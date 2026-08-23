# Graph Implementation Blueprint

**SMCP Compliance Dashboard — computational graph architecture**
**Prepared for:** Franklin Nyairo · MSc Maritime Digital Solutions, TalTech · DigiMar / Novia UAS
**Date:** 2026-08-18
**Status:** Specification. Nothing in this document is implemented yet — the live engine is still a linear evaluator (`smcp_analysis/checker.py`).
**Intended placement:** thesis Appendix, and the technical reference for Article I.

---

## 1. Scope and terminology

The word *graph* is used here in the **orchestration** sense, not the representation-learning sense. This is a directed graph whose **nodes are units of computation** and whose **edges encode control flow and data dependency**, executed over a shared, explicitly typed state object. Nothing in this architecture learns a graph; no claim is made about graph neural networks or graph-structured representation learning.

The lineage is dataflow and large-scale graph processing — the bulk-synchronous-parallel model (Valiant, 1990), its realisation in Pregel (Malewicz et al., 2010), and map-reduce (Dean & Ghemawat, 2008) — re-instantiated in contemporary agentic orchestration frameworks, of which LangGraph is the reference implementation adopted here.

---

## 2. Node inventory

Nine node types. Nodes 3a–3f are the 36-way parallel layer.

| # | Node | Type | Reads | Writes | Notes |
|---|------|------|-------|--------|-------|
| 0 | **Whisper ASR + diarisation** | pre-processing | audio (WAV / MP3 / mic) | transcript + per-segment confidence | **Audio path only.** Open-weights Whisper, self-hosted, with speaker diarisation. Sits *upstream of and outside* the compliance graph — see §3.1 for why that separation matters to Article I. |
| 1 | **Input Router** | entry | typed entry, uploaded transcript (CSV / Excel / Word / text), or Whisper output | `raw_text`, `labelled_utterances`, `session_metadata` | Converges all three input modes into one state, applying `split_speaker_label()` normalisation. Everything downstream is input-mode agnostic — the graph cannot tell whether an utterance was typed, uploaded, or transcribed. |
| 2 | **Transcript Quality Gate** | conditional | `raw_text`, `labelled_utterances`, ASR confidence (when present) | `signal_quality` | Checks transcript well-formedness — speaker attribution present, utterances non-empty, encoding clean — and, on the audio path, per-segment ASR confidence. Routes degraded input to a stripped-down path (lexical nodes only) and flags it on the session, so semantic nodes never score noise. |
| 3 | **36 Variable Nodes** | parallel workers | `labelled_utterances` | one `per_variable_hits[var_id]` each | The core. Fan-out via `asyncio.gather`. Method per variable from config — see §3. |
| 4 | **Consensus & Categorization** | fan-in / reduce | all `per_variable_hits` | merged `per_variable_hits`, WP4.4 theme rollup | Deterministic append-and-sort reducer. Also normalises per-node error states. |
| 5 | **IALA V-103 Risk Stratification** | transform | merged hits | `master_metrics` (FA, IA, UQ, LC, CA), `aggregated_risk_tier` | Computes the five master metrics and the tier. |
| 6 | **Conditional Risk Router** | **conditional edge** | `per_variable_hits`, lethal-variable set | `is_critical_alert`, `branch_trace` | **Circuit breaker.** Any lethal variable fires → route to `Alert_Priority`, bypass aggregation and the normal render. |
| 6a | **Alert_Priority** | terminal | triggering hit | alert payload | Terminal node on the critical branch. Emits variable, verbatim utterance, timestamp, speaker, tier. No composite score presented as a summary. |
| 7 | **Remediation Linker** | sub-graph (DAG) | `per_variable_hits`, prerequisite DAG | `recommendations[]` | Traverses prerequisite relations; overrides surface recommendation when a prerequisite is also failing. |
| 8 | **Persistent Updater (Checkpointer)** | side-effect | full state | Supabase Postgres (EU) | Writes every state transition. This is the audit trail GDPR Art. 5 and IACS UR E26 claims rest on. |
| 9 | **Dashboard Renderer** | terminal | final state | UI payload (heatmap, radar, timeline, recommendations) | Reached **only** on the standard branch. |

