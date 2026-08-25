#!/usr/bin/env python3
"""
Build the SMCP MVP conference deck on Novia's 2026 brand template.

    python3 build_deck.py            # writes ../SMCP_MVP_Conference_Deck_Novia.pptx

Assets are read from ../assets (screenshots N01-08, brand diagrams N09-N11,
consortium logos under assets/logos). Template is ../Novia-Presentation-template-EN.pptx.
Run add_animation.py afterwards to inject slide transitions and text builds.
"""
from pptx import Presentation
from pptx.util import Inches as In, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from PIL import Image as PILImage
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
IMG  = os.path.join(ROOT, "assets")
LOGO = os.path.join(IMG, "logos")
TPL  = os.path.join(ROOT, "Novia-Presentation-template-EN.pptx")
OUT  = os.path.join(ROOT, "SMCP_MVP_Conference_Deck_Novia.pptx")
if len(sys.argv) > 1: OUT = sys.argv[1]

C=lambda h: RGBColor.from_string(h)
RED=C("FF1324"); INK=C("000000"); GREY=C("595959"); MUTE=C("8C8C8C")
CARD=C("F8F8F8"); LINE=C("E0E0E0")
CRIT=C("FF1324"); HIGH=C("FF7C36"); OK=C("5DD089"); PURP=C("B082FF")
GRN=C("2E7D4F"); ORG=C("C25E1F")
F="Be Vietnam Pro"
FOOTER_RIGHT="DigiMar Transnational Meeting"

prs=Presentation(TPL)
LAY=prs.slide_layouts[9]                    # Title Only
xml=prs.slides._sldIdLst
orig=list(xml)
cover=orig[0]; closing=orig[9]
drop=[s for i,s in enumerate(orig) if i not in (0,9)]

# ───────────────────────── helpers ─────────────────────────
def tb(s,x,y,w,h,text,size=11,color=INK,bold=False,align=PP_ALIGN.LEFT,italic=False,
       space=3,line=None,anchor=MSO_ANCHOR.TOP,font=F):
    box=s.shapes.add_textbox(In(x),In(y),In(w),In(h)); tf=box.text_frame
    tf.word_wrap=True; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.vertical_anchor=anchor
    for i,ln in enumerate(text.split("\n")):
        p=tf.paragraphs[0] if i==0 else tf.add_paragraph()
        p.alignment=align; p.space_after=Pt(space)
        if line: p.line_spacing=line
        r=p.add_run(); r.text=ln
        r.font.size=Pt(size); r.font.bold=bold; r.font.italic=italic
        r.font.color.rgb=color; r.font.name=font
    return box

def card(s,x,y,w,h,fc=CARD,ec=LINE,lw=0.75):
    sh=s.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE,In(x),In(y),In(w),In(h))
    sh.fill.solid(); sh.fill.fore_color.rgb=fc
    sh.line.color.rgb=ec; sh.line.width=Pt(lw); sh.shadow.inherit=False
    try: sh.adjustments[0]=0.04
    except Exception: pass
    sh.text_frame.text=""
    return sh

def dot(s,x,y,d,fc):
    sh=s.shapes.add_shape(MSO_SHAPE.OVAL,In(x),In(y),In(d),In(d))
    sh.fill.solid(); sh.fill.fore_color.rgb=fc; sh.line.fill.background()
    sh.shadow.inherit=False; sh.text_frame.text=""
    return sh

SLIDE_NO=[1]
def newslide(head, sub=None, hsize=24):
    """Title bottom-anchored so 1- and 2-line headings share a baseline."""
    s=prs.slides.add_slide(LAY)
    for sh in list(s.shapes):                       # drop empty inherited image ph
        if sh.is_placeholder and sh.placeholder_format.idx==13:
            sh._element.getparent().remove(sh._element)
    SLIDE_NO[0]+=1
    t=s.shapes.title
    t.left,t.top,t.width,t.height=In(0.68),In(0.55),In(11.9),In(1.18)
    tf=t.text_frame; tf.word_wrap=True
    tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    tf.vertical_anchor=MSO_ANCHOR.BOTTOM
    p=tf.paragraphs[0]; p.line_spacing=Pt(hsize*1.16); p.space_after=Pt(0)
    r=p.add_run(); r.text=head
    r.font.size=Pt(hsize); r.font.bold=True; r.font.color.rgb=INK; r.font.name=F
    if sub: tb(s,0.68,1.84,11.9,0.3,sub,size=11.5,color=RED)
    tb(s,1.27,6.82,5.13,0.24,"Novia University of Applied Sciences",size=8,color=MUTE)
    tb(s,8.60,6.82,3.95,0.24,"%s        %d" % (FOOTER_RIGHT,SLIDE_NO[0]),
       size=8,color=MUTE,align=PP_ALIGN.RIGHT)
    return s

