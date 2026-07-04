"""
gold_loader.py
==============
Converts the human-coded gold-standard maritime VHF corpus
(`maritime_vhf_corpus_full.xlsx`) into a flat list of VTS-operator turns with
their gold compliance labels, ready to be scored against `analysis.smcp_checker`.

Corpus facts established by inspection (see session notes):
  - Canonical file: "maritime_vhf_corpus_full.xlsx" (8 scenario tabs, superset
    of "maritime_vhf_corpus.xlsx"; the 2 tabs common to both files are
    byte-identical, so there is no evidence of a second/divergent coder in
    this pair of files -- no inter-annotator-agreement computation is
    possible from these two files alone).
  - Each scenario sheet repeats the same 39-variable Expected/Observed column
    layout (row 3 = variable group, row 4 = sub-type, row 5 = Expected/Observed).
  - Compliance is only annotated for the VTS operator's turns (column C).
    Vessel turns (column B) carry no Expected/Observed values -- this corpus
    evaluates VTS-side SMCP compliance only.
  - "n/a" cells mean the variable did not apply to that turn and are excluded
    from gold-violation computation.
  - Gold-violation rule: for a given (turn, variable), the turn is
    non-compliant on that variable iff Expected != Observed (excluding n/a).
    This works uniformly regardless of whether the variable is a "required"
    behaviour (Expected=1, Observed=0 -> missing) or a "discouraged" one
    (Expected=0, Observed=1 -> present when it shouldn't be).

PERFORMANCE FIX (2026-07): the first version of this loader opened the workbook
in openpyxl's default mode and resolved the Expected/Observed column layout by
walking `ws.merged_cells.ranges` on every sheet. That is correct but very slow
on this specific file -- default-mode load time measured at 40s+ for this
4.6MB, 8-sheet, heavily-merged workbook, vs. 0.4s in `read_only=True` mode.
`read_only` worksheets don't expose `.merged_cells` at all, so column
resolution now uses a STATIC map instead: the 39 corpus variables in
corpus_mapping.CORPUS_VARIABLES are already ordered to match the workbook's
left-to-right column order exactly (verified empirically against all 8
scenario sheets: column pair i starts at column 4+2*i). `_validate_headers()`
does a cheap, merge-free sanity check (every expected/observed column pair
must literally contain "Expected"/"Observed" in row 5) so a header layout
change in a future version of the spreadsheet fails loudly instead of
silently mis-mapping columns.
"""
import re
from dataclasses import dataclass, field

import openpyxl

from corpus_mapping import CORPUS_VARIABLES, RULE_TO_CORPUS_KEYS

SCENARIO_SHEETS = [
    "Entering VTS area", "Approaching port", "Traffic info", "Departure",
    "Pilot", "Berthing", "Anchoring", "Other",
]

MOVE_LABELS = {"CONTACT", "EXCHANGE", "END OF CONVERSATION"}

# Static column map: CORPUS_VARIABLES[i] <-> columns (4+2i, 5+2i).
# Verified against all 8 scenario sheets to be identical and in this order.
_STATIC_COLUMN_MAP = {
    v["key"]: (4 + 2 * i, 5 + 2 * i) for i, v in enumerate(CORPUS_VARIABLES)
}


def _validate_headers_row(row5_values, sheet_name):
    """Cheap check that row 5 (already fetched via iter_rows) still says
    Expected/Observed at every mapped column pair. Raises if the layout has
    drifted so we never silently score against the wrong columns.

    IMPORTANT: never fetch this via repeated ws.cell(row, col) calls in
    read_only mode -- see the PERFORMANCE FIX note below load_gold_turns.
    Single calls are fast; thousands of them are not (measured: 500 rows x 2
    columns of ws.cell() random access alone exceeded 35s on this file).
    Always slice a row already produced by ws.iter_rows(values_only=True).
    """
    bad = []
    for key, (ec, oc) in _STATIC_COLUMN_MAP.items():
        e_label = str(row5_values[ec - 1] or "").strip().lower()
        o_label = str(row5_values[oc - 1] or "").strip().lower()
        if e_label != "expected" or o_label != "observed":
            bad.append((key, ec, oc, e_label, o_label))
    if bad:
        raise ValueError(
            f"Header layout drift detected on sheet '{sheet_name}' -- "
            f"{len(bad)} column(s) no longer say Expected/Observed where "
            f"expected: {bad[:5]}{' ...' if len(bad) > 5 else ''}. "
            f"Re-run with the old merge-resolving column mapper before trusting results."
        )


@dataclass
class GoldTurn:
    scenario: str
    exchange_num: int
    move: str
    text: str
    row: int
    expected_observed: dict = field(default_factory=dict)   # corpus_key -> (exp, obs)
    gold_violations: set = field(default_factory=set)       # rule_ids with a mismatch


