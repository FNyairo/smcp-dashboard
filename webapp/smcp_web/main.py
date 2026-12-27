"""The web app: python -m smcp_web serve"""

# No "from __future__ import annotations" here: FastAPI has to read the local
# types (DB, Me, Instructor) inside create_app.

import errno
import threading
import time
from collections import Counter
from dataclasses import asdict
from pathlib import Path
from typing import Annotated, Optional

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, select, text
from sqlalchemy.orm import Session

from . import __version__, files, schemas as s, security, transcribe as t
from .db import Assessment, Login, Person, Recording, Usage, User, connect, now
from .engine import Engine
from .jobs import Jobs
from .settings import Settings

STATIC = Path(__file__).resolve().parent / "static"
LANGUAGES = ("en", "auto", "fi", "sv", "et")


def create_app(cfg: Optional[Settings] = None, run=t.transcribe) -> FastAPI:
    cfg = cfg or Settings.load()
    cfg.audio_dir.mkdir(parents=True, exist_ok=True)
    engine = Engine(cfg.engine_dir)
    sessions = connect(cfg.database_url)
    jobs, throttle = Jobs(cfg, sessions, run), security.Throttle(sessions)
    app = FastAPI(title="SMCP assessment", version=__version__, docs_url=None, redoc_url=None, openapi_url=None)
    app.state.sessions, app.state.jobs = sessions, jobs

    @app.middleware("http")
    async def guard(request: Request, call_next):
        # Another website cannot add this header without permission, which is
        # never given, so it cannot act through a signed-in user's browser.
        if request.method not in ("GET", "HEAD") and request.headers.get("x-smcp") != "1":
            return Response("Missing X-SMCP header", 403)
        r = await call_next(request)
        r.headers["Content-Security-Policy"] = ("default-src 'self'; style-src 'self' 'unsafe-inline'; "
                                                "frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        r.headers["X-Content-Type-Options"] = "nosniff"
        # Not no-referrer: some hosts' firewalls refuse a file upload that does not name the page it came
        # from. Other websites still learn nothing, and an invitation (after the #) is never part of it.
        r.headers["Referrer-Policy"] = "same-origin"
        if cfg.public_url:
            r.headers["Strict-Transport-Security"] = "max-age=31536000"
        if request.url.path.startswith("/api/"):
            r.headers["Cache-Control"] = "no-store"
        return r

    def database():
        with sessions() as db:
            yield db

    DB = Annotated[Session, Depends(database)]

    def signed_in(request: Request, db: DB) -> User:
        return security.user_from(request, db)

    Me = Annotated[User, Depends(signed_in)]

    def instructor(user: Me) -> User:
        if user.role != "instructor":
            raise HTTPException(403, "Only an instructor can do this.")
        return user

    Instructor = Annotated[User, Depends(instructor)]

    def fetch(db, model, item_id: str, user: User):
        item = db.get(model, item_id)
        if item is None or not security.may_see(user, item):
            raise HTTPException(404, "Not found.")       # the same answer either way
        return item

    @app.get("/api/health")
    def health(db: DB) -> dict:
        db.execute(text("select 1"))
        return {"ok": True}

    # ── signing in ──────────────────────────────────────────────────────────
    def me_out(user: User) -> s.Me:
        return s.Me(email=user.email, role=user.role, person_code=user.person_code)

    def give_cookie(response: Response, token: str) -> None:
        response.set_cookie(security.COOKIE, token, max_age=security.HOURS * 3600, httponly=True,
                            samesite="strict", secure=cfg.secure_cookie)

    @app.post("/api/login")
    def login(body: s.Credentials, response: Response, db: DB) -> s.Me:
        user, token = security.sign_in(db, throttle, body.email, body.password)
        give_cookie(response, token)
        return me_out(user)

    @app.post("/api/logout", status_code=204)
    def logout(request: Request, response: Response, db: DB) -> None:
        security.sign_out(db, request.cookies.get(security.COOKIE, ""))
        response.delete_cookie(security.COOKIE)

    @app.get("/api/me")
    def me(user: Me) -> s.Me:
        return me_out(user)

    def hashed(password: str) -> str:
        try:
            return security.hash_password(password)
        except ValueError as exc:
            raise HTTPException(422, str(exc)) from exc

    @app.post("/api/password", status_code=204)
    def change_password(body: s.NewPassword, request: Request, user: Me, db: DB) -> None:
        throttle.check(user.email)
        if not security.check_password(body.current, user.password_hash):
            throttle.fail(user.email)
            raise HTTPException(422, "The current password is not right.")
        user.password_hash = hashed(body.new)
        security.close_sessions(db, user, keep=request.cookies.get(security.COOKIE, ""))
        db.commit()

    # ── invitations ─────────────────────────────────────────────────────────
    # The link is /#/welcome/<token>. Browsers do not send what follows the #,
    # so the token never reaches a server log.
    @app.get("/api/notice")
    def notice() -> s.Notice:
        return s.Notice(engines=[e.id for e in t.engines(cfg) if e.ready],
                        keep_unchecked_days=cfg.keep_unchecked_days, contact=cfg.contact)

    @app.post("/api/invitation")
    def invitation(body: s.Link, db: DB) -> s.Invitation:
        user = security.user_of_link(db, body.token)
        return s.Invitation(email=user.email, role=user.role, first_time=user.accepted_at is None)

    @app.post("/api/invitation/accept")
    def accept(body: s.Accept, response: Response, db: DB) -> s.Me:
        user = security.user_of_link(db, body.token)
        if user.accepted_at is None and not (body.read_notice and body.adult):
            raise HTTPException(422, "Confirm both points to open the account.")
        user.password_hash = hashed(body.password)
        user.accepted_at = user.accepted_at or now()
        user.link_hash = user.link_expires = None
        security.close_sessions(db, user)
        give_cookie(response, security.open_session(db, user))      # writes; the next line opens its own session
        throttle.clear(user.email)
        return me_out(user)

    # ── accounts, for instructors ───────────────────────────────────────────
    def user_out(u: User) -> s.UserOut:
        state = "disabled" if u.disabled else "active" if u.password_hash else "invited"
        return s.UserOut(id=u.id, email=u.email, role=u.role, person_code=u.person_code, state=state)

    def other(db, uid: str, user: User) -> User:
        u = db.get(User, uid)
        if u is None:
            raise HTTPException(404, "Not found.")
        if u.id == user.id:
            raise HTTPException(409, "Ask another instructor to change your own account.")
        return u

    @app.get("/api/users")
    def users(user: Instructor, db: DB) -> list[s.UserOut]:
        return [user_out(u) for u in db.scalars(select(User).order_by(User.email))]

    @app.post("/api/users", status_code=201)
    def invite(body: s.NewUser, user: Instructor, db: DB) -> s.Invited:
        email = body.email.strip().lower()
        if db.scalar(select(User.id).where(User.email == email)):
            raise HTTPException(409, f"{email} already has an account.")
        person = Person() if body.role == "trainee" else None
        if person:
            db.add(person)
            db.flush()
        u = User(email=email, role=body.role, person_code=person.code if person else None)
        token = security.new_link(u)
        db.add(u)
        db.commit()
        return s.Invited(user=user_out(u), token=token)

    @app.post("/api/users/{uid}/link")
    def renew_link(uid: str, user: Instructor, db: DB) -> s.Invited:
        """For a lost invitation or a forgotten password. The old password works until the link is used."""
        u = other(db, uid, user)
        if u.disabled:
            raise HTTPException(409, "Open the account first.")
        token = security.new_link(u)
        db.commit()
        return s.Invited(user=user_out(u), token=token)

    @app.post("/api/users/{uid}/access")
    def set_access(uid: str, body: s.Access, user: Instructor, db: DB) -> s.UserOut:
        u = other(db, uid, user)
        u.disabled = body.disabled
        if u.disabled:
            u.link_hash = u.link_expires = None
            security.close_sessions(db, u)
        db.commit()
        return user_out(u)

    @app.delete("/api/users/{uid}", status_code=204)
    def delete_user(uid: str, user: Instructor, db: DB) -> None:
        """Remove a trainee and everything about them. Instructors can only be closed,
        because their assessments are about other people."""
        u = other(db, uid, user)
        if u.role == "instructor":
            raise HTTPException(409, "An instructor's account can be closed, not deleted.")
        if db.scalar(select(Recording.id).where(Recording.created_by == u.id, Recording.status == "running")):
            raise HTTPException(409, "Wait until this person's transcription has finished.")
        about = Assessment.created_by == u.id
        if u.person_code:
            about |= Assessment.person_code == u.person_code
        gone = list(db.scalars(select(Assessment).where(about)))
        recs = {x.recording_id for x in gone if x.recording_id}
        recs |= set(db.scalars(select(Recording.id).where(Recording.created_by == u.id)))
        for x in gone:
            db.delete(x)
        db.flush()
        paths = []
        for rid in recs:
            rec = db.get(Recording, rid)
            paths.append(jobs.path(rec))
            db.delete(rec)
        db.execute(delete(Login).where(Login.user_id == u.id))
        db.execute(delete(Usage).where(Usage.user_id == u.id))
        db.flush()
        code = u.person_code
        db.delete(u)
        db.flush()
        db.execute(delete(Person).where(Person.code == code))
        db.commit()
        for p in paths:
            p.unlink(missing_ok=True)

    # ── codes for the people who are assessed ───────────────────────────────
    @app.get("/api/people")
    def people(user: Instructor, db: DB) -> list[str]:
        return list(db.scalars(select(Person.code).order_by(Person.created_at.desc())))

    @app.post("/api/people", status_code=201)
    def new_person(user: Instructor, db: DB) -> str:
        person = Person()
        db.add(person)
        db.commit()
        return person.code

    @app.get("/api/people/{code}")
    def history(code: str, user: Me, db: DB) -> dict:
        """One person's sessions, oldest first, with the findings in each."""
        if user.role != "instructor" and code != user.person_code or db.get(Person, code) is None:
            raise HTTPException(404, "Not found.")
        rows = db.scalars(select(Assessment).where(Assessment.person_code == code).order_by(Assessment.created_at))
        out = []
        for a in rows:
            speakers = [x.upper() for x in a.score_speakers or []]
            turns = sum(not speakers or any(p in x["speaker"].upper() for p in speakers) for x in a.turns)
            out.append({**summary(a), "turns_assessed": turns,
                        "found": dict(Counter(f["aspect_id"] for f in a.result["findings"]))})
        return {"code": code, "sessions": out}

    # ── engines ─────────────────────────────────────────────────────────────
    @app.get("/api/engine")
    def engine_info(user: Me) -> s.EngineInfo:
        return engine.info()

    @app.get("/api/speech-engines")
    def speech_engines(user: Me) -> list[dict]:
        return [asdict(e) for e in t.engines(cfg)]

    checked: dict = {"at": 0.0}
    check_lock = threading.Lock()

    @app.get("/api/speech-engines/gemini/check")
    def check_gemini(user: Instructor) -> str:
        with check_lock:                    # at most one question to Google every ten seconds
            if time.monotonic() - checked["at"] > 10 or "answer" not in checked:
                checked.update(answer=t.check_gemini(cfg), at=time.monotonic())
            return checked["answer"]

    # ── recordings ──────────────────────────────────────────────────────────
    def recording_out(r: Recording, full=False) -> dict:
        stage, done = r.stage or "Waiting", r.progress or 0.0
        out = {"id": r.id, "filename": r.filename, "created_at": r.created_at, "engine": r.engine,
               "status": r.status, "error": r.error, "stage": stage, "progress": done,
               "has_audio": r.audio_deleted_at is None}
        if full and r.transcript:
            from smcp_analysis.audio_transcription import suggest_vts
            out |= {"transcript": r.transcript, "suggested_vts": suggest_vts(r.transcript["turns"])}
        return out

    @app.post("/api/recordings", status_code=201)
    def upload(user: Me, db: DB, file: Annotated[UploadFile, File()], engine_id: Annotated[str, Form()],
               speakers: Annotated[int, Form(ge=0, le=8)] = 2, language: Annotated[str, Form()] = "en",
               cleared: Annotated[bool, Form()] = False) -> dict:
        info = next((e for e in t.engines(cfg) if e.id == engine_id), None)
        if info is None or not info.ready:
            raise HTTPException(422, info.note if info else "Unknown speech engine.")
        if info.cloud and not cleared:
            raise HTTPException(422, f"Confirm that this recording may be sent to {info.name}.")
        if language not in LANGUAGES:
            raise HTTPException(422, "Unknown language.")
        name = Path(file.filename or "recording").name[:200]
        suffix = name.rsplit(".", 1)[-1].lower()
        if suffix not in t.MIME:
            raise HTTPException(422, "Use a WAV, MP3, M4A, FLAC or OGG file.")
        today = db.get(Usage, (user.id, now()[:10])) or Usage(user_id=user.id, day=now()[:10], recordings=0)
        if info.cloud and today.recordings >= cfg.daily_recordings:
            raise HTTPException(429, f"The limit of {cfg.daily_recordings} recordings a day has been reached.")
        rec = Recording(created_by=user.id, filename=name, suffix=suffix, engine=engine_id, speakers=speakers,
                        language=language, cleared_by=user.id if info.cloud else None,
                        cleared_at=now() if info.cloud else None)
        db.add(rec)
        db.flush()
        path, size = jobs.path(rec), 0
        try:
            with path.open("wb") as out:
                while chunk := file.file.read(1 << 20):
                    size += len(chunk)
                    if size > cfg.max_upload_mb << 20:
                        raise HTTPException(413, f"The file is larger than {cfg.max_upload_mb} MB.")
                    out.write(chunk)
            if not size:
                raise HTTPException(422, "The file is empty.")
        except BaseException as exc:
            path.unlink(missing_ok=True)
            if isinstance(exc, OSError) and exc.errno == errno.ENOSPC:
                raise HTTPException(507, "The server has no room for this recording. Tell the instructor.") from exc
            raise
        if info.cloud:
            today.recordings += 1
            db.add(today)
        db.commit()
        jobs.submit(rec)
        return recording_out(rec)

    @app.get("/api/recordings")
    def recordings(user: Me, db: DB) -> list[dict]:
        """Recordings of this user that have not become an assessment yet."""
        if time.monotonic() - jobs.looked > 10:
            jobs.rescue()
        used = select(Assessment.recording_id).where(Assessment.recording_id.is_not(None))
        q = select(Recording).where(Recording.created_by == user.id, Recording.id.not_in(used))
        return [recording_out(r) for r in db.scalars(q.order_by(Recording.created_at.desc()))]

    @app.get("/api/recordings/{rid}")
    def recording(rid: str, user: Me, db: DB) -> dict:
        if time.monotonic() - jobs.looked > 10:
            jobs.rescue()
        return recording_out(fetch(db, Recording, rid, user), full=True)

    @app.get("/api/recordings/{rid}/audio")
    def audio(rid: str, user: Me, db: DB) -> FileResponse:
        rec = fetch(db, Recording, rid, user)
        if rec.audio_deleted_at or not jobs.path(rec).exists():
            raise HTTPException(404, "The audio has been deleted.")
        return FileResponse(jobs.path(rec), media_type=t.MIME[rec.suffix])

    def drop_audio(rec: Recording) -> None:
        jobs.path(rec).unlink(missing_ok=True)
        rec.audio_deleted_at = now()

    @app.delete("/api/recordings/{rid}", status_code=204)
    def delete_recording(rid: str, user: Me, db: DB) -> None:
        rec = fetch(db, Recording, rid, user)
        if rec.status == "running":
            raise HTTPException(409, "Wait until the transcription has finished.")
        if db.scalar(select(Assessment.id).where(Assessment.recording_id == rid)):
            raise HTTPException(409, "An assessment uses this recording. Delete the assessment instead.")
        drop_audio(rec)
        db.delete(rec)
        db.commit()

    # ── transcripts and assessments ─────────────────────────────────────────
    @app.post("/api/transcripts/parse")
    def parse(body: s.TranscriptText, user: Me) -> list[dict]:
        return read_rows(lambda: files.from_csv(body.text) if body.kind == "csv" else files.from_text(body.text))

    @app.post("/api/transcripts/file")
    def parse_file(user: Me, file: Annotated[UploadFile, File()]) -> list[dict]:
        data = file.file.read((10 << 20) + 1)
        if len(data) > 10 << 20:
            raise HTTPException(413, "The file is larger than 10 MB.")
        return read_rows(lambda: files.read(file.filename or "", data))

    def read_rows(fn) -> list[dict]:
        try:
            return fn()
        except files.FileProblem as exc:
            raise HTTPException(422, str(exc)) from exc

    def summary(a: Assessment) -> dict:
        return {k: getattr(a, k) for k in ("id", "created_at", "title", "person_code", "source", "status",
                                          "score", "alert_count", "engine_version")}

    @app.post("/api/assessments", status_code=201)
    def assess(body: s.NewAssessment, user: Me, db: DB) -> dict:
        code = body.person_code if user.role == "instructor" else user.person_code
        if code and db.get(Person, code) is None:
            raise HTTPException(422, "Unknown code. Create one first; names are not accepted.")
        rec, changed = None, None
        if body.recording_id:
            rec = fetch(db, Recording, body.recording_id, user)
            if rec.status != "done":
                raise HTTPException(409, "This recording has no finished transcript.")
            if not body.confirmed:
                raise HTTPException(422, "Confirm that you have checked the transcript against the recording.")
            if db.scalar(select(Assessment.id).where(Assessment.recording_id == rec.id)):
                raise HTTPException(409, "This recording has already been assessed.")
            said = [x["utterance"].strip() for x in rec.transcript["turns"]]
            final = [x.utterance.strip() for x in body.turns]
            changed = sum(x not in said for x in final) + max(len(said) - len(final), 0)
        result = engine.analyse(body)
        a = Assessment(created_by=user.id, title=body.title.strip(), person_code=code,
                       recording_id=rec.id if rec else None, source="recording" if rec else "transcript",
                       turns_changed=changed, status=result.status, score=result.score,
                       alert_count=len(result.alerts), engine_version=result.provenance.engine_version,
                       turns=[x.model_dump() for x in body.turns], score_speakers=body.score_speakers,
                       result=result.model_dump())
        db.add(a)
        if rec and not body.keep_audio:
            drop_audio(rec)
        db.commit()
        return summary(a)

    @app.get("/api/assessments")
    def assessments(user: Me, db: DB) -> list[dict]:
        rows = db.scalars(select(Assessment).order_by(Assessment.created_at.desc()).limit(500))
        return [summary(a) for a in rows if security.may_see(user, a)]

    @app.get("/api/overview")
    def overview(user: Me, db: DB) -> dict:
        """The start page: the latest sessions with what was found, and the latest critical one."""
        rows = [a for a in db.scalars(select(Assessment).order_by(Assessment.created_at.desc()).limit(500))
                if security.may_see(user, a)][:200]
        worst = next((a for a in rows if a.result["alerts"]), None)
        return {
            "sessions": [{**summary(a), "found": dict(Counter(f["aspect_id"] for f in a.result["findings"]))}
                         for a in rows],
            "latest_critical": worst and {**summary(worst), "alert": worst.result["alerts"][0]},
        }

    @app.get("/api/assessments/{aid}")
    def assessment(aid: str, user: Me, db: DB) -> dict:
        a = fetch(db, Assessment, aid, user)
        rec = db.get(Recording, a.recording_id) if a.recording_id else None
        return {**summary(a), "turns": a.turns, "score_speakers": a.score_speakers, "result": a.result,
                "turns_changed": a.turns_changed,
                "recording": {"id": rec.id, "engine": rec.transcript["engine"],
                              "has_audio": rec.audio_deleted_at is None} if rec else None}

    @app.delete("/api/assessments/{aid}", status_code=204)
    def delete_assessment(aid: str, user: Me, db: DB) -> None:
        a = fetch(db, Assessment, aid, user)
        if user.role != "instructor" and a.created_by != user.id:
            raise HTTPException(403, "Only an instructor can delete this.")
        rec = db.get(Recording, a.recording_id) if a.recording_id else None
        db.delete(a)
        db.flush()
        if rec:                       # the transcript goes with the assessment
            drop_audio(rec)
            db.delete(rec)
        db.commit()

    if STATIC.exists():
        app.mount("/", StaticFiles(directory=STATIC, html=True), name="web")
    return app