def foot(s,t): tb(s,0.68,6.46,11.9,0.26,t,size=8.5,color=MUTE,italic=True)

def key(s, point, source=None):
    """Bottom strip: the audience-facing citation or caveat only.

    2026-08-24: `point` is still accepted so every call site reads unchanged,
    but it is deliberately NOT rendered any more. Those lines were speaker cues
    — "Thank the funder, then move to questions", "Answer the data-protection
    question before the room has to ask it" — and they were being projected to
    the audience. They now live in DECK_NOTES as spoken script. Only `source`,
    which is a genuine reference or caveat meant to be read, is drawn here.
    """
    if not source:
        return None
    box=s.shapes.add_textbox(In(0.68),In(6.46),In(11.9),In(0.26)); tf=box.text_frame
    tf.word_wrap=True; tf.margin_left=tf.margin_right=tf.margin_top=tf.margin_bottom=0
    p=tf.paragraphs[0]; p.space_after=Pt(0)
    r=p.add_run(); r.text=source
    r.font.size=Pt(7.5); r.font.italic=True; r.font.color.rgb=MUTE; r.font.name=F
    return box
def imgh(n,w):
    iw,ih=PILImage.open(os.path.join(IMG,n)).size; return w*ih/iw
def img(s,n,x,y,w): return s.shapes.add_picture(os.path.join(IMG,n),In(x),In(y),width=In(w))
def logo(s,n,x,y,w):
    return s.shapes.add_picture(os.path.join(LOGO,n),In(x),In(y),width=In(w))
def logoh(n,w):
    iw,ih=PILImage.open(os.path.join(LOGO,n)).size; return w*ih/iw
def fit(s,n,y,bottom,max_w=11.9,x=0.68,centre=True):
    w=min(max_w,(bottom-y)/imgh(n,1.0))
    if centre: x=(13.333-w)/2
    img(s,n,x,y,w); return y+imgh(n,w)
def img_pair(s,n1,c1,n2,c2,y=2.24,w=5.75):
    x1,x2=0.68,6.90
    img(s,n1,x1,y,w); img(s,n2,x2,y,w)
    cy=y+max(imgh(n1,w),imgh(n2,w))+0.18
    tb(s,x1,cy,w,0.66,c1,size=10,color=GREY,line=1.22)
    tb(s,x2,cy,w,0.66,c2,size=10,color=GREY,line=1.22)
from speaker_notes import DECK_NOTES   # prompt-style notes for the notes pane;
                                      # the full script lives in NOTES, printed separately

# ═════════════ COVER (template slide 1, retitled) ═════════════
c=prs.slides[0]
for sh in list(c.shapes):
    # NB: this placeholder *is* the white card — do not resize it, or the card
    # shrinks to the text. Only its contents and anchoring change.
    if sh.has_text_frame and "Quick guide" in sh.text_frame.text:
        tf=sh.text_frame; tf.clear(); tf.word_wrap=True
        tf.margin_left=In(0.41); tf.margin_right=In(0.30)
        tf.margin_top=Pt(0); tf.margin_bottom=In(0.34)
        tf.vertical_anchor=MSO_ANCHOR.BOTTOM
        p=tf.paragraphs[0]; p.line_spacing=Pt(26); p.space_after=Pt(7)
        r=p.add_run(); r.text="Automated SMCP Compliance Analysis for Maritime VHF Communication"
        r.font.size=Pt(22); r.font.bold=True; r.font.name=F; r.font.color.rgb=INK
        p2=tf.add_paragraph(); p2.line_spacing=Pt(16); p2.space_after=Pt(8)
        r2=p2.add_run(); r2.text="A working MVP, and the graph architecture behind it"
        r2.font.size=Pt(12.5); r2.font.name=F; r2.font.color.rgb=RED
        p3=tf.add_paragraph(); p3.line_spacing=Pt(13)
        r3=p3.add_run(); r3.text=("Franklin Nyairo, Project Leader\n"
                                  "Faculty of Technology and Seafaring\n"
                                  "Novia University of Applied Sciences")
        r3.font.size=Pt(10); r3.font.name=F; r3.font.color.rgb=GREY
    # blank the template's subtitle slot — the affiliation now lives in the block above
    if sh.is_placeholder and sh.placeholder_format.idx==1 and sh.has_text_frame:
        sh.text_frame.clear()
