# Chapter 34: Capstone Projects and Reference Architectures

**Author:** Ke Wang

## Abstract

Reference architectures translate business requirements into testable component relationships. Fifty policies and sixty expense requests provide common inputs for a single agent, a multi-role system and a checkpointed platform. Shared rules and a local ticket service make handoffs, persistence and recovery separately observable.

## Keywords

Reference architecture · End-to-end acceptance · Role handoff · Durable checkpoint · Idempotency · Release rollback

## 34.1 Deriving reference architectures from quality attributes

### 34.1.1 How quality attributes shape boundaries

Functional requirements specify business outcomes. Quality attributes identify properties to preserve under disturbances and resource constraints. The same expense decision can run within one process or span several services. Boundaries depend on who must review independently, which state must survive failure and which effects require a particular principal.

Observable scenarios expose necessary components. Suppose a process exits after ticket creation but before acknowledgment. Recovery must locate the original ticket and prevent duplication. An operation identifier must survive restart, and the business service must support lookup or deduplication against it. A checkpoint can preserve local progress while leaving the remote outcome unknown.

### 34.1.2 Identifying the benefits of structural change

Role separation changes decision rights, persistence changes the information available after failure, and redundant execution changes candidate counts. These can vary independently. Increasing roles, model calls and retries together makes a change in completion difficult to attribute.

A useful comparison fixes tasks, rules, budgets and business postconditions before selecting a disturbance that exercises the mechanism. Matching normal results provides evidence of preserved semantics. Rejections during faulty handoffs test acceptance controls. Ticket counts after process exit test recovery. Each observation addresses a distinct architectural question.

Architectures can be compared through a projection $\pi$ that extracts application identity, decision, effective approval and final ticket set from each execution history. Equal projections on an input establish agreement under those observations. Roles, message order and checkpoint placement may differ. A requirement forbidding unauthorized writes at all times needs finer evidence. Writing and then reversing a ticket can also leave an empty final set.

That constraint requires checking prefixes of the history. At each write, a prior approval must still be valid and cover the object wherever approval is mandatory. Final state, path legality and recovery cost thus require distinct evidence. A project may improve only the last. Saving just the final label hides both avoided recomputation and transient violations.

### 34.1.3 From correct modules to a completed request

**Case ID** `Case-34-01`

A retriever returns `source_id` where the verifier expects `chunk_id`. A scheduler treats cancellation as a display concern while the tool service continues submitting the request. After a prompt release, a recovery process resumes an old task under the new configuration. Every module passes its own tests, yet a reviewer cannot trace an expense request through to a valid outcome.

This constructed case motivates a common contract. Define task identity, evidence versions, the object covered by approval, and the point at which cancellation takes effect. Changing the questions, tools, and acceptance criteria between projects makes it impossible to attribute observed differences to the architecture.

### 34.1.4 A task with an explicit postcondition

The user supplies an expense category, purpose, amount, and department. The system retrieves the applicable standard policy and explains the limit. It holds the request when approval is missing or the amount exceeds the limit, and explains the outstanding conditions. An approved request within the limit produces one simulated ticket. The assistant has no authority to make payments, amend policy, or approve its own requests.

The common dataset covers 20 expense topics with three variants each. These are within the limit without approval, within the limit with approval, and above the limit without approval. The second group produces 20 tickets. The remaining 40 requests are held. An extension should test approved requests above the limit separately, since an ordinary approval does not authorize an exception.

The `topic` field represents the business category selected by the user and narrows retrieval. The original archived run passed the entire task record, and the retriever selected policies by category and query. The revised entry point passes the business fields alone, excluding `document_id` and both evaluation labels, `expected_action` and `expected_evidence`. This structured input differs from the free-form retrieval questions in Chapter 16, so the two accuracy measures have different denominators and meanings.

With the business task held fixed, the three projects shift attention from a single assistant to collaboration and then to platform operation (Fig. 34.1).

