#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
apply_whisper_asr_locked_docx.py
================================

Replaces the proprietary chatter.ai ASR pipeline with **open-source Whisper**
across the four .docx files that were open in Microsoft Word during the
2026-08-23 session and therefore could not be written at the time:

    research/ThesisProposal_SMCP_Dashboard_Nyairo_2026_v6_GraphArchitecture.docx
    research/ThesisProposal_SMCP_Dashboard_Nyairo_2026_v5.docx   (superseded)
    research/ConceptPaper_ArticleI_GraphArchitecture_Nyairo_2026.docx
    SMCP_Dashboard_Progress_Report.docx

This SUPERSEDES `apply_chatterai_removal_locked_docx.py`, which was written
earlier the same day against a transcript-only scope that Franklin then
reversed. Delete that script; do not run both.

HOW TO RUN
----------
    1. CLOSE MICROSOFT WORD COMPLETELY (all four documents above).
    2. From the project root:  python research/apply_whisper_asr_locked_docx.py
    3. Re-open the documents and skim the changed sections listed in the output.

Backups (pre-edit) already exist in:
    research/_pre_chatterai_removal_backup_2026-08-23/

IDEMPOTENT: re-running after a successful run is a no-op, since every
replacement is keyed on text that no longer exists afterwards.

WHAT CHANGES IN v6 (the structural part)
-----------------------------------------
  * para 8  - background opener: chatter.ai -> Whisper-based transcription
  * SS 1.3  - retitled "Existing infrastructure: Whisper-based VHF transcription";
              both body paragraphs rewritten around the open-source model rather
              than the proprietary wrapper. NOT deleted - the subsection carries
              the data-provenance and prior-work framing the thesis needs.
  * O1      - objective now ingests transcripts from any of the three input
              paths, including Whisper transcription
  * SS 4.2  - ASR literature subsection gains a full TECHNOLOGY-SELECTION
              ARGUMENT for Whisper: open weights / MIT licence, robustness on
              noisy accented code-switched speech, self-hostability and the
              GDPR consequence. This is where an examiner looks for it.
  * SS 5.1  - data acquisition rewritten: recordings pass through self-hosted
              Whisper; adds the component-separation caveat (the compliance
              graph is evaluated on fixed transcripts so ASR error is not
              folded into Article I's coverage/latency/determinism figures)
"""
import os
import re
import sys

try:
    from docx import Document
except ImportError:
    sys.exit("python-docx is not installed.  Run:  pip install python-docx")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)


# ───────────────────────── helpers ─────────────────────────
def set_text(p, new):
    """Replace paragraph text, preserving run[0]'s character formatting."""
    if not p.runs:
        p.text = new
        return
    p.runs[0].text = new
    for r in p.runs[1:]:
        r._element.getparent().remove(r._element)


def sub_para(p, old, new):
    if old not in p.text:
        return False
    for r in p.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    set_text(p, p.text.replace(old, new))
    return True


def insert_after(p, text, style=None):
    """Clone p's XML to preserve run formatting, then set new text."""
    import copy
    new_el = copy.deepcopy(p._element)
    p._element.addnext(new_el)
    from docx.text.paragraph import Paragraph
    np = Paragraph(new_el, p._parent)
    set_text(np, text)
    if style:
        try:
            np.style = style
        except Exception:
            pass
    return np


def locked(path):
    d, b = os.path.split(path)
    for cand in {os.path.join(d, "~$" + b), os.path.join(d, "~$" + b[2:])}:
        if os.path.exists(cand):
            return True, os.path.basename(cand)
    try:
        with open(path, "ab"):
            pass
    except PermissionError:
        return True, "in use by another process"
    return False, ""


def residual(path):
    d = Document(path)
    t = "\n".join(p.text for p in d.paragraphs)
    for tb in d.tables:
        for r in tb.rows:
            for c in r.cells:
                t += "\n" + c.text
    return len(re.findall(r"chatter", t, re.I))


# ═══════════════════════ v6 content ═══════════════════════
F6 = "research/ThesisProposal_SMCP_Dashboard_Nyairo_2026_v6_GraphArchitecture.docx"

PARA8 = (
    "Vessel Traffic Service (VTS) communication is assessed today largely by subjective "
    "instructor observation and post-hoc manual review. Research conducted under the EU-funded "
    "DigiMar project at Novia University of Applied Sciences has established, using open-source "
    "Whisper-based transcription, that maritime VHF speech can be transcribed, diarised, and "
    "matched to Standard Marine Communication Phrases (SMCP) at the level of general intent. What "
    "does not yet exist is a systematic, variable-level assessment of whether a communication "
    "actually complies with the structural, procedural, and linguistic requirements of the SMCP "
    "framework, nor any means of stratifying detected gaps by operational risk."
)

S13_HEAD = "1.3 Existing infrastructure: Whisper-based VHF transcription"

S13_A = (
    "Research at Novia University of Applied Sciences, conducted with Abo Akademi University under "
    "the EU-funded DigiMar project, has established a maritime transcription capability operating in "
    "four stages: audio segmentation and signal processing; transcription using OpenAI's open-weights "
    "Whisper model; speaker diarisation through audio-embedding clustering; and SMCP content matching "
    "using sentence embeddings (Jatta, 2024; Nakilcioglu et al., 2023; Radford et al., 2023). The "
    "output is an enhanced, diarised transcription carrying broad SMCP intent classification."
)

S13_B = (
    "The present study adopts Whisper directly as its transcription engine rather than depending on "
    "any particular wrapper around it, and treats transcription as existing infrastructure that is "
    "not redeveloped here. The contribution begins where transcription stops: at the transition from "
    "broad intent classification to variable-level compliance assessment and operational risk "
    "stratification. Section 4.2 sets out why Whisper specifically."
)

O1 = (
    "O1. Design and implement a stateful computational graph that ingests speaker-labelled VHF "
    "transcripts — typed directly, uploaded as transcript files, or produced by self-hosted Whisper "
    "transcription of VHF audio — and instantiates the 36 WP4.4 risk variables as independent, "
    "concurrently executing worker nodes over a shared typed session state."
)

S42_OLD = (
    "The chatter.ai pipeline instantiates this line of work and is the input layer for "
    "the present study rather than an object of it."
)
S42_NEW = (
    "This study adopts OpenAI's Whisper as its transcription engine, for three reasons that bear "
    "directly on the thesis rather than on convenience. First, Whisper is released under a permissive "
    "MIT licence with published weights. There is no per-minute API charge that scales with corpus "
    "size, no rate limit interposed in a batch run, and — the point that matters for a research "
    "artefact — no dependency on a commercial service that could be deprecated or withdrawn, so the "
    "pipeline remains reproducible by a third party after submission. Second, Whisper is trained on a "
    "large and heterogeneous multilingual corpus, and the practical consequence is graceful "
    "degradation rather than sharp failure under precisely the conditions maritime VHF presents: "
    "low signal-to-noise ratio, marked accent variation, code-switching, and dense proper-noun "
    "vocabulary. It is not accurate enough on this domain untouched; it is a strong starting position "
    "for the domain adaptation that addresses the residual error (Jatta, 2024). Third, Whisper is "
    "self-hostable. Inference runs on infrastructure under the researcher's control, so VHF audio — "
    "which constitutes personal data and arguably voice biometrics — never leaves the European Union. "
    "This is what makes the data-governance position set out in Section 7 an architectural property "
    "rather than a statement of intent, and it would be forfeited by routing the same audio through a "
    "third-country transcription API."
)

S51_OLD_A = "Recordings pass through the chatter.ai pipeline, yielding enhanced, diarised, SMCP-matched transcriptions."
S51_NEW_A = (
    "Recordings are transcribed by a locally hosted Whisper instance with speaker diarisation, "
    "yielding enhanced, diarised, SMCP-matched transcriptions that never leave EU infrastructure."
)
S51_OLD_B = "The system additionally accepts typed entry and live microphone capture, all three converging on a single internal representation."
S51_NEW_B = (
    "The system additionally accepts direct typed entry and upload of existing transcript files "
    "(CSV, Excel, Word, or plain text), all three paths converging on a single internal "
    "representation so that every downstream node is input-mode agnostic. The transcription layer "
    "sits upstream of, and outside, the compliance graph: the graph is evaluated against fixed "
    "transcripts, so the coverage, latency, and determinism results reported for Article I are not "
    "confounded by speech-recognition error. Transcription accuracy is assessed separately, as a "
    "property of the ASR layer rather than of the compliance layer."
)


def do_v6():
    d = Document(F6)
    acted = []

    for p in d.paragraphs:
        t = p.text
        try:
            st = p.style.name or ""
        except Exception:
            st = ""

        if "through the chatter.ai pipeline" in t:
            set_text(p, PARA8); acted.append("para 8 background opener -> Whisper")
        elif st == "Heading 2" and t.strip().startswith("1.3"):
            set_text(p, S13_HEAD); acted.append("SS 1.3 retitled")
        elif "has produced chatter.ai" in t:
            set_text(p, S13_A); acted.append("SS 1.3 body 1 rewritten (Whisper stack)")
        elif "The contribution begins where chatter.ai stops" in t:
            set_text(p, S13_B); acted.append("SS 1.3 body 2 rewritten (adopts Whisper directly)")
        elif t.strip().startswith("O1.") and "chatter" in t.lower():
            set_text(p, O1); acted.append("O1 -> three input paths incl. Whisper")
        elif S42_OLD in t:
            sub_para(p, S42_OLD, S42_NEW)
            acted.append("SS 4.2 gains full Whisper technology-selection argument")
        else:
            if sub_para(p, S51_OLD_A, S51_NEW_A):
                acted.append("SS 5.1 transcription -> self-hosted Whisper")
            if sub_para(p, S51_OLD_B, S51_NEW_B):
                acted.append("SS 5.1 gains component-separation caveat")

    d.save(F6)
    return acted


# ═══════════ v5 / ConceptPaper I / Progress Report ═══════════
SIMPLE = {
    "research/ThesisProposal_SMCP_Dashboard_Nyairo_2026_v5.docx": [
        ("known as chatter.ai (Novia University of Applied Sciences, 2023)",
         "built on the open-source Whisper model (Novia University of Applied Sciences, 2023)"),
        ("The chatter.ai pipeline operates in four stages", "The pipeline operates in four stages"),
        ("What chatter.ai does not produce", "What that pipeline does not produce"),
        ("The chatter.ai pipeline establishes that ASR-based maritime VHF communication analysis is technically feasible",
         "This prior work establishes that Whisper-based maritime VHF communication analysis is technically feasible"),
        ("from enhanced maritime VHF transcriptions produced by the chatter.ai pipeline",
         "from speaker-labelled maritime VHF transcripts produced by self-hosted Whisper transcription"),
        ("processes enhanced transcriptions from the chatter.ai pipeline",
         "processes speaker-labelled VHF transcripts"),
        ("describes the chatter.ai infrastructure on which both papers build",
         "describes the Whisper-based transcription infrastructure on which both papers build"),
        ("the enhanced, diarised, SMCP-matched transcription output of the chatter.ai pipeline, which is treated as existing infrastructure and is not redeveloped in this thesis",
         "enhanced, diarised, SMCP-matched Whisper transcription output, treated as existing infrastructure and not redeveloped in this thesis"),
        ("operating on enhanced transcriptions from the chatter.ai pipeline",
         "operating on speaker-labelled VHF transcripts"),
        ("extends the methodological foundation established by chatter.ai at Novia UAS",
         "extends the transcription foundation established at Novia UAS"),
        ("This is the completed MSc thesis from the chatter.ai / ARPA project at Novia UAS",
         "This is the completed MSc thesis from the ARPA project at Novia UAS"),
    ],
    "research/ConceptPaper_ArticleI_GraphArchitecture_Nyairo_2026.docx": [
        ("The DigiMar chatter.ai pipeline demonstrates that Whisper-based transcription",
         "Prior DigiMar work demonstrates that open-source Whisper-based transcription"),
    ],
    "SMCP_Dashboard_Progress_Report.docx": [
        ("Add real audio-file upload routed through ASR (chatter.ai), converging on the same session object as the other two input modes.",
         "Add real audio-file upload routed through self-hosted Whisper ASR, converging on the same session object as the other two input modes."),
    ],
}


def do_simple(path, pairs):
    d = Document(path)
    n = 0
    for p in d.paragraphs:
        for o, nw in pairs:
            if sub_para(p, o, nw):
                n += 1
    for t in d.tables:
        for row in t.rows:
            for c in row.cells:
                for p in c.paragraphs:
                    for o, nw in pairs:
                        if sub_para(p, o, nw):
                            n += 1
    d.save(path)
    return n


def main():
    targets = [F6] + list(SIMPLE)
    blocked = [(f, why) for f in targets if os.path.exists(f)
               for is_l, why in [locked(f)] if is_l]

    if blocked:
        print("\n  CANNOT PROCEED - close Microsoft Word first.\n")
        for f, why in blocked:
            print(f"    LOCKED  {os.path.basename(f)[:58]:60s} ({why})")
        print("\n  Close Word completely, then re-run this script.\n")
        return 1

    print("\n  Applying Whisper ASR revision...\n")
    for line in do_v6():
        print(f"    v6: {line}")
    print(f"    v6: residual chatter.ai references = {residual(F6)}")
    print()
    for path, pairs in SIMPLE.items():
        if os.path.exists(path):
            n = do_simple(path, pairs)
            print(f"    {os.path.basename(path)[:50]:52s} {n} replacement(s), residual = {residual(path)}")

    print("\n  Done.")
    print("  Skim v6 SS 1.3, SS 4.2 and SS 5.1 - those changed substantively.")
    print("  Add Radford et al. (2023) to the reference list if not already present.\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