---

## 2.1 Why Whisper for the ASR layer

Three engineering reasons, in the order that matters for this project.

**Open weights, permissive licence.** Whisper is released under the MIT licence with published
weights. There is no per-minute API cost that scales with the corpus, no rate limit sitting between
the pipeline and a batch run, and no risk of a vendor deprecating the model mid-thesis. For a
research artefact that must remain reproducible by a third party after submission, a closed API
behind an account is a liability — a reviewer cannot re-run what they cannot access.

**Robustness under exactly the conditions VHF presents.** Whisper is trained on a large, diverse
multilingual corpus (~680k hours), and the practical consequence is that it degrades gracefully
rather than failing sharply on accented speech, code-switching, and low-SNR audio. Maritime VHF is
narrow-band, noisy, heavily accented, and full of proper nouns — the failure modes that break
narrowly-trained models. Whisper is not accurate *enough* on this domain out of the box; the point
is that it is a strong starting position for domain adaptation, which is where the remaining error
is addressed (Jatta, 2024; Nakilcioglu et al., 2023).

**Self-hostable, therefore GDPR-defensible.** Whisper runs locally. Seafarer audio — which is
personal data, and arguably voice biometrics — never leaves EU infrastructure. This is what turns
the data-governance position in the proposal from an aspiration into an architectural fact, and it
is consistent with hosting the whole system on an EU VPS. Routing the same audio through a
third-country ASR API would undermine that argument entirely.

### 2.1.1 Why the ASR layer sits *outside* the compliance graph

Whisper is node 0 rather than node 1, and that boundary is deliberate. The 36-node graph is
evaluated on **fixed transcripts**, so its coverage, latency and determinism figures — the Article I
deliverable — are not confounded by speech-recognition error. The audio path is built and
demonstrated, but ASR word-error rate is measured as a property of the ASR layer, not folded into
the compliance layer's numbers. Two components, assessed separately, each on its own terms.

The practical test of the separation: the graph cannot tell whether an utterance was typed,
uploaded, or transcribed. If that ever stops being true, the boundary has leaked.

---

## 3. The Hybrid Detection Map (Option A)

Each of the 36 nodes selects its method by the nature of the variable, held in `smcp_analysis/config/variable_methods.yaml` — configuration, not code, so the mapping is a reviewable research artefact and a variable can be reassigned without touching the graph.

| Variable class | Method | Examples | Rationale |
|---|---|---|---|
| Lexical / structural — compliance decidable from surface form | Regex + lexical lookup | V1.1 Message Marker, V5.3 digit-by-digit, proword inventory, unrecommended practices | Fast, deterministic, fully inspectable; failure modes legible to a human reviewer |
| Semantic / contextual — compliance depends on meaning | SentenceTransformers similarity vs. curated SMCP phrase-template library | V4.3 ambiguity, V3.1 navigational intent, forms of politeness, communication style | Surface form under-determines compliance; template similarity is the tractable proxy |

```yaml
# smcp_analysis/config/variable_methods.yaml
V1.1: { method: regex,                pattern_set: message_markers }
V5.3: { method: regex,                pattern_set: digit_by_digit }
V4.3: { method: sentence_transformer, template_set: ambiguity,  threshold: 0.62 }
V3.1: { method: sentence_transformer, template_set: nav_intent, threshold: 0.58 }
```

**Implementation constraint:** all semantic nodes must share **one batched encoder pass**. Thirty-six independent model initialisations would consume the entire concurrency gain and invert the latency argument.

---

## 4. Flowchart

