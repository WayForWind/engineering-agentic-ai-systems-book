# Appendix C: Interfaces, Schemas, and Event Traces

The chapters of this book share common object semantics: goals constrain actions, plans organize dependencies, tool call requests enter controlled execution, and results and events support state updates and independent acceptance. Shared semantics do not mean that every chapter's reference implementation shares one JSON Schema. Chapter 3 introduces conceptual objects; Chapters 9–21 isolate planning, tools, state, memory, and coordination; Chapters 23–25 define interaction events; and Chapter 36 implements a narrowly scoped reference system.

This appendix specifies how those objects correspond, which fields are not interchangeable, and what integration checks are required. Each local implementation validates against its own schema version; absent cross-implementation compatibility evidence, none is claimed to be a frozen universal wire protocol. Configuration and run records appear in [Appendix E](appendix_e_config.md).

Understanding cross-chapter contracts starts with tracing how a single business request crosses subsystem boundaries without dropping core invariants. Beginning with `Goal` and `AgentState` in [Chapter 3](part1/ch03_agent_architecture.md), currency, permission, and acceptance bounds flow into working state in [Chapter 14](part4/ch14_state_working_memory_context.md), while long-term memory in [Chapter 15](part4/ch15_long_term_memory.md) supplies supporting information with documented provenance and validity windows. Experience cards and candidate updates in [Chapter 17](part4/ch17_reflection_adaptation.md) then record verified improvements, event logs in [Chapter 23](part6/ch23_sessions_events_state.md) turn committed effects into replayable state, and end-to-end admission, attribution, and reconciliation are exercised across the capstone reference architecture in [Chapter 34](part8/ch34_capstone_reference_architectures.md) and the long-horizon autonomy and continual-learning evaluations in [Chapter 35](part8/ch35_open_problems.md).

Every boundary must separate model proposals from committed execution facts. Consider a cross-layer boundary failure: a model-proposed `ToolCall` from Chapter 3's object layer is written directly into a Chapter 23 event log under `tool_effect_committed` before Chapter 12 executes authorized idempotent invocation or Chapter 13 confirms external state. Chapter 14 state projection then records an unexecuted call as a completed side effect, and Chapter 17 feedback attribution credits a phantom success as positive experience, propagating one boundary mistake across multiple chapters.

## C.1 Semantic interface registry

