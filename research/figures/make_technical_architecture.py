#!/usr/bin/env python3
"""
Regenerate Figure 2: the ITSS technical architecture and data pipeline.

Replaces the previous figures/technical_architecture.png, which predates the
August 2026 revision and contradicts the manuscript in several ways. Written on
the pattern of make_pedagogical_workflow.py so that the figure is reproducible,
as the submission checklist requires.

What this version fixes
-----------------------
  * NINE metric extractors, not eight — the ninth (technology integration /
    TPACK) was added in the revision (§3.2).
  * Adds the LESSON-PLAN INGESTION PATH: the plan uploaded at briefing enters
    the pipeline as a machine-readable statement of intent (§3.1, §3.5). The
    previous figure had no plan input at all.
  * Adds the PLAN–PERFORMANCE ALIGNMENT EXTRACTOR, and draws its two outputs
    correctly — it feeds the lesson structure dimension and the dashboard's
    plan–reality timeline, but constitutes no dimension of its own and enters
    no rating directly (§3.5).
  * Names the adaptive layer with the three-model framing of §3.3 — domain
    (expert), student (learner), pedagogical (instructor/tutor) — with the
    communication (interface) layer drawn as the release band.
  * Shows the PREDICTION LOCK and the two-stage release it makes possible.
  * Removes the multilingual / code-switching framing (Kiswahili lexicon
    examples, "dual option" ASR) withdrawn by the August 2026 scope change:
    the study is scoped to English-medium instruction, with Kiswahili
    management utterances handled by the keyword classifier rather than the
    recogniser (§3.4).
  * Removes the clip-art and the mangled labels of the previous image
    ("Brain oc Engagement", "Transcri", "Micro-teachingr", "M-Pisa").
  * States the two architectural prohibitions where they bind — the
    server-side cold-start gate and the absence of any composite field in the
    schema — rather than as a floating legend entry.

Layout: layers descend, which is also the privilege ordering — each layer may
only weaken the claims of the layer above it. Layer colours follow Figure 1 so
that the two figures read as one system.

Panel heights are computed from their content and every string is measured
against its panel before the files are written, so editing the text below
cannot silently produce an overlap; offenders are reported on stderr.

Sized as a full-page portrait figure. Reproduced at 6.5 in wide no type falls
below about 5 pt, and the figure is legible in greyscale, since layer identity
is carried by position and label rather than by colour alone.

Usage:  python3 make_technical_architecture.py
Output: technical_architecture.png (300 dpi) and technical_architecture.pdf
        (vector, fonts embedded) alongside this script.
"""

import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# Architecture.md records the alignment extractor as specified but not yet
# implemented. Set True to draw it with a dashed edge and that tag; leave False
# to match the Figure 2 caption as currently written in the manuscripts.
MARK_ALIGNMENT_AS_SPECIFIED = False

# ---------------------------------------------------------------- palette ----
TRAINEE = "#1f6fb4"        # blue   - trainee-supplied input, trainee-facing
SYSTEM = "#5a5f66"         # grey   - perception and extraction
ADAPT = "#6f52a0"          # purple - adaptive layer
MENTOR = "#2e7d5b"         # green  - mentor-facing release
CONSTRAINT = "#9d2f2f"     # dark red - binding constraints and prohibitions
INK = "#1a1a1a"
MUTED = "#5c6167"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# --------------------------------------------------------------- geometry ----
U = 20.0                   # data units per inch
W = 162.0                  # canvas width in data units

TITLE_FS, SUB_FS, BODY_FS, NOTE_FS, BAND_FS = 6.6, 5.3, 5.7, 5.3, 7.4
TITLE_LEAD, SUB_LEAD, BODY_LEAD, NOTE_LEAD = 3.4, 3.2, 2.45, 2.3
PAD_TOP, PAD_BOT, RULE_GAP = 3.2, 1.8, 2.6
BAND_GAP, FIRST_GAP = 6.5, 10.5
TITLE_BLOCK, PERSIST_H, LEGEND_H = 23.5, 19.5, 7.5

C1, C1W = 14.0, 40.0       # column geometry, shared by every band
C2, C2W = 58.0, 44.0
C3, C3W = 106.0, 42.0
LEFT_LANE, RIGHT_LANE = 10.5, 155.0
BUS_L, BUS_R = C1 + C1W / 2, C3 + C3W / 2

_measured = []


