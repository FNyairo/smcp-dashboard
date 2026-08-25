#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Speaker notes for the SMCP MVP deck — DigiMar Transnational Meeting.

Two tiers, deliberately:

    DECK_NOTES  goes into the PowerPoint notes pane. Prompt-style — what to
                cover, the hard numbers you might need mid-sentence, and the
                question each slide invites. Nothing to read aloud.

    NOTES       the full presenter script, rendered to the printable document
                by make_notes_docx.py. Rehearse from this; present from the
                deck notes.

────────────────────────────────────────────────────────────────────────────
Below: the full script.

One entry per slide. Each is written to be read in peripheral vision while
presenting, so the structure is always the same:

    TIME     budget for the slide, and the running total
    OPEN     the line to say as the slide appears
    ▸        one cue per build step, in click order
    LAND     what to say as the key-point strip arrives
    ASKED    the question this slide invites, and the answer
    REF      sources for anything claimed out loud

Imported by build_deck.py; also rendered to a printable document by
make_notes_docx.py. Edit here, not in PowerPoint.

Total budget 12:00. If you are running long, the cuts in priority order are:
slide 9 (fold into 10), slide 12 (mention, do not walk), slide 4 (show the
count, skip the themes).
"""

NOTES = {

1: """TIME  0:30   ·   running 0:30   ·   self-assembling, no clicks

OPEN  "I am Franklin Nyairo, project leader in the Faculty of Technology and
Seafaring at Novia. What I am showing you today is a working system, not a plan
— you will see it run."

SIGNPOST  Four parts: the problem, the method, a walkthrough of the live MVP,
and what happens next. Roughly twelve minutes, then questions.

NOTE  The DigiMar and EU lockup is top right. If the funder is represented in
the room, acknowledge them here rather than waiting for the closing slide.""",

2: """TIME  0:45   ·   running 1:15   ·   6 clicks

OPEN  "Everyone here knows communication matters at sea. The difficulty is that
we have never been able to measure it."

▸ 90%      Ninety per cent of world trade by volume moves by sea. In congested
           water that traffic is coordinated by VHF voice — it is the mechanism
           through which intent is declared and manoeuvres are agreed.
▸ 2001     The IMO adopted the SMCP as Resolution A.918(22); STCW makes
           competence in it a certification requirement. This is a regulated
           register, not a house style.
▸ Manual   And yet compliance is still assessed by an instructor listening in a
           simulator, or by pulling VDR audio after an incident.
▸ Drift    The drift from the standard is well documented — omitted message
           markers, non-standard phrase construction, missing identification,
           "roger that" in place of a proword.
▸ Monitor  None of that observation scales. It supports no comparison across
           operators or scenarios, and produces no evidence at the level of an
           individual compliance variable.

LAND  "Decades of evidence that the drift happens — and still no systematic way
to measure it. That asymmetry is the problem."

ASKED  "Isn't it 80% of accidents that are communication-related?" — That figure
is widely repeated and I have not been able to trace it to a primary IMO source,
so I deliberately do not use it. The documented pattern of communication as a
recurring contributing factor is enough to make the case.

REF  UNCTAD (2023) Review of Maritime Transport · IMO Res. A.918(22) (2001) ·
     STCW Convention as amended · Farjami (2024) Seatific 4(2), 88–99 ·
     Nursyam et al. (2025) Elsya 7(3), 263–280 · Schriever (2009) IMEC ·
     Berg (2013) TransNav 7(3), 343–352""",

3: """TIME  0:45   ·   running 2:00   ·   6 clicks

OPEN  "This project does not start from nothing. DigiMar has already solved the
hard part of the input problem."

▸ Stage 1  Audio segmentation and signal processing.
▸ Stage 2  Transcription with Whisper, domain-adapted for maritime VHF — narrow
           band, high noise, heavy accent variation, specialist vocabulary.
▸ Stage 3  Speaker diarisation by audio-embedding clustering.
▸ Stage 4  SMCP content matching, which gives a broad intent label.
▸ Red box  What the pipeline does not produce is a judgement about compliance.

LAND  "We build on open-source Whisper ASR. The gap this thesis occupies is what
comes after transcription."

SAY PLAINLY  Frame this as building on the investment, not as a shortfall. The
pipeline does exactly what it was designed to do. Knowing that a transmission
was a question is not the same as knowing whether it was a compliant question.

ASKED  "Why not just fine-tune the ASR further?" — Because the gap is not
transcription accuracy. Even a perfect transcript does not tell you whether the
message marker was present or the numerals were spoken digit by digit.

REF  Jatta (2024) MSc thesis, Åbo Akademi / Novia UAS ·
     Nakilcioglu, Reimann & John (2023) maritime ASR for VHF ·
     Novia UAS ARPA / DigiMar project documentation""",

4: """TIME  1:00   ·   running 3:00   ·   8 clicks

OPEN  "To measure compliance you need a definition of it. We use the WP4.4
Maritime Communication Risk Matrix — thirty-six risk aspects across seven
themes."

▸ Themes 1–2   Message Structure (4) and Message Markers (7). Markers are the
               MISTAKE-prone ones: QUESTION, ANSWER, INSTRUCTION, ADVICE,
               INFORMATION, REQUEST, WARNING.