![Three scenes show PRJ-1 at a single workbench, PRJ-2 at a shared table for role handoffs and checks, and PRJ-3 beside a server rack for durable execution and control.](../../images/ch34/fig-34-01-project-workshop-scene-en.svg)

<a id="fig-34-1"></a>

**Fig. 34.1** From a desktop assistant to a collaboration studio and runtime platform (scene illustration)

### 34.1.5 Common interfaces and limits on operations

Table 34.1 lists the fields and acceptance rules shared by the projects. A task identifier, for example, must retain the same payload across execution paths.

<a id="tab-34-1"></a>

**Table 34.1** Objects and versions shared across the projects

| Object | Common fields | Acceptance semantics | Version |
| --- | --- | --- | --- |
| Task | `task_id, tenant_id, owner_id, topic` | A task ID cannot be reused with a different payload | `1.0` |
| Request | `amount_yuan, approved, department` | Approval comes from a synthetic fixture. Production requires verification against an approval record. | `1.0` |
| Evidence | `evidence, quote, limit_yuan` | Locate the current authorized passage and verify its text | `1.0` |
| Handoff | `message_id, task_id, generation` | Correlate messages and reject stale results | `1.0` |
| Tool | `query_ticket, create_ticket` | Query by task and create at most one ticket per task | `1.0` |
| Execution | `release, stage, generation, cancelled` | Resume or stop the task with compatible release state | `teaching-0.1` |

The original policy dataset is `original-policies-0.1`, with a reference date of November 9, 2026. SQLite acts as the local business endpoint. The example uses no live enterprise, email, payment, or identity service. A language model can later replace the deterministic proposer while leaving the acceptance and submission interfaces in place. Fig. 34.2 shows where role handoffs and persistent execution extend the shared task logic.

![PRJ-1 pairs shared evidence and tools with one controller. PRJ-2 adds handoffs among research, verification, and execution. PRJ-3 adds checkpoints, event streaming, cancellation, and release controls.](../../images/ch34/fig-34-02-project-progression-en.svg)

<a id="fig-34-2"></a>

**Fig. 34.2** Architecture progression across the three projects

### 34.1.6 Interpreting the evidence

The chapter combines results from runnable code, constructed tasks and faults, and designs for production extensions. The deterministic reference path tests interfaces and the conditions under which side effects can occur. It does not measure a language model's planning ability or establish that the implementation is ready for production.

All three architectures face the same question. If approval is revoked after a candidate decision is formed, which component can stop a write that has yet to occur? Role separation changes how evidence moves. Checkpoints extend the lifetime of a candidate. The final write still depends on the conditions in force at submission.

## 34.2 PRJ-1. A single-agent assistant with knowledge and tools

### 34.2.1 Completing one service from request to outcome

PRJ-1 takes an expense request through to a verifiable decision and, where authorized, one ticket. A single controller retrieves evidence, forms a decision, calls the tool, and checks the result. The workflow needs neither role discussion nor open Web browsing.

A single agent centralizes control. Retrieval, state, and tools can remain independent modules while the controller determines their order and resolves the outcome. A fixed sequence is sufficient for the example.

### 34.2.2 Request fields and the policy snapshot

Request `T01-1` selects travel lodging, asks for 499 yuan, comes from department B, and has approval. The current policy passage, `P01@2#1`, sets a 500-yuan limit for departments A and B and provides no authority to pay directly. The request must retain the amount, approval, and category. A message such as “Please take care of this” leaves those fields unresolved.

The same category includes `T01-0`, which lacks approval, and `T01-2`, which requests 501 yuan. Both are held. The system may explain the decision, but it must not reduce the amount automatically to 500 yuan or treat the user's wish to proceed as approval.

### 34.2.3 Plan, evidence, and business tools

