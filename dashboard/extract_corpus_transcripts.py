"""
extract_corpus_transcripts.py — turn the annotated corpus workbook into
testable, speaker-labelled transcripts.

Rebuilds each EXCHANGE as an ordered transcript in the "VESSEL: …" / "VTS: …"
convention that smcp_analysis/text_parsing.py's split_speaker_label()
understands, so any exchange can be pasted straight into the MVP's *Paste
Transcript* box or the dashboard's *Upload Session* page with no reformatting.

Usage
-----
    python extract_corpus_transcripts.py                       # default corpus, write to project root
    python extract_corpus_transcripts.py path\\to\\corpus.xlsx   # a different workbook
    python extract_corpus_transcripts.py corpus.xlsx out_dir   # and a different output dir

(Windows: use `python`, not `python3` — the latter is a Microsoft Store alias
stub. macOS/Linux: `python3`.)

Outputs
-------
    <out>/SMCP_Corpus_Exchanges.md          indexed, browsable, every exchange
    <out>/exchanges/<Scenario>/EX###.txt    one plain-text file per exchange

Workbook layout (established by inspection, same as gold_loader.py)
-------------------------------------------------------------------
    col A : structural labels — "EXCHANGE n", "PURPOSE: …", "MOVES",
            and move markers (CONTACT / EXCHANGE / END OF CONVERSATION)
    col B : VESSEL turns
    col C : VTS turns
Turn order is row order — a row carries text in B or C, not both — so a
straight top-to-bottom read reconstructs each conversation faithfully.

NOTE — this deliberately skips `MOVES` header rows, which gold_loader.py does
not. On maritime_vhf_corpus.xlsx that is a 103-row difference (one per
exchange, each containing the literal header string "VTS"). See the "Found
while extracting" section of the generated Markdown for why that matters.
"""
import os
import re
import sys
from collections import Counter

import openpyxl

_HERE = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(_HERE)

DEFAULT_CORPUS = os.path.join(_PROJECT_ROOT, "maritime_vhf_corpus.xlsx")
SKIP_SHEETS = {"GENERAL"}
MOVE_LABELS = {"CONTACT", "EXCHANGE", "END OF CONVERSATION"}
VESSEL, VTS = "VESSEL", "VTS"


class Exchange:
    def __init__(self, scenario, number, row):
        self.scenario, self.number, self.row = scenario, number, row
        self.purpose = ""
        self.turns = []                      # (speaker, move, text)

    def counts(self):
        c = Counter(sp for sp, _, _ in self.turns)
        return c[VESSEL], c[VTS]

    def as_transcript(self):
        return "\n".join(f"{sp}: {txt}" for sp, _, txt in self.turns)


def _clean(v):
    if v is None:
        return ""
    return re.sub(r"\s+", " ", str(v).replace("\r", " ").replace("\n", " ")).strip()


def slug(s):
    return re.sub(r"[^A-Za-z0-9]+", "_", s).strip("_")


def parse_sheet(ws, scenario):
    exchanges, cur, move = [], None, ""
    for r, row in enumerate(ws.iter_rows(values_only=True), start=1):
        a = _clean(row[0] if len(row) > 0 else "")
        b = _clean(row[1] if len(row) > 1 else "")
        c = _clean(row[2] if len(row) > 2 else "")
        au = a.upper()

        m = re.match(r"^EXCHANGE\s+(\d+)$", au)
        if m:
            if cur and cur.turns:
                exchanges.append(cur)
            cur, move = Exchange(scenario, int(m.group(1)), r), ""
            continue
        if au.startswith("PURPOSE:"):
            if cur:
                cur.purpose = a.split(":", 1)[1].strip()
            continue
        if au == "MOVES":
            continue          # header row: B="VESSEL", C="VTS" — not speech
        if au in MOVE_LABELS:
            move = au         # may also carry text on the same row

        if cur is None:
            continue
        if b and len(b) > 1:
            cur.turns.append((VESSEL, move, b))
        if c and len(c) > 1:
            cur.turns.append((VTS, move, c))

    if cur and cur.turns:
        exchanges.append(cur)
    return exchanges


