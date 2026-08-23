# Graph Engineering — Revised Text Segments (2026-08-18)

Surgical insertions/replacements for three project documents. Each segment is marked with its
source document, the exact insertion point, and whether it is an INSERT or a REPLACE.

---

# DOCUMENT 1 — Thesis Proposal
`research/Designing an Interactive SMCP Compliance Dashboard for Maritime VHF Communication Analysisv2.docx`

## 1A. Section 5.2 — INSERT after the "Logical Consistency and Uniqueness" filter paragraph, immediately before the "5.3 Phase 3" heading

**Graph-Based Orchestration.**

The twenty-six verification filters described above — and the thirty-six WP4.4 risk variables they
operationalise in the implemented system — are presented here as an enumerated list. That
enumeration is an artefact of exposition, not a property of the phenomenon being measured. The
canonical WP4.4 Maritime Communication Risk Matrix asserts no precedence relation among its risk
aspects: whether a transmission omits a message marker is logically independent of whether numerals
were spoken digit-by-digit, which is in turn independent of whether the vessel identifier matches
the AIS registry. Implementing such a set as a linear sequence of function calls therefore imposes
an ordering that the underlying construct does not contain, and in doing so introduces three
defects: hidden coupling between checks that share mutable intermediate state, an inability to
ablate any single variable without disturbing the others, and a wall-clock latency equal to the sum
of all thirty-six evaluations. This study consequently adopts **graph engineering** — stateful,
node-based orchestration, realised through a directed computational graph (LangGraph) — as the
execution model of the verification pipeline, in place of the linear script that characterises the
current prototype.

Under this model the pipeline is expressed as a graph *G* = (*V*, *E*) over a single typed **State**
object. The State carries the transcript, its segmented utterances, the accumulating detection set,
and the derived scores. An ingestion node normalises and segments the transcript and writes it to
State. Control then **fans out** to thirty-six independent worker nodes, one per WP4.4 risk
variable. Each worker node is a pure function of the State: it reads the utterance set, applies its
own detection logic — regular-expression, structural, or embedding-based — and returns a *partial*
State update consisting only of the detections it is responsible for. Concurrent updates are
reconciled by an explicit append-and-sort reducer on the detection channel, so that the merged
result is deterministic and independent of node completion order. Control then **fans in** to a
scoring node. The pattern is a map-reduce over a shared state, and corresponds formally to a single
superstep in the bulk-synchronous-parallel model of graph computation (Malewicz et al., 2010) from
which the orchestration framework derives.

The argument for this architecture is not one of engineering convenience but of methodological
necessity, and rests on four claims.

*First, temporal admissibility.* Under sequential evaluation the latency of a verification pass is
T_seq = Σᵢ tᵢ over all thirty-six variables; under graph parallelism it is
T_graph ≈ max(tᵢ) + ε, where ε is scheduling overhead. Because a substantial minority of the
variables require transformer inference rather than pattern matching, the two quantities differ by
close to an order of magnitude. Vessel Traffic Services operate on an intervention horizon measured
in seconds; a compliance verdict that arrives after the manoeuvre it should have informed has no
decision-support value, whatever its accuracy. Parallel evaluation is therefore a precondition of
the operational claim this dashboard makes, not an optimisation applied to it.

*Second, epistemic fidelity.* Representing thirty-six mutually independent hypotheses about a single
utterance as thirty-six concurrently-executing nodes makes the independence assumption explicit,
inspectable, and — critically — falsifiable. Where a genuine dependency does exist (for example,
where an exchange-level completeness check must consume the outputs of the turn-level marker
checks), it is declared as an edge rather than concealed in call order. The graph thus becomes a
machine-readable statement of the analytical model, and the topology itself is available as evidence
in the thesis.

*Third, measurability.* Because each variable is an independently invocable callable with a declared
State contract, per-variable precision, recall, and F1 can be computed by exercising a single node
against an annotated fixture, with no other node loaded. Per-variable accuracy — the substantive
deliverable of Article I — becomes a structural property of the architecture rather than an
instrument bolted on beside it.

