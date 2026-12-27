"""Copy what a server needs, and nothing else, into a new folder.

The project folder also holds transcripts, recordings and results. None of
those may reach a server or GitHub, so this copies from a fixed list instead
of leaving things out.
"""

from __future__ import annotations

import shutil
from pathlib import Path

from .engine import CORE, CORE_FOLDERS
from .settings import APP_DIR, ConfigError

ENGINE_FILES = (*CORE, "critical_policy.json", "audio_transcription.py", "audio_worker.py", "text_parsing.py")
APP_FILES = ("requirements.txt", "requirements-server.txt")
IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "test*", "*.csv", "*.xlsx", "*.docx", "*.jsonl", "*.wav", "*.db")
GITIGNORE = ".env\ndata/\n__pycache__/\n*.db\n*.csv\n*.xlsx\n*.docx\n*.wav\n*.mp3\n*.m4a\n*.flac\n*.ogg\n"


def pack(engine_dir: Path, target: Path, host: str = "render",
         address: str | None = None, home: str | None = None) -> list[str]:
    target = target.resolve()
    if target.exists() and any(p.name != ".git" for p in target.iterdir()) and not (target / "smcp_analysis").exists():
        raise ConfigError(f"{target} already holds something else. Choose a new folder.")
    for old in ("smcp_analysis", "webapp"):
        shutil.rmtree(target / old, ignore_errors=True)
    source, engine, app = engine_dir / "smcp_analysis", target / "smcp_analysis", target / "webapp"
    engine.mkdir(parents=True)
    app.mkdir()
    for name in ENGINE_FILES:
        if (source / name).exists():
            shutil.copyfile(source / name, engine / name)
    for name in CORE_FOLDERS:
        shutil.copytree(source / name, engine / name, ignore=IGNORE)
    for name in APP_FILES:
        shutil.copyfile(APP_DIR / name, app / name)
    shutil.copytree(APP_DIR / "smcp_web", app / "smcp_web", ignore=IGNORE)
    for p in (APP_DIR / ("server" if host == "render" else "cpanel")).iterdir():
        shutil.copyfile(p, target / p.name)
    if host == "cpanel" and address and home:
        (app / ".env").write_text(f"SMCP_PUBLIC_URL=https://{address}\nSMCP_DATA_DIR={home}/smcp-data\n"
                                  "SMCP_DATABASE_URL=file\n", encoding="utf-8")
    (target / ".gitignore").write_text(GITIGNORE, encoding="utf-8")
    return sorted(p.relative_to(target).as_posix() for p in target.rglob("*")
                  if p.is_file() and ".git" not in p.relative_to(target).parts)
