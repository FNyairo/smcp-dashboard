"""
eval_harness_holdout.py
========================
Held-out validation harness -- the reproducible ~20% holdout re-run called
for in SMCP_Dashboard_MVP_Scope.md's "Immediate next 3 steps" (item 2), and
tracked as an Increment 1 engineering backlog item in HANDOVER.md §5 item 5
/ Variable_Coverage_Tracker.md.

WHAT THIS DOES
--------------
Splits the annotated corpus into an 80% TRAIN slice and a 20% HOLDOUT slice
using a fixed seed (same split every run -- reproducible), scores
analysis/smcp_checker.py separately against each slice using the exact same
TP/FP/FN/precision/recall/F1 method as eval_harness_real.py, and prints both
tables side by side plus a per-rule TRAIN-vs-HOLDOUT F1 delta. If TRAIN and
HOLDOUT numbers are close, that's a (weak, see caveat #2 below) signal the
rules aren't just fitting quirks of the specific turns they were tuned
against.

IMPORTANT CAVEATS -- READ BEFORE CITING THESE NUMBERS ANYWHERE
----------------------------------------------------------------
1. CORPUS AVAILABILITY (checked 2026-07-11): only "maritime_vhf_corpus.xlsx"
   (397 turns, 2 scenario sheets -- "Entering VTS area" and "Traffic info")
   is present in this Cowork project folder. The full annotated corpus,
   "maritime_vhf_corpus_full.xlsx" (2,238 turns, 8 scenario sheets), that
   eval_results_real_after_fix.csv was generated from is NOT in this folder
   -- it must live only on Franklin's own machine and was never copied into
   the folder Claude has access to here.

   This script looks for the full corpus first and falls back to the local
   397-turn file, ALWAYS PRINTING which file and how many turns it actually
   used at the top of its output -- check that line before trusting any
   result below it. A holdout split of 397 turns is a mechanism smoke test
   (does the split/scoring code work at all?), not the Article I deliverable.
   To get the real numbers: run this script with the full corpus path, e.g.
       python eval_harness_holdout.py /path/to/maritime_vhf_corpus_full.xlsx
   or drop that file into the project folder so the default lookup finds it.

2. NOT A TRUE BLIND TEST: the regex rules in smcp_checker.py were
   iteratively tuned by inspecting false positives/negatives directly
   against this same corpus (see the "2026-07 fix" comments throughout that
   file). This holdout split is therefore reproducible and useful for
   catching gross overfitting to specific turns, but it is NOT a held-out
   test set in the ML sense of "the model never saw this data during
   development" -- the corpus as a whole informed every rule's regex. A
   close TRAIN/HOLDOUT match is reassuring but does not by itself prove the
   rules generalise to VHF transcripts outside this corpus. State this
   caveat explicitly if these numbers go in the thesis.

Run:
    python eval_harness_holdout.py [xlsx_path] [--seed N] [--holdout-frac F]

Defaults: seed=42, holdout-frac=0.2 (matches "~20%" in the MVP scope doc).
"""
import argparse
import csv
import os
import random
from collections import defaultdict

from analysis.smcp_checker import analyse_utterances
from corpus_mapping import RULE_TO_CORPUS_KEYS
from gold_loader import load_gold_turns

RULE_IDS = sorted(RULE_TO_CORPUS_KEYS.keys())

_DEFAULT_CANDIDATES = [
    "maritime_vhf_corpus_full.xlsx",
    "../maritime_vhf_corpus_full.xlsx",
    "maritime_vhf_corpus.xlsx",
    "../maritime_vhf_corpus.xlsx",
]


def _resolve_corpus_path(explicit: str | None) -> str:
    if explicit:
        if not os.path.exists(explicit):
            raise FileNotFoundError(f"Corpus file not found: {explicit}")
        return explicit
    for candidate in _DEFAULT_CANDIDATES:
        if os.path.exists(candidate):
            return candidate
    raise FileNotFoundError(
        "No corpus file found. Looked for: " + ", ".join(_DEFAULT_CANDIDATES) +
        ". Pass the path explicitly: python eval_harness_holdout.py <path>.xlsx"
    )


def predict(text):
    res = analyse_utterances([{"speaker": "VTS", "timestamp": "00:01", "utterance": text}])
    return {v["variable_id"] for v in res["violations"]}


def _prf(t_, f_, n_):
    prec = t_ / (t_ + f_) if (t_ + f_) else (1.0 if n_ == 0 else 0.0)
    rec = t_ / (t_ + n_) if (t_ + n_) else (1.0 if f_ == 0 else 0.0)
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return prec, rec, f1


def _score(turns):
    """Score a list of GoldTurns; return per-rule (tp, fp, fn) dicts + micro totals."""
    tp = defaultdict(int); fp = defaultdict(int); fn = defaultdict(int)
    for t in turns:
        pred = predict(t.text)
        gold = t.gold_violations
        for rid in RULE_IDS:
            g, p = rid in gold, rid in pred
            if g and p:
                tp[rid] += 1
            elif p and not g:
                fp[rid] += 1
            elif g and not p:
                fn[rid] += 1
    return tp, fp, fn