| Registry ID | Objects and required semantics | Producer and consumer chapters | Integration constraints |
| --- | --- | --- | --- |
| SCH-CORE-01 | `Goal`, `AgentState`, `ModelRequest`, `ToolCall`, `ToolResult`, `Event` | Chapter 3; book-wide | Conceptual interfaces whose concrete types are implemented by local adapters; model proposals and execution facts remain separate |
| SCH-PLAN-01 | Goal reference, plan version, task dependencies, preconditions and postconditions, budget, and acceptance | Chapters 9–10 → Chapters 11–13, 22 | Validate DAG acyclicity, version, and current state; structural validity does not prove real-world feasibility |
| SCH-TOOL-01 | Tool identifier, catalog version, input/output schemas, permissions, effects, and deadlines | Chapter 11 → Chapter 12 | Model-generated tool names and permission claims do not constitute trusted authorization |
| SCH-ACT-01 | Business intent, invocation attempt, idempotency identity, unknown outcome, and compensation | Chapter 12 → Chapters 13, 23 | Redeliveries reuse the same business intent; detect identity conflicts when payloads change |
| SCH-VERIFY-01 | Condition version, evidence references, pass/fail/unknown status, and recovery preconditions | Chapter 13 → Chapters 10, 26, 28 | Do not equate tool call success with goal completion; re-collect evidence once it expires |
| SCH-STATE-01 | Task/subject, state version, fact revision, provenance, and summary basis | Chapter 14 → Chapters 6, 15–17, 23 | Validate state updates and summary updates separately; compression must not strip provenance or validity periods |
| SCH-MEM-01 | Memory ownership, category, scope, revision, temporal validity, provenance, and deletion | Chapter 15 → Chapters 6, 17, 33 | Memory supplies informational support and never grants tool permissions |
| SCH-KNOW-01 | Document/chunk, version, effective period, permissions, source, and citation locator | Chapter 16 → Chapters 13, 26, 33 | Distinguish retrieval relevance, current access authorization, and sufficiency to support a claim |
| SCH-ADAPT-01 | Feedback, candidate change, validation set, acceptance criteria, and rollback | Chapter 17 → Chapters 26, 30, 35 | Compare before and after updates under the same protocol; do not treat self-evaluation as independent verification |
| SCH-COORD-01 | Role, task/message identity, revision, assignment epoch, lease, evidence, and budget | Chapters 18–20 → Chapters 22, 34, 36 | Task revision, assignment epoch, and message deduplication each serve a distinct responsibility |
| SCH-ENV-01 | Environment/episode, observation timestamp, action identity, feedback, and stop reason | Chapter 21 → Chapters 25, 35 | Stale observations, expired episodes, and unknown external effects must not enter current decisions |
| SCH-RT-22 | Execution slots, queue capacity, tenant quotas, leases, deadlines, and cancellation channel | Chapter 22 → Chapters 27, 30, 36 | Use consistent capacity and time units; lease expiry does not automatically reverse remote writes |
| SCH-EVT-23 | Session/turn, event identity, sequence number, schema, causation, and payload | Chapter 23 → Chapters 24, 34, 38 | Sequence numbers are ordered within the designated log partition; replay never re-executes external effects |
| SCH-FSM-23 | Created, running, paused, completed, canceled, and failed states with transition guards | Chapter 23 → Chapters 22, 24, 36 | Terminal-state rules belong to that session model; new requests start a new session or an explicit successor |
| SCH-STR-24 | Turn/output generation, channel, interruption timestamps, and committed effects | Chapter 24 → Chapters 25, 27, 34 | Handle cancellation, stale-output discard, and business compensation separately |
| SCH-MM-25 | Modality/source, capture and receive timestamps, chunk revision, referent target, and state version | Chapter 25 → Chapters 27, 29, 35 | Calibrate source clocks first; temporal alignment does not guarantee correct semantic coreference |
| SCH-TRACE-38 | Stable trace fields, risk slices, diffs, and observability assertions | Chapter 38 → Chapters 30, 39 | OpenTelemetry-style fields do not prove compatibility with a production collector backend or full telemetry specification |
| SCH-CD-39 | Environment stage, artifact and configuration versions, gates, and recovery records | Chapter 39 → Chapter 30, Appendix D | Record environment stages and architecture tiers separately; recovery must reconcile external business effects |

## C.2 Local schemas and version boundaries

| Reference implementation | Schema or version identifier | Key fields | Compatibility limits |
| --- | --- | --- | --- |
| Chapter 9 plan | `ch09-proposal-0.1` | `plan_id`, `version`, `previous_version`, `snapshot_id`, `tasks` | Remains a local instructional proposal rather than a book-wide Plan wire protocol |
| Chapter 14 task state | `agent-state-draft-0.1` | `task_id`, `tenant_id`, `owner_id`, `state_version`, `task_revision`, `facts_revision` | Cannot losslessly substitute for the simplified Chapter 36 task fixture |
| Chapter 15 memory | Schema title `memory-record-1.0` | `memory_id`, `tenant_id`, `owner_id`, `kind`, `scope`, `revision`, `valid_from`, `valid_until` | The title is schema registration metadata and does not imply every payload carries an identically named version field |
| Chapter 23 session events | `event-v1` / `event-v2` | `session_id`, `turn_id`, `event_id`, `sequence`, `producer`, `payload` | The upcaster covers only declared legacy versions and cannot migrate arbitrary third-party histories |
| Chapter 25 multimodal events | `mm-event-v1` | `modality`, `event_time_ms`, `receive_time_ms`, `revision` | Does not automatically synchronize device clocks or transport live media streams |
| Chapter 34 project handoff | Schema title `project-handoff-1.0`; payload `schema_version=1.0` | `message_id`, `task_id`, `generation`, `remaining_steps`, `release`, `evidence` | `generation` is not a universal alias for similarly named fields in other chapters |
| Chapter 19 local coordination message | `coordination-local-1` | `revision`, `epoch`, `lease_until`, `candidate_id` | Produced by `Board.envelope` and accepted by `Board.submit`; schema lives in `examples/ch36/fixtures/study/message_schema.json` and rejects field spellings from Chapter 19's conceptual JSON |
| Chapter 36 task fixture | `demo-1` | `task_id`, `tenant`, `revision`, `assignment_epoch`, `amount`, `policy_version` | Trusted local input; provides no real authentication, lease service, or open tool protocol |

