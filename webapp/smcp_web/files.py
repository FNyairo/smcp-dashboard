"""Transcript files -> rows of speaker, timestamp and utterance."""

from __future__ import annotations

import csv
import io
import zipfile

NEEDS = "The table needs a column named utterance, and ideally speaker and timestamp."
MAX_UNPACKED = 50 << 20


class FileProblem(ValueError):
    pass


def tidy(rows) -> list[dict]:
    out = [{"speaker": (r.get("speaker") or "").strip().upper(), "timestamp": (r.get("timestamp") or "").strip(),
            "utterance": " ".join(r["utterance"].split())} for r in rows if (r.get("utterance") or "").strip()]
    if not out:
        raise FileProblem("No turns were found in this transcript.")
    if len(out) > 1000:
        raise FileProblem("This transcript has more than 1,000 turns. Split it into sessions.")
    return out


def from_text(text: str) -> list[dict]:
    from smcp_analysis.text_parsing import parse_transcript_text
    return tidy(parse_transcript_text(text))


def _cell(value) -> str:
    if value is None:
        return ""
    if hasattr(value, "strftime"):
        return value.strftime("%H:%M:%S")
    return str(value)


def _table(rows) -> list[dict] | None:
    """Rows of cells -> turns, if one of the first rows names an utterance column."""
    rows = [[_cell(c) for c in r] for r in rows]
    for i, r in enumerate(rows[:20]):
        head = [c.strip().lower() for c in r]
        if "utterance" in head:
            return [dict(zip(head, body)) for body in rows[i + 1:]]
    return None


def from_csv(text: str) -> list[dict]:
    first = text.lstrip("\ufeff").splitlines()[:1] or [""]
    sep = ";" if first[0].count(";") > first[0].count(",") else ","       # Finnish Excel writes ;
    rows = _table(csv.reader(io.StringIO(text.lstrip("\ufeff")), delimiter=sep))
    if rows is None:
        raise FileProblem(NEEDS)
    return tidy(rows)


def _office(data: bytes) -> io.BytesIO:
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
                raise FileProblem("This file is too large.")
    except zipfile.BadZipFile as exc:
        raise FileProblem("This file could not be read. Save it again as .xlsx or .docx.") from exc
    return io.BytesIO(data)


def from_xlsx(data: bytes) -> list[dict]:
    import openpyxl
    book = openpyxl.load_workbook(_office(data), read_only=True, data_only=True)
    for sheet in book:
        rows = _table(sheet.iter_rows(values_only=True, max_row=5000, max_col=30))
        if rows is not None:
            return tidy(rows)
    raise FileProblem(NEEDS)


def from_docx(data: bytes) -> list[dict]:
    import docx
    document = docx.Document(_office(data))
    for table in document.tables:
        rows = _table([c.text for c in r.cells] for r in table.rows)
        if rows is not None:
            return tidy(rows)
    return from_text("\n".join(p.text for p in document.paragraphs))


def read(name: str, data: bytes) -> list[dict]:
    kind = name.rsplit(".", 1)[-1].lower()
    if kind in ("xlsx", "docx"):
        try:
            return {"xlsx": from_xlsx, "docx": from_docx}[kind](data)
        except FileProblem:
            raise
        except Exception as exc:  # noqa: BLE001 - damaged files fail in many ways
            raise FileProblem("This file could not be read. Open it, save it again and retry.") from exc
    if kind not in ("txt", "csv"):
        raise FileProblem("Use a text, CSV, Excel (.xlsx) or Word (.docx) file.")
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("cp1252", errors="replace")
    return from_csv(text) if kind == "csv" else from_text(text)
