#!/usr/bin/env python3
"""
Regenerate Figure 2a: the ITSS execution topology.

New figure, added with the August 2026 graph refactor (§2.3.1, §3.3.1). It
exists because the previous single architecture figure rendered the system as a
descending stack of layers — a pipeline diagram — which now silently
contradicts the manuscript. Four things the text argues cannot be seen in a
stack, and each is drawn explicitly here:

  * the CONDITIONAL EDGE out of the quality gate, on which a recording whose
    acoustics fall outside tolerance is routed to conservative extraction and
    the unreachable dimensions are marked *unavailable* rather than uncertain;
  * the FAN-OUT AND JOIN across the metric extractors, which are parallel leaf
    nodes that cannot read one another, not a numbered list evaluated in order;
  * the TERMINAL CHECKPOINT, at which execution stops after the trainee's
    stage-1 view is rendered — there is no queued continuation to suppress;
  * the RESUME EDGE, the mentor's external action, which is the only edge into
    the debrief subgraph.

Together with the cold-start gate and the prerequisite-deferral rewrite, these
are the "topological governance" claims of §2.4 and §6.1. A reader should be
able to check them against this figure without reading the code.

Figure 2b (make_technical_architecture.py) carries the component detail —
module paths, model choices, the on-premises boundary, the schema constraint.
This figure carries only the topology, and deliberately says nothing about how
any node is implemented.

Visual grammar, stated because the figure is teaching it:
    rectangle          a node (a unit of computation)
    diamond            a conditional router
    double-ruled box   a checkpoint: execution terminates and state persists
    solid arrow        an unconditional edge
    dashed + label     a conditional edge, labelled with its predicate
    heavy green arrow  an external human event
    dotted grey        a read from or write to the session state
    grey crossed edge  a path not taken while a predicate holds

Usage:  python3 make_execution_topology.py
Output: execution_topology.png (300 dpi) and execution_topology.pdf (vector)
        alongside this script.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Polygon

# ---------------------------------------------------------------- palette ----
TRAINEE = "#1f6fb4"        # blue   - trainee-supplied / trainee-facing
SYSTEM = "#5a5f66"         # grey   - perception and extraction
ADAPT = "#6f52a0"          # purple - adaptive layer
MENTOR = "#2e7d5b"         # green  - mentor action and mentor-facing
CONSTRAINT = "#9d2f2f"     # dark red - binding constraints
STATE = "#8a6d1f"          # ochre  - the session state
INK = "#1a1a1a"
MUTED = "#5c6167"
GHOST = "#a8adb4"

plt.rcParams.update({
    "font.family": "DejaVu Sans",
    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

fig, ax = plt.subplots(figsize=(16.0, 11.6))
ax.set_xlim(0, 170)
ax.set_ylim(-17.5, 106)
ax.axis("off")


# ------------------------------------------------------------- primitives ----
def node(x, y, w, h, title, body, edge, face="white", fs=7.6, tfs=8.6,
         lw=1.6, ls="-", tag=None, tag_color=CONSTRAINT):
    """A rectangular node: bold title, plain body, optional constraint tag."""
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.35,rounding_size=1.4",
                                linewidth=lw, edgecolor=edge, facecolor=face,
                                linestyle=ls, zorder=3))
    cx = x + w / 2
    if tag:
        ax.text(cx, y + h - 2.6, title, ha="center", va="top",
                fontsize=tfs, weight="bold", color=edge, zorder=4)
        ax.text(cx, y + h / 2 - 0.6, body, ha="center", va="center",
                fontsize=fs, color=INK, linespacing=1.5, zorder=4)
        ax.plot([x + 3, x + w - 3], [y + 4.4, y + 4.4], color=GHOST,
                lw=0.7, zorder=4)
        ax.text(cx, y + 2.2, tag, ha="center", va="center", fontsize=6.7,
                color=tag_color, style="italic", linespacing=1.4, zorder=4)
    else:
        ax.text(cx, y + h - 2.6, title, ha="center", va="top",
                fontsize=tfs, weight="bold", color=edge, zorder=4)
        ax.text(cx, y + (h - 5) / 2, body, ha="center", va="center",
                fontsize=fs, color=INK, linespacing=1.5, zorder=4)


def checkpoint(x, y, w, h, title, body, tag):
    """A terminal checkpoint: double rule, to read as a barrier not a box."""
    for inset, lw in ((0.0, 2.6), (1.1, 1.1)):
        ax.add_patch(FancyBboxPatch((x + inset, y + inset),
                                    w - 2 * inset, h - 2 * inset,
                                    boxstyle="round,pad=0.3,rounding_size=1.2",
                                    linewidth=lw, edgecolor=CONSTRAINT,
                                    facecolor="#fdf4f4" if inset == 0 else "none",
                                    zorder=3))
    cx = x + w / 2
    ax.text(cx, y + h - 3.0, title, ha="center", va="top", fontsize=9.0,
            weight="bold", color=CONSTRAINT, zorder=4)
    ax.text(cx, y + h / 2 - 1.4, body, ha="center", va="center", fontsize=7.6,
            color=INK, linespacing=1.55, zorder=4)
    ax.plot([x + 4, x + w - 4], [y + 5.6, y + 5.6], color="#d8b8b8", lw=0.8,
            zorder=4)
    ax.text(cx, y + 3.1, tag, ha="center", va="center", fontsize=6.9,
            color=CONSTRAINT, style="italic", weight="bold", linespacing=1.4,
            zorder=4)


def gate(cx, cy, label, sub, hw=11.5, hh=8.0, color=SYSTEM):
    """A diamond: a conditional router."""
    ax.add_patch(Polygon([(cx, cy + hh), (cx + hw, cy), (cx, cy - hh),
                          (cx - hw, cy)], closed=True, linewidth=1.9,
                         edgecolor=color, facecolor="white", zorder=3))
    ax.text(cx, cy + 1.7, label, ha="center", va="center", fontsize=7.8,
            weight="bold", color=color, linespacing=1.35, zorder=4)
    ax.text(cx, cy - 2.6, sub, ha="center", va="center", fontsize=6.5,
            color=MUTED, style="italic", linespacing=1.35, zorder=4)


def edge(pts, color=INK, lw=1.7, ls="-", head=True, rad=0.0, zorder=2):
    style = "-|>" if head else "-"
    for a, b in zip(pts[:-1], pts[1:]):
        last = b is pts[-1]
        ax.add_patch(FancyArrowPatch(a, b,
                                     arrowstyle=style if last and head else "-",
                                     mutation_scale=14, linewidth=lw,
                                     color=color, linestyle=ls,
                                     connectionstyle=f"arc3,rad={rad}",
                                     shrinkA=1, shrinkB=1, zorder=zorder))


def elabel(x, y, text, color=MUTED, fs=6.8, weight="normal", ha="center",
           box=True, style="italic"):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color=color,
            style=style, weight=weight, linespacing=1.35, zorder=5,
            bbox=dict(boxstyle="round,pad=0.28", facecolor="white",
                      edgecolor="none", alpha=0.94) if box else None)


# ------------------------------------------------------------------ title ----
ax.text(82, 102.5, "ITSS execution topology", ha="center", va="center",
        fontsize=19, weight="bold", color=INK)
ax.text(82, 97.8,
        "The briefing–performance–debriefing cycle as a stateful graph. "
        "Governance commitments are held in the topology:\n"
        "the gate edge is conditional on measured acoustics, the "
        "recommendation edge is unreachable during cold start, and the debrief "
        "subgraph is reachable only from a human event.",
        ha="center", va="center", fontsize=9.0, color=MUTED, style="italic",
        linespacing=1.55)

# ================================================================= BAND 1 ====
node(4, 85, 48, 10.5, "1 · BRIEFING",
     "mentor and trainee agree objectives and focus areas;\n"
     "lesson plan uploaded  →  session state initialised",
     TRAINEE, face="#eef4fa")

node(58, 85, 50, 10.5, "PERFORMANCE",
     "trainee teaches; audio captured\nno node emits output during the lesson",
     SYSTEM, face="#f2f3f4")

node(114, 85, 52, 10.5, "PREDICTION LOCK",
     "trainee predicts own bands, written to state\n"
     "and sealed before any measurement is read",
     TRAINEE, face="#eef4fa")

edge([(52.5, 90.2), (57.4, 90.2)])
edge([(108.5, 90.2), (113.4, 90.2)])
edge([(140, 84.6), (140, 78.6)])

# ================================================================= BAND 2 ====
gate(140, 68, "2 · QUALITY GATE", "conditional router on\nmeasured acoustics",
     hw=13.0, hh=9.4)

# ---- full extraction path (fan-out) ----
node(56, 69.5, 66, 14.5, "FULL EXTRACTION PATH", "",
     SYSTEM, face="#f2f3f4", tfs=8.4,
     tag="fan-out: the extractors are parallel leaf nodes over the same\n"
         "transcript; none may read another's result  ·  the join waits for all",
     tag_color=MUTED)
for i in range(9):
    px = 60.0 + i * 6.9
    ax.add_patch(FancyBboxPatch((px, 75.2), 5.7, 4.0,
                                boxstyle="round,pad=0.12,rounding_size=0.6",
                                linewidth=0.9, edgecolor=SYSTEM,
                                facecolor="white", zorder=4))
    ax.text(px + 2.85, 77.2, str(i + 1), ha="center", va="center", fontsize=6.4,
            color=MUTED, zorder=5)

# ---- conservative extraction path ----
node(56, 51.5, 66, 14.5, "CONSERVATIVE EXTRACTION PATH",
     "only dimensions that do not depend\non reliable speaker attribution",
     SYSTEM, face="#f4f2f2", ls=(0, (4, 2)), tfs=8.4,
     tag="the remainder are written to state as UNAVAILABLE — a distinct\n"
         "value from low confidence, and rendered distinctly")

edge([(128.5, 71.5), (123.0, 76.5)], ls=(0, (5, 2.5)))
elabel(133.0, 79.6, "SNR and overlap\nwithin tolerance", color=SYSTEM)

edge([(128.5, 64.5), (123.0, 58.5)], ls=(0, (5, 2.5)))
elabel(134.5, 56.4, "outside\ntolerance", color=CONSTRAINT)

# ---- join ----
node(4, 51.5, 44, 32.5, "3 · JOIN",
     "\nbarrier: proceeds only when every\ndispatched extractor has returned\n\n"
     "plan–performance alignment and\ncontent coverage join here",
     SYSTEM, face="#f2f3f4",
     tag="which route the session took is itself recorded,\n"
         "and is a feasibility measure in its own right (§4.4)",
     tag_color=MUTED)

edge([(55.4, 76.5), (48.6, 76.5)])
edge([(55.4, 58.5), (48.6, 58.5)])
edge([(26, 50.9), (26, 49.2)])

# ================================================================= BAND 3 ====
node(4, 31, 44, 18, "4 · PLACEMENT &\nPREREQUISITE TRAVERSAL",
     "\nraw values → common axis\nwalk the prerequisite DAG",
     ADAPT, face="#f4f0fa", tfs=8.4,
     tag="deferral REWRITES the ranking in place and emits a\n"
         "PrerequisiteDeferral event — the substitution is never silent",
     tag_color=ADAPT)

# deferral rewrite: self-loop below the node
ax.add_patch(FancyArrowPatch((31, 30.6), (45, 30.6), arrowstyle="-|>",
                             mutation_scale=11, linewidth=1.4, color=ADAPT,
                             connectionstyle="arc3,rad=0.85", zorder=2))
elabel(38, 24.6, "rewrite", color=ADAPT, fs=6.6)

gate(63, 40, "5 · COLD-START GATE", "≥ 3 sessions?", hw=13.0, hh=9.6,
     color=ADAPT)

node(80, 31, 36, 18, "6 · RANKING",
     "\nexplicit rules as data\nband dominance, then\nfoundational depth\n\n"
     "at most three focus areas",
     ADAPT, face="#f4f0fa", tfs=8.4)

edge([(48.6, 40), (49.6, 40)], color=ADAPT)
edge([(76.2, 40), (79.4, 40)], color=ADAPT)
elabel(78.0, 43.4, "yes", color=ADAPT, fs=6.8, style="normal", weight="bold")

# suppressed branch out of the cold-start gate
edge([(63, 30.2), (63, 25.6)], color=GHOST, ls=(0, (4, 2.5)))
ax.plot([60.6, 65.4], [28.6, 26.6], color=CONSTRAINT, lw=1.7, zorder=4)
ax.plot([60.6, 65.4], [26.6, 28.6], color=CONSTRAINT, lw=1.7, zorder=4)
elabel(56.0, 29.4, "no", color=GHOST, fs=6.8, style="normal", weight="bold")

node(41, 11, 44, 14, "EDGE NOT TRAVERSED",
     "no recommendation is generated,\nso none has to be withheld",
     GHOST, face="#f7f8f9", tfs=7.8, lw=1.3, ls=(0, (4, 2)),
     tag="the trainee sees general tips and an explicit\n"
         "statement of what is not being produced",
     tag_color=MUTED)

edge([(116.4, 40), (121.4, 40)], color=ADAPT)

# ============================================================== CHECKPOINT ====
checkpoint(122, 29, 44, 22, "7 · CHECKPOINT",
           "stage-1 view rendered to the trainee\n— agreed focus areas only —\n"
           "full state written to durable storage",
           "EXECUTION TERMINATES HERE\n"
           "no queued continuation · no timeout · no override")

# ================================================= resume + debrief subgraph ==
edge([(144, 28.4), (144, 25.6)], color=MENTOR, lw=3.6)
ax.text(140.0, 27.0, "MENTOR RESUME EVENT", ha="right", va="center",
        fontsize=7.3, weight="bold", color=MENTOR, zorder=6,
        bbox=dict(boxstyle="round,pad=0.32", facecolor="white",
                  edgecolor=MENTOR, linewidth=1.0))

node(122, 11, 44, 14, "8 · DEBRIEF SUBGRAPH",
     "instantiated by the resume event —\nthe only edge into it\n"
     "full dashboard opened with the trainee",
     MENTOR, face="#eaf4ef", tfs=8.4)

# ================================================= cohort reduce =============
node(90, 11, 28, 14, "9 · COHORT REDUCE",
     "distribution of bands\nacross trainees within a\ndimension, never across\n"
     "dimensions within a trainee",
     MENTOR, face="#eaf4ef", tfs=7.8, fs=6.6)

edge([(104, 7.6), (104, 10.4)], color=MENTOR, ls=(0, (3, 2)))
elabel(104, 9.0, "× N session states", color=MENTOR, fs=6.4)

# ============================================================ SESSION STATE ===
ax.add_patch(FancyBboxPatch((4, -1.5), 162, 8.4,
                            boxstyle="round,pad=0.35,rounding_size=1.4",
                            linewidth=2.0, edgecolor=STATE,
                            facecolor="#fdf9ee", zorder=3))
ax.text(85, 4.6, "SESSION STATE  —  initialised at briefing, persists across "
                 "the whole cycle, survives the checkpoint",
        ha="center", va="center", fontsize=9.0, weight="bold", color=STATE,
        zorder=4)
ax.text(85, 0.9,
        "lesson plan and parsed structure  ·  confirmed focus area  ·  locked "
        "prediction  ·  measured acoustic properties  ·  transcript  ·  raw "
        "values and placements  ·  confidence terms\n"
        "deferral and suppression events  ·  rule identifiers  ·  release "
        "history      —      every node reads and writes here; no node "
        "communicates with another except through it",
        ha="center", va="center", fontsize=7.0, color=INK, linespacing=1.5,
        zorder=4)

# state read/write ties
edge([(26, 30.6), (26, 7.2)], color=STATE, ls=(0, (1.6, 2.4)), lw=1.2,
     head=False, zorder=1)
edge([(144, 10.4), (144, 7.2)], color=STATE, ls=(0, (1.6, 2.4)), lw=1.2,
     head=False, zorder=1)

# ================================================================== legend ====
ax.text(4, -5.0, "How to read this figure", ha="left", va="center",
        fontsize=8.6, weight="bold", color=INK)

COLS = (4.0, 62.0, 118.0)
ROWS = (-8.6, -12.0)
keys = [
    ("rect", SYSTEM, "node — a unit of computation"),
    ("diamond", SYSTEM, "conditional router"),
    ("double", CONSTRAINT, "checkpoint — execution terminates, state persists"),
    ("dash", SYSTEM, "conditional edge, labelled with its predicate"),
    ("heavy", MENTOR, "external human event"),
    ("dot", STATE, "read from / write to the session state"),
]
for idx, (kind, colour, text) in enumerate(keys):
    lx, ky = COLS[idx % 3], ROWS[idx // 3]
    if kind == "rect":
        ax.add_patch(FancyBboxPatch((lx, ky - 1.5), 5.6, 3.0,
                                    boxstyle="round,pad=0.1,rounding_size=0.5",
                                    linewidth=1.4, edgecolor=colour,
                                    facecolor="white"))
    elif kind == "diamond":
        ax.add_patch(Polygon([(lx + 2.8, ky + 1.9), (lx + 6.0, ky),
                              (lx + 2.8, ky - 1.9), (lx - 0.4, ky)],
                             closed=True, linewidth=1.4, edgecolor=colour,
                             facecolor="white"))
    elif kind == "double":
        ax.add_patch(FancyBboxPatch((lx, ky - 1.7), 5.6, 3.4,
                                    boxstyle="round,pad=0.1,rounding_size=0.5",
                                    linewidth=2.2, edgecolor=colour,
                                    facecolor="#fdf4f4"))
        ax.add_patch(FancyBboxPatch((lx + 0.8, ky - 0.9), 4.0, 1.8,
                                    boxstyle="round,pad=0.08,rounding_size=0.4",
                                    linewidth=0.9, edgecolor=colour,
                                    facecolor="none"))
    elif kind == "dash":
        edge([(lx, ky), (lx + 5.8, ky)], color=colour, ls=(0, (5, 2.5)))
    elif kind == "heavy":
        edge([(lx, ky), (lx + 5.8, ky)], color=colour, lw=3.6)
    elif kind == "dot":
        edge([(lx, ky), (lx + 5.8, ky)], color=colour, ls=(0, (1.6, 2.4)),
             lw=1.2, head=False)
    ax.text(lx + 7.6, ky, text, ha="left", va="center", fontsize=7.0,
            color="#3d4147")

# seventh key, on its own so the crossed glyph lines up
lx, ky = COLS[0], ROWS[1] - 3.4
edge([(lx, ky), (lx + 5.8, ky)], color=GHOST, ls=(0, (4, 2.5)))
ax.plot([lx + 1.6, lx + 4.2], [ky + 1.3, ky - 1.3], color=CONSTRAINT, lw=1.6)
ax.plot([lx + 1.6, lx + 4.2], [ky - 1.3, ky + 1.3], color=CONSTRAINT, lw=1.6)
ax.text(lx + 7.6, ky, "edge not traversed while a predicate holds",
        ha="left", va="center", fontsize=7.0, color="#3d4147")


# ------------------------------------------------------------------ write ----
here = Path(__file__).parent
for ext in ("png", "pdf"):
    out = here / f"execution_topology.{ext}"
    fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
    print(f"wrote {out.name}")