▸ Themes 3–4   Sentence Structure (4) and Unrecommended Practices (7).
▸ Themes 5–6   Prowords and Preventing Ambiguity (8), Communication Codes (2).
▸ Theme 7 +    Communication Style (4), and the canonical total of thirty-six.
  TOTAL
▸ Properties   Two properties matter for the method. Independent: no aspect is
               a precondition for another — whether you omitted a marker says
               nothing about whether you spoke numerals digit by digit.
▸ Explanation  Heterogeneous: some are decidable from surface form, others need
               meaning. "Won't" instead of "will not" is a pattern match.
               Whether a transmission was ambiguous is not.

LAND  "Independent and heterogeneous — that is precisely why a linear scanner is
the wrong shape."

DO NOT read the table. Point at it, give the total, then spend your time on the
two properties. Those two words justify the entire architecture that follows.

ASKED  "Theme 1 says five, you show four." — Correct, and well spotted. The
header in the source document claims five and enumerates four. It is an
unresolved gap in the framework, not a transcription error on our side, and we
reproduce it faithfully. The working total is thirty-six.

REF  WP4.4 Activity Guidelines, Annex 7.1 "Updated Maritime Communication Risk
     Aspects" · IMO Res. A.918(22) (2001)""",

5: """TIME  1:00   ·   running 4:00   ·   5 clicks

OPEN  "The thesis is article-based — two papers, one shared architecture."

▸ Article I   RQ1 is a feasibility question. Can a hybrid graph evaluate all
              thirty-six variables in parallel, from authentic transcriptions,
              and produce structured risk-categorised output fast enough to be
              useful in a VTS setting? Validated by coverage, latency
              benchmarks, structured output and determinism.
▸ Article II  RQ2 is about risk and operational validity. What IALA V-103 risk
              levels attach to the patterns we detect, and do instructors and
              VTS officers judge the dashboard to be valid and usable?
              Validated by the System Usability Scale and thematic analysis.
▸ Red box     And here is what we deliberately do not claim.

LAND  "Feasibility is what we claim. Accuracy is left to expert judgement — and
we say so."

SAY THE RED BOX OUT LOUD. Do not let the room read it silently. This is the
slide where an academic audience decides whether to trust you, and volunteering
the limitation is what earns that trust.

ASKED  "Why no precision and recall?" — Three reasons. First, no corpus
annotated at the granularity of all thirty-six variables exists, and building
one properly — multiple trained coders, inter-rater reliability, adjudication
across thirty-six categories — is a research programme in itself. Second,
criterion validity against such a corpus establishes agreement with those
coders, which is only as strong as their own construct validity; and this
taxonomy has documented internal ambiguity. Third, for a decision-support
instrument the operative question is whether practitioners judge the flagged
gaps to be the gaps that matter. That is operational validity, and in a
design-based research frame expert evaluation of a designed artefact is an
established approach rather than a fallback.

ASKED  "So you have no accuracy numbers at all?" — We have engineering
regression figures from development, measured on a 2,238-turn annotated corpus,
and they may appear in an appendix as evidence of implementation soundness. They
are not the basis of any claim in either paper.

REF  IALA (2017) Model Course V-103 · Munim et al. (2025) IJAIED ·
     Karimi et al. (2024) Discover Artificial Intelligence 4, Article 51 ·
     Brooke (1996) SUS, in Usability Evaluation in Industry [verify edition]""",

6: """TIME  1:30   ·   running 5:30   ·   3 clicks — the longest slide, take it slowly

OPEN  "This is the architecture. Nine node types, and the only idea you need to
take away is what happens in the middle."

▸ Diagram   Walk the top row left to right: three input paths converge on an
            Input Router; a Signal Quality Gate routes degraded audio to a
            lexical-only path so the semantic checks never score noise. Then —
            and this is the point — control fans OUT to thirty-six independent
            worker nodes running concurrently, and fans back IN through a
            deterministic reducer.

            Two details worth naming. The blue nodes are regex and lexical
            lookup; the purple nodes are sentence-embedding similarity against a
            curated SMCP phrase library. Which variable gets which method lives
            in a configuration file, not in the code — so it is a reviewable
            research artefact, and a reader of Article I can see at a glance
            what we treated as lexical and what we treated as semantic.

            Then the red box: the Conditional Risk Router. It is the only edge
            in the graph that can stop execution early.

LAND  "Parallel fan-out bounds latency. One edge can stop execution early."

TERMINOLOGY GUARD  If anyone hears "graph" and thinks graph neural networks,
correct it immediately: this is graph orchestration, in the dataflow sense.
Nothing here learns a graph. The lineage is bulk-synchronous parallel and
map-reduce, not representation learning.

ASKED  "Why does parallelism matter — is it not just faster?" — Sequential
evaluation costs the sum of all thirty-six checks; parallel costs the slowest
one. A VTS operator works to a decision horizon measured in seconds. A verdict
that arrives after the manoeuvre it should have informed has no decision-support
value, whatever its content.

ASKED  "What speed-up do you actually get?" — Be honest: the clean thirty-six-
fold figure holds only for a homogeneous regex workload. On the realistic hybrid
mix, with the embedding nodes sharing one batched encoder pass, the projection
is closer to threefold, because that batch becomes the slowest node. We will
report the measured figure, not the idealised one.

REF  Valiant (1990) CACM 33(8), 103–111 · Malewicz et al. (2010) SIGMOD, 135–146
     · Dean & Ghemawat (2008) CACM 51(1), 107–113 ·
     Reimers & Gurevych (2019) EMNLP, 3982–3992""",

