#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Render the presenter script to a printable Word document.

    python3 make_notes_docx.py [built_deck.pptx] [out.docx]

Slide titles and the real build-step counts are read back out of the built deck,
so the printed script cannot drift from what is on screen. Run this after
build_deck.py and add_animation.py.
"""
import sys, os, re
from pptx import Presentation
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

from speaker_notes import DECK_NOTES as NOTES  # 2026-08-24: print the spoken
                                              # script, not the old prompt notes

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DECK = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "SMCP_MVP_Conference_Deck_Novia.pptx")
OUT  = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "SMCP_MVP_Speaker_Notes.docx")

RED  = RGBColor(0xFF, 0x13, 0x24)
INK  = RGBColor(0x00, 0x00, 0x00)
GREY = RGBColor(0x59, 0x59, 0x59)
MUTE = RGBColor(0x8C, 0x8C, 0x8C)
P_NS = "{http://schemas.openxmlformats.org/presentationml/2006/main}"

LABELS = ("TIME", "OPEN", "LAND", "ASKED", "REF", "SIGNPOST", "NOTE", "SAY PLAINLY",
          "SAY IT CLEARLY", "DO NOT", "EXPECT THIS QUESTION", "WORKED EXAMPLE",
          "TERMINOLOGY GUARD", "THE ARGUMENT", "WHY THIS SLIDE EXISTS", "KEEP IT SHORT",
          "THIS IS THE INSTRUCTOR SLIDE", "THE FORWARD-LOOKING POINT", "CUT THIS SLIDE FIRST",
          "CUT SECOND", "THE ARCHITECTURAL POINT", "THE ASKS", "IF TIME IS SHORT",
          "IF NOBODY STARTS", "THE THREE QUESTIONS", "CONTACT", "THEN STOP TALKING",
          "SAY THE RED BOX", "DO NOT RUSH", "IF ASKED")


def deck_facts(path):
    """(title, build-step count) per slide, straight from the built deck."""
    prs = Presentation(path)
    out = {}
    for i, s in enumerate(prs.slides, 1):
        title = ""
        if s.shapes.title is not None and s.shapes.title.has_text_frame:
            # on the cover and closing slides the title placeholder is the whole
            # white card, so take its first line only
            title = s.shapes.title.text_frame.text.strip().split("\n")[0]
        if not title:
            for sh in s.shapes:
                if sh.has_text_frame and sh.text_frame.text.strip():
                    title = sh.text_frame.text.strip().split("\n")[0]
                    break
        if len(title) > 78:
            title = title[:75].rstrip() + "…"
        tm = s._element.find(P_NS + "timing")
        steps = len(tm.findall(".//" + P_NS + "seq/" + P_NS + "cTn/" + P_NS +
                               "childTnLst/" + P_NS + "par")) if tm is not None else 0
        out[i] = (title or "(untitled)", steps)
    return out


def rule(doc, colour="FF1324", size="8"):
    p = doc.add_paragraph()
    pPr = p._p.get_or_add_pPr(); b = OxmlElement("w:pBdr"); bot = OxmlElement("w:bottom")
    bot.set(qn("w:val"), "single"); bot.set(qn("w:sz"), size)
    bot.set(qn("w:space"), "1"); bot.set(qn("w:color"), colour)
    b.append(bot); pPr.append(b)
    p.paragraph_format.space_after = Pt(6)
    return p


def main():
    facts = deck_facts(DECK)
    doc = Document()
    st = doc.styles["Normal"]
    st.font.name = "Calibri"; st.font.size = Pt(10)
    st.element.rPr.rFonts.set(qn("w:eastAsia"), "Calibri")
    st.paragraph_format.space_after = Pt(3); st.paragraph_format.line_spacing = 1.1
    sec = doc.sections[0]
    sec.top_margin = sec.bottom_margin = Cm(1.6)
    sec.left_margin = sec.right_margin = Cm(1.8)

    p = doc.add_paragraph(); r = p.add_run("SMCP Compliance Dashboard — Presenter Script")
    r.bold = True; r.font.size = Pt(18); r.font.color.rgb = RED
    p.paragraph_format.space_after = Pt(2)
    p = doc.add_paragraph(); r = p.add_run("DigiMar Transnational Meeting  ·  16 slides  ·  12 minutes  ·  Franklin Nyairo")
    r.font.size = Pt(10.5); r.font.color.rgb = GREY
    p = doc.add_paragraph()
    r = p.add_run("This is a spoken script: everything below is written to be read aloud as it "
                  "stands. Bracketed timings and 'IF ASKED' headings are the only exceptions. "
                  "Each slide builds in steps — the heading first, then one content unit per "
                  "click. Click counts "
                  "and slide titles are read from the built deck, so this script cannot drift from "
                  "what is on screen.")
    r.font.size = Pt(9.5); r.italic = True; r.font.color.rgb = GREY
    rule(doc)

    for i in sorted(NOTES):
        title, steps = facts.get(i, ("(not in deck)", 0))
        p = doc.add_paragraph()
        r = p.add_run("%02d  " % i); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = RED
        r = p.add_run(title); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = INK
        r = p.add_run("     %d build steps" % steps if steps else "     self-assembling")
        r.font.size = Pt(8.5); r.font.color.rgb = MUTE
        p.paragraph_format.space_before = Pt(10); p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True

        # same sync the deck gets: the authored click count is advisory, the
        # built deck is the truth
        body = re.sub(r"\d+\s+clicks", "%d clicks" % steps, NOTES[i]) if steps else NOTES[i]
        for raw in body.split("\n"):
            line = raw.rstrip()
            if not line.strip():
                doc.add_paragraph().paragraph_format.space_after = Pt(2)
                continue
            para = doc.add_paragraph()
            pf = para.paragraph_format
            stripped = line.strip()
            if stripped.startswith("▸"):
                pf.left_indent = Cm(0.7); pf.first_line_indent = Cm(-0.7)
                r = para.add_run("▸ "); r.bold = True; r.font.color.rgb = RED
                r = para.add_run(stripped[1:].strip()); r.font.size = Pt(9.5)
                continue
            label = next((L for L in LABELS if stripped.startswith(L)), None)
            if label:
                pf.left_indent = Cm(0.0)
                r = para.add_run(label); r.bold = True; r.font.size = Pt(9.5)
                r.font.color.rgb = RED if label in ("LAND", "OPEN", "ASKED", "EXPECT THIS QUESTION") else INK
                rest = stripped[len(label):]
                r2 = para.add_run(rest); r2.font.size = Pt(9.5)
                if label in ("REF", "TIME"):
                    r.font.color.rgb = MUTE; r2.font.color.rgb = MUTE
                    r.font.size = r2.font.size = Pt(8.5)
                continue
            pf.left_indent = Cm(0.7)
            r = para.add_run(stripped); r.font.size = Pt(9.5)
        rule(doc, colour="DDDDDD", size="4")

    doc.save(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
