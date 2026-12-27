"""python -m smcp_web serve | add-user | set-password | users | gemini-key | check-gemini | pack"""

from __future__ import annotations

import argparse
import dataclasses
import getpass
import sys
from pathlib import Path

from sqlalchemy import delete, select

from .db import Login, Person, User, connect
from .security import MIN_PASSWORD, hash_password, new_link
from .settings import APP_DIR, ConfigError, Settings, write_env_value


def ask_password() -> str:
    while True:
        first = getpass.getpass(f"Password (at least {MIN_PASSWORD} characters, not shown while typing): ")
        try:
            hashed = hash_password(first)
        except ValueError as exc:
            print(exc)
            continue
        if getpass.getpass("The same password again: ") == first:
            return hashed
        print("The two did not match.")


def add_user(sessions, email: str, role: str, hashed: str) -> str | None:
    """Create an account. Returns the trainee's code, if there is one."""
    email = email.strip().lower()
    if "@" not in email:
        raise ValueError("That is not an email address.")
    with sessions() as db:
        if db.scalar(select(User).where(User.email == email)):
            raise ValueError(f"{email} already has an account.")
        person = Person() if role == "trainee" else None
        if person:
            db.add(person)
            db.flush()
        db.add(User(email=email, role=role, password_hash=hashed, person_code=person.code if person else None))
        db.commit()
        return person.code if person else None


def first_invitation(cfg, sessions) -> str | None:
    """A new server has no accounts. Its owner reads this link in the host's log."""
    email = cfg.first_admin.strip().lower()
    if not email:
        return None
    with sessions() as db:
        if db.scalar(select(User.id).where(User.password_hash.is_not(None)).limit(1)):
            return None
        user = db.scalar(select(User).where(User.email == email)) or User(email=email, role="instructor")
        token = new_link(user)
        db.add(user)
        db.commit()
    return f"{cfg.public_url or 'http://127.0.0.1:8000'}/#/welcome/{token}"


def once(key: str) -> str:
    """The window hides what is pasted, so people paste again. Undo that."""
    size = (key + key).find(key, 1)
    return key[:size]


def check(cfg, clip: str | None) -> int:
    from .transcribe import TranscriptionError, check_gemini, transcribe
    answer = check_gemini(cfg)
    print("Gemini Transcribe 1:", answer)
    if answer != "ready" or not clip:
        return 0 if answer == "ready" else 1
    sys.path.insert(0, str(cfg.engine_dir))
    try:
        out = transcribe(cfg, "gemini", Path(clip.strip('"')), progress=lambda stage, _: print(f"  {stage}..."))
    except (TranscriptionError, OSError) as exc:
        print("It did not work:", exc)
        return 1
    print()
    for x in out["turns"]:
        print(f"  {x['start']:6.1f}s  {x['speaker']}: {x['utterance']}")
    return 0