def _print_table(label, tp, fp, fn, n_turns):
    print(f"\n=== {label} ({n_turns} turns) ===")
    print(f"{'Rule':6} {'TP':>5} {'FP':>5} {'FN':>5} {'Prec':>6} {'Rec':>6} {'F1':>6}")
    TP = FP = FN = 0
    per_rule_f1 = {}
    for rid in RULE_IDS:
        t_, f_, n_ = tp[rid], fp[rid], fn[rid]
        TP += t_; FP += f_; FN += n_
        p, r, f1 = _prf(t_, f_, n_)
        per_rule_f1[rid] = f1
        print(f"{rid:6} {t_:5} {f_:5} {n_:5} {p:6.2f} {r:6.2f} {f1:6.2f}")
    P, R, F = _prf(TP, FP, FN)
    print("-" * 44)
    print(f"{'MICRO':6} {TP:5} {FP:5} {FN:5} {P:6.2f} {R:6.2f} {F:6.2f}")
    return per_rule_f1, (P, R, F)


def run(xlsx_path: str, seed: int = 42, holdout_frac: float = 0.2):
    resolved_path = _resolve_corpus_path(xlsx_path)
    turns, timing = load_gold_turns(resolved_path)

    print(f"Corpus file used: {resolved_path}")
    print(f"(workbook loaded in {timing['load_seconds']}s, read_only mode)")
    print(f"Total annotated turns: {len(turns)}")
    if len(turns) < 1000:
        print(
            "\n*** WARNING: this is NOT the full 2,238-turn annotated corpus. ***\n"
            "*** Only a partial corpus is present in this project folder.   ***\n"
            "*** Treat the numbers below as a mechanism smoke test only --  ***\n"
            "*** see this script's module docstring, caveat #1.            ***"
        )

    rng = random.Random(seed)
    indices = list(range(len(turns)))
    rng.shuffle(indices)
    split_point = int(len(turns) * (1 - holdout_frac))
    train_idx, holdout_idx = indices[:split_point], indices[split_point:]
    train_turns = [turns[i] for i in train_idx]
    holdout_turns = [turns[i] for i in holdout_idx]

    print(f"\nSeeded split (seed={seed}, holdout_frac={holdout_frac}): "
          f"{len(train_turns)} train / {len(holdout_turns)} holdout")

    train_tp, train_fp, train_fn = _score(train_turns)
    holdout_tp, holdout_fp, holdout_fn = _score(holdout_turns)

    train_f1, train_micro = _print_table("TRAIN", train_tp, train_fp, train_fn, len(train_turns))
    holdout_f1, holdout_micro = _print_table("HOLDOUT", holdout_tp, holdout_fp, holdout_fn, len(holdout_turns))

    print(f"\n=== TRAIN vs HOLDOUT delta (per rule, F1) ===")
    print(f"{'Rule':6} {'Train F1':>9} {'Holdout F1':>11} {'Delta':>8}")
    for rid in RULE_IDS:
        delta = holdout_f1[rid] - train_f1[rid]
        flag = "  <- big drop" if delta < -0.15 else ""
        print(f"{rid:6} {train_f1[rid]:9.2f} {holdout_f1[rid]:11.2f} {delta:8.2f}{flag}")
    micro_delta = holdout_micro[2] - train_micro[2]
    print("-" * 40)
    print(f"{'MICRO':6} {train_micro[2]:9.2f} {holdout_micro[2]:11.2f} {micro_delta:8.2f}")

    with open("eval_results_holdout.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["split", "rule_id", "TP", "FP", "FN", "precision", "recall", "f1"])
        for split_name, tpd, fpd, fnd in (
            ("train", train_tp, train_fp, train_fn),
            ("holdout", holdout_tp, holdout_fp, holdout_fn),
        ):
            for rid in RULE_IDS:
                p, r, f1 = _prf(tpd[rid], fpd[rid], fnd[rid])
                w.writerow([split_name, rid, tpd[rid], fpd[rid], fnd[rid],
                            round(p, 3), round(r, 3), round(f1, 3)])
        w.writerow(["train", "MICRO", "", "", "", *[round(x, 3) for x in train_micro]])
        w.writerow(["holdout", "MICRO", "", "", "", *[round(x, 3) for x in holdout_micro]])
    print("\nSaved -> eval_results_holdout.csv")
    print(f"\nSplit is reproducible: same seed ({seed}) + same corpus file always "
          f"produces this same train/holdout partition.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("xlsx_path", nargs="?", default=None,
                         help="Path to the annotated corpus .xlsx. If omitted, "
                              "looks for maritime_vhf_corpus_full.xlsx or "
                              "maritime_vhf_corpus.xlsx in the current or "
                              "parent directory.")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--holdout-frac", type=float, default=0.2)
    args = parser.parse_args()
    run(args.xlsx_path, seed=args.seed, holdout_frac=args.holdout_frac)