def build_markdown(by_scenario, all_ex, corpus_name):
    lines = []
    A = lines.append
    total_v = sum(e.counts()[0] for e in all_ex)
    total_t = sum(e.counts()[1] for e in all_ex)

    A("# SMCP Corpus — Exchanges in Transcript Form")
    A("")
    A(f"Extracted from `{corpus_name}` for quick manual testing of the SMCP "
      "dashboard and MVP. Regenerate with "
      "`dashboard/extract_corpus_transcripts.py`.")
    A("")
    A("**How to use:** copy any exchange's code block and paste it into the "
      "*Paste Transcript* box in `mvp/app.py` or the dashboard's *Upload "
      "Session* page. The `VESSEL:` / `VTS:` labels are parsed automatically "
      "by `smcp_analysis/text_parsing.py`, so the speaker column is populated "
      "with no extra formatting.")
    A("")
    A("> **Caveat before comparing to gold numbers.** These transcripts "
      "contain **both** speakers, but the WP4.3 corpus annotates **VTS turns "
      "only** — vessel turns carry no Expected/Observed values. The engine "
      "will flag vessel turns too, so a compliance score shown in the app is "
      "**not** comparable to the F1 figures in "
      "`Variable_Coverage_Tracker.md`. For gold-comparable scoring use "
      "`dashboard/eval_harness_real.py`, which reads the VTS column directly.")
    A("")
    A("The corpus is anonymised: vessel and place names appear as the literal "
      "tokens `Vessel`, `Station VTS`, `PlaceName`, and unintelligible speech "
      "as `(…)`. That is corpus convention, not corruption — and it is why "
      "V1.1 carries a dedicated bare-identifier pattern "
      "(see `smcp_analysis/checker.py`).")
    A("")
    A("---")
    A("")
    A("## ⚠ Found while extracting: the eval harness scores header rows as "
      "utterances")
    A("")
    A(f"`dashboard/gold_loader.py` returns **397 turns** for "
      f"`maritime_vhf_corpus.xlsx`. **103 of them are the literal string "
      f"`VTS`** — the column header from each exchange's `MOVES` row, one per "
      f"exchange. They are not speech. They survive the loader's filters "
      f"because those header cells do carry Expected/Observed values, so the "
      f"`if not eo: continue` guard never drops them.")
    A("")
    A("So the real content is **294 annotated VTS turns, not 397** — the "
      "figure quoted throughout the project docs is inflated by 35%.")
    A("")
    A("**Current scoring impact: none.** A bare `VTS` matches V1.1's "
      "`_BARE_IDENTIFIER` pattern (compliant), V2.5's guard requires >4 "
      "words, and no other rule finds anything to flag in a one-word token — "
      "so these rows contribute 0 TP, 0 FP and 0 FN today. Every number in "
      "`Variable_Coverage_Tracker.md` is unaffected.")
    A("")
    A("**Why it still matters:**")
    A("")
    A("1. *It is fragile.* Any future rule that fires on a short bare token "
      "would instantly manufacture 103 phantom false positives, with a cause "
      "that would be very hard to trace.")
    A("2. *It inflates the reported corpus size.* Check whether the full "
      "workbook's headline **2,238 turns** has the same problem — the "
      "`GENERAL` sheet declares 792 exchanges across all 8 scenarios, which "
      "would imply ~792 header rows and a real total nearer ~1,450. "
      "**Verify before quoting 2,238 in Article I.**")
    A("")
    A("This extractor excludes them by skipping rows whose column A reads "
      "`MOVES`; the same one-line guard would fix `gold_loader.py`.")
    A("")
    A("---")
    A("")
    A("## Summary")
    A("")
    A("| Scenario | Exchanges | Vessel turns | VTS turns | Total turns |")
    A("|---|---:|---:|---:|---:|")
    for sn, exs in by_scenario.items():
        v = sum(e.counts()[0] for e in exs)
        t = sum(e.counts()[1] for e in exs)
        A(f"| {sn} | {len(exs)} | {v} | {t} | {v + t} |")
    A(f"| **Total** | **{len(all_ex)}** | **{total_v}** | **{total_t}** | "
      f"**{total_v + total_t}** |")
    A("")
    A("## Index")
    A("")
    for sn, exs in by_scenario.items():
        A(f"### {sn}")
        A("")
        A("| # | Turns | Opening line | Jump |")
        A("|---|---:|---|---|")
        for e in exs:
            first = e.turns[0][2] if e.turns else ""
            first = (first[:60] + "…") if len(first) > 60 else first
            A(f"| {e.number} | {len(e.turns)} | {first} | "
              f"[open](#{slug(sn).lower()}-exchange-{e.number}) |")
        A("")
    for sn, exs in by_scenario.items():
        A(f"## {sn}")
        A("")
        for e in exs:
            nv, nt = e.counts()
            A(f"### {slug(sn)} — Exchange {e.number}")
            A("")
            meta = [f"**{len(e.turns)} turns** ({nv} vessel / {nt} VTS)"]
            if e.purpose:
                meta.append(f"purpose: {e.purpose.lower()}")
            meta.append(f"source row {e.row}")
            A(" · ".join(meta))
            A("")
            A("```")
            A(e.as_transcript())
            A("```")
            A("")
    return "\n".join(lines) + "\n"


def main():
    corpus = sys.argv[1] if len(sys.argv) > 1 else DEFAULT_CORPUS
    out = sys.argv[2] if len(sys.argv) > 2 else _PROJECT_ROOT
    if not os.path.exists(corpus):
        sys.exit(f"corpus not found: {corpus}")

    wb = openpyxl.load_workbook(corpus, data_only=True, read_only=True)
    all_ex, by_scenario = [], {}
    for sn in wb.sheetnames:
        if sn in SKIP_SHEETS:
            continue
        exs = parse_sheet(wb[sn], sn)
        if exs:
            by_scenario[sn] = exs
            all_ex.extend(exs)

    txt_root = os.path.join(out, "exchanges")
    for sn, exs in by_scenario.items():
        d = os.path.join(txt_root, slug(sn))
        os.makedirs(d, exist_ok=True)
        for e in exs:
            with open(os.path.join(d, f"EX{e.number:03d}.txt"), "w",
                      encoding="utf-8") as fh:
                fh.write(e.as_transcript() + "\n")

    md_path = os.path.join(out, "SMCP_Corpus_Exchanges.md")
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(build_markdown(by_scenario, all_ex, os.path.basename(corpus)))

    tv = sum(e.counts()[0] for e in all_ex)
    tt = sum(e.counts()[1] for e in all_ex)
    print(f"corpus          : {os.path.basename(corpus)}")
    for sn, exs in by_scenario.items():
        print(f"  {sn:24} {len(exs):4d} exchanges")
    print(f"exchanges total : {len(all_ex)}")
    print(f"turns total     : {tv + tt} ({tv} vessel / {tt} VTS)")
    print(f"txt files       : {len(all_ex)} -> {txt_root}")
    print(f"markdown        : {md_path}")


if __name__ == "__main__":
    main()
