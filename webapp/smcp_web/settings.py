"""Configuration. Values come from the environment, then from webapp/.env."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1]


class ConfigError(RuntimeError):
    pass


def read_env_file(path: Path) -> dict:
    if not path.exists():
        return {}
    out = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, _, value = line.partition("=")
            out[key.strip()] = value.strip().strip("\"'")
    return out


def write_env_value(path: Path, key: str, value: str) -> None:
    lines = path.read_text(encoding="utf-8-sig").splitlines() if path.exists() else []
    kept = [x for x in lines if x.partition("=")[0].strip() != key]
    path.touch(mode=0o600)
    path.chmod(0o600)
    path.write_text("\n".join([*kept, f"{key}={value}"]) + "\n", encoding="utf-8")


@dataclass(frozen=True)
class Settings:
    engine_dir: Path
    data_dir: Path
    database_url: str
    secure_cookie: bool = False
    gemini_key: str = ""
    mistral_key: str = ""
    mistral_url: str = "https://api.eu.mistral.ai"
    max_upload_mb: int = 200
    daily_recordings: int = 40        # per person, so that one account cannot run up the bill
    keep_unchecked_days: int = 14     # recordings nobody turned into an assessment
    public_url: str = ""              # set on a server; the app then insists on https
    first_admin: str = ""             # who gets the first invitation on a new server
    contact: str = ""                 # shown in the privacy notice

    @property
    def audio_dir(self) -> Path:
        return self.data_dir / "audio"

    @classmethod
    def load(cls, env=None) -> "Settings":
        env = {**read_env_file(APP_DIR / ".env"), **os.environ} if env is None else env
        # By default this folder sits inside the dashboard project.
        engine = Path(env.get("SMCP_ENGINE_DIR") or APP_DIR.parent).resolve()
        if not (engine / "smcp_analysis" / "graph_engine.py").exists():
            raise ConfigError(f"No smcp_analysis folder in {engine}. Put the webapp folder inside the "
                              "dashboard project, or set SMCP_ENGINE_DIR in webapp/.env.")
        data = Path(env.get("SMCP_DATA_DIR") or APP_DIR / "data").resolve()
        # Render tells the app its own address.
        public = (env.get("SMCP_PUBLIC_URL") or env.get("RENDER_EXTERNAL_URL") or "").rstrip("/")
        if public and not public.startswith("https://"):
            raise ConfigError("SMCP_PUBLIC_URL has to start with https://")
        database = env.get("SMCP_DATABASE_URL", "")
        if public and not database:
            raise ConfigError("On a server SMCP_DATABASE_URL has to be set. Otherwise accounts and results "
                              "could disappear at the next restart.")
        if database == "file":           # one file in the data folder, where that folder is permanent
            database = f"sqlite:///{(data / 'smcp.db').as_posix()}"
        for short in ("postgres://", "postgresql://"):        # what hosts hand out
            if database.startswith(short):
                database = "postgresql+psycopg://" + database[len(short):]
        return cls(
            engine_dir=engine, data_dir=data,
            database_url=database or f"sqlite:///{(data / 'smcp.db').as_posix()}",
            secure_cookie=bool(public) or env.get("SMCP_SECURE_COOKIE", "0") == "1",
            public_url=public, first_admin=env.get("SMCP_FIRST_ADMIN", ""), contact=env.get("SMCP_CONTACT", ""),
            daily_recordings=int(env.get("SMCP_DAILY_RECORDINGS") or cls.daily_recordings),
            gemini_key=env.get("GEMINI_API_KEY", "").strip(), mistral_key=env.get("MISTRAL_API_KEY", "").strip(),
            mistral_url=(env.get("MISTRAL_BASE_URL") or cls.mistral_url).rstrip("/"),
        )