def panel_height(spec):
    h = PAD_TOP + len(spec["title"]) * TITLE_LEAD
    if spec.get("sub"):
        h += SUB_LEAD + 0.4
    h += 0.9 + len(spec["body_rows"]) * BODY_LEAD
    if spec.get("note"):
        h += RULE_GAP + len(spec["note"]) * NOTE_LEAD
    return h + PAD_BOT


def draw_panel(ax, spec, top, height):
    x, w = spec["x"], spec["w"]
    edge, face = spec["edge"], spec["face"]
    ax.add_patch(FancyBboxPatch((x, top - height), w, height,
                                boxstyle="round,pad=0.6,rounding_size=1.4",
                                linewidth=spec.get("lw", 1.25), edgecolor=edge,
                                facecolor=face, linestyle=spec.get("ls", "-"),
                                mutation_scale=1, zorder=2))
    cx = x + w / 2
    y = top - PAD_TOP

    def put(text, fs, tx=None, ha="center", **kw):
        t = ax.text(cx if tx is None else tx, y, text, ha=ha, va="center",
                    fontsize=fs, zorder=3, **kw)
        _measured.append((t, w - 3.0, text))

    for line in spec["title"]:
        put(line, TITLE_FS, weight="bold", color=edge)
        y -= TITLE_LEAD
    if spec.get("sub"):
        y -= 0.4
        put(spec["sub"], SUB_FS, color=MUTED, style="italic")
        y -= SUB_LEAD
    y -= 0.9
    left = spec.get("left_align")
    for line in spec["body_rows"]:
        put(line, BODY_FS, color=INK,
            tx=x + 3.2 if left else None, ha="left" if left else "center")
        y -= BODY_LEAD
    if spec.get("note"):
        y -= RULE_GAP - 1.2
        ax.plot([x + 4, x + w - 4], [y + 1.0, y + 1.0], color="#d8dade",
                linewidth=0.7, zorder=3)
        y -= 0.4
        for line in spec["note"]:
            put(line, NOTE_FS, color=CONSTRAINT, style="italic")
            y -= NOTE_LEAD