```mermaid
flowchart TD
    A1["Typed entry"]
    A2["Transcript upload<br/>CSV / Excel / Word / text"]
    A3["Audio input<br/>WAV / MP3 / mic capture"]
    ASR["Whisper ASR<br/>open weights, self-hosted<br/>+ diarisation"]:::asr

    A1 --> R
    A2 --> R
    A3 --> ASR
    ASR --> R

    R["1. Input Router<br/>writes raw_text, labelled_utterances,<br/>session_metadata"]
    R --> Q{"2. Transcript Quality Gate<br/>well-formed? ASR confidence?"}

    Q -->|degraded| DEG["Lexical-only path<br/>flag low confidence"]
    Q -->|acceptable| FAN

    FAN(["FAN-OUT via asyncio.gather"])
    DEG --> FAN

    FAN --> N1["V1.1 regex"]
    FAN --> N2["V1.2 regex"]
    FAN --> N3["V3.1 sentence-transformer"]
    FAN --> N4["V4.3 sentence-transformer"]
    FAN --> N5["V5.3 regex"]
    FAN --> NDOTS["31 further variable nodes<br/>36 total, all concurrent"]

    N1 --> MERGE
    N2 --> MERGE
    N3 --> MERGE
    N4 --> MERGE
    N5 --> MERGE
    NDOTS --> MERGE

    MERGE["4. Consensus and Categorization<br/>append-and-sort reducer<br/>WP4.4 theme rollup"]
    MERGE --> RISK["5. IALA V-103 Risk Stratification<br/>FA, IA, UQ, LC, CA<br/>tier: Critical / High / Advisory"]

    RISK --> ROUTER{"6. CONDITIONAL RISK ROUTER<br/>circuit breaker<br/>any lethal variable fired?"}

    ROUTER -->|"CRITICAL: missing Mayday,<br/>wrong vessel ID in collision avoidance,<br/>unacknowledged manoeuvre"| ALERT["6a. Alert_Priority<br/>bypasses aggregation<br/>bypasses normal render"]
    ROUTER -->|standard| REM["7. Remediation Linker<br/>prerequisite DAG traversal"]

    REM --> CP
    ALERT --> CP

    CP["8. Persistent Updater / Checkpointer<br/>Supabase Postgres, EU<br/>immutable per-transition audit trail"]

    CP --> ROUTE2{"branch taken?"}
    ROUTE2 -->|critical| ALERTUI["Alert view<br/>escalation to instructor"]
    ROUTE2 -->|standard| DASH["9. Dashboard Renderer<br/>heatmap, radar, timeline,<br/>recommendations"]

    classDef asr fill:#e8f1fd,stroke:#5993ee,stroke-width:2px,color:#1a4d8f

    style ROUTER fill:#fadbd8,stroke:#922b21,stroke-width:3px
    style ALERT fill:#fadbd8,stroke:#922b21,stroke-width:2px
    style FAN fill:#d1f2eb,stroke:#0e6655,stroke-width:2px
    style MERGE fill:#d1f2eb,stroke:#0e6655,stroke-width:2px
    style CP fill:#d5d8dc,stroke:#283747,stroke-width:2px
```

**Two edges carry the architectural argument.** The fan-out/fan-in pair (green) is the latency claim. The Conditional Risk Router (red) is the triage claim — it is the only edge in the graph that can terminate execution early, and it exists because a weighted mean cannot represent a discontinuity.

---

## 5. State schema

One typed object passed between nodes. Nodes **return partial updates**; they never mutate state in place. Pydantic models, validated at every boundary.

### 5.1 Top-level `SessionState`