7: """TIME  1:00   ·   running 6:30   ·   3 clicks   ·   this is your Q&A slide

OPEN  "Here is the design argument I would most like to defend."

▸ Diagram  On the left, the conventional treatment: reduce everything to a
           composite compliance index. Thirty-five of thirty-six variables
           passed, so it reads ninety-seven per cent. It looks fine. The one
           that failed was the Mayday prefix.

           On the right, what the graph does instead. The routing edge fires
           before aggregation runs, so no composite score is ever computed. The
           session surfaces as an alert with the triggering variable, the
           verbatim utterance, the timestamp and the speaker.

LAND  "A weighted mean cannot escalate. A conditional edge can."

THE ARGUMENT, IN ONE BREATH  A composite index is a weighted mean. A weighted
mean is order-preserving, so it dilutes. But the risk model treats safety-
critical failure as a discontinuity, not a gradient — as any clarity term
approaches zero, collision probability diverges. No mean of bounded inputs can
represent a discontinuity. Therefore escalation has to be control flow, not
arithmetic and not interface emphasis.

ASKED  "Could you not just weight the critical variables more heavily?" — No,
and this is the crux. Re-weighting shifts where the dilution happens; it does
not remove it. Any monotone aggregation of bounded inputs stays bounded. The
mismatch is structural, not parametric.

ASKED  "Is this not just an alert threshold?" — A threshold is evaluated after
the score exists. This is evaluated before, and it changes which path through
the system the session takes. The consequence is testable: the routing predicate
is a pure function of the detection set, so we can validate escalation logic
independently of detection accuracy.

REF  Gözalan et al. (2020) on AI-based assistance for SAR ·
     the P(collision) relation as set out in the thesis proposal §5.3""",

8: """TIME  0:30   ·   running 7:00   ·   4 clicks   ·   move briskly

OPEN  "Now the system itself. First, how you get in."

▸ Login    Supabase Auth in the EU region. Accounts are provisioned by an
           instructor; self-signup is disabled for the pilot. Two roles —
           instructor and cadet.
▸ Consent  Operator identifiers are one-way hashed before storage. No raw name
           or callsign is ever persisted. Consent is recorded per session under
           GDPR Article 6(1)(a).

LAND  "Answer the data-protection question before the room has to ask it."

WHY THIS SLIDE EXISTS  Maritime audiences raise data protection almost
immediately when you mention recording seafarers. Answering before the question
is asked is worth considerably more than answering after.

ASKED  "Where does the data physically sit?" — EU-region Postgres, under
institutional control, not a third-country free tier. That is a deliberate
choice and it is defensible in the thesis.

REF  Regulation (EU) 2016/679, Articles 5 and 6(1)(a) ·
     IACS UR E26 on integrated system integrity""",

9: """TIME  0:40   ·   running 7:40   ·   4 clicks

OPEN  "Three ways in, one analysis layer."

▸ Home     Typed entry, transcript upload and audio converge on the same session
           object, so every downstream view is input-agnostic.
▸ Analyse  Typed, CSV, Word and text all run today against the real engine.
           The audio path puts Whisper transcription in front of that same graph —
           specified and demonstrated, not yet wired end to end.

LAND  "This is the real detection engine, not a mock — and it is scope-frozen on
purpose."

SAY IT CLEARLY  The MVP is deliberately limited to five of the thirty-six
variables. The purpose was to prove the whole path end to end — authentication,
consent, ingest, real detection, persistence, recommendations — before widening
the taxonomy. Coverage was never the point of this build.

CUT THIS SLIDE FIRST if you are running long; fold the input-router point into
the next slide.""",

10: """TIME  1:00   ·   running 8:40   ·   7 clicks

OPEN  "This is a real run, on a deliberately bad transcript."

▸ Screen        Seven utterances between Maya VTS and a vessel. Compliance rate
                fourteen per cent. Eleven deviations: six critical, three high,
                two advisory.
▸ 11 deviations The critical ones are all V1.1 — the message does not open with
                proper vessel or station identification. The SMCP form is
                "THIS IS [vessel name]", or MAYDAY / PAN PAN / SÉCURITÉ in
                distress traffic.
▸ Confidence    Each bar carries the rule's measured F1 on our 2,238-turn
                annotated corpus. V1.1 sits at 0.995, contractions at 0.972,
                the QUESTION marker at 0.791.
▸ Weak rules    And two of them are weak — 22.6 and 26.4 per cent. They are
                displayed, not hidden. The interface does not flatter the
                engine.
▸ Tagline       Honest instrumentation is a design position, not a limitation.

LAND  "The 14% is a deliberately bad transcript — and the weak rules are left on
show."

EXPECT THIS QUESTION  "Why does V1.1 fire six times out of seven?" — Because the
engine is per-turn today, so it wants identification on every turn, and that
over-flags. Exchange-level analysis is the fix, and it is on the roadmap. It is
worth doing because one structural change unlocks roughly six canonical
variables at once — the opening-turn context for V1.1, Over and Out, read-back
pairs, and completeness of communication — rather than one variable per
additional regex. Do not hide this; volunteering it is a strong answer.

WORKED EXAMPLE if you want one  "Vessel Horizon, do you copy?" fires two rules:
V1.1 because it opens without identifying the calling station, and V2.1 because
it is a question with no QUESTION marker. The compliant form is
"Vessel Horizon, THIS IS Maya VTS. QUESTION — do you read me? Over."

REF  IMO Res. A.918(22) (2001), message markers and procedural phrases ·
     project corpus eval_results_real_after_fix.csv (2,238 turns)""",