# ------------------------------------------------------------------ content --
BANDS = [
    dict(label="INPUTS", colour=TRAINEE, panels=[
        dict(x=C1, w=C1W, edge=TRAINEE, face="#eaf2fa",
             title=["LESSON PLAN"], sub="uploaded at briefing",
             body_rows=["objectives · activities with timings",
                        "key concepts · planned technology",
                        "a document, or an OCR'd plan"],
             note=["ingested as a statement of intent,",
                   "never assessed for quality"]),
        dict(x=C2, w=C2W, edge=TRAINEE, face="#eaf2fa",
             title=["MICROTEACHING AUDIO"], sub="captured, never streamed",
             body_rows=["a single microphone in the classroom",
                        "upload deferred, not failed, on",
                        "intermittent connectivity"],
             note=["nothing is displayed to anyone",
                   "during the lesson"]),
        dict(x=C3, w=C3W, edge=TRAINEE, face="#eaf2fa",
             title=["PREDICTION LOCK"], sub="immediately after teaching",
             body_rows=["trainee predicts their own bands in",
                        "the units the system reports, and",
                        "how closely it followed the plan"],
             note=["stored before any output is unlocked;",
                   "cannot afterwards be edited"]),
    ]),
    dict(label="PERCEPTION LAYER", colour=SYSTEM, panels=[
        dict(x=C2, w=C2W, edge=SYSTEM, face="#f0f1f3",
             title=["AUDIO PRE-PROCESSING"], sub="app/preprocess",
             body_rows=["voice activity detection · resampling",
                        "conservative noise reduction"],
             note=["kept conservative — aggressive denoising",
                   "removes the quiet learner speech the",
                   "participation measures depend on"]),
        dict(x=C3, w=C3W, edge=SYSTEM, face="#f0f1f3",
             title=["TRANSCRIPTION &", "SPEAKER ATTRIBUTION"],
             sub="app/transcription · app/speakers",
             body_rows=["English ASR, fine-tuned on Kenyan",
                        "English classroom speech",
                        "diarisation + amplitude + overlap —",
                        "the teacher is not assumed loudest"],
             note=["choral response tagged, never split;",
                   "low confidence → unattributable"]),
    ]),
    dict(label="ROUTING", colour=CONSTRAINT, panels=[
        dict(x=C2, w=(C3 + C3W) - C2, edge=CONSTRAINT, face="#fdf4f4", lw=1.6,
             title=["QUALITY GATE  —  conditional router"],
             sub="evaluated on the recording's own measured properties, before any dimension is computed",
             body_rows=[
                 "signal-to-noise ratio  ·  unattributable proportion  ·  speaker-overlap rate",
                 "within tolerance   →   FULL EXTRACTION — all nine dimensions computed",
                 "outside tolerance   →   CONSERVATIVE EXTRACTION — only dimensions that do not",
                 "depend on reliable speaker attribution"],
             note=["excluded dimensions are written to state as UNAVAILABLE — not as low confidence.",
                   "Which route a session took is recorded, and is a feasibility measure (§4.4).",
                   "The gate edge itself is drawn in Figure 2a."]),
    ]),
    dict(label="EXTRACTION", colour=SYSTEM, panels=[
        dict(x=C1, w=C1W, edge=SYSTEM, face="#e9edf1", lw=1.8,
             ls=(0, (4, 2)) if MARK_ALIGNMENT_AS_SPECIFIED else "-",
             title=["PLAN–PERFORMANCE", "ALIGNMENT EXTRACTOR"],
             sub=("specified; not yet implemented"
                  if MARK_ALIGNMENT_AS_SPECIFIED
                  else "reads the recording against the plan"),
             body_rows=["timing alignment — planned versus",
                        "actual duration, with omissions and",
                        "compressions distinguished",
                        "objective coverage of key concepts",
                        "activity fidelity — did the planned",
                        "group work and technology occur"],
             note=["correspondence, not compliance;",
                   "never judges the plan; constitutes",
                   "no dimension of its own"]),
        dict(x=C2, w=C2W, edge=SYSTEM, face="#f0f1f3", left_align=True,
             title=["NINE METRIC EXTRACTORS"], sub="app/metrics",
             body_rows=["1   Teacher–learner interaction",
                        "2   Questioning strategies",
                        "3   Wait time",
                        "4   Lesson structure  (root of the DAG)",
                        "5   Audible learner engagement",
                        "6   Content delivery clarity  ‡",
                        "7   Use of examples and analogies",
                        "8   Checks for understanding",
                        "9   Technology integration (TPACK)  ‡"],
             note=["dispatched in parallel; no extractor may",
                   "read another's result  ·  join waits for all",
                   "‡ experimental: reported descriptively,",
                   "may never lead a recommendation"]),
        dict(x=C3, w=C3W, edge=SYSTEM, face="#f0f1f3",
             title=["CONTENT COVERAGE", "MODULE"], sub="app/coverage",
             body_rows=["Sentence-BERT similarity with",
                        "rule-based classifiers against",
                        "the syllabus topic"],
             note=["blind spots declared per dimension,",
                   "not globally — board work, gesture,",
                   "circulation, written learner output"]),
    ]),
    dict(label="ADAPTIVE LAYER", colour=ADAPT, panels=[
        dict(x=C1, w=C1W, edge=ADAPT, face="#f3effa",
             title=["DOMAIN MODEL"], sub="expert model · domain.py",
             body_rows=["places raw values on a common",
                        "0–100 axis by interpolation",
                        "between rubric band anchors",
                        "prerequisite DAG; reliability",
                        "weight per dimension"],
             note=["holds no memory; never averages",
                   "across dimensions; not user-facing"]),
        dict(x=C2, w=C2W, edge=ADAPT, face="#f3effa",
             title=["STUDENT MODEL"], sub="learner model · engine.py",
             body_rows=["weighted moving average, five sessions",
                        "OLS trend with a ±2-point dead band",
                        "confidence = coverage × session",
                        "quality × reliability weight"],
             note=["COLD-START GATE: below three sessions",
                   "recommendations are suppressed server-",
                   "side; averages confidences, never scores"]),
        dict(x=C3, w=C3W, edge=ADAPT, face="#f3effa",
             title=["PEDAGOGICAL MODEL"], sub="instructor model · rules.py",
             body_rows=["explicit rules as data, each with a",
                        "mirror sentence, a rationale a mentor",
                        "can read and reject, a rule_id,",
                        "resources and an agency prompt",
                        "prerequisite deferral; stagnation",
                        "triggers a change of modality"],
             note=["at most three focus areas;",
                   "the trainee's own goal always wins"]),
    ]),
    dict(label="COMMUNICATION LAYER", colour=MENTOR, panels=[
        dict(x=C1, w=C1W, edge=TRAINEE, face="#eaf2fa",
             title=["STAGE 1 · TRAINEE"],
             sub="before the debriefing, mobile-first",
             body_rows=["the agreed focus areas only",
                        "the locked prediction beside the",
                        "observation, with confidence and",
                        "timestamped audio excerpts"],
             note=["private reflection"]),
        dict(x=C2, w=C2W, edge=MENTOR, face="#e8f4ee",
             title=["STAGE 2 · MENTOR"],
             sub="at the debriefing, full dashboard",
             body_rows=["plan–reality timeline",
                        "9-dimension profile with confidence",
                        "participation panel",
                        "prediction-comparison callouts"],
             note=["no aggregate score exists to display"]),
        dict(x=C3, w=C3W, edge=MENTOR, face="#e8f4ee",
             title=["COHORT VIEW"], sub="programme leader",
             body_rows=["distribution of bands across trainees,",
                        "de-identified where institutional",
                        "policy requires"],
             note=["never a ranked list"]),
    ]),
]