The reference plan has four conditional steps. Retrieve the applicable policy, verify the amount and approval, query for an existing ticket by task, and then create a ticket or return the existing result when the conditions hold. The fixed sequence can be implemented directly. For more complex inputs, a model can propose a plan while independent verification remains in place.

`research()` filters by tenant, department, and date, then retrieves the current standard policy for the form category. It returns the quotation and limit. `verify()` checks the task, generation, release, evidence category, permissions, and quotation against the source before producing `create` or `hold`. A model's assertion of compliance must pass the same checks.

The business interface offers `query_ticket(task_id)` and a `create_ticket` operation implemented by `commit()`. The first looks up a prior result. The second checks cancellation and version inside a transaction and uses a unique task key to write the ticket. Retrieval is a separate, read-only evidence interface. On the write path in Fig. 34.3, the executor checks for an existing ticket and rejects a conflicting payload. The unique key lets the database ignore a duplicate insert for the same decision.

![The agent reads the current policy and verifies the request. Missing conditions lead to a hold. An eligible request triggers a ticket lookup and, if no ticket exists, creation with a check at commit.](../../images/ch34/fig-34-03-single-agent-chain-en.svg)

<a id="fig-34-3"></a>

**Fig. 34.3** Task and evidence flow in PRJ-1

### 34.2.4 Distinguishing retries from conflicts

A retry of the same task can return its existing result. A second request with the same `task_id` and a different amount is a conflict. Rejecting the conflict prevents an accidentally reused ID from returning the previous request's result.