def _compute_rule_violations(expected_observed):
    """Aggregate per-corpus-variable Expected/Observed mismatches up to rule_id level."""
    violations = set()
    for rule_id, keys in RULE_TO_CORPUS_KEYS.items():
        for key in keys:
            eo = expected_observed.get(key)
            if eo is None:
                continue
            exp, obs = eo
            if exp in ("n/a", None) or obs in ("n/a", None):
                continue
            try:
                if int(exp) != int(obs):
                    violations.add(rule_id)
                    break
            except (ValueError, TypeError):
                continue
    return violations


def load_gold_turns(xlsx_path, sheets=None, validate=True):
    """Parse the workbook and return (turns, timing_info).

    Uses read_only=True for speed (~0.4s vs 40s+ in default mode on this
    file). Pass validate=False to skip the per-sheet header sanity check
    (not recommended -- it's cheap and catches silent column drift).

    PERFORMANCE FIX #2 (2026-07): the first read_only rewrite still used
    ws.cell(row, column) for every data cell -- ~40 calls per row x up to
    ~3958 rows on the Pilot sheet alone. That pattern is NOT O(1) per call
    in read_only mode; measured, 500 rows x 2 columns of ws.cell() random
    access alone exceeded 35s, vs. 1.25s to sequentially iterate all 3958
    rows of the same sheet with iter_rows(values_only=True). So this
    version reads each sheet with exactly one sequential iter_rows() pass
    and indexes into the returned row tuples (column c -> tuple[c-1])
    instead of ever calling ws.cell() again after load.
    """
    import time
    t0 = time.time()
    wb = openpyxl.load_workbook(xlsx_path, data_only=True, read_only=True)
    load_s = time.time() - t0
    sheets = sheets or [s for s in SCENARIO_SHEETS if s in wb.sheetnames]

    turns = []
    max_col = max(oc for (_, oc) in _STATIC_COLUMN_MAP.values())

    for sn in sheets:
        ws = wb[sn]

        exchange_num = 0
        move = None
        header_checked = not validate

        for r, row_vals in enumerate(ws.iter_rows(values_only=True), start=1):
            # row_vals is a tuple indexed 0..n-1 for columns 1..n; pad defensively
            if len(row_vals) < max_col:
                row_vals = row_vals + (None,) * (max_col - len(row_vals))

            if not header_checked and r == 5:
                _validate_headers_row(row_vals, sn)
                header_checked = True

            a = row_vals[0]        # column 1
            c_val = row_vals[2]    # column 3, VTS text column

            if isinstance(a, str):
                au = a.strip().upper()
                m = re.match(r"^EXCHANGE\s+(\d+)$", au)
                if m:
                    exchange_num = int(m.group(1))
                    move = None
                    continue
                if au in MOVE_LABELS:
                    move = au
                    # move label row may or may not carry the VTS text itself

            if not c_val or not str(c_val).strip():
                continue
            text = str(c_val).strip()
            if len(text) < 2:
                continue

            eo = {}
            for key, (ec, oc) in _STATIC_COLUMN_MAP.items():
                exp_v = row_vals[ec - 1]
                obs_v = row_vals[oc - 1]
                if exp_v is None and obs_v is None:
                    continue
                eo[key] = (exp_v, obs_v)

            if not eo:
                continue  # no annotation on this row (shouldn't happen for VTS rows, but be safe)

            gold_violations = _compute_rule_violations(eo)
            turns.append(GoldTurn(
                scenario=sn, exchange_num=exchange_num, move=move or "UNKNOWN",
                text=text, row=r, expected_observed=eo, gold_violations=gold_violations,
            ))

    return turns, {"load_seconds": round(load_s, 3)}


if __name__ == "__main__":
    import sys
    path = sys.argv[1] if len(sys.argv) > 1 else "maritime_vhf_corpus_full.xlsx"
    turns, timing = load_gold_turns(path)
    print(f"Workbook loaded in {timing['load_seconds']}s (read_only mode).")
    print(f"Loaded {len(turns)} annotated VTS turns from {len(SCENARIO_SHEETS)} scenario sheets.")
    by_scenario = {}
    for t in turns:
        by_scenario.setdefault(t.scenario, 0)
        by_scenario[t.scenario] += 1
    for sn, n in by_scenario.items():
        print(f"  {sn:20s} {n:5d} turns")
    print("\nHeader validation passed on all sheets (Expected/Observed columns match corpus_mapping.py).")

    with_violations = sum(1 for t in turns if t.gold_violations)
    print(f"\nTurns with >=1 gold rule-level violation (of the 11 mapped rules): "
          f"{with_violations}/{len(turns)} ({100*with_violations/len(turns):.1f}%)")