| Key | Type | Written by | Description |
|---|---|---|---|
| `session_id` | `str` (UUID) | Input Router | Primary key; the join key for the audit trail |
| `raw_transcript` | `str` | Input Router | Normalised full text, both input modes |
| `labelled_utterances` | `list[Utterance]` | Input Router | Ordered, speaker-attributed, timestamped. Speaker labels are read from the transcript, not inferred from audio |
| `session_metadata` | `SessionMetadata` | Input Router | Pseudonymised operator ID, scenario, date, channel, training phase |
| `signal_quality` | `SignalQuality \| None` | Transcript Quality Gate | Speaker-attribution completeness, empty-utterance count, encoding warnings, degraded-path flag |
| `variable_results` | `dict[str, VariableHit]` | 36 nodes → reducer | **The fan-in target.** One entry per variable |
| `theme_rollup` | `dict[str, ThemeSummary]` | Consensus node | The 7 WP4.4 themes |
| `master_metrics` | `MasterMetrics \| None` | Risk Stratification | FA, IA, UQ, LC, CA — 0–100 each |
| `aggregated_risk_score` | `float \| None` | Risk Stratification | Composite index. **`None` on the critical branch** — never computed |
| `aggregated_risk_tier` | `Literal["critical","high","advisory","clear"]` | Risk Stratification | Session tier |
| `is_critical_alert` | `bool` | Conditional Risk Router | Set once; drives the branch |
| `critical_trigger` | `VariableHit \| None` | Conditional Risk Router | Which variable tripped the breaker |
| `branch_trace` | `list[BranchRecord]` | every conditional edge | Which edge, which predicate, which outcome, when. The audit surface |
| `recommendations` | `list[Recommendation]` | Remediation Linker | Ordered after DAG traversal, not by raw tier |
| `node_timings` | `dict[str, float]` | all nodes | Per-node wall-clock ms. **An Article I result, not a diagnostic** |

### 5.2 `VariableHit` — the per-node contract

| Key | Type | Description |
|---|---|---|
| `var_id` | `str` | Canonical WP4.4 ID (e.g. `V1.1`) |
| `hit` | `bool` | Did the variable fire — i.e. non-compliance detected |
| `confidence` | `float` | `1.0` for deterministic regex; cosine similarity for semantic nodes |
| `method_used` | `Literal["regex","sentence_transformer"]` | From config. Recorded per hit so the output is self-describing |
| `utterance_id` | `str` | Which utterance triggered it |
| `evidence` | `str \| None` | Matched span, or nearest SMCP template for semantic hits |
| `theme` | `str` | WP4.4 theme, assigned at fan-in |
| `tier` | `Literal["critical","high","advisory"]` | Risk tier for this variable |
| `error` | `str \| None` | Set if the node raised. **A failed node degrades one variable, never the batch** |

### 5.3 Invariants worth testing

1. `len(variable_results) == 36` after fan-in, always — a missing key is a silent failure and must be an explicit error state instead.
2. Two consecutive runs over identical input produce byte-identical `variable_results` (deterministic reducer).
3. `is_critical_alert is True` ⟹ `aggregated_risk_score is None`. The composite is not merely hidden on the critical branch; it is never computed.
4. The prerequisite DAG is acyclic — validated at load time, failing loudly. A cycle is a taxonomy specification error, not a runtime condition.

---

## 6. Latency projection

The latency argument is the technical enabler for the VTS real-time claim, and it is arithmetic rather than assertion.

Let *tᵢ* be the execution time of variable node *i*.

- **Sequential:** `T_seq = Σᵢ tᵢ` over all 36
- **Parallel:** `T_par = max(tᵢ) + ε`, ε = scheduling and merge overhead

### Worked projection

Treating regex nodes as broadly uniform at *X* ms and semantic nodes as the dominant cost:

| Configuration | Sequential | Parallel | Speed-up |
|---|---|---|---|
| 36 uniform regex nodes @ *X* ms | `36X` | `1X + ε` | ≈ 36× (bounded by ε) |
| 24 regex @ *X* + 12 semantic @ *8X*, **naïve** (each loads the model) | `24X + 96X = 120X` | `8X + ε` | ≈ 15× |
| 24 regex @ *X* + 12 semantic sharing **one batched encoder pass** @ *12X* total | `24X + 12X = 36X` | `12X + ε` | ≈ 3× |