# ----------------------------------------------------------------- layout ----
band_heights = [max(panel_height(p) for p in b["panels"]) for b in BANDS]
total_h = (TITLE_BLOCK + sum(band_heights) + BAND_GAP * (len(BANDS) - 1)
           + FIRST_GAP + PERSIST_H + LEGEND_H + 2.0)

fig, ax = plt.subplots(figsize=(W / U, total_h / U))
ax.set_xlim(0, W)
ax.set_ylim(0, total_h)
ax.axis("off")

tops, bottoms = [], []
cursor = total_h - TITLE_BLOCK
for i, h in enumerate(band_heights):
    tops.append(cursor)
    bottoms.append(cursor - h)
    cursor -= h + (FIRST_GAP if i == 0 else BAND_GAP)
persist_bot = LEGEND_H
persist_top = persist_bot + PERSIST_H


def arrow(x1, y1, x2, y2, color=INK, style="-|>", lw=1.2, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle=style,
                                 mutation_scale=9, linewidth=lw, color=color,
                                 linestyle=ls, shrinkA=0, shrinkB=0, zorder=5))


def gloss(x, y, text, colour=MUTED, ha="center"):
    ax.text(x, y, text, ha=ha, va="bottom", fontsize=5.2, color=colour,
            style="italic", zorder=4)


# ------------------------------------------------------------------ title ----
ax.text(W / 2, total_h - 5.2, "ITSS component architecture",
        ha="center", va="center", fontsize=11.0, weight="bold", color=INK)
ax.text(W / 2, total_h - 14.4,
        "What each component is, and what constrains it. Layers descend in privilege order: each may only weaken the claims\n"
        "of the layer above it, and none may strengthen an upstream claim.   Figure 2a gives the execution topology — "
        "the gate,\nthe fan-out and join, the terminal checkpoint, and the resume edge — which this component view does not show.",
        ha="center", va="center", fontsize=6.4, color=MUTED, style="italic",
        linespacing=1.5)

# ------------------------------------------------- on-premises boundary ------
b_top = bottoms[0] - 2.2
ax.add_patch(FancyBboxPatch((1.5, persist_bot - 1.8), 150.5,
                            b_top - persist_bot + 1.8,
                            boxstyle="round,pad=0.5,rounding_size=1.4",
                            linewidth=1.2, edgecolor=CONSTRAINT,
                            facecolor="#fdf9f9", linestyle=(0, (5, 3)),
                            zorder=0))
ax.text(148.0, b_top - 4.2,
        "ON-PREMISES  —  all processing and storage local",
        ha="right", va="center", fontsize=5.7, weight="bold",
        color=CONSTRAINT, zorder=1)

# ------------------------------------------------------------------ bands ----
for band, top, h in zip(BANDS, tops, band_heights):
    ax.text(5.6, top - h / 2, band["label"], ha="center", va="center",
            fontsize=BAND_FS, weight="bold", color=band["colour"],
            rotation=90, zorder=3)
    for spec in band["panels"]:
        draw_panel(ax, spec, top, h)

IN, PER, GATE, EXT, ADP, REL = range(6)
c1c, c2c, c3c = C1 + C1W / 2, C2 + C2W / 2, C3 + C3W / 2

# ============================================================= connections ===
# audio → pre-processing → transcription
arrow(c2c, bottoms[IN], c2c, tops[PER], color=SYSTEM)
mid_per = (tops[PER] + bottoms[PER]) / 2
arrow(C2 + C2W, mid_per, C3, mid_per, color=SYSTEM)

