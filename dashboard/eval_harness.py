"""
SMCP detection accuracy harness (mini Article-I evaluation).

Compares the rule-based engine in analysis/smcp_checker.py against a hand-labelled
gold-standard set and reports per-variable and overall precision / recall / F1.

Run:  python eval_harness.py
This is a seed harness — extend GOLD with human-annotated simulator transcripts
to produce the full Article I results table.
"""
import csv
from collections import defaultdict
from analysis.smcp_checker import analyse_utterances

# ── GOLD SET ─────────────────────────────────────────────────────────────────
# Each item: (utterance, {set of variable_ids that SHOULD be flagged})
# Empty set = fully SMCP-compliant, engine should flag nothing.
GOLD = [
    # --- Clearly non-compliant (true positives expected) ---
    ("Going to berth 4, okay?",                                  {"V1.1", "V2.7", "V4.2"}),
    ("OVER AND OUT.",                                            {"V1.1", "V5.1"}),
    ("INTEND TO arrive at fourteen hundred hours.",              {"V1.1", "V5.3"}),
    ("We're heading to the pilot station now.",                  {"V1.1", "V2.7", "V4.3"}),
    ("THIS IS pilot. REPEAT your last message.",                 {"V1.2", "V5.2"}),
    ("What is your position?",                                   {"V1.1", "V2.1"}),
    ("Can you give me your ETA please?",                         {"V1.1", "V2.5"}),
    ("Yeah we'll proceed to anchorage shortly.",                 {"V1.1", "V2.7", "V4.3"}),
    ("Arriving at twenty three hundred, don't worry.",           {"V1.1", "V4.3", "V5.3"}),

    # --- Compliant (no violation expected) ---
    ("MV Arctic Voyager THIS IS Tallinn VTS. QUESTION. What is your ETA? OVER.",  set()),
    ("Tallinn VTS THIS IS MV Arctic Voyager. ANSWER. My ETA is one five zero zero. OVER.", set()),
    ("MAYDAY MAYDAY MAYDAY THIS IS MV Northern Star. OVER.",     set()),
    ("Harbour Control THIS IS MV Baltic Trader. INFORMATION. I am passing buoy number three. OVER.", set()),
    ("MV Baltic Trader THIS IS Harbour Control. INSTRUCTION. Proceed to berth two. OVER.", set()),
    ("MV Northern Star THIS IS Tallinn VTS. WARNING. You are entering restricted area. OVER.", set()),

    # --- Single-rule targeted cases ---
    ("MV Star THIS IS VTS. This is a very long transmission that keeps going well beyond the recommended forty word limit for a single VHF exchange because it just will not stop adding more and more clauses and unnecessary detail. OVER.", {"V3.1"}),
    ("Tallinn VTS THIS IS MV Star. REQUEST permission to enter. OVER.",  set()),
    ("MV Star THIS IS VTS. QUESTION. Do you require a pilot? OVER.",      set()),
    ("VTS THIS IS MV Star. INTENTION. I WILL proceed to anchorage. OVER.", set()),
]

VARIABLES = ["V1.1","V1.2","V2.1","V2.5","V2.7","V3.1","V4.2","V4.3","V5.1","V5.2","V5.3"]


def run():
    tp = defaultdict(int); fp = defaultdict(int); fn = defaultdict(int)
    per_utt = []

    for utt, gold in GOLD:
        res = analyse_utterances([{"speaker": "X", "timestamp": "00:01", "utterance": utt}])
        pred = {v["variable_id"] for v in res["violations"]}
        for var in VARIABLES:
            g, p = var in gold, var in pred
            if g and p: tp[var] += 1
            elif p and not g: fp[var] += 1
            elif g and not p: fn[var] += 1
        per_utt.append((utt, gold, pred, gold == pred))

    def prf(t, f, n):
        prec = t / (t + f) if (t + f) else 1.0
        rec  = t / (t + n) if (t + n) else 1.0
        f1   = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        return prec, rec, f1

    print("\n=== PER-VARIABLE ===")
    print(f"{'Var':6} {'TP':>3} {'FP':>3} {'FN':>3} {'Prec':>6} {'Rec':>6} {'F1':>6}")
    TP = FP = FN = 0
    rows = []
    for var in VARIABLES:
        t, f, n = tp[var], fp[var], fn[var]
        TP += t; FP += f; FN += n
        prec, rec, f1 = prf(t, f, n)
        print(f"{var:6} {t:3} {f:3} {n:3} {prec:6.2f} {rec:6.2f} {f1:6.2f}")
        rows.append([var, t, f, n, round(prec,2), round(rec,2), round(f1,2)])

    P, R, F = prf(TP, FP, FN)
    print("-" * 40)
    print(f"{'MICRO':6} {TP:3} {FP:3} {FN:3} {P:6.2f} {R:6.2f} {F:6.2f}")

    exact = sum(1 for *_ , ok in per_utt if ok)
    print(f"\nUtterance-level exact match: {exact}/{len(per_utt)} "
          f"({100*exact/len(per_utt):.0f}%)")

    print("\n=== MISCLASSIFIED UTTERANCES ===")
    for utt, gold, pred, ok in per_utt:
        if not ok:
            fps = pred - gold; fns = gold - pred
            note = []
            if fps: note.append("FALSE POS: " + ", ".join(sorted(fps)))
            if fns: note.append("MISSED: " + ", ".join(sorted(fns)))
            print(f" - \"{utt[:60]}...\"" if len(utt) > 60 else f" - \"{utt}\"")
            print("     " + " | ".join(note))

    # save CSV
    with open("eval_results.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["variable","TP","FP","FN","precision","recall","f1"])
        w.writerows(rows)
        w.writerow(["MICRO", TP, FP, FN, round(P,2), round(R,2), round(F,2)])
    print("\nSaved -> eval_results.csv")


if __name__ == "__main__":
    run()