logo(c,"00_digimar_eu.png",10.30,0.62,2.55)     # funder lockup, clear of the card

# ═════════════ 2 BACKGROUND ═════════════
s=newslide("Communication is the coordination layer of the sea",
           "and it is assessed today almost entirely by subjective observation")
for i,(big,cap,col) in enumerate([("90%","of global trade by volume moves\nby sea (UNCTAD, 2023)",RED),
                                  ("2001","IMO Res. A.918(22) makes SMCP\nthe required register",INK),
                                  ("Manual","how compliance is still monitored —\nobservation and post-hoc review",RED)]):
    x=0.68+i*4.05
    card(s,x,2.28,3.78,1.62)
    tb(s,x+0.28,2.44,3.2,0.55,big,size=30 if i<2 else 25,color=col,bold=True)
    tb(s,x+0.28,3.18,3.2,0.62,cap,size=10,color=GREY,line=1.3)
for i,(h,b) in enumerate([
    ("The drift is documented","Omitted message markers, non-standard phrase construction, missing vessel identification, colloquial acknowledgements replacing prowords (Farjami, 2024; Nursyam et al., 2025)."),
    ("The monitoring is not","Instructor impressions do not support comparison across operators, scenarios or training phases — and produce no evidence at the level of individual compliance variables.")]):
    y=4.28+i*0.78
    dot(s,0.68,y+0.06,0.16,RED)
    tb(s,0.95,y-0.01,2.8,0.32,h,size=12,color=INK,bold=True)
    tb(s,3.95,y-0.01,8.6,0.68,b,size=10.5,color=GREY,line=1.25)
key(s,"Decades of evidence that the drift happens — and still no systematic way to measure it.",
      "The often-quoted '80% of accidents are communication-related' figure cannot be traced to a primary IMO source — this argument does not rely on it.")

# ═════════════ 3 WHERE DIGIMAR STOPS ═════════════
s=newslide("DigiMar solved transcription. Compliance is the next layer.",
           "Whisper-based transcription turns VHF radio into structured, speaker-attributed text — then stops at intent")
for i,(t,b) in enumerate([("Audio segmentation","signal processing"),("Whisper transcription","domain-adapted"),
                          ("Speaker diarisation","embedding clustering"),("SMCP intent match","broad category")]):
    x=0.68+i*2.38
    card(s,x,2.30,2.12,1.30,ec=OK,lw=1.3)
    tb(s,x+0.18,2.46,1.78,0.6,t,size=10.5,color=INK,bold=True,line=1.18)
    tb(s,x+0.18,3.18,1.78,0.3,b,size=9,color=GREY)
    if i<3:
        a=s.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW,In(x+2.15),In(2.86),In(0.16),In(0.17))
        a.fill.solid(); a.fill.fore_color.rgb=MUTE; a.line.fill.background()
        a.shadow.inherit=False; a.text_frame.text=""
card(s,10.28,2.30,2.27,1.30,fc=C("FFF0F1"),ec=CRIT,lw=1.6)
tb(s,10.48,2.54,1.9,0.35,"Compliance?",size=12,color=CRIT,bold=True)
tb(s,10.48,3.06,1.9,0.3,"not produced",size=9,color=CRIT)
tb(s,0.68,3.92,11.9,0.34,"What the pipeline does not produce is the question an instructor actually asks:",size=12.5,color=INK)
card(s,0.68,4.44,11.87,1.28)
tb(s,1.15,4.72,10.95,0.8,"“Did this transmission comply with the SMCP — in what specific respect did it fail — and with what operational consequence?”",
   size=15,color=RED,italic=True,line=1.3)