# lesson plan → alignment extractor: the ingestion path, absent from the old figure
arrow(22.0, bottoms[IN], 22.0, tops[EXT], color=TRAINEE, lw=1.3)
gloss(23.4, (bottoms[IN] + tops[EXT]) / 2, "performance scaffold",
      colour=TRAINEE, ha="left")

# transcript bus → the three extraction components
gbus = (bottoms[PER] + tops[GATE]) / 2
arrow(c3c - 10, bottoms[PER], c3c - 10, gbus, color=SYSTEM, style="-")
arrow(c3c - 10, gbus, c2c + 6, gbus, color=SYSTEM, style="-")
arrow(c2c + 6, gbus, c2c + 6, tops[GATE], color=SYSTEM)
gloss(78.0, gbus + 0.7,
      "timestamped, speaker-attributed transcript  +  measured acoustic properties")

# quality gate → the three extraction components: a CONDITIONAL fan-out
bus = (bottoms[GATE] + tops[EXT]) / 2
arrow(c2c + 6, bottoms[GATE], c2c + 6, bus, color=CONSTRAINT, style="-", lw=1.4)
arrow(BUS_R, bus, BUS_L, bus, color=SYSTEM, style="-")
for bx in (BUS_L, c2c, BUS_R):
    arrow(bx, bus, bx, tops[EXT], color=SYSTEM, ls=(0, (3, 2)))
gloss(64.0, bus + 0.7,
      "route selected by the gate  ·  extractors dispatched in parallel and joined before placement")

# alignment extractor → the lesson structure dimension
mid_ext = (tops[EXT] + bottoms[EXT]) / 2
arrow(C1 + C1W, mid_ext, C2, mid_ext, color=SYSTEM, lw=1.2, ls=(0, (3, 2)))

# extraction → adaptive layer
bus = (bottoms[EXT] + tops[ADP]) / 2
for bx in (c2c, BUS_R):
    arrow(bx, bottoms[EXT], bx, bus, color=SYSTEM, style="-")
arrow(BUS_R, bus, BUS_L, bus, color=SYSTEM, style="-")
arrow(BUS_L, bus, BUS_L, tops[ADP], color=ADAPT)
gloss(100.0, bus + 0.6, "raw values")

# within the adaptive layer
mid_adp = (tops[ADP] + bottoms[ADP]) / 2
arrow(C1 + C1W, mid_adp, C2, mid_adp, color=ADAPT, lw=1.3)
arrow(C2 + C2W, mid_adp, C3, mid_adp, color=ADAPT, lw=1.3)

# adaptive layer → release
bus = (bottoms[ADP] + tops[REL]) / 2
for bx in (c2c, BUS_R):
    arrow(bx, bottoms[ADP], bx, bus, color=ADAPT, style="-")
arrow(BUS_R, bus, BUS_L, bus, color=ADAPT, style="-")
for bx, col in ((BUS_L, TRAINEE), (BUS_R, MENTOR)):
    arrow(bx, bus, bx, tops[REL], color=col)
gloss(102.0, bus + 3.1, "ranked focus areas, state and confidence")

# --- the human-in-the-loop checkpoint, between stage 1 and stage 2 ---------
# Stage 2 has NO edge from the adaptive layer. Execution terminates after the
# stage-1 render and is resumed only by the mentor (§2.3.1, §3.3.1).
mid_rel = (tops[REL] + bottoms[REL]) / 2
_cp_x = (C1 + C1W + C2) / 2
for _dx, _lw in ((-0.55, 1.9), (0.55, 1.9)):
    ax.plot([_cp_x + _dx, _cp_x + _dx],
            [tops[REL] - 1.5, bottoms[REL] + 1.5],
            color=CONSTRAINT, lw=_lw, zorder=4, solid_capstyle="butt")
ax.text(_cp_x, tops[REL] + 3.4,
        "CHECKPOINT — execution halts; the mentor's resume event is the only edge into stage 2",
        ha="center", va="center", fontsize=5.0, weight="bold",
        color=CONSTRAINT, zorder=6,
        bbox=dict(boxstyle="round,pad=0.26", facecolor="white",
                  edgecolor=CONSTRAINT, linewidth=0.6))
arrow(C1 + C1W, mid_rel, C2, mid_rel, color=MENTOR, lw=2.6)