11: """TIME  0:50   ·   running 9:30   ·   7 clicks

OPEN  "A score tells an instructor that a cadet did badly. This tells them what
to do about it."

▸ Screen    The timeline places every deviation against speaker and turn order,
            so you can see where in the exchange the communication broke down.
▸ Where     Colour follows the risk tier, not the variable — so a glance tells
            you severity before detail.
▸ Which     Each row names the variable and the tier.
▸ What      And this is the column that matters: the SMCP phrase that should
            have been used, sitting beside the operator's actual words.

LAND  "Which turn, which rule, what it should have said. That is teaching, not
scoring."

THIS IS THE INSTRUCTOR SLIDE  If there are MET teachers in the room, slow down
here. The traceability is what converts an assessment artefact into a teaching
artefact, and it is the feature instructors respond to in informal review.

ASKED  "Can an instructor override a flag?" — Not in the MVP. False-positive and
false-negative marking is designed and scoped for the expert validation
interface in Article II, and those judgements are exactly what the operational
validity study collects.

REF  IMO Res. A.918(22) (2001) phrase templates ·
     Camossi et al. (2023) NATO STO-TR-IST-141 on drill-down visual analytics""",

12: """TIME  0:40   ·   running 10:10   ·   4 clicks

OPEN  "Findings become a training plan, and the session becomes a record."

▸ Recommendations  Top three by risk tier. Each carries the deviation, the
                   correct SMCP template with its IMO reference, and the
                   Learning Module section that teaches it.
▸ History          Sessions persist in EU Postgres, scoped to the account by
                   row-level security. That persistence is what makes
                   longitudinal work possible at all — pre and post training
                   comparison, cohort gap analysis, per-operator trend.

LAND  "Today it ranks by risk. Next it traverses a prerequisite graph —
foundations first."

THE FORWARD-LOOKING POINT  Ranking by severity alone sends a trainee to the most
consequential gap rather than the most tractable one. SMCP competence is
cumulative: a cadet who cannot identify their own vessel should not be coached
on advanced intention signalling first. In the full build the engine walks a
prerequisite DAG and overrides the surface recommendation when a foundation is
also failing.

CUT SECOND if short: mention persistence, skip the walkthrough.""",

13: """TIME  1:00   ·   running 11:10   ·   5 clicks

OPEN  "Let me be precise about what this does and does not establish."

▸ Demonstrated  The full path runs end to end. Variable-level assessment from
                authentic transcriptions rather than intent classification. Every
                detection carries a risk tier. Sessions persist. Detection
                confidence reported transparently, weak rules included.
▸ Not yet       Eighteen of the thirty-six aspects have a rule today; the demo
                runs the five in frozen MVP scope. Of the eighteen without one:
                eight need input the engine does not yet take — six need
                exchange-level context, two need audio. Four need genuine
                semantic understanding; that is the embedding layer, not a
                regex. And six are lexical and simply unwritten — no blocker at
                all. Detection is still sequential; the graph refactor is
                specified, not built. And there is no expert validation study
                yet; that is Article II.
▸ Verdict       The MVP's purpose was never coverage.

LAND  "An audience that hears you name your own limitations stops hunting for
them."

DO NOT RUSH THE RIGHT-HAND COLUMN. It is tempting to hurry past it. Resist that.
Reading the limitations at the same pace as the achievements is what makes the
achievements credible.

ASKED  "So how much of this is actually built?" — The path is real and running;
the coverage is five of thirty-six by choice. What is specified but not yet
built is the graph refactor, and that is the October work.""",

14: """TIME  0:50   ·   running 12:00   ·   8 clicks

OPEN  "Here is why the remaining twenty-five variables are additive rather than
another twenty-five problems."

▸ MVP / Engine     Five variables wired into the demo; eleven rules implemented
                   in the engine, touching eighteen of the thirty-six aspects.
▸ Increment 1 / 2  Thirty-six nodes with the hybrid map; then the router, the
                   remediation DAG, the dashboard and expert validation.
▸ Coverage bar     Where we are against the canonical thirty-six.
▸ Timeline         Graph engine in October. Feasibility evaluation and Article I
                   November to December. Dashboard and expert validation January
                   to February. Article II in March.
▸ Asks             And this is what I need from the room.

LAND  "The asks are small and concrete — which is what makes them easy to say
yes to."

THE ARCHITECTURAL POINT  Once each variable is an independent node, adding one
is registering a file. No edit to a shared evaluator, no regression risk to the
rules already measured. That is the whole reason the refactor comes before the
expansion rather than after it.

THE ASKS, SPECIFICALLY  Anonymised simulator recordings for pilot testing. Two
instructors willing to give informal usability feedback. And an expert panel —
instructors and serving VTS officers — for the Article II validation. Name
partners directly if you know who can help.

IF TIME IS SHORT  Drop the timeline column and say: engine work in October,
Article I by December, validation in the new year.""",