key(s,"We build on open-source Whisper ASR. The gap this thesis occupies is what comes after transcription.",
      "Whisper: MIT-licensed, self-hostable, robust to noise and accent — no vendor lock-in, and EU-local inference · Jatta (2024) · Radford et al. (2023)")

# ═════════════ 4 TAXONOMY ═════════════
s=newslide("36 risk aspects across 7 themes — the WP4.4 matrix",
           "compliance is defined against a finite, published inventory, which is what makes it automatable")
themes=[("1  Message Structure",4),("2  Message Markers",7),("3  Sentence Structure",4),
        ("4  Unrecommended\n     Practices",7),("5  Prowords &\n     Ambiguity",8),
        ("6  Communication\n     Codes",2),("7  Communication\n     Style",4)]
for i,(t,n) in enumerate(themes):
    col=i%4; row=i//4
    x=0.68+col*3.02; y=2.28+row*1.06
    card(s,x,y,2.80,0.92)
    tb(s,x+0.20,y+0.12,1.90,0.52,t,size=10,color=INK,bold=True,line=1.06,space=0)
    tb(s,x+0.20,y+0.62,1.90,0.24,"risk aspects",size=8.5,color=MUTE)
    tb(s,x+2.02,y+0.24,0.58,0.44,str(n),size=19,color=RED,bold=True,align=PP_ALIGN.RIGHT)
card(s,9.74,3.34,2.80,0.92,fc=C("F1FBF5"),ec=OK,lw=1.4)
tb(s,9.94,3.46,1.90,0.3,"TOTAL",size=10,color=GRN,bold=True)
tb(s,9.94,3.96,1.90,0.24,"canonical",size=8.5,color=MUTE)
tb(s,11.08,3.30,0.58,0.44,"36",size=19,color=GRN,bold=True,align=PP_ALIGN.RIGHT)
# Coverage marker — states the real number here rather than letting the room
# assume all 36 are detected until slide 13 corrects it seven minutes later.
tb(s,6.72,4.27,5.83,0.22,"18 of the 36 have automatic detection today — slide 13 details which, and why.",
   size=8.5,color=ORG,bold=True,align=PP_ALIGN.RIGHT)
tb(s,0.68,4.52,5.6,0.3,"Two properties matter for the method",size=12,color=INK,bold=True)
for i,(h,b) in enumerate([("Independent","no aspect is a precondition for another —\nthe matrix asserts no ordering"),
                          ("Heterogeneous","some are decidable from surface form,\nothers require meaning")]):
    y=4.94+i*0.62
    dot(s,0.70,y+0.05,0.14,RED)
    tb(s,0.95,y-0.01,1.5,0.3,h,size=11,color=RED,bold=True)
    tb(s,2.55,y-0.01,3.7,0.55,b,size=9.5,color=GREY,line=1.22)
card(s,6.72,4.46,5.83,1.72)
tb(s,7.06,4.78,5.15,1.1,"Together these two properties are why a linear scanner applying one technique is the wrong shape — and why the architecture on the next slides is a graph.",
   size=11.5,color=INK,line=1.3)
key(s,"Independent and heterogeneous — that is precisely why a linear scanner is the wrong shape.",
      "WP4.4 Activity Guidelines, Annex 7.1 — 'Updated Maritime Communication Risk Aspects'")

# ═════════════ 5 RESEARCH DESIGN ═════════════
s=newslide("Two questions, two papers, one architecture",
           "design-based research — an artefact plus transferable design knowledge")
for i,(tag,rq,q,val,c_) in enumerate([
    ("ARTICLE I","RQ1 — Architectural feasibility",
     "Can a hybrid graph evaluate all 36 variables in parallel from authentic VHF transcriptions, producing structured, risk-categorised output within a VTS-compatible latency envelope?",
     "Validated by: coverage · latency benchmarks ·\nstructured output · determinism",RED),
    ("ARTICLE II","RQ2 — Risk and operational validity",
     "What IALA V-103 risk levels attach to detected non-compliance patterns, and how do instructors and VTS officers evaluate the dashboard's validity and usability?",
     "Validated by: System Usability Scale ·\nthematic analysis · expert escalation agreement",PURP)]):
    x=0.68+i*6.22
    card(s,x,2.28,5.83,3.15,ec=c_,lw=1.5)
    tb(s,x+0.32,2.48,5.2,0.26,tag,size=9.5,color=c_,bold=True)
    tb(s,x+0.32,2.82,5.2,0.34,rq,size=13,color=INK,bold=True)
    tb(s,x+0.32,3.32,5.2,1.4,q,size=10.5,color=GREY,line=1.3)
    tb(s,x+0.32,4.78,5.2,0.55,val,size=9.5,color=c_,line=1.25)