Three things this table is meant to make explicit:

1. **The headline `36X → 1X` figure holds only for a homogeneous regex workload.** Quoting it for the real hybrid configuration would overstate the result.
2. **Batching inverts the trade-off.** A shared encoder pass cuts the sequential total but raises the parallel floor, because that batch becomes the slowest single node. It is still the right choice — but the honest claim is roughly 3× on the realistic mix, not 36×.
3. **ε is not free.** With 36 coroutines, event-loop scheduling plus reducer merge is measurable. Report it separately rather than folding it into the node times.

### What to actually measure

Do not publish the projection. Publish the measurement:

- Per-node wall-clock, all 36, across the full corpus (`node_timings`)
- `T_seq` measured by forcing serial execution behind a flag — not computed by summing
- `T_par` measured end-to-end
- ε as `T_par − max(tᵢ)`
- Distribution, not just the mean — the tail is what determines whether a VTS operator waits

> **Claim discipline.** The defensible statement is: *"parallel node execution reduced end-to-end analysis latency from A ms to B ms on the evaluation corpus, a factor of C."* The indefensible one is *"the graph architecture makes the system real-time."* Real-time is a systems property with a stated deadline; the thesis should state the measured latency and let the reader judge it against a VTS decision window, rather than claim the label.

---

## 7. What this buys the thesis

| Property | Mechanism | Where it is claimed |
|---|---|---|
| Bounded latency | Parallel fan-out | Proposal §4.5, §5.2; Article I |
| Algorithmic triage | Conditional Risk Router | Proposal §5.3; Article II |
| Pedagogically ordered remediation | Prerequisite DAG traversal | Proposal §5.5; Article II |
| Provenance / auditability | Checkpointer + `branch_trace` | Proposal §6 (GDPR Art. 5, IACS UR E26) |
| Per-variable observability | Node isolation + `node_timings` | Article I coverage and latency results |
| Extensibility without rewrite | Node registration | Proposal §5.2 "Scope boundary" — LLM Semantic Arbiter as future work |

---

## 8. Open engineering questions

1. **Where is the lethal-variable set defined?** It is a safety-critical judgement, not a config convenience. It should be a documented, supervisor-reviewed list with a citation trail to SMCP/IALA source material — not a YAML key someone edits casually.
2. **Threshold calibration for semantic nodes** without a ground-truth corpus in scope. Likely answer: calibrate against the SMCP template library itself (a template should match itself at ≈1.0 and its near-neighbours below threshold), and report the chosen thresholds as a design parameter rather than a tuned result.
3. **Degraded-path semantics.** If the Signal Quality Gate routes to lexical-only, `variable_results` will have 12 or so entries in a defensible "not evaluated" state — distinct from `hit: False`. Invariant 1 above must accommodate this without weakening.
4. **Checkpoint volume.** Per-transition writes for every session will grow quickly. Decide the retention window up front, since GDPR storage limitation is being claimed as a feature.

---

## References

Dean, J., & Ghemawat, S. (2008). MapReduce: Simplified data processing on large clusters. *Communications of the ACM, 51*(1), 107–113.

Malewicz, G., Austern, M. H., Bik, A. J. C., Dehnert, J. C., Horn, I., Leiser, N., & Czajkowski, G. (2010). Pregel: A system for large-scale graph processing. In *Proceedings of the 2010 ACM SIGMOD International Conference on Management of Data* (pp. 135–146).

Reimers, N., & Gurevych, I. (2019). Sentence-BERT: Sentence embeddings using Siamese BERT-networks. In *Proceedings of EMNLP 2019* (pp. 3982–3992).

Valiant, L. G. (1990). A bridging model for parallel computation. *Communications of the ACM, 33*(8), 103–111.
