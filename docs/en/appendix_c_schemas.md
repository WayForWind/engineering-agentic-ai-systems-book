# Appendix C: Interfaces, Schemas, and Event Traces

The chapters of this book share common object semantics: goals constrain actions, plans organize dependencies, tool call requests enter controlled execution, and results and events support state updates and independent acceptance. Shared semantics do not mean that every chapter's reference implementation shares one JSON Schema. Chapter 3 introduces conceptual objects; Chapters 9–21 isolate planning, tools, state, memory, and coordination; Chapters 23–25 define interaction events; and Chapter 36 implements a narrowly scoped reference system.

This appendix specifies how those objects correspond, which fields are not interchangeable, and what integration checks are required. Each local implementation validates against its own schema version; absent cross-implementation compatibility evidence, none is claimed to be a frozen universal wire protocol.

Consider an expense request. Its goal and limits can be represented using Chapter 3’s conceptual objects. A state store such as the one in Chapter 14 records the current facts. A memory record from Chapter 15 can supply background, while Chapter 17 asks when a proposed change may be reused. Chapter 23 records the effects of an execution. Chapters 34 and 35 ask different questions about the resulting history. Can an interrupted operation be recovered, and can a later failure be traced to the facts available at the time? These are semantic links between the examples. Running one chapter’s code does not invoke this sequence of components.

The difference between a proposal and a committed effect matters at every boundary. A proposed `ToolCall` establishes no external outcome. In the Chapter 23 reducer, a `tool_effect_committed` event removes a pending intent and records a ticket. If a producer emits this event on proposal alone, replay will faithfully reconstruct a ticket for which there may be no service receipt. The producer needs evidence of commitment before emitting that event. Configuration and run records appear in [Appendix E](appendix_e_config.md).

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
| SCH-FSM-23 | Created, running, paused, completed, canceled, and failed states with transition conditions | Chapter 23 → Chapters 22, 24, 36 | Terminal-state rules belong to that session model; new requests start a new session or an explicit successor |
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

Consider the information required to reuse a memory in an experience card. The Chapter 15 schema `memory-record-1.0` includes `tenant_id`, `owner_id`, `scope`, `valid_from`, `valid_until`, `revision` and `source_ref`. It has no dedicated policy-version field. The record revision identifies a change to the memory itself. It cannot stand in for the version of the policy that justified a recommendation. The Chapter 17 entry `SCH-ADAPT-01` describes the meaning of an update and its checks. It does not extend the Chapter 15 JSON schema.

Suppose a team derives a recommendation from tenant A’s earlier cases. The source records identify their owner and validity period. A separate policy register links them to version 2, and a validation record describes the cases on which the recommendation was checked. Version 3 later replaces the relevant rule.

An adapter that retains only the recommendation text loses the basis for deciding whether it applies to tenant B or under version 3. Even a perfectly preserved quotation may therefore be inadmissible. The receiving component must be able to resolve the source, the authorized scope and the applicable policy at the time of use.

A cross-chapter envelope carrying experience cards or memory-derived artifacts should therefore retain source task ID, tenant and principal scope, applicable policy version, effective and expiration timestamps, underlying evidence references, and the independent verification verdict. Regardless of how confident its text sounds, an experience card stays advisory in consuming chapters; it never substitutes for tool authorization from Chapters 11 and 12 or bypasses version invalidation after a policy rollback.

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

Retrying the same operation must also be distinguished from revising request content. When the requested amount changes, first determine whether the earlier operation took effect and re-verify authorization for the new amount. Incrementing the task revision cannot undo a ticket that has already been written.

A handoff requires two separate facts. Who is now entitled to act, and what happened to the last operation? Chapter 19 uses `assignment_epoch` for the first concept and `epoch` in its local coordination messages. Chapter 34 checks a project-specific `generation`. None of these counters records whether an earlier external write has been sent, remains uncertain, has committed or has been compensated. That information belongs to the operation record.

Takeover against a downstream service that deduplicates only by `operation_id`, rather than by `task_id` as in Chapter 34's local ticket table, exposes this boundary. Suppose Worker 1 holds grant epoch 1 (`assignment_epoch` equal to 1), sends an external reimbursement write under OP-09, and loses connectivity before any reply arrives, leaving OP-09 recorded as in-flight unknown. The coordinator revokes the prior grant and assigns epoch 2 to Worker 2. Advancing the epoch blocks Worker 1 from committing new decisions after reconnection, yet does not establish that OP-09 failed to commit externally.

If an adapter treats the new epoch as clearing outstanding obligations and resets obligation state to not started, Worker 2 issues a new operation ID OP-10 under valid authority and submits a second write, creating a duplicate downstream ticket if OP-09 actually committed.

Proper handoff carries both the incremented epoch and the unresolved obligation record, requiring the new worker to reconcile OP-09 against the external authoritative service first. A lookup miss alone does not prove non-commit because the request may remain in flight or face visibility lag. Issue a fresh operation ID only after authoritative confirmation that the original operation terminated without effect; otherwise retain OP-09 for idempotent recovery, or bind directly to the existing ticket once confirmed. Related definitions of idempotency key, task revision, and compensation appear in [Appendix A](appendix_a_terms.md).

<a id="recovery-identity"></a>

### Which identifiers change during handoff and cancellation

Reassigning a task, stopping output, and changing the task itself affect different identifiers. The scope of each change determines which records remain applicable. The table illustrates these distinctions with loss of contact, interrupted playback, and a revised amount.