card(s,0.68,5.50,11.87,0.68,fc=C("FFF0F1"),ec=CRIT,lw=1.2)
tb(s,1.02,5.64,11.2,0.42,"Deliberately not claimed:  precision / recall / F1 against a human-annotated corpus. No reference set annotated at 36-variable granularity exists — so accuracy is assessed as operational validity, by domain experts.",
   size=10.5,color=INK,line=1.25)
key(s,"Feasibility is what we claim. Accuracy is left to expert judgement — and we say so.")

# ═════════════ 6 ARCHITECTURE ═════════════
s=newslide("36 parallel workers, one shared state, one conditional escalation edge",
           "asyncio.gather orchestration · lineage: BSP (Valiant, 1990) · Pregel (Malewicz et al., 2010) · map-reduce (Dean & Ghemawat, 2008)",
           hsize=22)
fit(s,"N09_architecture.png",2.14,6.30)
key(s,"Parallel fan-out bounds latency. One edge can stop execution early.")

# ═════════════ 7 DILUTION ═════════════
s=newslide("A composite score cannot represent a discontinuity",
           "one missed Mayday, averaged against 35 satisfied variables")
fit(s,"N10_dilution.png",2.24,6.28)
key(s,"A weighted mean cannot escalate. A conditional edge can.")

# ═════════════ 8 DEMO 1 ═════════════
s=newslide("Access and consent are part of the design, not an afterthought")
img_pair(s,"01_login.png","Supabase Auth, EU region. Instructor-provisioned accounts — self-signup is disabled for the pilot. Roles: instructor / cadet.",
         "02_gdpr.png","Operator ID is one-way hashed before storage; no raw name or callsign is ever persisted. Consent recorded per session under Art. 6(1)(a).")
key(s,"Answer the data-protection question before the room has to ask it.",
      "Processing seafarer voice data is personal-data processing — the architecture treats that as a first-class requirement.")

# ═════════════ 9 DEMO 2 ═════════════
s=newslide("Three input paths, one analysis layer")
img_pair(s,"03_home.png","Typed and file upload converge on the same session object — so every downstream view is input-agnostic.",
         "04_analyze.png","Typed, CSV, Word and text run today against the real engine. The audio path adds Whisper transcription ahead of the same graph.")
key(s,"This is the real detection engine, not a mock — and it is scope-frozen on purpose.",
      "Analysis runs through smcp_analysis.checker, filtered to the 5 variables in the MVP's frozen scope.")

# ═════════════ 10 DEMO 3 ═════════════
s=newslide("Detection, scored and tiered")
img(s,"05_results.png",0.68,2.24,7.35)
for i,(h,b,c_) in enumerate([("9 deviations","6 critical · 1 high · 2 advisory,\non a 7-turn exchange",CRIT),
                             ("Two metrics, not one","69% of individual checks passed —\nbut 1 turn of 7 was completely clean",INK),
                             ("Weak rules shown","22.6% and 26.4% are displayed, not hidden —\nthe UI does not flatter the engine",GRN)]):
    y=2.30+i*1.24
    card(s,8.46,y,4.09,1.08)
    tb(s,8.74,y+0.14,3.6,0.28,h,size=11.5,color=c_,bold=True)
    tb(s,8.74,y+0.46,3.6,0.55,b,size=9.5,color=GREY,line=1.22)
tb(s,8.46,6.10,4.09,0.4,"Honest instrumentation is a design position, not a limitation.",size=10,color=INK,italic=True,line=1.2)
key(s,"The 14% is a deliberately bad transcript — and the weak rules are left on show.",
      "Live output on EX003 — 69% of checks passed (20 of 29 in MVP scope); 1 of 7 turns fully clean.")

