#!/usr/bin/env python3
"""
Regenerate Figure 1: the ITSS pedagogical workflow (BPD cycle).

Replaces the previous figures/pedagogical_workflow.png, which contradicted the
revised manuscript in several ways. This version:

  * shows BRIEFING as a JOINT mentor + trainee activity (mentor appears at both
    ends of the cycle, not only at DEBRIEF);
  * adds the "Upload Lesson Plan" box to the briefing phase;
  * shows the two-stage post-performance release (agreed focus areas to the
    trainee for private reflection; full dashboard opened by the mentor at the
    debriefing);
  * labels the dashboard explicitly as a post-performance summary;
  * uses "9-dimension observations" rather than "scores";
  * removes the "Mirror, not Judge" slogans and the typographical errors
    ("descriitive constrans", "Keny's", "Visue of research paper");
  * (Aug 2026 scope change) replaces the "language note" dashboard component
    with the "participation panel", following removal of the multilingual
    framing; the study is now scoped to English-medium instruction.

Usage:  python3 make_pedagogical_workflow.py
Output: pedagogical_workflow.png (300 dpi) alongside this script.
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

# ---------------------------------------------------------------- palette ----
TRAINEE = "#1f6fb4"        # blue
SYSTEM = "#6b6f76"         # grey
MENTOR = "#2e7d5b"         # green
JOINT = "#7a5ea8"          # purple: joint mentor+trainee activity
CHECK = "#9d2f2f"          # dark red: the human-in-the-loop checkpoint
INK = "#1a1a1a"
LIGHT = "#f4f5f7"
RULE = "#c8ccd2"

FONT = {"family": "DejaVu Sans"}
plt.rcParams.update({"font.family": FONT["family"]})

fig, ax = plt.subplots(figsize=(14.6, 7.9))
ax.set_xlim(0, 146)
ax.set_ylim(0, 76)
ax.axis("off")


def box(x, y, w, h, text, edge, face="white", fs=8.2, weight="normal",
        text_color=INK, style="round,pad=0.35,rounding_size=1.6", lw=1.5):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle=style,
                                linewidth=lw, edgecolor=edge, facecolor=face,
                                mutation_scale=1))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center",
            fontsize=fs, color=text_color, weight=weight, linespacing=1.45,
            wrap=True)


def arrow(x1, y1, x2, y2, color=INK, style="-|>", lw=1.5, rad=0.0, ls="-"):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2),
                                 arrowstyle=style, mutation_scale=13,
                                 linewidth=lw, color=color, linestyle=ls,
                                 connectionstyle=f"arc3,rad={rad}",
                                 shrinkA=2, shrinkB=2))


# ------------------------------------------------------------------ title ----
ax.text(73, 72.8, "Briefing  →  Performance  →  Debriefing",
        ha="center", va="center", fontsize=17, weight="bold", color=INK)
ax.text(73, 69.1,
        "The ITSS pedagogical cycle, adapted from maritime simulator training",
        ha="center", va="center", fontsize=9.6, color="#55595f", style="italic")

# ------------------------------------------------------------ phase bands ----
phases = [("BRIEFING", 4, 36), ("PERFORMANCE", 44, 30), ("DEBRIEFING", 78, 62)]
for label, x, w in phases:
    ax.add_patch(FancyBboxPatch((x, 8.5), w, 56,
                                boxstyle="round,pad=0.4,rounding_size=1.2",
                                linewidth=1.1, edgecolor=RULE,
                                facecolor=LIGHT, zorder=0))
    ax.text(x + w / 2, 61.8, label, ha="center", va="center",
            fontsize=11.5, weight="bold", color="#3d4147", zorder=1)

# ------------------------------------------------------------ swimlane key ---
lanes = [("Trainee", TRAINEE, 50.5), ("System", SYSTEM, 32.0), ("Mentor", MENTOR, 14.5)]
for name, colour, y in lanes:
    ax.text(2.2, y + 3.0, name, ha="center", va="center", fontsize=9.2,
            weight="bold", color=colour, rotation=90)

# ============================================================== BRIEFING =====
# Joint planning (spans trainee + mentor lanes)
box(7.0, 45.0, 30, 11.0,
    "JOINT LESSON PLANNING\nMentor + trainee agree objectives\nand 1–2 focus areas",
    JOINT, face="#f2eefa", fs=8.2, weight="bold")

# Lesson plan upload  <-- NEW
box(7.0, 28.0, 30, 12.5,
    "UPLOAD LESSON PLAN\nObjectives · activities + timings\n"
    "key concepts · planned tech use\n"
    "→ ingested as performance scaffold",
    TRAINEE, face="#eaf2fa", fs=7.8, weight="bold")

box(7.0, 12.5, 30, 10.5,
    "Focus areas drawn from the\n9 rubric dimensions.\nSession marked briefed\nonly when both confirm",
    JOINT, face="white", fs=7.7)

arrow(22, 45.0, 22, 40.7, color=JOINT)
arrow(22, 28.0, 22, 23.2, color=TRAINEE)

# ============================================================ PERFORMANCE ====
box(46.5, 45.0, 25, 11.0,
    "MICROTEACHING SESSION\nTrainee teaches;\naudio captured",
    TRAINEE, face="#eaf2fa", fs=8.2, weight="bold")

box(46.5, 28.0, 25, 12.5,
    "SYSTEM OBSERVES,\nDOES NOT INTERVENE\nTranscription · speaker sep.\n"
    "9 extractors · plan alignment",
    SYSTEM, face="#f0f1f3", fs=7.8, weight="bold")

box(46.5, 12.5, 25, 10.5,
    "Mentor need not\nbe present\n(the observational labour\nthe system removes)",
    MENTOR, face="white", fs=7.7, text_color="#5a5f66")

arrow(38.2, 50.5, 45.8, 50.5, color=INK)
arrow(59, 45.0, 59, 41.0, color=TRAINEE)

# ============================================================= DEBRIEFING ====
# The dashboard artefact, spanning the system lane
box(80.5, 27.5, 60, 13.5,
    "DASHBOARD   (SUMMARY — POST-PERFORMANCE)\n"
    "plan–reality timeline  ·  9-dimension profile with confidence badges\n"
    "participation panel  ·  prediction-comparison callouts with audio excerpts\n"
    "no aggregate score  ·  nothing displayed during the lesson",
    SYSTEM, face="#f0f1f3", fs=7.9, weight="bold", lw=2.2)

arrow(71.8, 34.2, 80.0, 34.2, color=SYSTEM)

# Stage 1 - private trainee reflection
box(80.5, 45.5, 22, 13.5,
    "STAGE 1  (before the debrief)\nTrainee predicts, then sees\n"
    "the agreed focus areas only\n— private reflection",
    TRAINEE, face="#eaf2fa", fs=7.6, weight="bold")

# --- the human-in-the-loop checkpoint ---------------------------------------
# The single most consequential edge in the cycle, and the one a stack diagram
# cannot show: execution TERMINATES after Stage 1 and is resumed only by the
# mentor's release. Drawn as a barrier rather than an arrow (§2.3.1, §3.3.1).
ax.add_patch(FancyBboxPatch((105.8, 45.5), 7.0, 13.5,
                            boxstyle="round,pad=0.3,rounding_size=1.0",
                            linewidth=2.4, edgecolor=CHECK, facecolor="#fdf4f4",
                            zorder=3))
ax.add_patch(FancyBboxPatch((106.7, 46.4), 5.2, 11.7,
                            boxstyle="round,pad=0.2,rounding_size=0.8",
                            linewidth=0.9, edgecolor=CHECK, facecolor="none",
                            zorder=3))
ax.text(108.3, 52.2, "CHECKPOINT", ha="center", va="center", fontsize=7.4,
        weight="bold", color=CHECK, rotation=90, zorder=4)
ax.text(111.2, 52.2, "execution halts", ha="center", va="center", fontsize=6.4,
        color=CHECK, style="italic", rotation=90, zorder=4)

# Stage 2 - mentor-led debrief, instantiated by the release
box(116.8, 45.5, 23.7, 13.5,
    "STAGE 2  (at the debrief)\nOpened by the mentor's\n"
    "release — the event that\nresumes execution",
    MENTOR, face="#e8f4ee", fs=7.5, weight="bold")

arrow(91.5, 41.0, 91.5, 45.3, color=TRAINEE)
arrow(128.6, 41.0, 128.6, 45.3, color=MENTOR)

# into the checkpoint: an ordinary edge.  out of it: a human event.
arrow(102.7, 52.2, 105.4, 52.2, color=INK)
arrow(113.2, 52.2, 116.4, 52.2, color=MENTOR, lw=3.2)
ax.text(109.3, 43.3, "MENTOR RELEASE", ha="center", va="center", fontsize=6.5,
        weight="bold", color=MENTOR, zorder=5,
        bbox=dict(boxstyle="round,pad=0.26", facecolor="white",
                  edgecolor=MENTOR, linewidth=0.8))

# Coaching conversation
box(80.5, 12.5, 60, 11.0,
    "COACHING CONVERSATION\nSocratic questioning anchored in the shared record:\n"
    "“you planned 10 min for group work — the audio shows 4. What happened?”",
    MENTOR, face="#e8f4ee", fs=7.4, weight="bold")

# Stage 2 -> coaching, routed down the right-hand margin, clear of the dashboard
arrow(140.6, 52.2, 143.6, 52.2, color=MENTOR, style="-")  # noqa: E501
arrow(143.6, 52.2, 143.6, 18.0, color=MENTOR, style="-")
arrow(143.6, 18.0, 140.9, 18.0, color=MENTOR)

# ------------------------------------------- institutional / cohort feedback --
ax.add_patch(FancyBboxPatch((80.5, 1.4), 60, 6.0,
                            boxstyle="round,pad=0.3,rounding_size=1.2",
                            linewidth=1.4, edgecolor=MENTOR,
                            facecolor="white", linestyle=(0, (4, 2))))
ax.text(110.5, 4.4,
        "COHORT VIEW  —  supervisory assessment & curriculum feedback\n"
        "distribution of bands across trainees, never a ranked list",
        ha="center", va="center", fontsize=7.8, color=MENTOR, weight="bold",
        linespacing=1.4)

arrow(110.5, 12.5, 110.5, 7.7, color=MENTOR)

# Cycle-closing return path: debrief -> next briefing
arrow(79.8, 4.4, 22, 4.4, color="#8a8f96", style="-|>", lw=1.4, ls=(0, (5, 3)))
arrow(22, 4.4, 22, 12.3, color="#8a8f96", lw=1.4, ls=(0, (5, 3)))
ax.text(51, 5.9, "next cycle: findings return to the following lesson plan",
        ha="center", va="center", fontsize=7.6, color="#6c7178", style="italic")

# ---------------------------------------------------------------- legend -----
legend_items = [("Trainee", TRAINEE), ("System", SYSTEM),
                ("Mentor", MENTOR), ("Joint mentor + trainee", JOINT),
                ("Human-in-the-loop checkpoint", CHECK)]
lx = 5.0
for name, colour in legend_items:
    ax.add_patch(FancyBboxPatch((lx, 1.0), 2.0, 2.0,
                                boxstyle="round,pad=0.1,rounding_size=0.5",
                                linewidth=1.4, edgecolor=colour,
                                facecolor=colour, alpha=0.35))
    ax.text(lx + 2.8, 2.0, name, ha="left", va="center", fontsize=7.6,
            color="#3d4147")
    lx += len(name) * 0.72 + 6.5

out = Path(__file__).with_name("pedagogical_workflow.png")
fig.savefig(out, dpi=300, bbox_inches="tight", facecolor="white")
print(f"wrote {out}")