The [interface registry](https://github.com/datascale-ai/engineering-agentic-ai-systems-book/blob/main/manuscript_metadata/interfaces.json) lists the JSON schemas and declared fields for the first six entries. Local implementations define the remaining two. Chapter 19 uses `coordination-local-1` in `examples/ch36/fixtures/study/message_schema.json`. Chapter 36 provides `demo-1` task instances in `examples/ch36/fixtures/study/project_tasks.json`. The `validate_task` function in `examples/ch36/src/book_reference/contracts.py` enforces the field constraints. Reproducing an experiment requires pinning the inputs, validators, and schemas to the commit used for that run. Schema validation checks only the declared structure. Identity, authorization, temporal validity, and business outcomes still require runtime checks and independent observation.

When memory records and experience cards cross chapter boundaries, scope and provenance metadata are easily truncated during adapter conversion. Although concrete schema `memory-record-1.0` (Chapter 15) and the experience cards covered by registry entry `SCH-ADAPT-01` (Chapter 17) both store reusable historical knowledge, their existing declared fields and recommended cross-chapter metadata differ: memory records hold tenant- and owner-scoped factual information with bounded validity periods, whereas experience cards crossing chapters should also bind their validation slice, applicable policy version, and independent acceptance verdict.

Consider a failure connecting Chapters 15, 17, 34, and 35. Suppose a team distills an exception-handling experience card in Chapter 17 from Tenant A's historical tickets, citing Chapter 15 memory entries tagged with `tenant_id`, policy version v2, and an expiration date, and verifies the card on a v2 validation slice, after which policy version v3 explicitly supersedes the old rule.

If the receiving side validates only recommendation text and an integration adapter injects that text into the Chapter 34 reference architecture or the cross-organization, cross-time continual-learning settings examined in Chapter 35 while stripping `tenant_id`, `scope`, applicable policy version, `valid_until`, and source evidence references, text-level schema validation still passes while the system may apply the superseded rule to Tenant B or after policy v3 takes effect, potentially violating tenant isolation, temporal validity, or both.

Accordingly, any cross-chapter envelope carrying experience cards or memory-derived artifacts should preserve recommended metadata including source task ID, tenant and principal scope, applicable policy version, effective and expiration timestamps, underlying evidence references, and the independent verification verdict. Regardless of how confident its prose sounds, an experience card remains advisory information in consuming chapters; it cannot substitute for tool authorization from Chapters 11 and 12 or bypass version invalidation after a policy rollback.

## C.3 Field mappings and identities that must not be merged

| Semantics | Representative fields | Mapping rules |
| --- | --- | --- |
| Task identity | `task_id` | Preserve stable references across components; where namespaces differ, add an explicit source tag and mapping table |
| Tenant / ownership | Chapters 14–15 `tenant_id`; Chapter 36 `tenant` | Rename only when subject, scope, and trusted authority match; never establish authenticated identity from an arbitrary model payload |
| Task change | `task_revision`; Chapter 36 `revision` | Corresponds within a local task object; do not conflate with state write counters, prompt versions, or memory revisions |
| State update | `state_version` | Identifies the state version governing conditional writes |
| Fact revision | `facts_revision` | Identifies the fact set and summary basis; a new event does not necessarily alter facts |
| Execution authorization epoch | `assignment_epoch`, local `epoch` | Distinguishes successive grants of authority over the same task; cannot replace task revision |
| Lease | `lease_id`, local `lease_until` | The former identifies the lease and the latter marks its expiry under an authoritative clock; the Chapter 36 baseline fixture checks only the epoch |
| User interaction and output | `session_id`, `turn_id`, `generation_id` | Hierarchically links session, turn, and output generation within a turn; cannot be collapsed into one integer |
| Commands and external effects | `command_id`, `operation_id`, idempotency key, attempt ID | Track command resends, a single business effect, and individual transport attempts separately; mappings must preserve duplicate detection and same-key different-payload checks |
| Event identity and order | `producer`, `event_id`, `sequence`, causal links | Chapter 23 deduplicates events by `(producer, event_id)` and orders them by `sequence` within each session. Wall clocks cannot establish a total order across logs. |
| Project message generation | Chapter 34 `generation` | Interpreted as task generation within that project; does not map directly to Chapter 24's media output generation |
| Amounts and units | Chapter 14 `budget_minor`, Chapter 34 `amount_yuan` and `limit_yuan`, Chapter 36 `amount` | Chapter 14 uses integer minor units (fen for CNY). Chapter 34 uses yuan. The `demo-1` fixture in Chapter 36 and the same task in Appendices E and F use dimensionless integers. |

A comparison of monetary amounts requires a known currency and unit. For example, 250 fen equals 2.50 yuan. In Chapter 36, `amount=250` can be compared only with policy thresholds on the same fixture scale. It has no equivalent in yuan or fen. An interface to a live service must specify the currency, unit, and precision. If any of these is missing, the interface should reject the conversion.

Before integrating two components, determine which invariants the producer and consumer must preserve, then decide which fields can be transformed and which data must be fetched anew. When tenant provenance, external operation identity, or version semantics are missing, reject the conversion or narrow the supported scope rather than supplying a plausible default.

### Task and operation identities

A task ID connects work toward one goal. An operation ID groups attempts to produce a particular external effect. A task can require several operations, each with several deliveries. Sharing a deduplication key requires a one-to-one relation between the task and the operation in question.

[Chapter 34](part8/ch34_capstone_reference_architectures.md) constrains each request to create at most one ticket, using `task_id` directly as the ticket table's primary key. Within that scope, duplicate delivery of a request and duplicate ticket creation can be detected with the same key. If a business process permits one request to create separate travel and lodging tickets, retaining that constraint will reject the legitimate second ticket.

[Chapter 36](part9/ch36_reference_implementation.md) records tasks and operations separately. The ticketing service enforces uniqueness on `(tenant, operation_id)`. For instance, `T-DEMO-01:1:create` identifies a single creation intent. After a lost response and restart, the client still queries the server under the original operation identifier. Generating a fresh identifier on every retry allows both requests to pass the uniqueness check independently. That identifier format is a local convention; other implementations must define their own operation scope and payload conflict checks.

Retrying the same operation must also be distinguished from revising request content. When the requested amount changes, first determine whether the earlier operation took effect and re-verify authorization for the new amount. Incrementing the task revision cannot undo a ticket that has already been written. Related definitions of idempotency key, task revision, and compensation appear in [Appendix A](appendix_a_terms.md).

Across Chapter 14 state records, Chapter 19 coordination grants, the Chapter 34 reference architecture, and long-horizon tasks in Chapter 35, explicit obligation state and authorization generation must be kept as two orthogonal fields. The assignment epoch (`assignment_epoch` in Chapter 19, distinct from project-handoff `generation` in Chapter 34) identifies the current grant of authority. The commit authority must verify both the executor's identity and the epoch. By contrast, explicit obligation state specifies whether an external business side effect is not started, in flight with unknown outcome, committed, or compensated; a single `state_version` counter cannot carry both semantics.

Consider a takeover failure against a downstream service that deduplicates only by `operation_id` without a task-level uniqueness constraint (unlike Chapter 34's local ticket table, which uses `task_id` as primary key). Worker 1 holds `assignment_epoch=1` and dispatches an external reimbursement write under operation ID `OP-09`, then loses connectivity before any reply arrives, leaving `OP-09`'s obligation state as in-flight unknown. The coordinator revokes the prior grant and assigns `assignment_epoch=2` to Worker 2. Advancing the assignment epoch blocks Worker 1 from committing new decisions after reconnection, yet it does not establish that `OP-09` failed to commit externally.

If an adapter mistakes `assignment_epoch=2` for the absence of outstanding obligations and resets obligation state to not started, Worker 2 creates a new operation ID `OP-10` under its current authorization and submits a second write, producing duplicate tickets downstream. Proper handoff carries both the incremented epoch and the unresolved obligation record, requiring reconciliation of `OP-09` against the external authoritative service first: a lookup miss alone does not prove non-commit because the request may remain in flight or face visibility lag. Issue a replacement operation ID only after authoritative confirmation that the original operation terminated without effect; otherwise retain `OP-09` for idempotent recovery, or bind directly to the existing ticket once confirmed.

<a id="recovery-identity"></a>

### Which identifiers change during handoff and cancellation

Reassigning a task, stopping output, and changing the task itself affect different identifiers. The scope of each change determines which records remain applicable. The table illustrates these distinctions with loss of contact, interrupted playback, and a revised amount.

| Change | Object requiring a new decision | Facts that must be preserved |
| --- | --- | --- |
| Task reassignment in [Chapter 19](part5/ch19_multi_agent_communication.md) | A fresh assignment epoch granting commit authority to the new worker while revoking the prior worker's authority | Original task revision and already issued operation identifiers for the new worker to query |
| Playback interruption in [Chapter 24](part6/ch24_streaming_interrupts.md) | The current output generation's eligibility to continue presenting chunks | Issued requests and their receipts for independent reconciliation |
| Amount modification in [Chapter 14](part4/ch14_state_working_memory_context.md) | A new task revision with re-verified approval scope and eligibility for subsequent actions | Prior amount, original approval, and historical links to already submitted tickets |

A single user action can trigger multiple handlers simultaneously. Explicitly withdrawing an entire request may stop playback and block unsubmitted actions at once, yet the two mechanisms take effect at different times. Observing silence alone does not prove that business cancellation succeeded.

Preventing late messages from contaminating subsequent turns after cancellation or barge-in requires monotonic cancellation-generation fencing rather than a resettable boolean cancel flag. Consider a streaming interaction spanning Chapters 23 and 24: during output generation `G1`, the system launches a slow tool call and speech synthesis; the user then interrupts, advancing cancellation generation to `G2`, and immediately asks a valid follow-up question that opens generation `G3`. If consumers track only a global boolean `is_cancelled` that flips to true at `G2` and resets to false when `G3` begins, delayed audio chunks or stale tool results from `G1` arriving during `G3` slip past the flag and inject discarded answers into the new turn.

Pairing monotonic session-scoped output and cancellation generations with a minimum active generation watermark prevents this cross-turn interference (while task reassignment remains checked independently via assignment epoch). Cancellation invalidates `G1` at `G2`, and the new turn activates `G3` while advancing the minimum active watermark monotonically to `G3`; every streaming chunk or asynchronous tool callback carries its originating generation. Stale output is discarded, whereas late tool receipts are retained for reconciliation and excluded from the current turn's output, protecting `G3` from contamination without losing traceability of issued external effects.

## C.4 Complete event example and interpretation

The following instructional event uses the Chapter 23 `event-v2` structure. It records a tool effect that has already committed rather than a command requesting tool execution. All identifiers are synthetic, and the example carries no live execution claim.

```json
{
  "schema_version": "event-v2",
  "session_id": "S-C-01",
  "turn_id": "TURN-C-01",
  "event_id": "EV-C-04",
  "sequence": 4,
  "event_type": "tool_effect_committed",
  "occurred_at_ms": 400,
  "producer": "session-authority",
  "command_id": "CMD-C-01",
  "correlation_id": "S-C-01",
  "causation_id": "EV-C-03",
  "payload": {
    "operation_id": "OP-C-01",
    "tool": "create_ticket",
    "payload_digest": "digest-C-01",
    "ticket_id": "TK-C-01"
  }
}
```

Suppose the first three events create a session, start a turn, and record the intent to create a ticket. At the snapshot watermark of 3, the outcome of `OP-C-01` is still unknown. Applying event 4 associates the operation with `TK-C-01`, removes the pending intent, and advances the watermark to 4. Replay updates local state without invoking `create_ticket` again. If the business goal is approval of the request, even a valid ticket record still leaves approval to be established.

The local reducer in Chapter 23 deduplicates events by `(producer, event_id)`. Redelivery of an identical event leaves state unchanged. If the same producer reuses `EV-C-04` with a different ticket ID, the key alone cannot reveal the conflict. Before suppressing a duplicate, the receiver should compare the entire event with the stored record or its digest and quarantine conflicting copies. The illustrative `payload_digest` covers the original tool request. It cannot establish that the returned ticket ID is unchanged or that the ticket exists in the external system.

Similarly, interruption records in Chapter 24 must retain the timestamps of receiving the request, stopping production, propagating cancellation, draining stale generations, and visible stop; Chapter 25 must retain both capture and receive timestamps alongside calibration evidence. Recording a timestamp does not imply that all devices share a single clock.

Across Chapter 14 state recovery, Chapter 23 event sourcing, Chapter 34 operational audits, and Chapter 35 long-horizon failure attribution, the boundary between deterministic replay of event projections and live external re-execution must remain explicit. Given the same initial state, ordered event log, and reducer and upcaster versions, replay produces the same projected state (with explicit merge ordering across partitions) by consuming only persisted, schema-verified events in partition `sequence` order, performing zero external tool writes, querying no live policy store, and avoiding current host wall clocks.

Leaving live dependencies wired into a replay harness introduces silent audit drift. Suppose an engineer replays `EV-C-01` through `EV-C-04` to audit a Chapter 34 reimbursement approval from the previous month, and the replay runner retains live tool adapters or a live Chapter 15 memory connection: re-invoking `create_ticket` creates a duplicate late ticket in production, and even read-only queries against updated policies or deleted memories reconstruct a state that contradicts the premises under which the original decision was made, undermining reproducibility and accountability.

This replay boundary also supports Chapter 35's mechanistic attribution of long-horizon failures. When the event log persists `valid_from`, `valid_until`, and the exact event-sequence visibility watermark observed at decision time for every fact, offline replay helps distinguish two outwardly similar failures: memory decay, in which a still-valid approval inside the visible watermark was overlooked, versus external state drift, in which an approval revocation arrived after the decision watermark or bypassed live pre-execution verification. Full attribution still requires retrieval logs, decision-context inputs, and external effective-change timestamps, yet without temporal and visibility-watermark fields post-hoc logs cannot even begin to separate the two.

Read-time schema upcasting during replay obeys the same determinism boundary. When a Chapter 23 consumer upcasts historical `event-v1` records to `event-v2` in memory and encounters a missing field such as `operation_id`, the upcaster must not generate a fresh random identifier on each pass. Recover a business `operation_id` only when historical fields uniquely identify that business operation; otherwise mark the business operation ID as unknown, and ensure any synthetic local correlation identifier derived deterministically from `(session_id, sequence, producer, event_id)` is explicitly tagged as synthesized rather than masquerading as an original business `operation_id`, preventing multiple events of one operation from being split.

## C.5 Compatibility and change checks

Whether adding an optional field remains compatible depends on whether consumers reject unknown fields. Renaming fields or changing units, enumerations, or terminal-state semantics generally requires an explicit adapter. Read-time upcasting alters only in-memory interpretation and never overwrites immutable historical events. New consumers encountering an unrecognized major version require an explicit rejection, migration, or degradation path.

Disguising security constraints or narrowing conditions as ignorable optional fields is one of the most subtle cross-chapter evolution hazards. Suppose a Chapter 15 memory service adds an optional `revoked_at` or narrowing `restriction_scope` field to `memory-record-1.0` without incrementing the major version, while an older Chapter 14 or Chapter 34 consumer follows a permissive parser rule that drops unknown fields.

Structural checks pass, yet the consumer injects a revoked or restricted memory into reasoning context as unrestricted evidence. Because older consumers cannot tell whether an unknown field narrows security, reject unrecognized fields in security-sensitive contracts unless compatibility has been explicitly established, and reject unsupported major versions, unsatisfied required capabilities, or unrecognized critical extensions rather than relying on silent ignore-unknown assumptions.

Unaligned units and terminal-state enumerations cause equally silent failures. Assuming both fields refer to the same monetary quantity, copying Chapter 14's `budget_minor=250` (measured in fen) straight into Chapter 34's integer `amount_yuan` field passes integer validation while inflating the value one hundredfold, and an integer-yuan field cannot losslessly represent 250 minor units (`2.50`). Likewise, Chapter 23's `SCH-FSM-23` defines session terminal states as `completed`, `canceled`, and `failed`, whereas Chapter 19 defines task-level terminal states including `escalated`; if a downstream task-orchestration consumer handles only the first two task states and routes unknown values into a default retry branch, a frozen `escalated` task awaiting human handling is accidentally redispatched.

Cross-chapter compatibility boundaries therefore rest on three testable requirements: reject unrecognized fields, unsupported major versions, or critical extensions in security-sensitive contracts unless compatibility is established; require explicit mapping tables and exhaustive branch checks whenever monetary units or distinct task-level and session-level terminal-state enumerations cross service boundaries; and restrict read-time upcasting to recovering business keys only when uniquely identifiable while tagging deterministic local correlation keys as synthesized. These checks supplement schema validation by enforcing cross-chapter invariants.

At a minimum, cross-chapter integration tests must cover valid payloads, missing fields, unknown fields, legacy versions, duplicate identifiers, conflicting content under the same identifier, stale state versions, results from an earlier generation, and uncertain external effects. Each test record must bind the producer schema version, consumer adapter version, upcaster version, input fixture, and observed verdict across both expected-pass and expected-reject fixtures. Compatibility claims belong only to the specific release scope backed by reproducible evidence; the semantic mappings in this appendix do not by themselves guarantee compatibility across arbitrary implementations.
