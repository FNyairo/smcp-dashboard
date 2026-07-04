"""
eval_harness_real.py
=====================
Runs analysis/smcp_checker.py against the REAL human-coded maritime VHF
corpus (via gold_loader.py) and reports honest per-rule and micro-averaged
precision / recall / F1 -- the first Article-I numbers grounded in actual
training-session transcripts rather than the 19 hand-typed synthetic
utterances in eval_harness.py.

Only the 10 rule IDs that have at least one mapped corpus variable
(see corpus_mapping.RULE_TO_CORPUS_KEYS) can be scored. V5.1 has no gold
correspondent in this corpus (see corpus_mapping.py) and is reported as N/A.

Run:  python eval_harness_real.py "maritime_vhf_corpus_full.xlsx"
"""
import csv
import sys
from collections import defaultdict

from analysis.smcp_checker import analyse_utterances
from corpus_mapping import RULE_TO_CORPUS_KEYS
from gold_loader import load_gold_turns

RULE_IDS = sorted(RULE_TO_CORPUS_KEYS.keys())


def predict(text):
    res = analyse_utterances([{"speaker": "VTS", "timestamp": "00:01", "utterance": text}])
    return {v["variable_id"] for v in res["violations"]}


def run(xlsx_path):
    turns, timing = load_gold_turns(xlsx_path)  # raises ValueError on header drift
    print(f"(workbook loaded in {timing['load_seconds']}s, read_only mode)")

    tp = defaultdict(int); fp = defaultdict(int); fn = defaultdict(int); tn = defaultdict(int)
    by_scenario = defaultdict(lambda: {"tp": 0, "fp": 0, "fn": 0})
    exact_match = 0

    for t in turns:
        pred = predict(t.text)
        gold = t.gold_violations
        if pred == gold:
            exact_match += 1
        for rid in RULE_IDS:
            g, p = rid in gold, rid in pred
            if g and p:
                tp[rid] += 1; by_scenario[t.scenario]["tp"] += 1
            elif p and not g:
                fp[rid] += 1; by_scenario[t.scenario]["fp"] += 1
            elif g and not p:
                fn[rid] += 1; by_scenario[t.scenario]["fn"] += 1
            else:
                tn[rid] += 1

    def prf(t_, f_, n_):
        prec = t_ / (t_ + f_) if (t_ + f_) else (1.0 if n_ == 0 else 0.0)
        rec = t_ / (t_ + n_) if (t_ + n_) else (1.0 if f_ == 0 else 0.0)
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        return prec, rec, f1

    print(f"\nLoaded {len(turns)} real VTS turns from {xlsx_path}\n")
    print("=== PER-RULE (against real maritime VHF corpus) ===")
    print(f"{'Rule':6} {'TP':>5} {'FP':>5} {'FN':>5} {'Prec':>6} {'Rec':>6} {'F1':>6}  corpus variables feeding this rule")
    TP = FP = FN = 0
    rows = []
    for rid in RULE_IDS:
        t_, f_, n_ = tp[rid], fp[rid], fn[rid]
        TP += t_; FP += f_; FN += n_
        p, r, f1 = prf(t_, f_, n_)
        keys = ", ".join(RULE_TO_CORPUS_KEYS[rid])
        print(f"{rid:6} {t_:5} {f_:5} {n_:5} {p:6.2f} {r:6.2f} {f1:6.2f}  {keys}")
        rows.append([rid, t_, f_, n_, round(p, 2), round(r, 2), round(f1, 2)])

    P, R, F = prf(TP, FP, FN)
    print("-" * 60)
    print(f"{'MICRO':6} {TP:5} {FP:5} {FN:5} {P:6.2f} {R:6.2f} {F:6.2f}")
    print(f"\nUtterance-level exact match (all 10 scored rules agree): "
          f"{exact_match}/{len(turns)} ({100*exact_match/len(turns):.1f}%)")

    print("\n=== BY SCENARIO ===")
    print(f"{'Scenario':20} {'TP':>5} {'FP':>5} {'FN':>5} {'Prec':>6} {'Rec':>6} {'F1':>6}")
    for sn, c in by_scenario.items():
        p, r, f1 = prf(c["tp"], c["fp"], c["fn"])
        print(f"{sn:20} {c['tp']:5} {c['fp']:5} {c['fn']:5} {p:6.2f} {r:6.2f} {f1:6.2f}")

    with open("eval_results_real.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rule_id", "TP", "FP", "FN", "precision", "recall", "f1", "corpus_variables"])
        for rid in RULE_IDS:
            w.writerow([rid, tp[rid], fp[rid], fn[rid],
                        round(prf(tp[rid], fp[rid], fn[rid])[0], 3),
                        round(prf(tp[rid], fp[rid], fn[rid])[1], 3),
                        round(prf(tp[rid], fp[rid], fn[rid])[2], 3),
                        ";".join(RULE_TO_CORPUS_KEYS[rid])])
        w.writerow(["MICRO", TP, FP, FN, round(P, 3), round(R, 3), round(F, 3), ""])
    print("\nSaved -> eval_results_real.csv")


if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "maritime_vhf_corpus_full.xlsx"
    run(path)
