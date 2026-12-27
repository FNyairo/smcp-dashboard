"""Transcription in the background: cloud engines three at a time, Whisper one."""

from __future__ import annotations

import logging
import secrets
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select, update

from .db import Assessment, Recording, now
from .transcribe import TranscriptionError, transcribe

log = logging.getLogger("smcp_web")


BEAT_S, LOST_S, MAX_TRIES = 15, 90, 3


class Jobs:
    """A web host may run several copies of the app and stop any of them. So each recording
    has an owner that signs in the database every few seconds. When the signs stop, the next
    copy that looks takes the recording over, and a late answer from the old owner is ignored."""

    def __init__(self, cfg, sessions, run=transcribe):
        self.cfg, self.sessions, self.run = cfg, sessions, run
        self.cloud = ThreadPoolExecutor(max_workers=3, thread_name_prefix="cloud")
        self.local = ThreadPoolExecutor(max_workers=1, thread_name_prefix="local")
        self.mine: set[str] = set()
        self.looked = 0.0
        with sessions() as db:
            # A server without a permanent disk loses its files at a restart.
            for r in db.scalars(select(Recording).where(Recording.audio_deleted_at.is_(None),
                                                        Recording.status.in_(("done", "failed")))):
                if not self.path(r).exists():
                    r.audio_deleted_at = now()
            db.commit()
        self.rescue()
        threading.Thread(target=self._daily, daemon=True, name="purge").start()
        threading.Thread(target=self._beat, daemon=True, name="beat").start()

    def _beat(self) -> None:
        while True:
            time.sleep(BEAT_S)
            if self.mine:
                try:
                    with self.sessions() as db:
                        db.execute(update(Recording).where(Recording.owner.in_(list(self.mine))).values(heartbeat=now()))
                        db.commit()
                except Exception:  # noqa: BLE001 - the next beat may succeed
                    log.exception("Could not sign for running transcriptions")

    def rescue(self) -> None:
        """Take over recordings whose owner has stopped."""
        self.looked = time.monotonic()
        limit = (datetime.now(timezone.utc) - timedelta(seconds=LOST_S)).isoformat(timespec="seconds")
        with self.sessions() as db:
            lost = list(db.scalars(select(Recording).where(
                Recording.status.in_(("queued", "running")),
                func.coalesce(Recording.heartbeat, Recording.created_at) < limit)))
            for r in lost:
                same = (Recording.id == r.id, Recording.owner.is_(None) if r.owner is None else Recording.owner == r.owner,
                        Recording.status == r.status)
                problem = ("The audio was lost in a restart. Upload it again." if not self.path(r).exists() else
                           "The app was stopped several times before this finished. Upload it again." if r.tries >= MAX_TRIES else None)
                if problem:
                    db.execute(update(Recording).where(*same).values(status="failed", error=problem, owner=None))
                    db.commit()
                    continue
                token = secrets.token_hex(12)
                won = db.execute(update(Recording).where(*same).values(
                    status="queued", owner=token, heartbeat=now(), tries=Recording.tries + 1, stage=None, progress=None)).rowcount
                db.commit()
                if won:                       # and no other copy was quicker
                    self._start(r.id, r.engine, token)

    def _daily(self) -> None:
        while True:
            try:
                with self.sessions() as db:
                    self.purge(db)
            except Exception:  # noqa: BLE001 - try again tomorrow
                log.exception("Could not delete old recordings")
            threading.Event().wait(24 * 3600)

    def purge(self, db) -> None:
        """Delete old recordings that never became an assessment."""
        limit = (datetime.now(timezone.utc) - timedelta(days=self.cfg.keep_unchecked_days)).isoformat()
        used = select(Assessment.recording_id).where(Assessment.recording_id.is_not(None))
        for r in db.scalars(select(Recording).where(Recording.created_at < limit, Recording.id.not_in(used),
                                                    Recording.status.in_(("done", "failed")))):
            self.path(r).unlink(missing_ok=True)
            db.delete(r)
        db.commit()

    def path(self, rec: Recording):
        return self.cfg.audio_dir / f"{rec.id}.{rec.suffix}"

    def submit(self, rec: Recording):
        token = secrets.token_hex(12)
        with self.sessions() as db:
            db.execute(update(Recording).where(Recording.id == rec.id).values(owner=token, heartbeat=now(), tries=1))
            db.commit()
        return self._start(rec.id, rec.engine, token)

    def _start(self, rid: str, engine: str, token: str):
        self.mine.add(token)
        return (self.local if engine == "whisper" else self.cloud).submit(self._work, rid, token)

    def _set(self, rid: str, token: str, **values) -> bool:
        with self.sessions() as db:
            n = db.execute(update(Recording).where(Recording.id == rid, Recording.owner == token).values(**values)).rowcount
            db.commit()
        return n == 1

    def _work(self, rid: str, token: str) -> None:
        try:
            if not self._set(rid, token, status="running", heartbeat=now()):
                return                        # deleted, or taken over, while it was waiting
            with self.sessions() as db:
                rec = db.get(Recording, rid)
            told = [0.0]

            def progress(stage: str, share: float) -> None:
                if time.monotonic() - told[0] > 1:          # not more than once a second
                    told[0] = time.monotonic()
                    self._set(rid, token, stage=stage[:60], progress=share, heartbeat=now())

            out, error = None, None
            try:
                out = self.run(self.cfg, rec.engine, self.path(rec), speakers=rec.speakers, language=rec.language,
                               progress=progress)
                if not out["turns"]:
                    error = "No speech was found in this recording."
            except TranscriptionError as exc:
                error = str(exc)
            except Exception:  # noqa: BLE001
                log.exception("Transcription failed")
                error = "Transcription stopped unexpectedly. The details are in the app's log."
            self._set(rid, token, status="failed" if error else "done", error=error,
                      transcript=None if error else out, owner=None)
        finally:
            self.mine.discard(token)