def main() -> int:
    p = argparse.ArgumentParser(prog="python -m smcp_web")
    sub = p.add_subparsers(dest="cmd", required=True)
    serve = sub.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    serve.add_argument("--open", action="store_true", help="open the browser")
    add = sub.add_parser("add-user")
    add.add_argument("email", nargs="?")
    add.add_argument("--role", choices=("instructor", "trainee"), default="instructor")
    pw = sub.add_parser("set-password")
    pw.add_argument("email")
    sub.add_parser("users")
    sub.add_parser("has-users")
    sub.add_parser("gemini-key", help="store the Gemini key in webapp/.env")
    test = sub.add_parser("check-gemini", help="ask Google whether the key works")
    test.add_argument("recording", nargs="?", help="also transcribe this file; it is sent to Google")
    first = sub.add_parser("first-link", help="on a server: make the link that opens the first account")
    first.add_argument("email", nargs="?")
    box = sub.add_parser("pack", help="copy what a server needs into a new folder")
    box.add_argument("folder", type=Path)
    box.add_argument("--address", help="cPanel: the web address, such as smcp.example.org")
    box.add_argument("--home", help="cPanel: the home directory, such as /home/user")
    box.add_argument("--for", dest="host", choices=("render", "cpanel"), default="render")
    a = p.parse_args()

    if a.cmd == "gemini-key":
        key = getpass.getpass("Paste the Gemini key and press Enter (it is not shown): ").strip()
        if not key:
            if not (APP_DIR / ".env").exists():
                write_env_value(APP_DIR / ".env", "GEMINI_API_KEY", "")
            print("Skipped. Run gemini-key.bat when you have the key.")
            return 0
        if not key.isprintable() or " " in key:
            raise ValueError("That is not a key, and nothing was changed. To paste in this window, click the right mouse button.")
        if key != once(key):
            key = once(key)
            print("The key was pasted more than once. One copy is kept.")
        write_env_value(APP_DIR / ".env", "GEMINI_API_KEY", key)
        print(f"{len(key)} characters received.")
        print("Stored in webapp\\.env. Asking Google...")
        return check(Settings.load(), None)
    cfg = Settings.load()
    if a.cmd == "check-gemini":
        return check(cfg, a.recording)
    if a.cmd == "pack":
        from .pack import pack
        names = pack(cfg.engine_dir, a.folder, a.host, a.address, a.home)
        print("\n".join(names) + f"\n\n{len(names)} files are in {a.folder.resolve()}")
        return 0
    if a.cmd == "first-link":
        if a.email:
            cfg = dataclasses.replace(cfg, first_admin=a.email)
        cfg.audio_dir.mkdir(parents=True, exist_ok=True)
        cfg.data_dir.chmod(0o700)             # on a shared server, for this account only
        link = first_invitation(cfg, connect(cfg.database_url))
        print(f"\nOpen this once, within 72 hours, and keep it to yourself:\n{link}\n" if link else
              "Give your email address after first-link." if not cfg.first_admin else "There is already an account. Sign in, or use set-password.")
        return 0 if link else 1
    if a.cmd == "serve":
        if a.host not in ("127.0.0.1", "localhost", "::1") and not cfg.public_url:
            raise ConfigError("To answer other computers, set SMCP_PUBLIC_URL to the https address people will "
                              "use. Without https, passwords would travel in the open.")
        import threading
        import webbrowser

        import uvicorn

        from .main import create_app
        app = create_app(cfg)
        url = cfg.public_url or f"http://{a.host}:{a.port}"
        print(f"\n  SMCP assessment is running at {url}\n  Close this window to stop it.\n", flush=True)
        link = first_invitation(cfg, app.state.sessions)
        if link:
            print(f"  First account for {cfg.first_admin}. Open this link once, within 72 hours, "
                  f"and keep it to yourself:\n  {link}\n", flush=True)
        if a.open:
            threading.Timer(1.5, webbrowser.open, [url]).start()
        uvicorn.run(app, host=a.host, port=a.port, log_level="warning")
        return 0
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    sessions = connect(cfg.database_url)
    if a.cmd == "add-user":
        email = a.email or input("Email address for the account: ")
        code = add_user(sessions, email, a.role, ask_password())
        print(f"Account created for {email.strip().lower()} ({a.role})." + (f" Code: {code}" if code else ""))
        return 0
    with sessions() as db:
        if a.cmd == "has-users":
            return 0 if db.scalar(select(User.id).limit(1)) else 1
        if a.cmd == "set-password":
            user = db.scalar(select(User).where(User.email == a.email.strip().lower()))
            if user is None:
                raise ValueError("No such account.")
            user.password_hash = ask_password()
            db.execute(delete(Login).where(Login.user_id == user.id))
            db.commit()
            print("Password changed. Open sign-ins for this account have been closed.")
        else:
            for u in db.scalars(select(User).order_by(User.email)):
                print(u.email, u.role, u.person_code or "", "closed" if u.disabled else "")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (ConfigError, ValueError) as exc:
        sys.exit(f"Error: {exc}")