# ═════════════ 11 DEMO 4 ═════════════
s=newslide("Every flag is traceable to an utterance and an SMCP template")
img(s,"06_timeline_table.png",0.68,2.20,8.35)
for i,(h,b) in enumerate([("Where in the exchange","the timeline places each deviation against speaker and turn order"),
                          ("Which rule, which tier","colour follows the risk tier, not the variable"),
                          ("What it should have been","the correct SMCP phrase sits beside the excerpt")]):
    y=2.30+i*1.30
    tb(s,9.32,y,3.23,0.3,h,size=11,color=RED,bold=True)
    tb(s,9.32,y+0.34,3.23,0.85,b,size=9.5,color=GREY,line=1.25)
key(s,"Which turn, which rule, what it should have said. That is teaching, not scoring.",
      "Traceability is what turns a score into feedback an instructor can act on.")

# ═════════════ 12 DEMO 5 ═════════════
s=newslide("From findings to a training plan — and a record that persists")
img_pair(s,"07_recommendations.png","Top three by risk tier, each linked to its SMCP template and Learning Module section.",
         "08_history.png","Sessions persist in EU Postgres — which is what makes longitudinal and cohort analytics possible at all.")
key(s,"Today it ranks by risk. Next it traverses a prerequisite graph — foundations first.",
      "In the full build, recommendation order comes from a prerequisite DAG.")

# ═════════════ 13 ESTABLISHES / DOES NOT ═════════════
s=newslide("What the MVP establishes — and what it does not")
card(s,0.68,2.24,5.83,3.62,ec=OK,lw=1.5)
tb(s,0.98,2.44,5.2,0.28,"DEMONSTRATED",size=9.5,color=GRN,bold=True)
for i,t in enumerate(["The full path runs end to end — auth, consent, ingest, real detection, persistence, recommendations",
                      "Variable-level assessment from authentic transcriptions, not intent classification",
                      "Every detection carries a risk tier — critical, high or advisory",
                      "Sessions persist, so longitudinal analytics become possible",
                      "Detection confidence reported transparently, including weak rules"]):
    y=2.86+i*0.60
    dot(s,0.98,y+0.055,0.13,OK)
    tb(s,1.24,y-0.01,4.95,0.55,t,size=10,color=INK,line=1.22)
card(s,6.72,2.24,5.83,3.62,ec=HIGH,lw=1.5)
tb(s,7.02,2.44,5.2,0.28,"NOT YET — AND SAID PLAINLY",size=9.5,color=ORG,bold=True)
for i,t in enumerate(["18 of 36 aspects have a rule; the demo runs the 5 in frozen MVP scope",
                      "Of the 18 with no rule: 8 need exchange-level or audio input the engine cannot yet take",
                      "4 need semantic understanding — the embedding layer; 6 are lexical and unwritten",
                      "IALA domain is a fixed label on each rule, not yet read from the exchange",
                      "Sequential detection; graph refactor specified. No expert validation — Article II"]):
    y=2.86+i*0.60
    dot(s,7.02,y+0.055,0.13,HIGH)
    tb(s,7.28,y-0.01,4.95,0.55,t,size=10,color=INK,line=1.22)
card(s,0.68,5.76,11.87,0.48,fc=C("FFF0F1"),ec=CRIT,lw=1.2)
tb(s,1.02,5.86,11.2,0.30,"The MVP's purpose was never coverage. It was to prove the path is real before widening the taxonomy — and it is.",
   size=11,color=RED,italic=True)
key(s,"An audience that hears you name your own limitations stops hunting for them.")

# ═════════════ 14 WAY FORWARD ═════════════
s=newslide("The refactor is what makes the remaining 25 variables additive")
img(s,"N11_roadmap.png",0.68,2.34,8.5)
tb(s,9.46,2.26,3.09,0.28,"NEXT 6 MONTHS",size=9.5,color=RED,bold=True)
for i,(t,d) in enumerate([("Oct 2026","graph engine — 36 nodes, hybrid map"),
                          ("Nov–Dec","feasibility evaluation · Article I"),
                          ("Jan–Feb 2027","dashboard · expert validation"),
                          ("Mar 2027","Article II")]):
    y=2.70+i*0.74
    tb(s,9.46,y,3.09,0.26,t,size=11,color=INK,bold=True)
    tb(s,9.46,y+0.30,3.09,0.48,d,size=9.5,color=GREY,line=1.22)