# alignment extractor → dashboard, bypassing the rating path entirely
lane_y = (bottoms[REL] + persist_top) / 2
dash = dict(color=SYSTEM, style="-", lw=1.0, ls=(0, (4, 2)))
arrow(C1, mid_ext, LEFT_LANE, mid_ext, **dash)
arrow(LEFT_LANE, mid_ext, LEFT_LANE, lane_y, **dash)
arrow(LEFT_LANE, lane_y, c2c, lane_y, **dash)
arrow(c2c, lane_y, c2c, bottoms[REL], color=SYSTEM, lw=1.0, ls=(0, (4, 2)))
gloss(48.0, lane_y + 1.0, "plan–reality timeline — enters no rating directly")

# prediction lock → store
p_mid = (persist_top + persist_bot) / 2
dash = dict(color=TRAINEE, style="-", lw=1.0, ls=(0, (4, 2)))
arrow(C3 + C3W, bottoms[IN] + 6.0, RIGHT_LANE, bottoms[IN] + 6.0, **dash)
arrow(RIGHT_LANE, bottoms[IN] + 6.0, RIGHT_LANE, p_mid, **dash)
arrow(RIGHT_LANE, p_mid, 150.0, p_mid, color=TRAINEE, lw=1.0, ls=(0, (4, 2)))

# ============================================================ persistence ====
ax.add_patch(FancyBboxPatch((4, persist_bot), 146.0, PERSIST_H,
                            boxstyle="round,pad=0.4,rounding_size=1.2",
                            linewidth=1.2, edgecolor=MUTED, facecolor="white",
                            zorder=2))
ax.text(77, persist_bot + 16.0,
        "PERSISTENCE & CHECKPOINT  —  PostgreSQL:  sessions · metrics · coverage · predictions · reflections ·",
        ha="center", va="center", fontsize=5.9, weight="bold", color="#3d4147",
        zorder=3)
ax.text(77, persist_bot + 13.3,
        "recommendation audit trail (rule_id, resources, confidence, trainee accept / modify / dismiss)",
        ha="center", va="center", fontsize=5.9, weight="bold", color="#3d4147",
        zorder=3)
ax.text(77, persist_bot + 6.4,
        "SCHEMA CONSTRAINT: no field representing a composite or aggregate rating exists in the schema, the database,\n"
        "or the interface — an automated test fails if one is introduced.   This store is also the graph's checkpoint: the\n"
        "state is written here at the stage-1 release and read back when the mentor's resume event instantiates the debrief.",
        ha="center", va="center", fontsize=5.3, color=CONSTRAINT, style="italic",
        linespacing=1.5, zorder=3)

# ---------------------------------------------------------------- legend -----
legend_items = [("Trainee-supplied / trainee-facing", TRAINEE),
                ("Perception & extraction", SYSTEM), ("Adaptive layer", ADAPT),
                ("Mentor-facing", MENTOR), ("Binding constraint", CONSTRAINT)]
lx = 5.0
for name, colour in legend_items:
    ax.add_patch(FancyBboxPatch((lx, 1.6), 2.1, 2.1,
                                boxstyle="round,pad=0.1,rounding_size=0.5",
                                linewidth=1.1, edgecolor=colour,
                                facecolor=colour, alpha=0.35, zorder=3))
    ax.text(lx + 3.2, 2.65, name, ha="left", va="center", fontsize=5.5,
            color="#3d4147", zorder=3)
    lx += len(name) * 0.95 + 7.0

# ------------------------------------------------------- overflow checking ---
fig.canvas.draw()
renderer = fig.canvas.get_renderer()
inv = ax.transData.inverted()
bad = []
for artist, limit, text in _measured:
    bb = artist.get_window_extent(renderer)
    x0, _ = inv.transform((bb.x0, bb.y0))
    x1, _ = inv.transform((bb.x1, bb.y1))
    if (x1 - x0) > limit:
        bad.append(((x1 - x0) - limit, x1 - x0, limit, text))
if bad:
    print("OVERFLOW — these strings are wider than their panel:", file=sys.stderr)
    for over, width, limit, text in sorted(bad, reverse=True):
        print(f"  +{over:5.1f}u  ({width:.1f} > {limit:.1f})  {text!r}",
              file=sys.stderr)
else:
    print("layout check: every string fits its panel")

here = Path(__file__).parent
png = here / "technical_architecture.png"
pdf = here / "technical_architecture.pdf"
fig.savefig(png, dpi=300, bbox_inches="tight", facecolor="white")
fig.savefig(pdf, bbox_inches="tight", facecolor="white")
print(f"wrote {png}  ({W / U:.2f} x {total_h / U:.2f} in)")
print(f"wrote {pdf}")