| Change | Object requiring a new decision | Facts that must be preserved |
| --- | --- | --- |
| Task reassignment in [Chapter 19](part5/ch19_multi_agent_communication.md) | A fresh assignment epoch granting commit authority to the new worker while revoking the prior worker's authority | Original task revision and already issued operation identifiers for the new worker to query |
| Playback interruption in [Chapter 24](part6/ch24_streaming_interrupts.md) | The current output generation's eligibility to continue presenting chunks | Issued requests and their receipts for independent reconciliation |
| Amount modification in [Chapter 14](part4/ch14_state_working_memory_context.md) | A new task revision with re-verified approval scope and eligibility for subsequent actions | Prior amount, original approval, and historical links to already submitted tickets |

A single user action can trigger multiple handlers simultaneously. Explicitly withdrawing an entire request may stop playback and block unsubmitted actions at once, yet the two mechanisms take effect at different times. Observing silence alone does not prove that business cancellation succeeded.

After cancellation takes effect, late messages can still contaminate later turns if cross-chapter interfaces rely on a resettable boolean cancel flag instead of monotonic cancellation generations or equivalent non-reusable turn identifiers. In a streaming interaction spanning Chapters 23 and 24, suppose the system starts a slow tool call and speech synthesis during output generation G1; the user then interrupts, advancing the shared session generation counter to G2, and immediately asks a valid follow-up question that opens generation G3.

If consumers rely on a single global boolean `is_cancelled` that flips to true at G2 and resets to false at G3, delayed audio chunks or stale tool results from G1 arriving during G3 pass the check and mix discarded answers into the new turn.

Pairing monotonic session-scoped output and cancellation generations with a minimum active watermark prevents that cross-turn interference, while assignment epoch continues to fence task reassignment independently. Cancellation invalidates G1 at G2, and the new turn activates G3 while raising the minimum active watermark to G3; every streaming chunk or asynchronous tool callback carries its originating generation. Output below G3 is discarded, whereas late external tool receipts stay stored for reconciliation without entering the current turn's output, preventing stale output from entering G3 while preserving auditability of issued effects.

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

For reproducible replay, retain the initial snapshot, event order, reducer and version-conversion rules. Chapter 23 orders events within a session by `sequence`. If an application combines several streams, it must also specify how it resolves dependencies between them. Reading the current clock or querying a mutable service during replay introduces information that was not necessarily present in the recorded history.

For instance, replay of `EV-C-04` records the supplied ticket identifier locally. Calling the ticket service again would initiate another interaction and might repeat a write. Looking up the current policy is also a different operation. It can answer whether this request would qualify today, but cannot establish which policy was visible to the original decision maker.

For the longitudinal comparison in Chapter 35, record when each fact took effect and how far the decision maker had read in each input stream. A revocation effective before a decision but absent from the visible events suggests propagation delay. A visible revocation missing from the assembled context suggests a selection error. Distinguishing these explanations requires the policy history, retrieval log and actual decision inputs in addition to the session events.

Chapter 23’s `upcast_event` copies the source record. For `event-v1` it supplies defaults for missing command, correlation and causation fields. When a payload contains `ticket_ref` but no `ticket_id`, it renames that field to `ticket_id`. It does not synthesize a missing `operation_id`. The event envelope accepts an object as its payload, but the reducer needs an operation ID for both intent and commitment. An integration adapter should quarantine an unresolved operation for reconciliation. A generated correlation label is no substitute for the original business key.

## C.5 Compatibility and change checks

Whether adding an optional field remains compatible depends on whether consumers reject unknown fields. Renaming fields or changing units, enumerations, or terminal-state semantics generally requires an explicit adapter. Read-time upcasting alters only in-memory interpretation and never overwrites immutable historical events. New consumers encountering an unrecognized major version require an explicit rejection, migration, or degradation path.

For example, the current Chapter 15 memory schema rejects additional properties. Consider a future producer that adds `revoked_at` to signal a withdrawal. The old schema will reject this record. A permissive adapter that drops the new field before validation could make the record pass while removing the withdrawal itself.

The producer and consumer must agree on how withdrawals are represented before accepting the new version. When a required restriction cannot be represented, preserve the original record and withhold it from use until a compatible reader is available. A compatibility test needs a revoked example as well as an active one.

A unit conversion is meaningful only after the quantities have been identified. Chapter 14’s `budget_minor` is a budget ceiling. Chapter 34’s `amount_yuan` is a requested amount in whole yuan. Even in a CNY transaction the two fields play different roles. For a ceiling of 250 fen and a request for 3 yuan, compare 250 with 300 in fen. Copying the ceiling into the amount field would turn 2.50 yuan of budget into a 250-yuan request.

Terminal states depend on the object. The Chapter 23 session reducer recognizes `completed`, `cancelled` and `failed` as terminal. The Chapter 19 coordination board closes a job as `closed`, `cancelled` or `escalated`. Escalation stops automatic assignment without asserting that a person has completed the business task. An adapter must preserve that distinction and must not dispatch an unknown state to a default retry path.

These examples suggest three checks for an adapter. Does it preserve restrictions on use? Does each quantity or state retain its meaning? Can a historical effect still be traced to the original operation? A structurally valid output can fail any of the three.

At a minimum, cross-chapter integration tests must cover valid payloads, missing fields, unknown fields, legacy versions, duplicate identifiers, conflicting content under the same identifier, stale state versions, results from an earlier generation, and uncertain external effects. Each test record must bind the producer schema version, consumer adapter version, upcaster version, input fixture, and observed verdict across both expected-pass and expected-reject fixtures. Compatibility claims belong only to the specific release scope backed by reproducible evidence; the semantic mappings in this appendix do not by themselves guarantee compatibility across arbitrary implementations.