15: """TIME  0:20   ·   running 12:20   ·   7 clicks

OPEN  "None of this is a solo effort."

▸ Partners     Ten institutions across six countries — universities, maritime
               administrations and traffic authorities.
▸ Disclaimer   Co-funded by the European Union, with the standard funding
               statement.

LAND  "Ten partners, six countries. Thank the funder, then move to questions."

KEEP IT SHORT  Twenty seconds. If a partner representative is in the room,
acknowledge them by name here — it is worth more than reading the logo wall.""",

16: """TIME  close   ·   self-assembling, no clicks

OPEN  "Thank you. I am happy to take questions."

THEN STOP TALKING. Let the silence do its work.

IF NOBODY STARTS  Offer the composite-score argument from slide 7 as bait: "The
question I expected was why we do not simply weight the critical variables more
heavily — I am glad to go into that if it is useful."

THE FOUR QUESTIONS MOST LIKELY TO COME
  0  "Why Whisper?"  →  Three reasons, in order. Open weights under an MIT
     licence, so there is no vendor lock-in and no per-minute API cost as the
     corpus grows. Trained on roughly 680,000 hours of multilingual audio, so it
     degrades gracefully on the noise, accent variation and code-switching that
     characterise VHF rather than failing sharply. And it is self-hostable — the
     audio never leaves EU infrastructure, which is what makes the GDPR position
     in the proposal defensible rather than aspirational. Domain adaptation on
     maritime vocabulary is where the remaining error is addressed.
  1  "How do you know the detection is correct?"  →  We do not claim criterion-
     related accuracy. We claim full variable coverage within a measured latency
     envelope, with well-formed reproducible output, and we establish operational
     validity by expert judgement. That delimitation is stated in the proposal,
     not buried. Note the compliance graph is evaluated on fixed transcripts, so
     ASR error is not folded into that measurement — the two layers are assessed
     separately, which is the point of keeping them separable.
  2  "Why not use an LLM for all of it?"  →  A fine-tuned LLM verification layer
     is designated future work and the architecture anticipates it — it would
     register as a Semantic Arbiter node behind a conditional edge, as a second
     opinion on low-confidence semantic detections. Scoping it out keeps the
     thesis deliverable and keeps the deterministic checks inspectable.
  3  "Could this run live in a VTS centre?"  →  Not yet, and I would not claim
     it. The latency argument is what makes it plausible; the measurement comes
     with Article I. Today it is a training instrument.

CONTACT  franklin.nyairo@novia.fi""",
}


# ═══════════════════════════════════════════════════════════════════════════
# DECK_NOTES — what goes in the PowerPoint notes pane.
#
# 2026-08-24: rewritten as SPOKEN SCRIPT, not prompts. Everything outside a
# bracketed timing line or an "IF ASKED" heading is meant to be read aloud as
# written. The old prompt-style cues ("move briskly", "say the red box out
# loud") were removed, and the on-slide ▸ punch lines — which were speaker
# cues projected to the audience by mistake — were folded back in here as
# spoken sentences.
#
# The click count is rewritten from the built deck by add_animation.py, so it
# never drifts.
# ═══════════════════════════════════════════════════════════════════════════

