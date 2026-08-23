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
                authentic transcriptions rather than intent classification. Risk
                tiering anchored to IALA V-103. Sessions persist. Detection
                confidence reported transparently, weak rules included.
▸ Not yet       Five of thirty-six variables in the frozen MVP scope, eleven
                rules in the engine. Detection is still sequential — the graph
                refactor is specified, not built. Per-turn analysis over-flags
                identification. The audio path is routed but not wired. And
                there is no expert validation study yet; that is Article II.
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
# Prompts, not prose. Each entry gives the timing, the build order, the points
# to make, the numbers worth having to hand, and the question the slide invites.
# Nothing here is meant to be read aloud. The click count is rewritten from the
# built deck by add_animation.py, so it never drifts.
# ═══════════════════════════════════════════════════════════════════════════

DECK_NOTES = {

1: """0:30  ·  running 0:30  ·  self-assembling

• Name yourself, role, faculty — project leader, Technology and Seafaring, Novia
• One framing line: this is a working system, not a plan. They will see it run.
• Signpost: problem → method → live walkthrough → what's next. ~12 min, then questions.

DigiMar + EU lockup is top right. If the funder is in the room, acknowledge now
rather than saving it for the closing slide.""",

2: """0:45  ·  running 1:15  ·  6 clicks
Build: 90% → 2001 → Manual → drift row → monitoring row → key point

• The asymmetry is the whole point — evidence of drift is decades old, measurement is what's missing
• 90% of world trade by volume moves by sea (UNCTAD 2023); VHF coordinates it in congested water
• SMCP = IMO Res. A.918(22), 2001. STCW makes competence a certification requirement — regulated register, not house style
• Compliance still assessed by an instructor listening, or VDR audio pulled after an incident
• Drift is well documented: omitted markers, non-standard construction, missing ID, "roger that" for a proword
• Observation doesn't scale — no comparison across operators, no per-variable evidence

⚠ Do not use the "80% of accidents are communication-related" figure. Widely repeated,
  untraceable to a primary IMO source. The documented pattern is enough.

Expect: "isn't it 80%?" → say you deliberately avoid it, and why

Refs: UNCTAD 2023 · A.918(22) · Farjami 2024 · Nursyam et al. 2025 · Schriever 2009 · Berg 2013""",

3: """0:45  ·  running 2:00  ·  6 clicks
Build: 4 pipeline stages left→right → red "Compliance?" box → the question → key point

• Frame as building on DigiMar, not as a shortfall — the pipeline does what it was designed to do
• ASR stages: segmentation → Whisper (domain-adapted) → diarisation → SMCP intent match
• Why Whisper: MIT-licensed and self-hostable (no vendor lock-in, no per-minute API cost),
  trained on ~680k h of multilingual audio so it degrades gracefully on noise, accent and
  code-switching — exactly VHF conditions — and runs on-premise, keeping seafarer audio in-EU
• Knowing a transmission was a question ≠ knowing whether it was a compliant question
• The red box is the gap this thesis occupies

Expect: "why not fine-tune the ASR further?" → the gap isn't transcription accuracy.
  A perfect transcript still won't tell you if the marker was present or numerals
  were spoken digit by digit.

Refs: Jatta 2024 · Nakilcioglu, Reimann & John 2023 · Novia ARPA/DigiMar""",

4: """1:00  ·  running 3:00  ·  8 clicks
Build: theme cards in pairs → TOTAL → two properties → explanation card → key point

• Don't read the table. Point at it, give the total, spend the time on the two properties.
• 36 risk aspects, 7 themes. Counts: 4 / 7 / 4 / 7 / 8 / 2 / 4
• The 7 message markers are the error-prone ones: QUESTION, ANSWER, INSTRUCTION,
  ADVICE, INFORMATION, REQUEST, WARNING
• Independent — no aspect is a precondition for another
• Heterogeneous — "won't" vs "will not" is pattern matching; ambiguity is not

These two words justify the entire architecture on the next slides. Land them.

Expect: "Theme 1 says five, you show four." → correct, and well spotted. The source
  header claims 5 and lists 4. Unresolved gap in the framework, not our error.
  Working total is 36.

Ref: WP4.4 Activity Guidelines, Annex 7.1""",

5: """1:00  ·  running 4:00  ·  5 clicks
Build: Article I card → Article II card → red "not claimed" box → key point

• Article-based thesis: two papers, one shared architecture
• RQ1 = feasibility. Coverage, latency, structured output, determinism.
• RQ2 = risk stratification + operational validity. SUS + thematic analysis.
• SAY THE RED BOX ALOUD — don't let the room read it silently

This is where an academic audience decides whether to trust you. Volunteering the
limitation is what earns it.

Expect: "why no precision and recall?" → three reasons:
  1. No corpus annotated at 36-variable granularity exists; building one properly
     (multiple coders, IRR, adjudication) is a research programme in itself
  2. Criterion validity = agreement with those coders, only as strong as their own
     construct validity — and this taxonomy has documented internal ambiguity
  3. For decision support the operative question is whether practitioners judge the
     flagged gaps to be the gaps that matter — that's operational validity, and in a
     DBR frame expert evaluation is established, not a fallback

Expect: "so no accuracy numbers at all?" → engineering regression figures exist on a
  2,238-turn corpus; may appear in an appendix as implementation evidence, not as a claim

Refs: IALA V-103 (2017) · Munim et al. 2025 · Karimi et al. 2024""",

6: """1:30  ·  running 5:30  ·  3 clicks  ·  longest slide, take it slowly
Build: diagram → key point

• Walk the top row left→right, then say "and here it fans out" — that's the whole idea
• 3 input paths → Input Router → Signal Quality Gate (degraded audio → lexical-only path,
  so semantic checks never score noise)
• Fan-out to 36 concurrent worker nodes → deterministic reducer → fan-in
• Blue = regex/lexical. Purple = sentence-embedding similarity vs a curated SMCP phrase library.
• Which variable gets which method lives in CONFIG, not code — reviewable research artefact
• Red box = the only edge that can stop execution early

⚠ Terminology guard: if anyone hears "graph" and thinks graph neural networks, correct it
  immediately. This is orchestration in the dataflow sense. Nothing learns a graph.

Expect: "why does parallelism matter?" → sequential costs the sum of 36 checks, parallel
  costs the slowest one. VTS decision horizon is seconds. A verdict arriving after the
  manoeuvre has no decision-support value.

Expect: "what speed-up do you get?" → be honest. The clean 36× figure only holds for a
  homogeneous regex workload. On the real hybrid mix, with embedding nodes sharing one
  batched encoder pass, it's closer to 3× — that batch becomes the slowest node. We report
  measured, not idealised.

Refs: Valiant 1990 · Malewicz et al. 2010 · Dean & Ghemawat 2008 · Reimers & Gurevych 2019""",

7: """1:00  ·  running 6:30  ·  3 clicks  ·  THIS IS YOUR Q&A SLIDE
Build: diagram → key point

• Left: the conventional treatment. 35 of 36 passed → reads 97%. Looks fine.
  The one that failed was the Mayday prefix.
• Right: routing edge fires BEFORE aggregation. No composite score is ever computed.
  Surfaces as an alert with variable, verbatim utterance, timestamp, speaker.

The argument in one breath: a composite index is a weighted mean; a weighted mean is
order-preserving, so it dilutes. The risk model treats safety-critical failure as a
discontinuity — as clarity → 0, collision probability diverges. No mean of bounded
inputs can represent a discontinuity. So escalation has to be control flow.

Expect: "just weight the critical variables more heavily?" → no, and this is the crux.
  Re-weighting shifts where dilution happens, doesn't remove it. Any monotone aggregation
  of bounded inputs stays bounded. The mismatch is structural, not parametric.

Expect: "isn't this just an alert threshold?" → a threshold is evaluated after the score
  exists. This is evaluated before, and changes which path the session takes. Testable
  consequence: the routing predicate is a pure function of the detection set, so escalation
  logic is validated independently of detection accuracy.""",

8: """0:30  ·  running 7:00  ·  4 clicks  ·  move briskly
Build: login → consent → key point

• Supabase Auth, EU region. Instructor-provisioned accounts, self-signup disabled for the pilot.
  Two roles: instructor / cadet.
• Operator IDs one-way hashed before storage — no raw name or callsign ever persisted
• Consent recorded per session under GDPR Art. 6(1)(a)

Why this slide exists: maritime audiences raise data protection almost immediately when you
mention recording seafarers. Answering before the question is worth more than answering after.

Expect: "where does the data sit?" → EU-region Postgres under institutional control, not a
  third-country free tier. Deliberate, and defensible in the thesis.

Refs: GDPR Arts. 5 and 6(1)(a) · IACS UR E26""",

9: """0:40  ·  running 7:40  ·  4 clicks  ·  CUT THIS FIRST if running long
Build: home → analyse → key point

• Typed entry, transcript upload and audio converge on the same session object — every
  downstream view is input-agnostic
• Typed, CSV, Word and text run today against the real engine. Audio adds Whisper
  transcription ahead of the same graph — specified, not yet wired end to end.
• If asked "why Whisper?": open weights + MIT licence, self-hostable so audio never leaves
  the EU, and robust to the noise/accent/code-switching that characterises VHF
• Say clearly: real detection engine, not a mock
• MVP deliberately limited to 5 of 36 variables — prove the whole path end to end
  (auth, consent, ingest, detection, persistence, recommendations) before widening

If cutting, fold the input-router point into slide 10.""",

10: """1:00  ·  running 8:40  ·  7 clicks
Build: screen → 11 deviations → confidence → weak rules → tagline → key point

• Real run on a deliberately bad transcript. 7 utterances, 14.3% compliance,
  11 deviations: 6 critical / 3 high / 2 advisory
• All six criticals are V1.1 — message doesn't open with proper vessel/station ID.
  SMCP form: "THIS IS [vessel name]", or MAYDAY / PAN PAN / SÉCURITÉ in distress traffic
• Each bar shows that rule's measured F1 on the 2,238-turn corpus:
  V1.1 0.995 · contractions 0.972 · QUESTION marker 0.791
• Two rules are weak — 22.6% and 26.4%. Displayed, not hidden.

⚠ EXPECT: "why does V1.1 fire six times out of seven?" → the engine is per-turn today, so
  it wants ID on every turn. That over-flags. Exchange-level analysis is the fix and it's on
  the roadmap — one structural change unlocks ~6 canonical variables (V1.1 opening-turn
  context, Over/Out, read-back pairs, completeness) rather than one per added regex.
  Volunteer this; it's a strong answer.

Worked example if useful: "Vessel Horizon, do you copy?" fires V1.1 (no identification) and
  V2.1 (question, no QUESTION marker). Compliant form: "Vessel Horizon, THIS IS Maya VTS.
  QUESTION — do you read me? Over."
""",

11: """0:50  ·  running 9:30  ·  7 clicks
Build: screen → where → which → what → key point

• A score says a cadet did badly. This says what to do about it.
• Timeline places each deviation against speaker and turn order — where the exchange broke
• Colour follows risk tier, not variable — severity before detail
• The column that matters: the SMCP phrase that should have been used, beside the actual words

This is the instructor slide. If MET teachers are in the room, slow down here — traceability
is what converts an assessment artefact into a teaching artefact.

Expect: "can an instructor override a flag?" → not in the MVP. False-positive/negative marking
  is scoped for the Article II expert validation interface, and those judgements are exactly
  what the operational validity study collects.

Refs: A.918(22) phrase templates · Camossi et al. 2023 (NATO STO-TR-IST-141)""",

12: """0:40  ·  running 10:10  ·  4 clicks  ·  CUT SECOND if running long
Build: recommendations → history → key point

• Top three by risk tier. Each carries the deviation, the correct SMCP template with its IMO
  reference, and the Learning Module section that teaches it.
• Sessions persist in EU Postgres, row-level security scopes them to the account
• Persistence is what makes longitudinal work possible — pre/post training, cohort gaps,
  per-operator trend

Forward-looking point: ranking by severity alone sends a trainee to the most consequential gap
rather than the most tractable one. SMCP competence is cumulative — a cadet who can't identify
their own vessel shouldn't be coached on advanced intention signalling first. Full build walks
a prerequisite DAG and overrides when a foundation is also failing.

If cutting: mention persistence, skip the walkthrough.""",

13: """1:00  ·  running 11:10  ·  5 clicks
Build: DEMONSTRATED column → NOT YET column → verdict → key point

Demonstrated:
• Full path end to end — auth, consent, ingest, real detection, persistence, recommendations
• Variable-level assessment from authentic transcriptions, not intent classification
• Risk tiering anchored to IALA V-103 · sessions persist · confidence reported transparently

Not yet:
• 5 of 36 variables in frozen scope; 11 rules in the engine
• Detection still sequential — graph refactor specified, not built
• Per-turn analysis over-flags identification
• Audio path routed but not wired · no expert validation study yet (that's Article II)

⚠ DO NOT RUSH THE RIGHT COLUMN. Reading limitations at the same pace as achievements is what
  makes the achievements credible.

Expect: "how much is actually built?" → the path is real and running; coverage is 5 of 36 by
  choice. The graph refactor is specified but not built — that's the October work.""",

14: """0:50  ·  running 12:00  ·  8 clicks
Build: MVP/Engine → Increment 1/2 → coverage bar → timeline → asks → key point

• Why the remaining 25 are additive, not 25 more problems: once each variable is an
  independent node, adding one is registering a file. No edit to a shared evaluator, no
  regression risk to rules already measured. That's why the refactor comes before the expansion.
• Where we are: 5 wired into the demo, 11 rules in the engine touching 18 of 36 aspects
• Timeline: graph engine Oct · feasibility eval + Article I Nov–Dec · dashboard + expert
  validation Jan–Feb · Article II Mar

THE ASKS — name partners directly if you know who can help:
• Anonymised simulator recordings for pilot testing
• Two instructors for informal usability feedback
• An expert panel (instructors + serving VTS officers) for Article II validation

If short on time: drop the timeline column, say "engine in October, Article I by December,
validation in the new year".""",

15: """0:20  ·  running 12:20  ·  7 clicks
Build: partner logos row 1 → row 2 → EU disclaimer → key point

• Ten institutions, six countries — universities, maritime administrations, traffic authorities
• Co-funded by the European Union, standard funding statement shown

Keep to 20 seconds. If a partner representative is in the room, acknowledge them by name —
worth more than reading the logo wall.""",

16: """close  ·  self-assembling

• "Thank you. Happy to take questions." Then stop talking and let the silence work.
• If nobody starts, bait with the composite-score argument from slide 7

THE THREE MOST LIKELY QUESTIONS:

1. "How do you know the detection is correct?"
   → We don't claim criterion-related accuracy. We claim full variable coverage within a
     measured latency envelope, well-formed reproducible output, and operational validity
     established by expert judgement. The delimitation is stated in the proposal, not buried.

2. "Why not use an LLM for all of it?"
   → A fine-tuned LLM verification layer is designated future work and the architecture
     anticipates it — a Semantic Arbiter node behind a conditional edge, second opinion on
     low-confidence semantic detections. Scoping it out keeps the thesis deliverable and the
     deterministic checks inspectable.

3. "Could this run live in a VTS centre?"
   → Not yet, and I wouldn't claim it. The latency argument makes it plausible; the
     measurement comes with Article I. Today it's a training instrument.

franklin.nyairo@novia.fi""",
}
