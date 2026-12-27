"""Tables. SQLite in one file by default; PostgreSQL by changing SMCP_DATABASE_URL.

No name is stored about the person who is assessed, only a random code made by
the app. Who a code belongs to is a list the instructor keeps somewhere else.
"""

from __future__ import annotations

import secrets
import time
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import JSON, ForeignKey, String, Text, create_engine, event, inspect, text
from sqlalchemy.exc import OperationalError, ProgrammingError
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_id() -> str:
    return secrets.token_hex(12)


def new_code() -> str:
    # No 0/O, 1/I/L: codes are read aloud and written on paper.
    return "P-" + "".join(secrets.choice("23456789ABCDEFGHJKMNPQRSTUVWXYZ") for _ in range(6))


class Base(DeclarativeBase):
    pass


class Person(Base):
    __tablename__ = "people"
    code: Mapped[str] = mapped_column(String(12), primary_key=True, default=new_code)
    created_at: Mapped[str] = mapped_column(String(32), default=now)


class User(Base):
    __tablename__ = "users"
    id: Mapped[str] = mapped_column(String(24), primary_key=True, default=new_id)
    email: Mapped[str] = mapped_column(String(254), unique=True)
    role: Mapped[str] = mapped_column(String(12))               # instructor | trainee
    password_hash: Mapped[Optional[str]] = mapped_column(String(200))    # none until the invitation is used
    link_hash: Mapped[Optional[str]] = mapped_column(String(64), unique=True)
    link_expires: Mapped[Optional[str]] = mapped_column(String(32))
    accepted_at: Mapped[Optional[str]] = mapped_column(String(32))       # privacy notice read, 18 or over
    disabled: Mapped[bool] = mapped_column(default=False, server_default=text("false"))
    person_code: Mapped[Optional[str]] = mapped_column(ForeignKey("people.code"))
    created_at: Mapped[str] = mapped_column(String(32), default=now)


class Login(Base):
    __tablename__ = "logins"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    expires_at: Mapped[str] = mapped_column(String(32))


class Usage(Base):
    """Recordings sent per person and day."""
    __tablename__ = "usage"
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    day: Mapped[str] = mapped_column(String(10), primary_key=True)
    recordings: Mapped[int] = mapped_column(default=0)


class WrongPassword(Base):
    __tablename__ = "wrong_passwords"
    id: Mapped[int] = mapped_column(primary_key=True)
    who: Mapped[str] = mapped_column(String(64), index=True)      # hash of the address
    at: Mapped[float] = mapped_column()


class Recording(Base):
    __tablename__ = "recordings"
    id: Mapped[str] = mapped_column(String(24), primary_key=True, default=new_id)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[str] = mapped_column(String(32), default=now)
    filename: Mapped[str] = mapped_column(String(200))
    suffix: Mapped[str] = mapped_column(String(8))
    engine: Mapped[str] = mapped_column(String(20))
    speakers: Mapped[int] = mapped_column(default=0)
    language: Mapped[str] = mapped_column(String(8), default="en")
    status: Mapped[str] = mapped_column(String(12), default="queued")   # queued | running | done | failed
    error: Mapped[Optional[str]] = mapped_column(Text)
    # Who is working on it. Several copies of the app may run, and any of them may be stopped.
    owner: Mapped[Optional[str]] = mapped_column(String(24))
    heartbeat: Mapped[Optional[str]] = mapped_column(String(32))
    tries: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    stage: Mapped[Optional[str]] = mapped_column(String(60))
    progress: Mapped[Optional[float]] = mapped_column()
    transcript: Mapped[Optional[dict]] = mapped_column(JSON)            # the machine's version, never edited
    # Set only when the audio was sent to an outside service.
    cleared_by: Mapped[Optional[str]] = mapped_column(String(24))
    cleared_at: Mapped[Optional[str]] = mapped_column(String(32))
    audio_deleted_at: Mapped[Optional[str]] = mapped_column(String(32))


class Assessment(Base):
    __tablename__ = "assessments"
    id: Mapped[str] = mapped_column(String(24), primary_key=True, default=new_id)
    created_by: Mapped[str] = mapped_column(ForeignKey("users.id"))
    created_at: Mapped[str] = mapped_column(String(32), default=now)
    title: Mapped[str] = mapped_column(String(120))
    person_code: Mapped[Optional[str]] = mapped_column(ForeignKey("people.code"))
    recording_id: Mapped[Optional[str]] = mapped_column(ForeignKey("recordings.id"))
    source: Mapped[str] = mapped_column(String(12))             # recording | transcript
    turns_changed: Mapped[Optional[int]]
    status: Mapped[str] = mapped_column(String(12))             # scored | escalated
    score: Mapped[Optional[float]]
    alert_count: Mapped[int]
    engine_version: Mapped[str] = mapped_column(String(20))
    turns: Mapped[list] = mapped_column(JSON)
    score_speakers: Mapped[Optional[list]] = mapped_column(JSON)
    result: Mapped[dict] = mapped_column(JSON)


def _add_new_columns(engine) -> None:
    """Bring a database made by an older version up to date. It only ever adds."""
    present = inspect(engine)
    with engine.begin() as con:
        for table in Base.metadata.sorted_tables:
            have = {c["name"] for c in present.get_columns(table.name)}
            for c in table.columns:
                if c.name not in have:
                    default = f" DEFAULT {c.server_default.arg}" if c.server_default is not None else ""
                    con.execute(text(f'ALTER TABLE {table.name} ADD COLUMN {c.name} '
                                     f'{c.type.compile(engine.dialect)}{default}'))


def connect(url: str) -> sessionmaker:
    """Open the database or raise. There is no fallback to another one."""
    lite = url.startswith("sqlite")
    engine = create_engine(url, pool_pre_ping=True,
                           connect_args={"check_same_thread": False, "timeout": 15} if lite else {})
    if lite:
        @event.listens_for(engine, "connect")
        def _pragmas(con, _):
            con.execute("PRAGMA foreign_keys=ON")
            con.execute("PRAGMA journal_mode=WAL")
    for again in (True, False):
        try:
            Base.metadata.create_all(engine)
            _add_new_columns(engine)
            break
        except (OperationalError, ProgrammingError):     # another copy of the app was doing the same
            if not again:
                raise
            time.sleep(1)
    return sessionmaker(engine, expire_on_commit=False)