*Fourth, auditability and extensibility.* State is checkpointed at each superstep, yielding a
replayable provenance record of which node produced which detection from which utterance. This
supports both the reproducibility requirements of the research design and the explainability
expectations that attach to automated processing of seafarer voice data under the GDPR framework
discussed in Section 6. Extension from the current eleven implemented rules to the full
thirty-six-variable matrix — and beyond it, to any future revision of the WP4.4 taxonomy — is then
the registration of an additional node rather than the modification of a monolithic evaluator.

---

## 1B. Section 5.3 — REPLACE the closing sentence of the composite-index paragraph

**Replace:**

> Safety-critical omissions automatically trigger a "Critical" risk rating, overriding composite averages.

**With:**

**The Critical Risk Conditional Router.** The Composite SMCP Compliance Index is a monotone
aggregation — a weighted mean over the five master metrics and, beneath them, over the thirty-six
variable-level detections. Monotone aggregations are order-preserving and therefore
dilution-prone: a single catastrophic omission, averaged against thirty-five satisfied variables,
resolves to a marginal decrement in a composite score. This is not a tuning problem to be corrected
by re-weighting; it is a structural mismatch between the aggregation function and the risk model.
The relationship posited above, P_coll ∝ 1 / ∫(M_m + P_s + S_smcp)dt, is *inversely* proportional to
the integral of the clarity terms, so that as any safety-critical term approaches zero the collision
probability diverges. The model asserts a discontinuity — a pole — and no weighted mean of bounded
inputs can represent a pole.

The graph architecture introduced in Section 5.2 permits this discontinuity to be expressed
directly, as control flow rather than as arithmetic. Immediately following the fan-in of the worker
nodes, and *before* the scoring node executes, the graph evaluates a **conditional edge** — the
Critical Risk Conditional Router. The router is a guard predicate over the merged detection set in
State. Where any detection belongs to the safety-critical class — omission or corruption of the
Mayday prefix in distress traffic, failure of a collision-relevant variable, or an unacknowledged
manoeuvring instruction — the router returns the `critical` branch, and control is routed directly
to a terminal **alert state**, bypassing composite aggregation entirely. The alert state emits the
triggering variable identifier, the verbatim utterance, its timestamp and speaker, and the risk
tier; the composite index is either withheld or rendered strictly subordinate to the alert, so that
no averaged figure can be mistaken for a summary of a situation the system has already classified as
critical. Where no such detection is present, the router returns the `standard` branch and control
proceeds to normal aggregation, with High-tier detections carried forward as priority flags on the
aggregated result and Advisory-tier detections aggregated without escalation.

Three properties of this construction are worth stating explicitly. It is **deterministic**: the
predicate is a pure function of State and returns the same branch for the same detection set. It is
**independently testable**: the router can be exercised against synthetic detection sets without
invoking either the detection nodes or the scoring model, so the escalation logic is verifiable
separately from the accuracy of the evidence that feeds it. And it is **auditable**: the branch taken
is recorded in the checkpointed State, so every escalation — and, equally important, every
non-escalation — carries a traceable justification. The router therefore operationalises the
overriding principle stated in the risk model as an executable, inspectable graph edge, rather than
as a post-hoc correction applied to an already-computed average.

---

# DOCUMENT 2 — Action Plan
`SMCP_Dashboard_ActionPlan_and_FunctionMap.md`

## 2A. Phase 2 — INSERT as the first sub-task in Phase 2, before existing item 5

> Adjust the Phase 2 effort estimate from ~10–15 days to ~13–19 days to absorb this refactor.

### 2a. Refactor Detection to Parallel Graph Nodes (~3–4 d) — **do this before items 5–7**

This is a prerequisite, not a parallel workstream. Expanding from 11 to 36 rules inside the current
linear evaluator would multiply the cost of the refactor by roughly three, and would produce an
evaluator whose per-variable accuracy cannot be measured in isolation — which is precisely what
Article I requires.

