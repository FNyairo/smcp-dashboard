"""
test_storage_migration.py — regression tests for the 2026-07-27 SQLite
schema-drift fix.

Background: a local `smcp_sessions.db` created before the `user_id` column
existed kept 12 columns, while `save_session()` supplied 13 values. Every save
against such a file crashed:

    sqlite3.OperationalError: table smcp_sessions has 12 columns
    but 13 values were supplied

The crash was the visible half of the bug. The dangerous half was that
`ALTER TABLE ADD COLUMN` appends to the END of a table's physical column
order, whereas the declared schema puts `user_id` BEFORE `payload` and
`app_session_id`. Simply adding the missing column would have left a
positional `INSERT INTO t VALUES (...)` writing user_id into payload, payload
into app_session_id, and app_session_id into user_id — silently, with no
error. `test_migrated_db_writes_land_in_the_correct_columns` is the test that
matters; it fails on the positional INSERT even once the column exists.

Run (Windows/PowerShell — `python3` is a Store alias stub there):
      python smcp_analysis\test_storage_migration.py
Run (macOS/Linux):
      python3 smcp_analysis/test_storage_migration.py
"""
import os
import sqlite3
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from smcp_analysis.storage import SessionStore  # noqa: E402

# The exact schema shipped before `user_id` was introduced.
_LEGACY_12_COL_SCHEMA = """
    CREATE TABLE smcp_sessions (
        id               TEXT PRIMARY KEY,
        created_at       TEXT NOT NULL,
        source           TEXT,
        operator_id      TEXT,
        transcript       TEXT,
        total_utterances INTEGER,
        compliance_rate  REAL,
        violation_counts TEXT,
        violations       TEXT,
        engine_version   TEXT,
        payload          TEXT,
        app_session_id   TEXT
    )
"""

_ANALYSIS = {
    "compliance_rate": 88.5,
    "total_utterances": 4,
    "counts": {"V2.7": 1},
    "violations": [{"variable_id": "V2.7"}],
}


def _legacy_db():
    path = os.path.join(tempfile.mkdtemp(), "legacy_smcp_sessions.db")
    with sqlite3.connect(path) as con:
        con.execute(_LEGACY_12_COL_SCHEMA)
    return path


def _columns(path):
    with sqlite3.connect(path) as con:
        return [c[1] for c in con.execute("PRAGMA table_info(smcp_sessions)")]


def _row(path, rid):
    cols = _columns(path)
    with sqlite3.connect(path) as con:
        raw = list(con.execute("SELECT * FROM smcp_sessions WHERE id=?", (rid,)))[0]
    return dict(zip(cols, raw))


def test_legacy_db_gains_the_missing_user_id_column():
    path = _legacy_db()
    assert "user_id" not in _columns(path), "fixture is not a legacy DB"
    SessionStore(sqlite_path=path)
    assert "user_id" in _columns(path), "migration did not add user_id"


def test_save_against_legacy_db_does_not_raise():
    """This is the reported crash: 12 columns but 13 values supplied."""
    path = _legacy_db()
    store = SessionStore(sqlite_path=path)
    store.save_session(_ANALYSIS, user_id="U1", payload={"k": "v"},
                       app_session_id="A1")


def test_migrated_db_writes_land_in_the_correct_columns():
    """The important one — guards against silent cross-column corruption.

    On a migrated DB the physical order is (..., payload, app_session_id,
    user_id) while the value tuple is ordered (..., user_id, payload,
    app_session_id). A positional INSERT passes the crash test above and still
    corrupts all three fields. Only a named-column INSERT survives this.
    """
    path = _legacy_db()
    store = SessionStore(sqlite_path=path)
    rid = store.save_session(_ANALYSIS, transcript="Vessel. Station VTS.",
                             source="typed", operator_id="HASHED",
                             engine_version="test-engine",
                             user_id="USER-123", payload={"k": "v"},
                             app_session_id="APP-9")
    row = _row(path, rid)
    assert row["user_id"] == "USER-123", f"user_id corrupted: {row['user_id']!r}"
    assert row["app_session_id"] == "APP-9", f"app_session_id corrupted: {row['app_session_id']!r}"
    assert row["payload"] == '{"k": "v"}', f"payload corrupted: {row['payload']!r}"
    assert row["engine_version"] == "test-engine"
    assert row["source"] == "typed"


def test_fresh_db_has_all_thirteen_columns():
    path = os.path.join(tempfile.mkdtemp(), "fresh.db")
    SessionStore(sqlite_path=path)
    cols = _columns(path)
    assert len(cols) == 13, f"expected 13 columns, got {len(cols)}: {cols}"
    for expected in ("user_id", "payload", "app_session_id"):
        assert expected in cols


def test_fresh_db_writes_land_in_the_correct_columns():
    path = os.path.join(tempfile.mkdtemp(), "fresh.db")
    store = SessionStore(sqlite_path=path)
    rid = store.save_session(_ANALYSIS, user_id="U1", payload={"x": 1},
                             app_session_id="A1")
    row = _row(path, rid)
    assert row["user_id"] == "U1"
    assert row["payload"] == '{"x": 1}'
    assert row["app_session_id"] == "A1"


def test_migration_is_idempotent():
    """Re-opening an already-migrated DB must not raise or duplicate columns."""
    path = _legacy_db()
    SessionStore(sqlite_path=path)
    first = _columns(path)
    SessionStore(sqlite_path=path)
    SessionStore(sqlite_path=path)
    assert _columns(path) == first


def test_sessions_remain_readable_after_migration():
    path = _legacy_db()
    store = SessionStore(sqlite_path=path)
    store.save_session(_ANALYSIS, user_id="U1", payload={"x": 1},
                       app_session_id="A1")
    rows = store.list_sessions(limit=5)
    assert rows and rows[0]["user_id"] == "U1"
    rich = store.list_sessions(limit=5, include_payload=True)
    assert "payload" in rich[0] and "app_session_id" in rich[0]


if __name__ == "__main__":
    failures = 0
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            try:
                fn()
                print(f"PASS  {name}")
            except AssertionError as exc:
                failures += 1
                print(f"FAIL  {name}: {exc}")
            except Exception as exc:  # noqa: BLE001
                failures += 1
                print(f"ERROR {name}: {type(exc).__name__}: {exc}")
    print(f"\n{failures} failure(s)")
    sys.exit(1 if failures else 0)