DECK_NOTES = {

1: """[0:30 · running 0:30]

Good morning. My name is Franklin Nyairo. I am project leader in the Faculty of
Technology and Seafaring at Novia University of Applied Sciences.

What I am going to show you today is a working system, not a plan. You will see
it run.

We will go through four things: the problem, the method, a walkthrough of the
live system, and what happens next. That is about twelve minutes, and then I am
happy to take questions.""",

2: """[0:45 · running 1:15]

Everyone in this room knows that communication matters at sea. The difficulty is
that we have never really been able to measure it.

Ninety per cent of world trade by volume moves by sea. In congested water, that
traffic is coordinated by VHF voice. It is the mechanism through which intent is
declared and manoeuvres are agreed.

In 2001 the IMO adopted the Standard Marine Communication Phrases as Resolution
A.918(22), and STCW makes competence in them a certification requirement. So this
is a regulated register, not a house style.

And yet compliance is still assessed by an instructor listening in a simulator,
or by pulling voyage data recorder audio after an incident.

The drift away from the standard is well documented — omitted message markers,
non-standard phrase construction, missing vessel identification, "roger that" in
place of a proword.

But none of that observation scales. It supports no comparison across operators,
scenarios or training phases, and it produces no evidence at the level of an
individual compliance variable.

So we have decades of evidence that the drift happens, and still no systematic
way to measure it. That asymmetry is the problem this project addresses.

IF ASKED — "Isn't it eighty per cent of accidents that are communication-related?"
That figure is widely repeated, and I have not been able to trace it to a primary
IMO source, so I deliberately do not use it. The documented pattern of
communication as a recurring contributing factor is enough to make the case.""",

3: """[0:45 · running 2:00]

This project does not start from nothing. DigiMar has already solved the hard
part of the input problem.

The pipeline runs in four stages. Audio segmentation and signal processing.
Transcription with Whisper, domain-adapted for maritime VHF — narrow band, high
noise, heavy accent variation, specialist vocabulary. Speaker diarisation by
audio-embedding clustering. And then SMCP content matching, which gives a broad
intent label.

What the pipeline does not produce is a judgement about compliance. It stops at
intent.

And that is the question an instructor actually asks: did this transmission
comply with the SMCP, in what specific respect did it fail, and with what
operational consequence?

So we build on open-source Whisper ASR. The gap this thesis occupies is what
comes after transcription.

I want to frame that as building on the investment, not as a shortfall. The
pipeline does exactly what it was designed to do. Knowing that a transmission was
a question is not the same as knowing whether it was a compliant question.

IF ASKED — "Why not just fine-tune the ASR further?"
Because the gap is not transcription accuracy. Even a perfect transcript does not
tell you whether the message marker was present, or whether the numerals were
spoken digit by digit.""",

4: """[1:00 · running 3:00]

To measure compliance, you need a definition of it. We use the WP4.4 Maritime
Communication Risk Matrix — thirty-six risk aspects across seven themes.

Message Structure has four. Message Markers has seven, and those are the
error-prone ones: QUESTION, ANSWER, INSTRUCTION, ADVICE, INFORMATION, REQUEST and
WARNING. Sentence Structure has four. Unrecommended Practices has seven. Prowords
and Preventing Ambiguity has eight. Communication Codes has two. And
Communication Style has four. Thirty-six in total.

Eighteen of those thirty-six have automatic detection today. I will come back to
which ones, and why the others do not, later in the talk.

Two properties of this matrix matter for the method.

The first is that the aspects are independent. No aspect is a precondition for
another — whether you omitted a marker says nothing about whether you spoke
numerals digit by digit.

The second is that they are heterogeneous. Some are decidable from surface form;
others require meaning. "Won't" instead of "will not" is a pattern match. Whether
a transmission was ambiguous is not.

Together, those two properties are why a linear scanner applying one technique is
the wrong shape — and why the architecture on the next slides is a graph.

IF ASKED — "Theme one says five, but you show four."
Correct, and well spotted. The header in the source document claims five and then
enumerates four. It is an unresolved gap in the framework, not a transcription
error on our side, and we reproduce it faithfully. The working total is
thirty-six.""",

5: """[1:00 · running 4:00]

The thesis is article-based: two papers, one shared architecture.

Article One answers a feasibility question. Can a hybrid graph evaluate all
thirty-six variables in parallel, from authentic VHF transcriptions, and produce
structured, risk-categorised output within a latency envelope that is compatible
with VTS work? That is validated by coverage, latency benchmarks, structured
output conformance, and determinism.

Article Two is about risk and operational validity. What IALA V-103 risk levels
attach to the non-compliance patterns we detect, and how do instructors and VTS
officers evaluate the dashboard's validity and usability? That is validated by
the System Usability Scale, thematic analysis, and expert agreement on
escalation.

And here is what we deliberately do not claim. We do not claim precision, recall
or F1 against a human-annotated corpus. No reference set annotated at
thirty-six-variable granularity exists. So accuracy is assessed as operational
validity, by domain experts.

Feasibility is what we claim. Accuracy is left to expert judgement — and we say
so.

IF ASKED — "Why no precision and recall?"
Three reasons. First, no corpus annotated at the granularity of all thirty-six
variables exists, and building one properly — multiple trained coders,
inter-rater reliability, adjudication across thirty-six categories — is a
research programme in itself. Second, criterion validity against such a corpus
establishes agreement with those coders, which is only as strong as their own
construct validity, and this taxonomy has documented internal ambiguity. Third,
for a decision-support instrument, the operative question is whether
practitioners judge the flagged gaps to be the gaps that matter. That is
operational validity, and in a design-based research frame, expert evaluation of
a designed artefact is an established approach rather than a fallback.

IF ASKED — "So you have no accuracy numbers at all?"
We have engineering regression figures from development, measured on a
2,238-turn annotated corpus. They may appear in an appendix as evidence of
implementation soundness. They are not the basis of any claim in either paper.""",

6: """[1:30 · running 5:30 — the longest slide, take it slowly]

This is the architecture. Nine node types, and the only idea you really need to
take away is what happens in the middle.

Reading the top row from left to right: three input paths converge on an Input
Router. A Signal Quality Gate routes degraded audio to a lexical-only path, so
the semantic checks never score noise.

And then — this is the point — control fans out to thirty-six independent worker
nodes running concurrently, and fans back in through a deterministic reducer.

Two details worth naming. The blue nodes are regex and lexical lookup. The purple
nodes are sentence-embedding similarity against a curated SMCP phrase library.
Which variable gets which method lives in a configuration file, not in the code —
so it is a reviewable research artefact, and a reader of Article One can see at a
glance what we treated as lexical and what we treated as semantic.

Then the red box: the Conditional Risk Router. It is the only edge in the graph
that can stop execution early.

Parallel fan-out bounds latency. One edge can stop execution early.

IF ANYONE HEARS "GRAPH" AND THINKS GRAPH NEURAL NETWORKS —
This is graph orchestration, in the dataflow sense. Nothing here learns a graph.
The lineage is bulk-synchronous parallel and map-reduce, not representation
learning.

IF ASKED — "Why does parallelism matter? Is it not just faster?"
Sequential evaluation costs the sum of all thirty-six checks; parallel costs the
slowest one. A VTS operator works to a decision horizon measured in seconds. A
verdict that arrives after the manoeuvre it should have informed has no
decision-support value, whatever its content.

IF ASKED — "What speed-up do you actually get?"
The clean thirty-six-fold figure holds only for a homogeneous regex workload. On
the realistic hybrid mix, with the embedding nodes sharing one batched encoder
pass, the projection is closer to threefold, because that batch becomes the
slowest node. We will report the measured figure, not the idealised one.""",

7: """[1:00 · running 6:30 — this is your Q&A slide]

Here is the design argument I would most like to defend.

On the left is the conventional treatment: reduce everything to a composite
compliance index. Thirty-five of thirty-six variables passed, so it reads
ninety-seven per cent. It looks fine. The one that failed was the Mayday prefix.

On the right is what the graph does instead. The routing edge fires before
aggregation runs, so no composite score is ever computed. The session surfaces as
an alert, with the triggering variable, the verbatim utterance, the timestamp and
the speaker.

A weighted mean cannot escalate. A conditional edge can.

The argument in one breath: a composite index is a weighted mean; a weighted mean
is order-preserving, so it dilutes. But the risk model treats safety-critical
failure as a discontinuity, not a gradient — as any clarity term approaches zero,
collision probability diverges. No mean of bounded inputs can represent a
discontinuity. So escalation has to be control flow, not arithmetic, and not
interface emphasis.

IF ASKED — "Could you not just weight the critical variables more heavily?"
No, and this is the crux. Re-weighting shifts where the dilution happens; it does
not remove it. Any monotone aggregation of bounded inputs stays bounded. The
mismatch is structural, not parametric.

IF ASKED — "Is this not just an alert threshold?"
A threshold is evaluated after the score exists. This is evaluated before, and it
changes which path through the system the session takes. The consequence is
testable: the routing predicate is a pure function of the detection set, so we
can validate escalation logic independently of detection accuracy.""",

8: """[0:30 · running 7:00]

Now the system itself. First, how you get in.

Authentication is Supabase Auth, in the EU region. Accounts are provisioned by an
instructor; self-signup is disabled for the pilot. There are two roles —
instructor and cadet.

Operator identifiers are one-way hashed before storage. No raw name or callsign
is ever persisted. Consent is recorded per session, under GDPR Article 6(1)(a).

Processing seafarer voice data is personal-data processing, and the architecture
treats that as a first-class requirement rather than something to be retrofitted.

IF ASKED — "Where does the data physically sit?"
EU-region Postgres, under institutional control — not a third-country free tier.
That is a deliberate choice and it is defensible in the thesis.""",

9: """[0:40 · running 7:40 — cut this slide first if running long]

Three ways in, one analysis layer.

Typed entry, transcript upload and audio all converge on the same session object,
so every downstream view is input-agnostic.

Typed, CSV, Word and text all run today against the real engine. The audio path
puts Whisper transcription in front of that same graph — specified and
demonstrated, but not yet wired end to end.

This is the real detection engine, not a mock. And it is scope-frozen on purpose:
the MVP is deliberately limited to five of the thirty-six variables. The purpose
was to prove the whole path end to end — authentication, consent, ingest, real
detection, persistence, recommendations — before widening the taxonomy. Coverage
was never the point of this build.""",

10: """[1:00 · running 8:40]

This is a real run, on a deliberately bad transcript.

Seven utterances between a vessel and Station VTS. Nine deviations in MVP scope:
six critical, one high, two advisory.

And notice there are two numbers here, not one. Sixty-nine per cent of the
individual rule-checks passed — twenty of twenty-nine. But only one of the seven
turns was completely clean. Those measure different things, and we show both
deliberately: the graded figure is the one that moves as an operator improves,
and the strict one is the one that says how far there is still to go.

The critical ones are all V1.1 — the message does not open with proper vessel or
station identification. The SMCP form is "THIS IS", followed by the vessel name;
or MAYDAY, PAN PAN or SÉCURITÉ in distress traffic.

Each bar carries that rule's measured F1 on our 2,238-turn annotated corpus. V1.1
sits at 0.995. Contractions at 0.972. The QUESTION marker at 0.791.

And two of them are weak — twenty-two point six, and twenty-six point four per
cent. They are displayed, not hidden. The interface does not flatter the engine.

Honest instrumentation is a design position, not a limitation.

IF ASKED — "Why does V1.1 fire six times out of seven?"
Because the engine is per-turn today, so it wants identification on every turn,
and that over-flags. Exchange-level analysis is the fix, and it is on the
roadmap. It is worth doing because one structural change unlocks roughly six
canonical variables at once — the opening-turn context for V1.1, Over and Out,
the read-back pairs, and completeness of communication — rather than one variable
per additional regex.

WORKED EXAMPLE, if useful —
"Vessel Horizon, do you copy?" fires two rules. V1.1, because it opens without
identifying the calling station; and V2.1, because it is a question with no
QUESTION marker. The compliant form is: "Vessel Horizon, THIS IS Maya VTS.
QUESTION — do you read me? Over." """,

11: """[0:50 · running 9:30]

A score tells an instructor that a cadet did badly. This tells them what to do
about it.

The timeline places every deviation against speaker and turn order, so you can
see where in the exchange the communication broke down.

Colour follows the risk tier, not the variable — so a glance tells you severity
before detail.

Each row names the variable and the tier.

And this is the column that matters: the SMCP phrase that should have been used,
sitting beside the operator's actual words.

Which turn, which rule, and what it should have said. That is teaching, not
scoring. Traceability is what turns a score into feedback an instructor can act
on.

IF ASKED — "Can an instructor override a flag?"
Not in the MVP. False-positive and false-negative marking is designed and scoped
for the expert validation interface in Article Two, and those judgements are
exactly what the operational validity study collects.""",

12: """[0:40 · running 10:10 — cut second if running short]

Findings become a training plan, and the session becomes a record.

The top three deviations by risk tier. Each carries the deviation itself, the
correct SMCP template with its IMO reference, and the Learning Module section
that teaches it.

Sessions persist in EU Postgres, scoped to the account by row-level security.
That persistence is what makes longitudinal work possible at all — pre- and
post-training comparison, cohort gap analysis, per-operator trend.

Today it ranks by risk. Next it will traverse a prerequisite graph — foundations
first.

The reason that matters: ranking by severity alone sends a trainee to the most
consequential gap rather than the most tractable one. SMCP competence is
cumulative. A cadet who cannot identify their own vessel should not be coached on
advanced intention signalling first.""",

13: """[1:00 · running 11:10]

Let me be precise about what this does and does not establish.

Demonstrated. The full path runs end to end — authentication, consent, ingest,
real detection, persistence, recommendations. Variable-level assessment from
authentic transcriptions, not intent classification. Every detection carries a
risk tier — critical, high or advisory. Sessions persist, so longitudinal
analytics become possible. And detection confidence is reported transparently,
weak rules included.

Not yet, and I will say it plainly. Eighteen of the thirty-six aspects have a
rule today; the demo runs the five in frozen MVP scope.

Of the eighteen with no rule: eight need input the engine does not yet take — six
need exchange-level context, and two need audio. Four need genuine semantic
understanding; that is the planned embedding layer, not a regex. And six are
lexical and simply unwritten — no technical blocker at all, nobody has written
them yet.

One more limitation worth naming: the IALA domain shown against each finding is
a fixed label written into the rule, not something read from the exchange. So it
tells you which rule fired, not what operational situation the vessel was in.
Reading domain from the exchange itself is design work still ahead.

Detection is also still sequential — the graph refactor is specified, not built.
And there is no expert validation study yet; that is Article Two.

The MVP's purpose was never coverage. It was to prove the path is real before
widening the taxonomy — and it is.

IF ASKED — "So how much of this is actually built?"
The path is real and running. Eighteen of thirty-six aspects have a rule, and the
demo runs five of them by choice. None of the remaining eighteen are blocked on
research. What is specified but not yet built is the graph refactor, and that is
the October work.""",

14: """[0:50 · running 12:00]

Here is why the remaining variables are additive, rather than another set of
problems.

Five variables are wired into the demo. Eleven rules are implemented in the
engine, touching eighteen of the thirty-six aspects.

Increment one is the graph engine: thirty-six nodes with the hybrid map.
Increment two is the router, the remediation DAG, the dashboard, and expert
validation.

The timeline. Graph engine in October. Feasibility evaluation and Article One,
November to December. Dashboard and expert validation, January to February.
Article Two in March.

The architectural point is this. Once each variable is an independent node,
adding one is registering a file. There is no edit to a shared evaluator, and no
regression risk to the rules already measured. That is the whole reason the
refactor comes before the expansion rather than after it.

And this is what I would like to ask of this room. Anonymised recordings for
pilot testing. Two instructors willing to give informal usability feedback. And
an expert panel — instructors and serving VTS officers — for the Article Two
validation.

My email is on the slide.

IF TIME IS SHORT — drop the timeline and say: engine work in October, Article One
by December, validation in the new year.""",

15: """[0:20 · running 12:20]

None of this is a solo effort.

The DigiMar consortium is ten institutions across six countries — universities,
maritime administrations, and traffic authorities.

The project is co-funded by the European Union.

Thank you to the consortium, and to the funder.

IF A PARTNER REPRESENTATIVE IS IN THE ROOM — acknowledge them by name here. It is
worth more than reading the logo wall.""",

16: """[close]

Thank you. I am happy to take questions.

IF NOBODY STARTS — offer this:
"The question I expected was why we do not simply weight the critical variables
more heavily. I am glad to go into that if it is useful."

IF ASKED — "Why Whisper?"
Three reasons, in order. Open weights under an MIT licence, so there is no vendor
lock-in and no per-minute API cost as the corpus grows. It was trained on roughly
six hundred and eighty thousand hours of multilingual audio, so it degrades
gracefully on the noise, accent variation and code-switching that characterise
VHF, rather than failing sharply. And it is self-hostable — the audio never
leaves EU infrastructure, which is what makes the GDPR position defensible rather
than aspirational.

IF ASKED — "How do you know the detection is correct?"
We do not claim criterion-related accuracy. We claim full variable coverage
within a measured latency envelope, with well-formed, reproducible output, and we
establish operational validity by expert judgement. That delimitation is stated
in the proposal, not buried. And the compliance graph is evaluated on fixed
transcripts, so ASR error is not folded into that measurement — the two layers
are assessed separately, which is the point of keeping them separable.

IF ASKED — "Why not use an LLM for all of it?"
A fine-tuned LLM verification layer is designated future work, and the
architecture anticipates it — it would register as a Semantic Arbiter node behind
a conditional edge, as a second opinion on low-confidence semantic detections.
Scoping it out keeps the thesis deliverable, and keeps the deterministic checks
inspectable.

IF ASKED — "Could this run live in a VTS centre?"
Not yet, and I would not claim it. The latency argument is what makes it
plausible; the measurement comes with Article One. Today it is a training
instrument.

My email: franklin.nyairo@novia.fi""",
}