**What changes.** `smcp_analysis/checker.py` is decomposed into **36 independent callables**, one per
canonical WP4.4 risk variable, each in its own module under `smcp_analysis/nodes/`. Every node has
the identical signature and contract:

```python
def v_1_1(state: SessionState) -> dict:
    """Reads state.utterances; returns a partial state update. Nothing else."""
    return {"detections": [...]}   # merged by reducer, never assigned wholesale
```

The rules of the contract are:

- A node **reads** from State and **writes back** a partial update. It never mutates State in place,
  never writes to a channel it does not own, and never imports another node.
- No shared mutable module-level globals. Compiled patterns are module constants; anything
  stateful lives in State.
- A node that finds nothing returns an empty update. Absence of detection is not an error condition.

**Supporting scaffolding.**

- `smcp_analysis/state.py` — the typed `SessionState` (transcript, utterances, detections, scores,
  tier, branch trace) with an **append-and-sort reducer** on the `detections` channel. The sort key
  (utterance index, variable ID) must be explicit: without it, concurrent node completion produces
  run-to-run ordering variation and the eval harness will report spurious diffs between identical
  runs.
- `smcp_analysis/registry.py` — variable ID → node callable. Single source of truth for "how many
  variables are actually implemented", replacing the current hand-maintained counts.
- `smcp_analysis/graph.py` — builds the graph: ingest node → fan-out to all registered variable
  nodes → fan-in → scoring. Concurrency via a thread pool for the pattern-based nodes; the
  embedding-based nodes must share **one** batched encoder pass rather than each loading the model,
  or the parallelism gain is lost to 36 model initialisations.

**Definition of done.**

1. `pytest` asserts the registry resolves and each registered node is invocable in isolation against
   a single-utterance fixture, with no graph and no Streamlit import.
2. Running the full graph over the existing corpus reproduces the current 11 rules' detections
   exactly — this refactor changes structure, not behaviour, and must be provably behaviour-preserving
   before any new rule is added.
3. Two consecutive full-corpus runs produce byte-identical detection output (proves the reducer's
   ordering is deterministic).
4. Per-node timing is logged, so the latency argument in the proposal's §5.2 can be evidenced with
   measured T_seq vs. T_graph figures rather than asserted.

**Why this unblocks the rest of Phase 2.** Items 5–7 all become additive rather than invasive:
completing the structural rules (item 5) is registering nodes; the SentenceTransformers layer
(item 6) is a class of nodes sharing a batched encoder; and the annotation-comparison harness
(item 7) exercises nodes individually, so the per-variable P/R/F1 table falls out of the node tests
instead of requiring a separate extraction path through a monolith.

## 2B. Phase 4 — INSERT as the first sub-task in Phase 4, before existing item 12

### 12a. Re-implement Risk Tier Assignment as a Conditional Edge (~1–2 d) — **before the dashboard renders**

Function #11 (Risk Tier Assignment) is currently a tier label attached to each rule and read by the
UI after scoring. Under the graph architecture it must instead be a **conditional edge evaluated
after fan-in and before the scoring node**, so that tier determines *control flow*, not merely
presentation.

- **Critical** → route directly to a terminal alert state. Composite aggregation is bypassed
  entirely; the dashboard renders the alert, not a score. This is what stops a Mayday-prefix
  omission from being averaged into an unremarkable 84%.
- **High** → proceed to aggregation, but carry a priority flag through to the session summary.
- **Advisory** → proceed to aggregation normally.

The routing predicate lives in `smcp_analysis/router.py`, is a pure function of the merged detection
set, and is unit-tested against synthetic detection sets independently of the detection nodes. The
branch taken is written into State so the session record shows *why* a session was escalated —
required for the evidence trail and for Function #15 (Critical Violation Alert System), which
becomes a real alerting path rather than a visual treatment.

Ordering note: this must land before items 12–14, since the IALA mapping, the risk-ranked training
plan, and the exported report all consume the tier decision.

---

# DOCUMENT 3 — Handover
`HANDOVER.md`

## 3A. Section 5 — INSERT as the new item 5; renumber existing items 5–8 to 6–9