card(s,0.68,5.82,11.87,0.46,fc=C("FFF0F1"),ec=CRIT,lw=1.2)
tb(s,1.02,5.94,8.55,0.30,"Asks:  anonymised recordings for pilot testing  ·  two instructors for usability review  ·  an expert panel for Article II",
   size=9.5,color=INK,line=1.2)
tb(s,9.62,5.94,2.9,0.26,"franklin.nyairo@novia.fi",size=11,color=RED,bold=True,align=PP_ALIGN.RIGHT)
key(s,"The asks are small and concrete — which is what makes them easy to say yes to.")

# ═════════════ 15 CONSORTIUM ═════════════
s=newslide("The DigiMar consortium",
           "Digital Education for Maritime Communication — co-funded by the European Union")
PARTNERS=[("01_novia.png",2.15),("02_fintraffic.png",1.55),("03_swedish_maritime_admin.png",2.35),
          ("04_kystverket.png",1.55),("05_chalmers.png",2.15),("06_ucg.png",0.95),
          ("07_univ_rijeka.png",1.15),("08_vlada_crne_gore.png",1.85),
          ("09_slovenia_ministry.png",2.55),("10_univ_ljubljana.png",2.05)]
rows=[PARTNERS[:5],PARTNERS[5:]]
for ri,row in enumerate(rows):
    widths=[w for _,w in row]; gap=0.55
    total=sum(widths)+gap*(len(row)-1)
    x=(13.333-total)/2
    band_mid=2.62+ri*1.62
    for name,w in row:
        h=logoh(name,w)
        logo(s,name,x,band_mid-h/2,w)
        x+=w+gap
card(s,0.68,5.44,11.87,0.80,fc=C("FFF0F1"),ec=CRIT,lw=1.2)
lg_w=2.05
logo(s,"00_digimar_eu.png",1.05,5.44+(0.80-logoh("00_digimar_eu.png",lg_w))/2,lg_w)
tb(s,3.45,5.64,8.9,0.40,"Funded by the European Union. Views and opinions expressed are those of the author only and do not necessarily reflect those of the European Union or the granting authority.",
   size=8.5,color=GREY,line=1.22)
key(s,"Ten partners, six countries. Thank the funder, then move to questions.")

# ═════════════ CLOSING (template slide 10, retitled) ═════════════
cl=prs.slides[9]
for sh in list(cl.shapes):
    if sh.has_text_frame and "Take a Novia direction" in sh.text_frame.text:
        tf=sh.text_frame; tf.clear(); tf.word_wrap=True
        tf.margin_left=In(0.41); tf.margin_right=In(0.30)
        tf.margin_top=Pt(0); tf.margin_bottom=In(0.34)
        tf.vertical_anchor=MSO_ANCHOR.BOTTOM
        p=tf.paragraphs[0]; p.line_spacing=Pt(34); p.space_after=Pt(9)
        r=p.add_run(); r.text="Thank you"
        r.font.size=Pt(30); r.font.bold=True; r.font.name=F; r.font.color.rgb=INK
        p2=tf.add_paragraph(); p2.line_spacing=Pt(15)
        r2=p2.add_run(); r2.text=("Franklin Nyairo, Project Leader\n"
                                  "Faculty of Technology and Seafaring\n"
                                  "franklin.nyairo@novia.fi")
        r2.font.size=Pt(11); r2.font.name=F; r2.font.color.rgb=GREY
    if sh.has_text_frame and sh.text_frame.text.strip()=="novia.fi":
        sh.text_frame.clear()
logo(cl,"00_digimar_eu.png",10.30,0.62,2.55)

# ═════════════ structural pass ═════════════
for sid in drop:
    rid=sid.get('{http://schemas.openxmlformats.org/officeDocument/2006/relationships}id')
    prs.part.drop_rel(rid); xml.remove(sid)
xml.remove(closing); xml.append(closing)

# notes are applied last, once the slide order is final, so NOTES keys match
# what the presenter actually sees on screen
missing=[]
for i, sl in enumerate(prs.slides, 1):
    if i in DECK_NOTES:
        sl.notes_slide.notes_text_frame.text = DECK_NOTES[i]
    else:
        missing.append(i)
if missing:
    print("  !! no speaker notes for slide(s):", missing)

prs.save(OUT)
print("wrote %s — %d slides" % (OUT, len(list(xml))))
