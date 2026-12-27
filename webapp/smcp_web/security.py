"""Passwords, sign-ins and who may see what. Standard library only."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
import threading
import time
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request
from sqlalchemy import delete, func, select

from .db import Login, User, WrongPassword

COOKIE = "smcp_session"
HOURS = 12
MIN_PASSWORD = 12
LINK_HOURS = 72
_N, _R, _P = 2 ** 15, 8, 3
# Each check takes 32 MB for a moment. Two at a time keeps a small server alive.
_SLOTS = threading.BoundedSemaphore(2)


def _scrypt(password: str, salt: bytes) -> bytes:
    with _SLOTS:
        return hashlib.scrypt(password.encode(), salt=salt, n=_N, r=_R, p=_P, maxmem=64 * 1024 * 1024, dklen=32)


def hash_password(password: str) -> str:
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"The password needs at least {MIN_PASSWORD} characters.")
    salt = secrets.token_bytes(16)
    return "scrypt$" + "$".join(base64.b64encode(b).decode() for b in (salt, _scrypt(password, salt)))


def check_password(password: str, stored: str) -> bool:
    salt, want = (base64.b64decode(x) for x in stored.split("$")[1:])
    return hmac.compare_digest(_scrypt(password, salt), want)


# Compared against when the address is unknown, so timing does not reveal it.
_NOBODY = hash_password(secrets.token_hex(16))


class Throttle:
    """After 5 wrong passwords for one address, wait 5 minutes. Kept in the database,
    because several copies of the app may be answering."""

    def __init__(self, sessions, limit=5, window=300):
        self.sessions, self.limit, self.window = sessions, limit, window

    def check(self, key: str) -> None:
        with self.sessions() as db:
            n = db.scalar(select(func.count()).select_from(WrongPassword).where(
                WrongPassword.who == _digest(key), WrongPassword.at > time.time() - self.window))
        if n >= self.limit:
            raise HTTPException(429, "Too many attempts. Wait five minutes and try again.")

    def fail(self, key: str) -> None:
        with self.sessions() as db:
            db.execute(delete(WrongPassword).where(WrongPassword.at < time.time() - self.window))
            db.add(WrongPassword(who=_digest(key), at=time.time()))
            db.commit()

    def clear(self, key: str) -> None:
        with self.sessions() as db:
            db.execute(delete(WrongPassword).where(WrongPassword.who == _digest(key)))
            db.commit()


def _digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def sign_in(db, throttle: Throttle, email: str, password: str) -> tuple[User, str]:
    email = email.strip().lower()
    throttle.check(email)
    user = db.scalar(select(User).where(User.email == email))
    known = user is not None and user.password_hash is not None and not user.disabled
    if not check_password(password, user.password_hash if known else _NOBODY) or not known:
        throttle.fail(email)
        raise HTTPException(401, "Wrong email or password.")
    throttle.clear(email)
    return user, open_session(db, user)


def open_session(db, user: User) -> str:
    present = datetime.now(timezone.utc)
    db.execute(delete(Login).where(Login.expires_at < present.isoformat()))
    token = secrets.token_urlsafe(32)
    db.add(Login(token_hash=_digest(token), user_id=user.id,
                 expires_at=(present + timedelta(hours=HOURS)).isoformat()))
    db.commit()
    return token


def close_sessions(db, user: User, keep: str = "") -> None:
    db.execute(delete(Login).where(Login.user_id == user.id, Login.token_hash != _digest(keep)))


def new_link(user: User) -> str:
    """A one-time link to choose a password. Only its hash is stored."""
    token = secrets.token_urlsafe(32)
    user.link_hash = _digest(token)
    user.link_expires = (datetime.now(timezone.utc) + timedelta(hours=LINK_HOURS)).isoformat()
    return token


def user_of_link(db, token: str) -> User:
    user = db.scalar(select(User).where(User.link_hash == _digest(token)))
    if user is None or user.disabled or user.link_expires < datetime.now(timezone.utc).isoformat():
        raise HTTPException(410, "This link has been used or has expired. Ask for a new one.")
    return user


def sign_out(db, token: str) -> None:
    db.execute(delete(Login).where(Login.token_hash == _digest(token)))
    db.commit()


def user_from(request: Request, db) -> User:
    token = request.cookies.get(COOKIE)
    login = db.get(Login, _digest(token)) if token else None
    if login is None or login.expires_at < datetime.now(timezone.utc).isoformat():
        raise HTTPException(401, "Please sign in.")
    user = db.get(User, login.user_id)
    if user is None or user.disabled:
        raise HTTPException(401, "Please sign in.")
    return user


def may_see(user: User, item) -> bool:
    """Instructors see everything; a trainee sees what is theirs."""
    code = getattr(item, "person_code", None)
    return (user.role == "instructor" or item.created_by == user.id
            or (code is not None and code == user.person_code))