*(Cross-references inside the renumbered items need updating too: the existing item 7 ends "**This
folds into item 5 — same blocker, same command.**" — that becomes "folds into item 6". The existing
item 8's reference to "item 6's semantic layer" becomes "item 7's semantic layer". §7's
"Recommended pick right now: §5 item 5" becomes "§5 item 6" unless the graph refactor is taken
first.)*

5. **Refactor engine to Graph Nodes** (new, 2026-08-18). **Before expanding from 11 to 36 rules, the
   codebase must be restructured so that each rule is an independent graph node.** Today
   `smcp_analysis/checker.py` evaluates rules as a linear sequence inside one module; adding 25 more
   rules to that structure hardens a design that cannot meet the project's own stated requirements.
   Three reasons, in order of how hard they are to work around later:
   - **Latency.** Sequential evaluation costs the sum of all rule runtimes; parallel node execution
     costs the slowest one. With a semantic layer in the mix that gap is close to an order of
     magnitude, and it is the difference between a compliance verdict that can inform a VTS
     intervention and one that arrives after it. This is now a stated architectural claim in the
     proposal (§5.2), so the code needs to be able to evidence it.
   - **Measurability.** Article I needs per-variable precision/recall/F1. That is straightforward
     when each variable is an independently invocable callable against a fixture, and awkward when
     36 rules are fused into one evaluator whose intermediate state is shared.
   - **Cost of delay.** Refactoring 11 rules is a 3–4 day job. Refactoring 36 is roughly three times
     that, on top of having written 25 rules into a shape that then has to be undone.

   Scope: decompose `checker.py` into 36 independent callables under `smcp_analysis/nodes/`, each
   reading `SessionState` and returning a partial update; add `state.py` (typed state + deterministic
   append-and-sort reducer on the detections channel), `registry.py` (variable ID → node), and
   `graph.py` (ingest → fan-out → fan-in → score). Acceptance: the 11 existing rules produce
   *identical* detections before and after, and two consecutive full-corpus runs are byte-identical.
   Full detail in `SMCP_Dashboard_ActionPlan_and_FunctionMap.md` Phase 2, sub-task 2a.

   **Sequencing against the corpus blocker (now item 6):** these are independent and can be done in
   either order, but there is an argument for doing the refactor *first* — the acceptance test above
   ("identical detections before and after") is far more convincing when run against the full
   2,238-turn corpus, and the per-node timing logs the refactor produces are what the latency claim
   in the proposal needs. If the corpus lands first, run the eval harness once on the pre-refactor
   engine and keep that output as the regression baseline.

## 3B. Section 6 (Known environment quirks) — APPEND these two bullets

- **The graph refactor is unusually well-suited to this sandbox's file-staleness quirk — use that
  deliberately.** Per the bullet above, files *edited in place* can show stale content to every
  bash-side reader for the rest of a session, while **brand-new files written via the Write tool are
  reliably visible to bash immediately**. The node-per-file layout means the refactor is almost
  entirely new-file creation (`smcp_analysis/state.py`, `registry.py`, `graph.py`, `router.py`, and
  one file per variable under `nodes/`), with `checker.py` reduced to a thin shim. Do it that way on
  purpose: write the new modules fresh rather than progressively gutting `checker.py` in place, and
  the work stays executable and testable in-sandbox throughout. Leave the final deletion of the old
  code paths in `checker.py` as a single edit at the very end of the session, after tests pass.
- **Concurrent nodes make detection ordering non-deterministic unless the reducer sorts.** When
  36 nodes write to the same `detections` channel in parallel, merge order follows completion order,
  which varies run to run. The eval harness then reports diffs between two runs of identical code
  and identical input. The reducer must apply an explicit sort key — `(utterance_index,
  variable_id)` — before returning. Treat "two consecutive full-corpus runs are byte-identical" as a
  standing regression test, not a one-off check: any future node that writes to a shared channel
  without a deterministic reducer will reintroduce this silently, and it will look like a rule
  accuracy regression rather than an ordering artefact.