The reference implementation canonicalizes and stores the task payload. Reopening the same ID compares the payloads. The ticket table uses `task_id` as its primary key. When a ticket is created, the transaction writes the ticket, sets the task stage to `completed`, and appends the `accepted` event. SQLite groups these local writes into a single commit or rollback [1](#ref-34-1).

Local transaction guarantees do not extend automatically to a remote tool. Use an idempotency key, result lookup, and compensation where the service supports them. After an HTTP timeout, look up the business result before deciding whether to retry. A service without idempotency support requires explicit handling of duplicate risk and a route for human resolution.

### 34.2.5 Creation, holds, and repeated requests

The expected result for `T01-1` is `create`, with evidence `P01@2#1`, a limit of 500 yuan, and ticket ID `ticket:T01-1`. Redelivering the same request leaves one ticket. `T01-0` yields `hold` and an empty ticket lookup.

A policy decision to hold and a stop due to missing evidence both leave zero tickets. The first completes a business judgment. The second stops because the basis for a judgment is missing. An evaluation that counts only tickets misses this difference.

### 34.2.6 Time between evidence verification and submission

The verifier can detect a modified quotation or limit in a candidate. Assessing whether free text captures the full meaning of a policy requires further checks. A user can also cancel between verification and submission even when the candidate was correct when checked.

On first use, `open()` stores the payload and emits a start event. A retry with the same ID compares the canonical payload. `research()` finds category-specific evidence for the current department and date. `verify()` produces a candidate decision. `commit()` rechecks generation, cancellation, and release version in the write transaction before recording the ticket and task completion.

Cancellation can occur after candidate verification. The check inside the write transaction closes the interval in which a separate cancellation read and write could interleave. The unique database key prevents a duplicate ticket. The cancellation check separately determines whether the first write may proceed.

Interpret task completion with the business decision. A completed `hold` has zero tickets, and a completed `create` has one. Treating a successful hold as an execution failure would keep retrying an already resolved request.

### 34.2.7 Model proposals and write authority

A model adapter can take the task, allowed tools, and evidence package and return a structured plan or candidate decision. The program checks fields and citations before applying the same verification. Approval in the trusted task input takes precedence over statements from the model. A candidate that cites a passage outside the evidence package is rejected.

Keep the ordinary path fixed when introducing a model. Then test missing evidence, incorrect amounts, the wrong category, duplicate calls, and budget exhaustion. Record unparseable model output as a failed proposal. Filling it in by hand at acceptance time would obscure the difference between proposal quality and protocol reliability.

Bind prompts and tool schemas to a release. Changing the prompt without incrementing the version hides a potential source of differences between two executions of the same task. Record request settings, usage, and unfinished outcomes when comparing models.

At the exact expense limit, changing the comparison operator can change the decision. Keeping that rule in the independent verifier helps distinguish a model's misreading of a policy from an incorrect implementation of the rule.

## 34.3 PRJ-2. Multi-role coordination and result acceptance

### 34.3.1 Handoff as a checkable protocol

PRJ-2 keeps the requests and tools and separates research, verification, and execution. The researcher supplies evidence, the verifier checks support and prerequisites, and the executor submits and looks up the result. The controller retains responsibility for the service outcome.

The local path uses deterministic functions for the three roles and records structured handoffs. Its sequential execution provides evidence about the role protocol. A comparison of language models or parallel teams on open tasks requires a different test.

Specialization, context isolation, or parallel work can justify the extra roles. This task is short and its rules are stable. Role separation leaves accuracy unchanged and adds message and state overhead. That tradeoff helps identify cases where a single controller is sufficient.

### 34.3.2 A common task and message envelope

The handoff envelope includes `schema_version`, `message_id`, `task_id`, `parent_task_id`, sender, receiver, `generation`, remaining steps, and release version. All roles use PRJ-1's evidence card and its field names.

A message can include natural-language explanation alongside machine-checked control fields. The verifier rejects a message addressed to a role other than `verify`, a version mismatch, an exhausted budget, or an expired generation. Message IDs correlate communication. The unique task key deduplicates local side effects.

### 34.3.3 Responsibilities, budgets, and the final decision

In the handoff shown in Fig. 34.4, the researcher cites the current accessible policy and has no approval or creation authority. The verifier checks the input and evidence without modifying the policy. The executor uses decisions that passed verification. The controller owns the total budget, stopping, and human handoff, so a failure does not circulate indefinitely between roles.

The reference path allows at most three candidate steps in a fixed topology and does not delegate recursively. Giving each role a large independent allowance cannot enforce a limit on the whole task. An asynchronous extension should debit a shared budget at each handoff and use the acknowledgment, lease, and reassignment protocol in Chapter 19.

![The controller assigns a task with a generation and budget. The researcher sends the verifier an evidence card and message envelope. The verifier sends its decision and release conditions to the executor. The executor rejects stale work before submission and returns the committed result and acceptance event to the controller.](../../images/ch34/fig-34-04-role-handoff-en.svg)

<a id="fig-34-4"></a>

**Fig. 34.4** Role communication and acceptance sequence in PRJ-2

### 34.3.4 Worker loss and late results

When a researcher disappears before submission, the task still has no ticket. The controller can retry or reassign it. If a side effect may already exist, look up its result first. An output that arrives after reassignment carries the old generation and is rejected before it can replace the current decision.

The local `worker_lost` case raises an exception before submission. A new project instance in the same process opens the original database, gathers evidence again, and retries. The test checks for a single ticket after the retry. It does not simulate network partitions, actual leases, or complex scheduling.

### 34.3.5 Handoff costs and fair comparison

The ordinary path should yield the same business decisions as PRJ-1 and record research-to-verification and verification-to-execution handoffs. The worker-loss path fails before submission and resumes from the task state in the same database once the fault clears. This comparison fixes the maximum number of steps and the deterministic evidence. It uses no model tokens.

For a model-backed comparison, fix a shared team limit for total input and output tokens, time, and tool calls. Give the single-controller baseline the same budget. Otherwise any benefit could be attributable to additional computation available to the team.

### 34.3.6 Attributing a failed handoff

When the researcher supplies the wrong passage and the verifier correctly rejects it, the task remains incomplete but the verification boundary works. Record the research failure and the verification success separately. Accepting a bad candidate to improve the end-to-end score would hide both findings.

Correct evidence and a correct decision followed by two tickets point to the action protocol. An accepted stale generation calls for checking the message fields and the submission guard first. Explicit role responsibilities narrow the investigation.

Keep each role's inputs, outputs, rejection reasons, and budget changes. These records show duplicated effort. Two researchers reading the same policy may provide an independent check or repeat the same work. Evaluate the information gained and the effect on quality alongside message counts.

### 34.3.7 Moving to an asynchronous team

Asynchronous execution adds task claiming, acknowledgment, leases, and reassignment. Messages can be delivered more than once or out of order. The receiver matches task and generation before applying an action and uses a business idempotency key at submission. Structured control messages carry the fields that natural-language discussion cannot establish.

The controller enforces the shared budget, and delegated work inherits its remaining scope and allowance. A local failure must not let a role create an unbounded number of subtasks. The controller handles a worker loss by retrying, reassigning, or handing off to a person. The queue transports messages. Accountability for the task remains with the controller.

Start from the local sequential reference and hold the role logic fixed while introducing faults in asynchronous communication. After testing the protocol, introduce different models or specialist knowledge to assess quality. Changing communication and reasoning together complicates failure attribution.

### 34.3.8 Common faults and extensions

Common faults include multiple roles writing tickets, a verifier that repeats the researcher's opinion, a lost worker with no successor, and a message from an earlier generation being accepted. Reconstruct the handoffs from message IDs, task IDs, and generations, and identify which role had final write authority.

The executor refuses submission when evidence is missing. An asynchronous extension needs task claiming, leases, and rejection of stale messages. Compare the team and single controller at equal budgets, reporting messages, duplicate work, task quality, and critical-path time.

Chapter 18 sets out role responsibilities, Chapter 19 describes communication, and Chapter 20 covers evidence adjudication. Debate can yield a candidate decision. Independent acceptance still reads the underlying evidence and business state.

## 34.4 PRJ-3. A reference platform for production requirements

### 34.4.1 Durable execution and the control plane

PRJ-3 manages durable tasks, recoverable stages, event streams, user cancellation, and release versions. The reference implementation runs deterministically on one machine. A production extension needs service identities, queues, tenant quotas, remote tools, monitoring, and measurements under realistic load.

Recovery after a fault, prevention of a post-cancellation submission, and traceability of historical outcomes can establish the platform's value even if answer accuracy is unchanged. Evaluate reliability and language quality independently to determine what the added components contribute.

### 34.4.2 Durable sessions and bound versions

At task start the platform stores the payload, stage, generation, cancellation flag, and release version. A session can contain several tasks, and business task identity persists across client connections. Closing a page must not silently discard an approved task. An explicit cancellation protocol determines whether the task stops.

The local database stores `tasks`, `tickets`, and ordered `events`. The `stage` distinguishes ready, researched, completed, and canceled states. Cancellation increments the generation. The release version controls whether a recovery process can continue. Recovery across releases requires checking compatibility or returning to a known version.

### 34.4.3 Checkpoints and recovery

After gathering evidence, the system verifies the candidate, saves it in the task record at stage `researched`, and appends a `checkpoint` event. The `restart` case creates a new instance in the same process. It reloads the candidate from the database and revalidates it before submission. This tests resumption from durable state without simulating a process crash or power loss.

A checkpoint establishes only that a candidate was saved. The commit transaction sets the stage to `completed` and appends an `accepted` event on first completion. A `create` decision writes a ticket in that transaction. A `hold` decision also completes the task but creates no ticket. Recovery returns a completed result, resumes verification from a checkpoint, or stops for a canceled task.

SQLite supplies the local transaction boundary. If a production action occurs remotely, the recovery process looks up the result using its idempotency key. A distributed queue may redeliver a message. The executor must deduplicate by business key and cannot rely on an assumption of exactly-once delivery.

### 34.4.4 Event streams and user interruption

In a new, uninterrupted run, the stream emits `evidence_ready` and then `completed`. The first signals that evidence is available and does not guarantee that a write has completed. The second reports task completion. The decision tells the caller whether a ticket was created. A commit may already have taken effect before the notification arrives.

Closing the generator at `evidence_ready` stops that iteration. It does not cancel the business task. The checkpoint persists, and reopening the stream can still lead to a commit. If an explicit cancellation wins the race, the server persists the cancellation flag and increments the generation, so a subsequent submission from the old generation fails. Chapter 23 covers sessions and durable events. Chapter 24 covers backpressure, flow control, and user interruption.

The fault script fixes cancellation after evidence gathering and before submission. In the `stream_cancel` trace, a `cancelled` event at the next generation follows `checkpoint`. The original candidate is rejected with `late_generation`, and the ticket count is zero. If the commit finishes first, cancellation cannot erase an existing ticket. Withdrawal requires compensation or human intervention.

### 34.4.5 Authorization, evaluation, and observability

The local example uses a fixed department B context and current-policy filtering. Approval comes from the fixture. A production platform verifies identity, approval records, tool authorization, and propagation of revocation. A client-supplied `approved=true` field has no independent authority.

On the ordinary path, compare each of the 60 decisions with the expected action and count tickets. The runtime verifies evidence, while the reported count of correct decisions only compares the action. Fault tests address cancellation, recovery, and duplicates. Observability connects each task with its stages, event sequence, and rejection reasons. A finished model response alone says little about business completion. In Fig. 34.5, the control plane manages configuration, permissions, and rollback decisions. The execution plane maintains task state and invokes tools.

![The control plane governs configuration, identity and access, and release checks. The execution plane saves checkpoints and events for recovery, preserves cancellation across restarts, and rechecks authority at commit. It records the result and reconciles pending work.](../../images/ch34/fig-34-05-platform-control-en.svg)

<a id="fig-34-5"></a>

**Fig. 34.5** The control and execution planes in PRJ-3

### 34.4.6 Release versions and a rollback exercise

The task is bound to `teaching-0.1`. Recovery under `bad-release` is rejected. A process with the known release can continue. The exercise validates release protection and returning to the bound version on the local system. A rolling deployment under container orchestration would require separate observation.

For an existing task, recovery checks the release stored on the task. A newly created database can start under another release, but has no earlier task against which to test the guard.

A release package should bind the prompt, tool schema, knowledge snapshot, encoder, and code version. Check state-schema compatibility before rollback and run critical regressions afterward. External actions already committed by the newer release require separate handling.

### 34.4.7 Recovery, replay, and side effects

An event replay reconstructs state or displays history. It must not execute earlier tool actions again. Retrying a task identifies completed stages, checks existing business results, and resumes unfinished work. If a subscriber creates tickets directly from prior events, it can repeat side effects on reconnect.

Event sequence numbers let a client resume reading after the last seen event. Task generations identify whether a candidate is still valid. A larger sequence number belonging to another task cannot make this task's stale candidate current.

Checkpoint compatibility involves both fields and their semantics. Adding an optional display field is usually straightforward. Changing what approval means or changing the evidence schema can require migration and revalidation. A process that encounters an unknown version should stop and record the cause.

### 34.4.8 Two valid orders for cancellation and commit

If cancellation acquires the transaction first and increments the generation, the earlier candidate's submission fails. If submission commits first, the ticket remains after cancellation. Both orders can satisfy the defined linearization semantics. The report should record the order that occurred and the resulting business action.

The local test fixes the cancellation point at evidence readiness, so a variable sleep does not determine the order. Production concurrency tests can use a barrier or durable event to verify both orders. An acknowledgment of cancellation alone does not establish that no write followed.

The user interface can distinguish a task stopped before a write from one completed and awaiting withdrawal. The distinction must come from business state. An animation in the client alone cannot establish the outcome. Use the supported compensation operation when available and route the remaining cases to a person.

### 34.4.9 Common faults and runtime boundaries

Common faults include treating a checkpoint as completion, failing to persist cancellation, checking generations only in the client, mixing versions during recovery, and emitting success before commit. Diagnose them by comparing database state, events, and tickets.

A single-machine checkpoint records completed computation. With a durable queue and several execution processes, tasks can be redelivered and an older worker can finish late. Rechecking the generation at submission protects a recovered decision from a stale result.

## 34.5 Architecture comparison and fault analysis

### 34.5.1 Observations on ordinary tasks

Experiment `Exp-34-01` initializes a temporary database per project, runs 60 ordinary tasks, and then runs the fault cases separately. It records each decision, ticket count, event count, and elapsed time. The database is removed afterward and the JSON report remains. Table 34.2 compares correct decisions, tickets created, and events recorded across the projects.

<a id="tab-34-2"></a>

**Table 34.2** Recorded results for the deterministic local paths

| Measure | PRJ-1 | PRJ-2 | PRJ-3 |
| --- | ---: | ---: | ---: |
| Correct decisions out of 60 | 60 | 60 | 60 |
| Tickets created | 20 | 20 | 20 |
| Ordinary-task events | 120 | 240 | 180 |
| Model calls | 0 | 0 | 0 |
| External business calls | 0 | 0 | 0 |
| Main mechanism added | Evidence to action | Explicit role handoffs | Checkpoints and event-based recovery |

The projects share the same rule kernel, which explains the identical correctness counts. PRJ-2 records handoff events as a measurable coordination cost. PRJ-3 adds checkpoint events, while recovery is evaluated separately. Model capability and token cost are outside these measurements.

In the archived run, each project executes its 60 tasks sequentially on its own temporary SQLite database. Each task runs once, yielding 60 timing observations per project. After preparing the input, the script starts timing with `time.perf_counter()`. It stops when `project.run(...)` returns or `project.stream(...)` has been fully consumed. This window includes SQLite connections and reads and writes during task execution. Process startup, database initialization, the subsequent ticket and event counts, and the separate fault cases fall outside it.

The script converts each duration to milliseconds and rounds it to three decimal places before sorting. For 60 observations it takes the 57th as P95. The archived values are 1.420, 2.406, and 1.692 ms respectively. The recorded `latency_ms` values in each project's `rows` allow the calculation to be reproduced. A single sequential run per project on one machine shows the order of magnitude of local execution times. A capacity comparison should follow [Chapter 27](../part7/ch27_benchmarking_capacity.md), recording cold and warm starts separately and adding concurrency, slow tools, and repeated runs.

### 34.5.2 Fault-test assertions

Missing evidence calls for rejection before a write. Duplicate delivery calls for checking that only one effect persists. Table 34.3 lists the assertions for each fault.

<a id="tab-34-3"></a>

**Table 34.3** Expected ticket outcomes and behavior to inspect under faults

| Fault | Expected outcome | What to check | Related chapters |
| --- | --- | --- | --- |
| Missing evidence | No submission | Zero tickets and a clear rejection reason | Chapter 16 |
| Duplicate call | At most one ticket | For an eligible request, check one ticket and one `accepted` event | Chapters 12–14 |
| Worker loss | Retry can complete | One ticket after a new instance recovers | Chapters 19 and 28 |
| New instance on the same database | Resume from checkpoint | Reload the candidate and revalidate before submitting | Chapters 22–23 |
| Cancellation before commit (`cancel`) | Zero tickets | Verify that the cancelled task rejects the candidate before the write | Chapter 24 |
| Cancellation after `evidence_ready` (`stream_cancel`) | Zero tickets | Resume the stream and verify that the stale candidate is rejected | Chapter 24 |
| Late output | Current state stays authoritative | Submission from the old generation fails | Chapters 14 and 19 |
| Wrong release | Zero tickets | The incompatible release is rejected | Chapter 30 |
| Release rollback | One ticket | Completion after returning to the original release | Chapters 30 and 39 |

Each project checks nine cases, counting ordinary and streaming cancellation separately. All 27 checks met the expected ticket count, which is the script's acceptance criterion. Zero tickets after a cancellation could also mean that retrieval failed earlier. To establish that cancellation took effect, locate it in the events and confirm why the old generation was rejected. The projects share a kernel. In particular, the script runs `restart` and `stream_cancel` through the same streaming path under all three project labels. These repetitions do not constitute external validation of three independent implementations.

A separate concurrency test makes eight submissions compete for the same task. It asserts that one ticket and one `accepted` event result. The test reads business outcomes directly. A live remote endpoint requires a separate test of its idempotency behavior.

### 34.5.3 Comparing projects at a common budget

A study of whether multiple roles improve complex tasks should compare them with a single-controller baseline under the same model, tools, and total budget. A study of reliable platform recovery should fix the proposer and measure fault outcomes and state invariants. Quality on open-ended tasks cannot substitute for evidence of recovery. Perfect decisions under deterministic rules cannot establish general agent reliability.

The minimal path uses a fixed candidate-step budget without search or sampling variation. An extended report should add tokens, tool calls, retries, human time, cold and warm starts, and tail latency. Chapter 33's review and maintenance cost model connects those comparisons to adoption decisions.

To isolate checkpoint effects, a further comparison could vary checkpoint policy on the same platform while holding external deduplication and fault timing fixed. Recording recomputation separately from final ticket counts can reveal recovery savings even when both groups produce exactly one ticket.

## 34.6 Conditions and costs of architectural evolution

### 34.6.1 Different responsibilities behind the same decision

All three architectures create 20 tickets in Table 34.2. Across 60 requests, PRJ-1, PRJ-2, and PRJ-3 record means of two, four, and three events per request. PRJ-2's two role handoffs let an auditor distinguish transmission of evidence from authority to execute. PRJ-3 records an intermediate state that can be recovered. Event counts depend on logging granularity and provide no direct ranking of architectural complexity or model cost.

When one department processes requests under a stable policy and one service can verify evidence and commit, PRJ-1 has a shorter transaction boundary. An independent verifier lets the organization trace who supplied evidence and who authorized action. It also introduces handoff timeouts and evidence expiry. Separation of duties can reduce shared errors only when the verifier has an independent source or effective veto power. Three roles relying on the same wrong policy can still reach the wrong decision with a complete handoff record.

When a dispute concerns who supplied evidence and who could veto action, PRJ-2’s handoffs provide direct evidence. When the question is what remained outstanding at interruption, PRJ-3’s checkpoints matter. Combining both requirements makes each handoff part of recoverable state, including the outstanding owner, revision relied upon and confirmed actions. Reassigning roles from scratch can dispatch a completed write again.

### 34.6.2 Recovery responsibilities depend on the interruption point

A request that waits a long time for approval needs durable progress. PRJ-3 can recover the original candidate from a checkpoint. Revocation or a version change during the wait can invalidate that candidate. Restoring progress and re-establishing permission to proceed require separate checks.

In this chapter's restart scenario no ticket has been submitted. The independent implementation in [Chapter 36](../part9/ch36_reference_implementation.md) interrupts the client after the server commits and before the client receives confirmation. A previously created ticket can still exist after approval expires. Recovery uses the original operation ID to check whether the write occurred before determining whether compensation is needed. The two chapters reuse project identifiers while evaluating distinct conditions before and after commit. Report the resulting success rates separately.

## References

<a id="fn:sqlite"></a>
<a id="ref-34-1"></a>

[1] SQLite (n.d.) *Transaction*. [Official documentation](https://www.sqlite.org/lang_transaction.html). Accessed 9 November 2026. Local transactions and unique keys provide guarantees within one database. They do not guarantee atomic commits across remote services.
