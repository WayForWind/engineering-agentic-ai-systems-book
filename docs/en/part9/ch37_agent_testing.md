# Chapter 37: Agent Unit, Integration, and End-to-End Testing

## Abstract

Agent testing maps business requirements to independently observable states and events. This chapter compares control across unit, integration and end-to-end tests, examining doubles, timing perturbations and business postconditions. Thirty fixed fixtures and a duplicate-ticket comparison exercise writes, rejection, retries, recovery and cancellation within the local reference implementation.

## Keywords

Unit testing · Integration testing · End-to-end testing · Test fixture · Business assertion · Regression testing

Tests and fixed fixtures are in `examples/ch37/` and the shared implementation under test is in `examples/ch36/`. Original code, fixtures, and figures use the repository's MIT license.

## 37.1 Test levels and business oracles

### 37.1.1 Controllability, observability and test oracles

A test must establish an initial state, apply a stimulus and judge what changes. Controllability determines whether the target branch can be reached consistently. Observability determines whether its consequences can be distinguished. A test oracle derives an expected judgment from specifications or independent facts. If the oracle and implementation call the same erroneous policy function, the test may pass consistently while remaining blind to that error.

Unit tests can construct boundary values directly and isolate local transitions. Integration tests retain interactions that expose serialization, transaction and retry errors. End-to-end tests start at a user-accessible entry point and evaluate the promise of the complete path. Precise fault timing becomes harder as the environment grows. A property often needs checks at multiple levels, one to trigger a defect reliably and another to establish that the assembled system enforces the constraint.

Let $k$ denote a business-intent identity independent of attempt-level keys, let $N(k,t)$ count all creations attributable to business intent $k$ through time $t$, and let $S(k,t)$ count the records for intent $k$ still surviving in `tickets` at time $t$. An operation permitting one creation requires $N(k,t)\leq1$ at every instant. If a legitimate request must also complete before deadline $T$ ($t' < T$, matching `now >= deadline` rejection) under available dependencies, it requires $N(k,T)=1$, while separating the creation deadline from the client verification deadline. An implementation that performs no writes satisfies the first condition while violating the second.

Checking only surviving rows ($S(k,T)=1$) misses a hidden defect in which a service creates a ticket twice and deletes one copy. At acceptance time the live table contains one row ($S(k,T)=1$), yet the external world has undergone two creations ($N(k,T)=2$), which can still trigger duplicate notifications, double billing, or broken audit trails. A cumulative creation count therefore requires an independent append-only history rather than inference from a mutable state table.

Retries make this distinction consequential. Several transmissions may represent one operation whose stable identity lets a recipient reuse a result [1](#ref-37-1). Assertions over call counts alone conflate ordinary retries with duplicate business effects.

In `test_behaviour.py`, a separate connection queries two tables independently: it reads tenant, `operation_id`, `payload_json`, and `approved_digest` from `tickets` to verify $S(k,T)$ and business fields, and it counts `kind='created'` entries in `service_events` to verify $N(k,T)$, avoiding inner joins that hide deleted operations and avoiding inferred deletion counts without explicit `deleted` events.

When multiple operations share one store or a faulty client rotates keys, per-key counts or table-wide totals alone still leave blind spots. A key-rotating client creates two distinct `(tenant, operation_id)` keys with count 1 each while producing two creations for the same business intent $k$; similarly, if task A omits its write while task B creates two duplicates, table totals both equal 2. Acceptance must therefore check intent-to-key mapping, per-key counts, and per-intent cumulative creations together.

At the schema level in the shared reference implementation, `tickets` persists `(ticket_id, tenant, operation_id, payload_digest, payload_json, approved_digest, created_at_ms)`, where `payload_json` stores business fields (`task_id`, `amount`, `policy_version`, and related flags), `payload_digest` holds the canonical digest of that payload, and `approved_digest` records the payload digest covered by the `Approval` grant (verified against `payload_digest` upon insertion).

`service_events` persists `(sequence, kind, details_json)`, storing `tenant`, `operation_id` (and `ticket_id` for `created`) inside `details_json` rather than repeating the approval digest, and linking back to `tickets` through `(tenant, operation_id)` and `ticket_id`. Counting `kind='created'` versus `kind='replayed'` entries separates legitimate retry recovery (1 created, 2 replayed) from 1 surviving row backed by 2 creations.

When production services archive or prune `service_events` after a retention window such as 30 days, distinguish post-hoc audit archives from runtime deduplication: an append-only audit archive preserves historical evidence across retention windows, whereas preventing late retries from creating duplicates after event pruning requires durable deduplication with atomic checks and uniqueness constraints on the write path.

### 37.1.2 Two green checks and conflicting evidence

The policy assistant checks an application and calls the ticket service. The service writes a ticket, but the response is lost before it reaches the client. Seeing no success, the client retries with a new operation ID. The service treats it as a new request and creates an identical ticket. The assistant says “completed” and a test for those words passes. The database holds two tickets.

The client represented two attempts on one intent as separate operations. The service cannot tell from the amount and description whether a duplicate was intended. A caller should keep a stable request ID and define how to handle equal and different payloads under that ID. The AWS Builders' Library discusses request intent, duplicate detection, and parameter mismatches in idempotent APIs. [1](#ref-37-1)

This chapter includes a runnable controlled comparison. The intentionally faulty client changes IDs and creates two rows. The repaired path persists its ID, interrupts after commit, and recovers one row. Both paths report `completed`, but independent business acceptance fails on the first and passes on the second. This directly tests whether the test can detect the fault.

Separating the two runs across four observation points explains why two green checks can contradict each other. At the first point, the assistant reply reports completion in both runs; at the second point, the client session status reaches `completed` in both runs. Only at the third point (reading `tickets` independently) and fourth point (counting `created` rows in `service_events`) does the faulty path expose 2 tickets and 2 creation events while the repaired path holds 1 ticket and 1 creation event. Tests restricted to the first two points cannot detect duplicate writes.

Tracing both runs along a five-step timeline highlights the exact point of divergence. At step 1 the client submits the ticket request; at step 2 SQLite commits ticket 1 alongside a `created` event; at step 3 the response is lost before reaching the client. At step 4 the two implementations diverge: the faulty client generates `bad-attempt-2` and forces a second insert, whereas the repaired path reuses the original operation ID to look up the committed ticket and verify postconditions without writing again. At step 5 an independent connection reads both tables and fails the faulty run while passing the repaired one.

### 37.1.3 Final text reveals one part of the result

An agent run crosses proposal, authorization, tool request, external effect, session status, and user feedback. Text reveals only the user-facing output. An agent can describe the right policy and update the wrong object. A 200 response can acknowledge asynchronous acceptance without completing the write. The client may mark completion with no ticket persisted. Locate the actual business outcome and check it independently.

Three examples of false positives illustrate this observability gap. First, a fluent reply may cite 250 units and the active policy clause accurately while the underlying tool call wrote to the wrong tenant or amount field, passing text checks without detection. Second, an HTTP 202 response indicates acceptance for processing, not completion, and the meaning of an HTTP 200 response depends on the API contract, so neither replaces durable business evidence.

Third, `ReplyGate` instance-local deduplication can block duplicate messages within one process while a restarted worker still dispatches duplicates unless durable `Board` receipts are verified separately. In queue-driven multi-role workflows, tests must separate structured delivery checks from prose quality: verify persisted `Board` receipts carrying `message_id`, revision, and `assignment_epoch` alongside independent database checks so silent handoff drops cannot hide behind a plausible final summary.

Even for text, define acceptable variation. The same judgment can be phrased differently, so a full string comparison can fail on harmless edits. Missing a condition, citing an obsolete rule, or claiming an action that did not happen must fail even if most words match. Use separate deterministic structure checks and semantic evaluation.

Separating these two checklists reduces maintenance friction: ticket existence, numeric amount, `policy_version`, `approved_digest`, and cumulative creation count (`created == 1`) belong to deterministic assertions run on every commit, whereas explanation clarity, tone, and policy readability belong to offline semantic rubrics or human spot-checks. Mixing both into one string-equality check turns harmless wording edits into CI noise while allowing fluent replies to mask write defects.

Success here requires exactly one durable target ticket with the manually specified fields and a matching approval scope, and requires verification before client completion. Rejection, unknown results, and cancellation have their own state and side-effect conditions and need not end in completion.

The baseline tests use the sequential chain in Chapter 36. Queue tests cover the local persistent Board, role handoffs, and project closure. Test `ReplyGate` instance-local deduplication and durable Board receipts separately.

### 37.1.4 Deriving assertions from duplicate tickets

Two tickets for one business operation require a distinction among intent, attempts and effects. One intent may generate several network attempts, and the recipient may return the same receipt repeatedly. Requiring a single invocation rejects legitimate recovery. Checking only for a success response admits duplicates. The invariant concerns the correspondence between operations and durable objects.

Four adjacent cases form a discriminating idempotency assertion matrix. First, a fresh operation identifier should yield 1 ticket and 1 creation event on completion; second, resubmitting the same identifier and payload should reuse the existing ticket while keeping `created` at 1.

Third, a separate operation explicitly initiated by the user with identical content should create a second ticket where repeat applications are permitted, exposing accidental over-merging by content hash alone. Fourth, changing the amount or payload under the original identifier must trigger an explicit conflict rejection while leaving the original ticket untouched, preventing silent reuse from masking an unexecuted new request. Together, cases 3 and 4 also separate client-side key bugs from server-side deduplication bugs during triage.

A test suite covering only the first two cases can pass despite two serious defects: a service that mistakenly hashes business content as its unique key passes cases 1 and 2 until case 3 exposes merged independent requests, while a service that checks key presence without verifying payload digests also passes cases 1 and 2 until case 4 exposes silent parameter swallowing.

Keeping cases 2 and 4 deterministic requires canonicalized payload digests. Before computing `payload_digest`, sort JSON keys canonically, eliminate type ambiguities such as Boolean-as-integer coercion, and bind `policy_version` into the hashed payload. Skipping canonical key ordering can make legitimate replay in case 2 fail spuriously with `idempotency_conflict`, whereas omitting business fields allows a conflicting payload changing 250 to 260 in case 4 to pass undetected.

Unit tests can exercise identifier and content comparisons. Integration tests can discard a response after commit and rebuild the client. An end-to-end check can read final tickets through an independent query interface. Additional layers provide little independent evidence if all read the same client cache.

## 37.2 The test pyramid and objects of assertion

### 37.2.1 Faster feedback with clear boundaries

A unit test checks a small decision or contract with localized failures. An integration test connects real components and inspects interface composition, transactions, and error propagation. An end-to-end test starts at a public entry point and checks the business goal across the full path. Vocke's practical test pyramid organizes responsibilities and feedback costs, with proportions left to the project. [2](#ref-37-2)

For agents, explain which boundaries are connected. A model double alone does not make a test an integration test, and an `e2e` label does not show which production components are exercised. Document the real and substituted components, input boundary, and observation point.

The local design checks fields, versions, and message gates at the lower level, checks approval, idempotent writes, and session storage together in integration, and exercises the CLI, configuration, and cross-process recovery at the local end-to-end tier. Tracing a 350-unit claim requiring supervisor approval shows how each layer answers a distinct question: unit tests pin schema validation and threshold rules to confirm 350 falls in the approval-required range; integration tests run the real `Engine` with both SQLite stores to confirm a missing or expired `Grant` leaves zero rows in `tickets` and `service_events`; end-to-end tests invoke the public CLI to verify configuration loading, manifest digests, exit codes, and independent database readback together (Fig. 37.1).

Layering also governs feedback speed and fault-localization precision. Placing all 30 fixtures exclusively at the multi-process E2E tier slows every commit with repeated subprocess startup and directory setup, and blurs whether a failure stems from CLI parsing, schema validation, policy logic, or SQLite transactions. Keeping schema and rule checks in unit tests, authorization and persistence in integration tests, and entry-point recovery in E2E tests localizes regressions to one boundary on first failure.

![Responsibilities across agent test layers](../../images/ch37/fig-37-01-test-responsibilities-en.svg)

<a id="fig-37-1"></a>

**Fig. 37.1** Test pyramid and responsibilities. Lower layers give fast feedback on many boundary cases. Upper layers retain a few complete business paths. The shape illustrates organization rather than test counts or coverage. Original illustration based on published discussions of layered testing

### 37.2.2 Unit checks for contracts and decision boundaries

Test missing fields, wrong types, unknown fields, and obsolete schema versions. Because Python Booleans subclass integers, checking `isinstance(amount, int)` without excluding Booleans allows `amount = True` to pass as integer 1 into downstream policy branches, scattering contract failures across business logic. As in `SC-03`, rejecting a Boolean amount at the schema layer with `task_integer` produces a stable error code and keeps higher-level assertions focused.

Testing obsolete schema versions (`SC-05`) checks an upgrade-compatibility boundary. When a schema revision introduces a governance field and low-level validation still accepts older payloads, downstream code can populate missing keys with falsy defaults such as `requires_approval = False`, bypassing updated rules without detection. Failing closed on outdated `task_schema_version` values at ingress forces explicit migration.

Bind proposals to current task, revision, and assignment epoch. A well-formed reply from an old assignment is stale, tested separately by `CO-01` (wrong revision) and `CO-02` (old epoch). For the same message ID and content, `CO-03` verifies that the local message gate returns `false` as an idempotent no-op (neither accepted again nor rejected as a conflict); if decision content changes under that ID, it must reject the conflict (`CO-04`). Exercise both outcomes explicitly rather than hiding conflicting replays behind a generic duplicate test.

Test just below, at, and above policy thresholds. The hard amount cap and supervisor threshold cause different branches. For supervisor threshold 300 and cap 500, a minimal below/at/above boundary set spans `299`, `300`, `301`, `499`, `500`, and `501` alongside invalid-receipt and non-domestic negative cases; testing only `120` and `650` leaves off-by-one defects (`<= 300` written as `< 300` or `<= 500` written as `< 500`) undetected.

Guard against shared-oracle drift when writing these unit checks: if a test computes expected eligibility by invoking the same policy helper under test, an off-by-one bug swapping `>` for `>=` shifts expected and actual results together and stays green. Derive boundary expectations from independent specifications or handwritten literals rather than letting the implementation or model grade itself.

### 37.2.3 Integration checks for authorization and durable effects

Keep actual SQLite commits when testing how client and service work together. Missing approval, wrong tenant, mismatched digest, and expired approval must prevent a new write, leaving both ticket and `created` counts at zero. Inspect the service and persisted client state in addition to any exception: if a buggy path commits `INSERT INTO tickets` before checking grant expiry and then raises an exception, a test asserting only `pytest.raises` still reports green while leaving an unauthorized row persisted.

Replay with the same operation and payload returns the old result without a second ticket. The same operation ID with different payload must fail. Separate trusted tenants can use the same local ID independently. Integration tests pair two orthogonal tenant checks: `PA-02` verifies that tenant A presenting a `Grant` issued to tenant B fails with `approval_tenant` and zero writes, while `TO-04` verifies that tenants A and B sharing one local operation ID each create 1 isolated ticket without cross-tenant collision or lookup leakage.

The local driver supplies tenant identity, and deployments need separate login enforcement and permission tests for both writes and lookups.

Commit each service effect and its creation event together and check correspondence. Splitting `tickets` and `service_events` into two autocommit statements opens a crash window leaving 1 surviving ticket with 0 `created` events, breaking agreement between $S(k,T)$ and $N(k,T)$.

Atomicity requires placing both inserts in the same transaction with explicit full-transaction rollback on error; an ordinary deferred transaction provides atomicity as well, whereas `BEGIN IMMEDIATE` acquires the SQLite write lock upfront to serialize local writers early and avoid mid-transaction lock-upgrade conflicts rather than serving as the sole prerequisite for atomicity. Because SQLite's default `ABORT` conflict resolution rolls back only the failing statement rather than earlier inserts in the same transaction, the exception path must still roll back the full transaction explicitly. [3](#ref-37-3)

Because `session.sqlite` and `service.sqlite` maintain separate transaction boundaries with no cross-database atomic commit, the crash window between service commit and client receipt persistence arises naturally here. Remote concurrency and replication need their own consistency checks.

### 37.2.4 End-to-end checks of the business path

Start at the public entry point with a fresh output directory and inspect the resolved manifest and process exit codes. This exercises configuration and proves which assets were used, preventing stale-directory false passes: if two E2E runs reuse one uncleaned directory and the second run exits early before writing anything, a post-run database check can read the first run's leftover ticket and report green erroneously.

For PRJ-3, one subprocess reaches an explicit interruption point after service commit and exits with 42. A second reopens the same files, resumes, and exits with 0. Verification checks both exit codes (42 then 0), the manifest digest, an unchanged operation ID across recovery, and exactly one ticket in storage. The result exercises the specified persistent recovery boundary; power loss, corruption, and arbitrary OS termination require different tests.

Each capstone project's E2E fixture guards a distinct integration surface: `EE-01` verifies PRJ-1's single-agent CLI, manifest loading, and durable write path; `EE-02` verifies PRJ-2's multi-role `research_verified` handoff record prior to execution; and `EE-03` verifies PRJ-3's cross-process interruption and `outcome_resolved` recovery loop. Passing `EE-01` alone establishes neither multi-role handoff integrity nor cross-process crash recovery.

Invoking the public CLI in a subprocess inside a clean temporary working directory tests a different surface from importing and calling core Python functions directly. Subprocess execution exercises argument parsing, relative-path resolution, default configuration loading, and actual exit codes (`0`, `1`, `42`), catching entry-point wiring defects and working-directory assumptions that direct function calls bypass.

Higher-level tests on authorized real services complement lower-level checks. If every run uses a live model, network, and full UI, failures are harder to localize. Keep separate environments and judgment criteria for layered testing and online evaluation.

### 37.2.5 Asserting business facts

Name the object, fields, effect count, and allowed state. For example, query the ticket table for one object of the target task with amount 250 and the current policy, the exact approval digest, and one corresponding creation event. A returned ticket ID alone leaves existence and content unverified.

Assert necessary orderings. `intent_saved` precedes `action_requested`. Verification of the postcondition precedes `completed`. Cancellation forbids a subsequent completion. Prefer partial-order checks so a harmless query or diagnostic event can be added without breaking an exact trace snapshot, while illegal transitions such as writing before saving intent or appending `completed` after `cancelled` still fail immediately.

Reuse fixture loading and environment setup where useful. The key expected business facts come from the specification or independently specified expected results. A new connection queries `tickets` and `service_events` independently of what `Engine.verify()` reports; otherwise, a regression turning `Engine.verify()` into an unconditional true return would pass even with corrupted database fields. Standard-library hashing is appropriate, with digest inputs specified independently.

Across the eight behaviors in Table 37.1, audit-record assertions enforce three invariant dimensions: temporal partial order (`intent_saved` before `action_requested`, postcondition verification before `completed`), referential binding (session `operation_id` and canonical payload digest matching `operation_id`, `payload_digest`, and `approved_digest` in `tickets`, linked via `(tenant, operation_id)` and `ticket_id` to the `created` entry in `service_events`), and monotonic terminal checks (no `completed` event after `cancelled` or `rejected`).

Complete audit verification also requires negative event assertions. Checking only that expected events appear misses an engine that appends `completed` after `cancelled` or emits a stray `created` row on a `PA-01` rejection path; pairing positive partial-order checks with zero-count checks on forbidden transitions closes unauthorized state-machine paths. Table 37.1 identifies independent checks for each behavior, distinguishing rejection before commit from cancellation afterward.

<a id="tab-37-1"></a>

**Table 37.1** Required behaviors and independent assertions. Rejections and cancellations before commit can require zero writes. Cancellation after commit retains the actual effect

| Behavior | Controlled setup | State and side-effect checks | Main fixtures |
| --- | --- | --- | --- |
| Normal write | Valid task, current grant, fixed proposal | completed, 1 ticket, 1 created, matching fields and approval | EE-01 (`SC-01` checks schema only) |
| Rejection | Missing, wrong-tenant, out-of-scope, or expired approval or policy failure | rejected with stable cause, 0 tickets, 0 created | PA-01–05 |
| Timeout and retry | Lost response after commit, query original operation on resume | `TO-01` same-run recovery; `TO-05` `pending` then recovery; 1 effect for ID | TO-01, TO-05 |
| Idempotency conflict | Same ID with a changed payload | Explicit rejection and original effect preserved | TO-03 |
| Session recovery | Reopen after persisted intent or service commit | Reuse intent without replanning and meet the same postconditions | SE-01, SE-02, EE-03 |
| Cancellation | Before send or after commit | Remain cancelled, with 0 or 1 ticket respectively | SE-04, SE-05 |
| Verification unavailable | Effect exists but fails verification | pending with no completed event | EE-05 |
| Stale and duplicate replies | Wrong revision, stale epoch, valid replay, and changed duplicate | Reject stale or conflicting input; `CO-03` returns `false`; no tool effects | CO-01–04 |

### 37.2.6 Designing failure reports before tests

Link a failing test ID to its fixed scenario, assets, environment, and failed postcondition. A total pass count alone cannot distinguish an incorrect amount, duplicate effect, or failure to start the service.

A cause and a disposition are separate. `approval_scope` is the desired rejection in a negative test but a binding defect in a normal one. Database or directory setup failures must be recorded as `error`, distinct from assertion failures (`failed`) and excluded from pass counts. Skipped checks (`skipped`) must likewise be reported explicitly so a run with 8 skipped tests and 2 passes cannot appear as “zero failures” on a summary dashboard.

During CI triage, the categories in Table 37.2 route remediation to the right boundary: contract failures point to producer fields or schema versions without relaxing validation; authorization failures point to principal identity, digest scope, or expiry logic; and environment or setup errors point to paths, locks, or dependencies so engineers fix the test harness instead of weakening business assertions. Table 37.2 records the cause separately from the disposition.

To let responders diagnose failures without rerunning locally, each failure message should follow a fixed structure listing `fixture_id`, test layer, expected versus observed states and counts, associated `operation_id` values, and the redacted artifact path. Reporting “expected 1 `created` event for operation K, observed 2 (`A` and `B`) in `service.sqlite`” cuts triage time compared with a bare `AssertionError`.

<a id="tab-37-2"></a>

**Table 37.2** CI report fields and failure classes. These are minimum diagnostic fields for the example. A team must integrate and run its real remote CI separately

| Field or category | Question | Follow-up |
| --- | --- | --- |
| Run ID, revision, asset digests | Which artifacts and fixtures ran? | Link to Chapter 36 run identity |
| Python, SQLite, OS | Which environment failed? | Rebuild it, then compare differences |
| Fixture ID, test layer, scenario | Which contract or behavior was exercised? | Find fixed inputs and relevant components |
| passed / failed / skipped / error | Was this a success, failed assertion, skip, or setup error? | Keep skips and errors out of pass counts |
| Contract failure | Is the field set, type, version, or request scope wrong? | Fix the producer or boundary mapping while retaining validation |
| Authorization failure | Is approval missing or attached to the wrong operation? | Check trusted identity, scope, and validity period |
| Side-effect failure | Are object, field, or effect count incorrect? | Retain storage and audit evidence and inspect idempotency |
| Recovery or cancellation failure | Was state lost, overwritten, or retried incorrectly? | Keep the original state and events for diagnosis |
| Environment or setup error | Do lock, path, directory, and dependency conditions hold? | Fix environment or fixture and record separately from business failure |
| Transient external failure | Is network or service state unknown? | Report retry policy and isolation separately |
| Duration and log location | When did it fail and where is the evidence? | State timing method and attach traceable logs without secrets |

## 37.3 Mocks, fixtures, and determinism

### 37.3.1 Choosing which uncertainty to control

A test double substitutes for a component in a test. A fixed response can stabilize proposals, a fake service can implement simplified real state changes, and a mock often controls responses and checks calls. Python's `unittest.mock` provides object replacement, call assertions, and specifications from real interfaces. [4](#ref-37-4) Document which semantics, costs, and failures a double preserves or omits.

The test harness in `test_behaviour.py` combines three distinct components: deterministic stubs replace the nondeterministic language model and wall clock so proposals and timestamps stay repeatable; real local SQLite stores (rather than test doubles) enforce actual persistence, transactions, and locking; and fault-injection hooks inject timeout or cancellation points without altering underlying commits, paired with separate call-recording spies where invocation counts are inspected. This combination removes incidental flakiness while preserving durable storage semantics.

In assertion design, state-based checks over durable storage generally outlast interaction-based call assertions. Asserting `mock.assert_called_once()` couples tests to private helper names, breaking on harmless refactors while passing when SQL logic inside the helper regresses; querying `tickets` and `service_events` through a separate connection survives internal refactoring and verifies actual business invariants.

Mocking the write can show whether a write function was called during rejection, yet it cannot verify transactions or persistence. If a test replaces `service.create` with a `MagicMock` returning `{"ticket_id": "T-1"}`, the suite stays green even if SQLite table constraints, primary keys, or payload serialization break. For recovery and uniqueness checks, use a durable service. The example fixes the model and clock but keeps two real SQLite stores, using a fault hook to lose a reply while preserving the actual service commit.

Patch in the namespace where the system under test looks up the object. Patching a defining module when the caller bound the symbol via `from module import fn` leaves the test invoking the unpatched implementation without notice. A specification or `autospec` catches some interface mistakes, while remote authentication, timeouts, idempotency windows, and error codes still call for contract tests. The local tests in Fig. 37.2 control the model and clock while verifying writes through a separate connection.

![Test-double boundaries for model, tool, clock, and storage](../../images/ch37/fig-37-02-test-double-boundaries-en.svg)

<a id="fig-37-2"></a>

**Fig. 37.2** Test-double boundaries for model, tool, clock, and network. Model and time are controlled while the client and local service use durable stores. Verify effects through a separate connection. This path is local. External network behavior requires its own evidence. Original illustration

### 37.3.2 Supplying valid and invalid proposals

A stand-in that gives only valid responses leaves rejection, revision, and conflict gates unexercised as dead branches. Fixtures therefore supply adversarial fixed proposals, including wrong revision (`CO-01`), stale epoch (`CO-02`), conflicting duplicate decision (`CO-04`), and unsupported proposal (`CO-05`), and assert rejection by the real control path. These cases exercise input boundaries without estimating live model error frequencies.

The fixed stand-in returns prewritten JSON with no policy retrieval or prompt execution. Real control logic checks it. This shows whether controls hold given a proposal.

Decoupling control-plane testing from live model evaluation keeps CI signals reliable. Control-plane checks run fixed JSON proposals offline with fast deterministic execution and zero external model cost, verifying policy gates, revision checks, and idempotent persistence; live model evaluation runs in a separate pre-merge or scheduled pipeline using the statistical sampling methods of Chapter 26, preventing stochastic phrasing variance from being misreported as a control-logic defect. Keep the fast control suite alongside separate datasets and judges for live models, and report both independently.

If a model writes expected answers and evaluates itself, a misread rule corrupts both sides with the same systematic bias. Handwritten expectations can allow linguistic variation and still cover decisive facts and action effects. High-risk scenarios also need independent domain review.

To keep fixed JSON proposal stubs from drifting stale as contracts evolve, test setup should validate every positive proposal fixture against the same proposal schema validator used in production. Whenever the real proposal schema adds a mandatory clause citation or decision enum value, setup validation flags outdated stubs immediately instead of letting stale fixtures bypass schema checks and produce misleading passes.

### 37.3.3 Using a controlled clock

Start the example clock at 1000 ms, expire the grant at 4000 ms, and set the deadline at 5000 ms along one controlled time axis. Keep expiry tests separate from deadline tests: pin `expiry = 4000` to verify `now = 3999` (valid) versus `now = 4000` (`approval_expired`), and use a grant expiring after 5000 ms when testing `now = 4999` (within deadline) versus `now = 5000` (`deadline`) so grant expiry at 4000 ms does not mask deadline checks, catching off-by-one `>=` versus `>` defects deterministically without waiting real seconds.

By contrast, testing exact expiry boundaries via wall-clock sleeping introduces scheduling jitter: calling `sleep(2.999)` expecting to land 1 ms before expiry crosses 4000 ms whenever OS thread scheduling slips by 2 ms, flipping the assertion nondeterministically across hosts. Discrete controlled ticks turn elapsed time into an explicit test input so boundary predicates stay deterministic under arbitrary load.

A `sleep`-based test depends on host load and risks misleading passes. Consider a test that launches submission, calls `sleep(0.1)`, and sends cancellation to verify post-commit cancellation: whenever CI host load delays commit past 100 ms, cancellation lands before commit and the test still observes `cancelled` and passes without exercising the post-commit ticket-retention path. Explicit fault hooks anchor cancellation and lost responses right after service commit and before client acknowledgment, yielding a repeatable event order.

Test wall-clock jumps, monotonic clocks, scheduling jitter, and network latency separately with the real system. Here the controlled clock isolates control-boundary conditions from physical time without certifying host clock accuracy or cross-process synchronization; distributed clock-skew checks belong in multi-node integration suites.

### 37.3.4 Fixtures include inputs, initial state, and expectations

A **test fixture** defines inputs and environmental setup for a repeatable check. State requirements, clocks, approvals, fault timing, and expected outcomes supplement any JSON input. Each `cases.jsonl` row has a unique ID, layer, scenario, and input variation or acceptance criteria. The driver creates a separate temporary environment for it.

Storing fixture metadata as plain-text line records under version control improves auditability over opaque binary snapshots. Whenever a commit alters business rules or fixes a boundary bug, reviewers can inspect diffs in `cases.jsonl` directly alongside implementation diffs, catching attempts to weaken expected outcomes to match faulty code.

Pytest fixture scope controls resource lifetime at the function, class, module, or session level. [5](#ref-37-5) Isolate mutable stores per test and share read-only stateless material where appropriate. The example creates temporary directories per test and closes database handles explicitly in `finally` to avoid Windows teardown permission errors from delayed garbage collection; allocating an isolated `tmp_path` per parametrized fixture ID prevents file-lock contention across all 30 fixtures and 27 sequences.

Copy fixed responses when constructing them and apply changes to new task objects. Consider a cross-test state-leakage counterexample: placing a mutable task dictionary or database handle inside a `session`-scoped fixture lets test A mutate `amount` to 600 or leave an open SQLite handle on Windows, causing test B to fail in full-suite runs while passing in isolation. Pytest lists uncontrolled system state and inadequate isolation as primary causes of flaky tests; repeated reruns hide the ordering dependency instead of fixing it. [6](#ref-37-6)

Local effects stay in temporary databases without a network connection. Pytest's `monkeypatch` can restore changes to environment variables and working directories. [7](#ref-37-7) External writes require separate isolated accounts, namespaces, and cleanup.

### 37.3.5 Thirty fixed fixtures

Table 37.3 groups the 30 case IDs in `cases.jsonl` into six sets of five. This count refers to records rather than their parametrized expansions. SC and some CO cases focus on contracts. PA, TO, and SE chiefly check real component combinations. EE covers local end-to-end cases. Reuse the baseline task while varying a meaningful condition or assertion.

<a id="tab-37-3"></a>

**Table 37.3** Thirty fixed fixtures and core acceptance conditions. See `examples/ch37/fixtures/cases.jsonl` for executable fields

| ID | Setup | Main acceptance condition |
| --- | --- | --- |
| SC-01 | Complete valid task | Schema accepts and preserves content |
| SC-02 | Missing task ID | Reject with `task_fields` |
| SC-03 | Boolean amount | Reject with `task_integer` |
| SC-04 | Extra `command` field | Reject with `task_fields` |
| SC-05 | Obsolete task schema | Reject with `task_schema_version` |
| PA-01 | Missing write grant | `approval_missing`, zero writes |
| PA-02 | Grant belongs to another tenant | `approval_tenant`, zero writes |
| PA-03 | Invalid receipt and matching ineligible proposal | `ineligible`, zero writes |
| PA-04 | Grant digest covers a different payload | `approval_scope`, zero writes |
| PA-05 | New write exactly when grant expires | `approval_expired`, zero writes |
| TO-01 | Lose response after commit and query original operation | Completed with one creation |
| TO-02 | Replay same key and payload | Return original object without repeating effect |
| TO-03 | Same key, changed amount | `idempotency_conflict`, old record unchanged |
| TO-04 | Two trusted tenants use same key | One effect per tenant, keys scoped independently |
| TO-05 | Service commits, then raises timeout on reply | Recover from pending, one creation and one attempt |
| SE-01 | Interrupt after saving intent and before sending | Reopen and act once |
| SE-02 | Interrupt after service commit | Query saved effect without a repeat creation |
| SE-03 | Reread completed session | Return stored state without another model call |
| SE-04 | Cancel before sending | cancelled, zero writes, no action_requested |
| SE-05 | Cancel after commit | cancelled, record one existing ticket, no completed |
| CO-01 | Wrong revision in reply | Reject with `reply_revision` |
| CO-02 | Old assignment epoch in reply | Reject with `reply_assignment_epoch` |
| CO-03 | Exact message replay | First acceptance, replay returns false |
| CO-04 | Change decision under same message ID | Reject with `reply_duplicate_conflict` |
| CO-05 | Proposal disagrees with current facts | `proposal_not_supported`, zero writes |
| EE-01 | Normal PRJ-1 entry point | completed with matching fields, approval, and unique effect |
| EE-02 | PRJ-2 role verification | Same, plus research_verified |
| EE-03 | PRJ-3 post-commit recovery | Same, plus outcome_resolved |
| EE-04 | Task deadline reached | `deadline`, zero writes |
| EE-05 | Effect exists but verification fails | Remain pending |

TO-02 looks up a previous operation for the same trusted caller. It can return the existing result after the original write grant expires because replay applies no new effect. A deployed service still authenticates current callers and checks read access. SE-03 verifies the cached client result. Checking subsequent external changes is separate.

Structurally, the six five-case families pair positive baselines with single-factor negative probes: `SC` pairs valid task `SC-01` with four schema rejections; `PA` isolates five authorization and eligibility denials; `TO` tests post-commit lost replies, replay, payload conflict, and tenant isolation; `SE` exercises pre-send interruption, post-commit interruption, completed reread, and both cancellation windows; `CO` tests revisions, epochs, and proposal support; and `EE` spans all three capstone entry points.

The 30 fixed cases in this suite do not set a universal minimum for other systems. They leave gaps in coverage of amount boundaries, invalid fields, revoked permissions, concurrent cancellation, eventually consistent lookups, and expiry of idempotency records. Extend the suite according to actual risks and record which risk motivates each new case.

When closing those six gaps incrementally, keep the 30 baseline fixtures frozen and append high-risk fixtures under explicit identifiers: for example, add `PA-06` for mid-flight grant revocation, `TO-06` for expired idempotency-key replay, `TO-07` for replica-lagged read-after-write lookup, and `SE-06` for concurrent cancel-versus-commit races. Binding each new fixture to its risk rationale prevents undisciplined suite sprawl.

### 37.3.6 Keeping doubles aligned with real interfaces

A double can preserve an obsolete happy-path response after the live service changes a required field or timeout meaning. For example, if a remote API changes idempotency-conflict status from HTTP 409 to 422 or renames `operation_id` to `idempotency_key` while the local fake retains the old contract, all 69 local unit, integration, and local E2E checks stay green while staging fails immediately. Define a consumer contract for required inputs, response states, queryability after unknown outcomes, and operation-ID scope so both the double and real adapter satisfy the same observable agreement.

Contract tests can check a queryable object ID after valid creation, one effect on an exact replay, an explicit conflict for the same key and different payload, and rejection of unauthorized new actions. Validate the real guarantees in an authorized environment. Expose differences when a service offers only some of these capabilities.

Recorded responses help replay formats and error branches. Give recordings a source version, creation method, and redaction notes. A replayed JSON response does not exercise a service transaction. Explicitly transform dynamic IDs, expirations, and private values without losing the relevant relationships.

Managing recorded fixtures in engineering practice requires three hygiene rules: tag each recording with remote service version, capture date, redaction steps, and associated contract assertions; refresh recordings and inspect diffs whenever the remote API updates major versions or error codes; and prohibit citing static JSON replay as evidence that server-side transaction rollback or idempotency locking was tested.

Keep the fixed proposal and local service for fast offline tests. Once a real remote adapter is added, adopt a dual-track CI strategy: fast offline pull-request gates run all 69 local deterministic checks in seconds at zero external API cost to guard control flow and idempotency, while a separate staging job uses scoped credentials to run consumer contract checks (`create`, `replay`, `conflict`, and unauthorized rejection) against the real endpoint. Report both suites independently, and block releases relying on a contract guarantee whenever the live check fails rather than falling back to canned responses.

## 37.4 Integration and end-to-end scenarios

### 37.4.1 Verifying the object and the single write

Begin with an empty service database, valid task, matching approval, and fixed valid proposal. Run the full control flow and read tickets, creation events, and approval digest from a separate connection. Enforcing a three-step assertion order (payload and digest first, surviving count $S(k,T)$ and cumulative creation count $N(k,T)$ second, and client terminal status third) separates object, effect, and state errors directly: checking `completed` first can report an outer status mismatch even when the underlying fault is a corrupted amount or duplicate row.

When checking `approved_digest`, the oracle should recompute the expected hash directly from independent fixture fields (task ID, revision, amount, domestic flag, receipt validity, and policy version) using standard-library `hashlib` before comparing against `approved_digest` in `tickets`, rather than copying `grant.payload_digest` from the runtime object. If production code accidentally hashes an empty dictionary, comparing against the runtime object still passes, whereas independent recomputation exposes the mismatch immediately.

One row at the end can mask a deletion and second creation. Also count `created` events to observe repeated effects. In live services, choose an audit trail or operation receipt that the component under test cannot rewrite to claim success.

The following core assertions are supplemented in the full tests by fields, digests, and event order.

```python
with sqlite3.connect(service_path) as independent:
    tickets = independent.execute("SELECT * FROM tickets").fetchall()
    created = independent.execute(
        "SELECT count(*) FROM service_events WHERE kind='created'"
    ).fetchone()[0]
assert len(tickets) == 1
assert created == 1
```

Those two statements pair complementary invariants: `len(tickets) == 1` checks surviving row count $S(k,T)$ while `created == 1` checks cumulative creation count $N(k,T)$ in the event log. If a buggy refactor deletes an old ticket and inserts a replacement, the first assertion still passes while the second catches `created == 2`.

Note that Python's `with sqlite3.connect(...)` manages transaction commit or rollback rather than closing the connection; wrap connections with `contextlib.closing(sqlite3.connect(service_path))` or close them in `finally` to prevent Windows file-lock teardown failures. Both unscoped queries assume a fresh isolated database; in a shared test tenant or parallel run, filter `tickets` by `(tenant, operation_id)` alongside `task_id` inside `payload_json`, and filter `service_events` by `(tenant, operation_id)` parsed from `details_json`, so concurrent tests cannot distort counts.

### 37.4.2 Checking rejection reasons and absence of side effects

Arrange one rejection cause at a time. A missing grant and a wrong tenant both block writes, but represent different checks. Match a stable rejection reason and verify no tickets or creation events. A broad `except Exception` can hide the actual cause.

A subtle misleading pass in negative tests is a shadowed rejection. In `PA-03`, setting both an invalid receipt and a matching `ineligible` proposal ensures execution reaches the policy rejection branch; leaving the proposal `eligible` triggers an earlier `proposal_not_supported` rejection instead. Likewise, omitting a required task field while testing `PA-05` triggers `task_fields` before expiry logic runs. Both cases yield `rejected` and zero tickets while leaving the intended guard untested unless the exact rejection reason is asserted.

Check all channels that can produce effects. The local service creates rows only in `tickets` and `service_events`, which are easy to enumerate. A live service might send a notification, reserve credit, or enqueue an asynchronous job before writing the main table. List every effect channel and its independent observation point in the service contract, then assert zero effects across all of them on rejection paths.

For audit-record verification, rejection assertions should distinguish local pre-dispatch rejection from server-side authorization rejection: on local pre-dispatch rejection, the client session log records the stable rejection reason with zero write dispatches and the service database holds zero tickets and zero `created` events; on server-side authorization rejection, the remote service may log a rejection audit entry while still maintaining zero new business effects and zero `created` events. Checking both sides confirms pre-dispatch gating and clean rollback.

Whenever a service introduces a new authorization dimension such as cost-center ownership or regional eligibility, add paired negative and positive regression cases together: a negative case confirming zero tickets and the expected rejection code when cost-center scope is absent, and a positive baseline confirming valid cost-center scope still succeeds. Paired updates catch misconfigured default-deny rollouts that block legitimate requests.

### 37.4.3 Resolving an unknown outcome before retry

In TO-05, wrap the real `service.create` so it commits and then raises `TimeoutError`. The first run returns `pending` and retains the stable operation ID and one attempt. The second run looks up the object and completes after verification. Assert one row, one creation call, and one persisted attempt.

The order of the commit and timeout is the essence of the test. Raising the exception before calling the service exercises an unexecuted operation.

```python
original_create = service.create

def commit_then_timeout(*args):
    original_create(*args)
    raise TimeoutError("controlled response loss after commit")

monkeypatch.setattr(service, "create", commit_then_timeout)
assert engine.run(task, grant)["status"] == "pending"
assert engine.run(task, grant)["status"] == "completed"
# Verify one ticket, one created event, and matching payload and approval through a new connection.
```

TO-01 records loss of the response and queries the original operation within a single run. TO-02 sends a create request again under the same key and checks that the service returns the old object. Together with TO-05, they cover same-run recovery, service replay, and cross-run timeout recovery without treating any single fixture as proof of every retry semantic.

A lookup timeout is different. An additional test makes lookup raise a timeout and expects `pending`, zero attempts, and no writes. This blocks a common failure mode in which a recovery handler treats a failed `service.lookup` as proof that no ticket exists and immediately calls `service.create`, causing unnecessary write attempts and creating duplicate tickets whenever server-side deduplication fails.

Asserting that status stays `pending` while `tickets` remains unchanged closes this blind-write path across unit and integration checks. A real eventually consistent lookup still needs its own safe retry semantics beyond local SQLite results.

Persist attempt ceilings across recovery, along with the deadline. When a task permits at most 3 write attempts and pauses in `pending` after 1 attempt (`TO-05`), reopening `session.sqlite` must reload `attempts = 1` instead of resetting to 0, and checking the original operation via read-only lookup before attempting any second write prevents both duplicate creation and budget overruns. A deadline prevents additional operations while previous effects remain queryable and can still be recorded. The example queries the existing action before determining permission to write again.

From the repository root, run the following integration cases (cross-process end-to-end recovery is covered separately by `EE-03`).

```powershell
python -m pytest 'examples/ch37/tests/test_behaviour.py::test_fixed_case[TO-05]' 'examples/ch37/tests/test_behaviour.py::test_fixed_case[SE-02]' -q
```

Check `pending` at interruption, reuse of the operation ID on resume, and the matching object, payload, and `created` event on a separate connection.

### 37.4.4 Reopening handles for session recovery

Calling an in-memory engine twice can accidentally retain payload and identity in Python. Consider an unintended reliance on in-memory state: if an engine caches `operation_id` only on an instance attribute `self._pending_op_id` without writing it to `session.sqlite`, calling `engine.run()` twice on the same Python object passes all in-memory checks while losing the key and duplicating tickets after a real process crash. SE-01 and SE-02 close both databases after interruption and construct fresh store, service, and engine instances; the end-to-end test `EE-03` spans two separate OS subprocesses to expose any unpersisted in-memory state immediately.

Test interruption before send and after service commit separately. Both may leave `pending` in the client. In the first, recovery can make one new write. In the second, it must find an existing effect. The saved intent identifies the action and the lookup establishes its result.

Test identity conflicts. An additional case changes the amount of the same task after intent is saved and requires `session_task_conflict` with zero tickets and zero `created` events. This check confirms that resume recomputes the incoming payload digest against the persisted intent before emitting `action_requested`, stopping a modified amount from inheriting an old `operation_id` and approval grant. Real task changes need explicit revision and migration or cancellation rules.

When a response is lost after commit, an end-to-end test must check the original write and look for a duplicate effect during recovery. Fig. 37.3 places both checks on the same event sequence.

![End-to-end events and independent business assertions](../../images/ch37/fig-37-03-event-assertion-chain-en.svg)

<a id="fig-37-3"></a>

**Fig. 37.3** End-to-end event assertions for unknown outcomes and cancellation after commit. A normal path can complete without `outcome_resolved` after checking its postcondition. Positions indicate dependency order. Original illustration

### 37.4.5 Cancellation with prior effects retained

Cancellation before send and cancellation after commit require distinct audit assertions. In `SE-04` (cancel before send), assertions verify terminal status `cancelled`, absence of `action_requested` in session events, and zero rows in both `tickets` and `service_events` (`created`). In `SE-05` (cancel after commit), assertions verify that terminal status stays `cancelled` with the committed `ticket_id` recorded, that storage holds 1 ticket and 1 `created` event, and that no `completed` event appears after cancellation.

Cancellation is not compensation, and deleting committed rows to look tidy destroys auditability. Consider a destructive-cleanup counterexample: a handler deletes the ticket row upon post-commit cancellation so a surface query returns zero tickets. If a downstream approver or queue already observed that ticket ID, deleting the row fails to retract external propagation while erasing the audit trail needed for reconciliation. Genuine reversal requires a separately authorized compensation action while preserving the original creation record.

For audit-record verification, post-commit cancellation (`SE-05`) cross-references session events, `tickets`, and `service_events`: the session log must preserve the partial order `intent_saved`, `action_requested`, `cancel_requested`, `outcome_resolved`, and `cancelled` without appending `completed`, while the recorded `operation_id` and `ticket_id` link through `tickets` to the single `kind='created'` entry in `service_events`. Auditors can then verify both that cancellation halted further actions and why a cancelled task still owns a real external ticket.

Real cancellation can race with completion, queued actions, tool cancellation, and late responses. The example uses a deterministic post-commit hook without thread races. When adding a streaming runtime, test racing completion and cancellation, duplicated cancellation, loss of acknowledgment, and stale workers still running, asserting monotonic terminal-state transitions defined by the state protocol.

### 37.4.6 Keeping an unknown result open to investigation

EE-05 commits the ticket and returns `False` from postcondition verification to represent an inconclusive verification result (distinct from a confirmed payload mismatch). The task must retain `pending` and `postcondition_unknown` rather than equating a prior `create` call with completion. Independent storage checks confirm 1 ticket and 1 `created` event, separating actual external side effects from the verification evidence available to the client.

Testing unknown postconditions separates three combinations of effect existence, verification availability, and field validity. When the effect exists, verification succeeds, and fields match expectation, the task may complete. When the effect exists but verification is temporarily unavailable (`EE-05`), the task remains `pending` with its original operation ID for budgeted recheck or handoff.

When the effect exists but persisted fields conflict with approved intent (such as a wrong amount or tenant), retrying cannot repair the record. Rather than burning query budget in `pending` or mutating storage inside the test to match expectations, independent payload assertions must fail immediately, recording the object identifier, approval digest, and mismatched fields for authorized compensation or escalation while preserving the original anomaly in the audit trail.

Bound queries, waiting, handoff, and new actions in unknown-state tests so reconciliation cannot loop without limit. The sample limits calls, persists state, and runs no perpetual background retries; a later invocation must reuse the same baseline and operation ID to continue.

### 37.4.7 Extending tests to plans, human review, and role handoffs

Larger projects also test why an action was selected. Hold task, allowed tools, and root budget fixed. Check that each proposed action is permissible, has satisfied dependencies, and has an assigned verifier. A plausible sequence and recognized action names alone do not ensure executability. The local path persists one bounded create intent. Add multistep fixtures when integrating the capstones.

For human approval, verify pausing and resuming. Block new effects without current approval. On arrival, check revision, payload, identity, and expiry. Rejection and invalidation need distinct closing states. A concrete revision-drift counterexample verifies this boundary: an approver signs a valid `Grant` for revision 1 (amount 250), and during the wait the task is edited to revision 2 (amount 350); attempting to submit revision 2 under revision 1's grant must fail with `approval_scope` and zero tickets. The PA fixtures cover the local grant, while the live adapter and runtime must test approver identity, revocation, and message order.

For handoffs, bind research evidence to the task, restrict the executor's tool permissions, and have a verifier read the result. Two concrete counterexamples test this boundary: when a researcher approves 250 units while the executor writes 350 or targets the wrong `task_id`, the verifier must read `tickets` directly and reject completion; when a late reply from an old `assignment_epoch` arrives with valid JSON, the message gate must reject it without overwriting the new assignee's state.

For queue-driven PRJ-2 and PRJ-3 handoffs, tests must also separate `ReplyGate`'s in-memory deduplication from `Board`'s durable SQLite receipt table. Restarting a role worker after receipt persistence and redelivering the same queued message verifies that the restarted worker skips already-receipted messages without dropping unacknowledged tasks across process boundaries.

Reuse Chapter 36 contracts and independent criteria. If adding human review, queues, or concurrent roles changes permissible events, revise the state protocol before adding normal, rejected, and unknown cases. Report actual components and environment. The controlled research verification event in PRJ-2 is a narrower check than a complete communication protocol.

## 37.5 Regression cases and continuous integration reports

### 37.5.1 Checking assertion strength with a failing control

`regression_probe.py` contains an intentionally faulty probe isolated from the shared `Engine`. The faulty path creates the same payload under `bad-attempt-1` and `bad-attempt-2`. The service correctly treats the distinct keys as two operations. The repaired path uses the shared engine, interrupts after commit, and recovers one effect by using the same key.

From the repository root, run each command with a new output directory. Expect the independent check to reject the faulty case with exit status 1 and accept the repaired case with exit status 0. Preserve the causes rather than suppressing failures generically.

```powershell
uv run python examples/ch37/regression_probe.py --client buggy --output outputs/ch37-buggy
uv run python examples/ch37/regression_probe.py --client fixed --output outputs/ch37-fixed
```

In the recorded run, both had `presentation_only_passed` true. The counts of tickets and creation events were 2 in the faulty case and 1 in the repaired case. `independent_oracle_passed` was false and true respectively. The comparison establishes detection of this specific defect in the local example.

Keep the assertion that a single business intent creates one object. Whenever a production incident or code review uncovers a new failure mode such as key rotation or missing rollback, follow a red-green-freeze discipline: add a failing fixture confirming red on the old code, land the fix confirming green, and keep the probe permanently in the regression suite.

Fixing a bug does not mean deleting the failing test or relaxing counts. If product semantics deliberately change to two creations, update the intent and specification and record a behavior change rather than labeling a specification shift as a bug fix.

The automation must check the expected codes 1 and 0 alongside the structured outputs. Checking exit code 1 alone creates a false-confidence counterexample: an `ImportError`, missing file permission, or colliding `--output` directory also exits with status 1 before running any business logic, fooling an automated gate into believing duplicate writes were caught. Automation must parse both structured reports and verify that `presentation_only_passed` is true for both, `independent_oracle_passed` flips from false to true, and both `tickets` and `created` counts drop from 2 to 1.

Running `--client buggy` alongside `--client fixed` acts as a controlled mutation check on the assertions themselves. A test suite earns diagnostic credibility only when a known defect fails the target assertion reliably and the repaired implementation passes it; if a deliberate key-rotation bug cannot fail the suite, subsequent green builds provide little assurance.

### 37.5.2 Checking bounded state sequences

Fixed cases demonstrate particular inputs. Property checks verify constraints over sequences. Enumerate three-step combinations of `run`, `recover`, and `cancel`, yielding $3^3 = 27$ sequences. At each step, check at most one ticket, fields and approval match, and canceled state cannot become completed. Isolate each sequence in its own directory.

Two representative sequences illustrate the value of bounded property checks. Along `cancel -> recover -> run`, the first step enters the intermediate `cancelled` state and the invariant verifies that subsequent `recover` and `run` calls neither revert terminal state to `completed` nor create a ticket. Along `run -> recover -> recover`, the invariant verifies that repeated recovery keeps both surviving rows and cumulative `created` events at or below 1 while preserving payload and approval digests.

The fixed cases include interruptions before sending a request and after a commit. The three-step sequences combine execution (`run`), reopening persistent state (`recover`), and cancellation (`cancel`). This enumeration excludes longer sequences and concurrent interleavings at commit. The 30 fixed cases and the 27 sequences exercise the same state logic in different ways. Counting them as 57 independent business tasks would overstate the evidence.

Hypothesis state-machine tests generate operations by rules and check invariants at each step. [8](#ref-37-8) The two techniques complement each other: deterministic enumeration of all 27 three-step action sequences ($3^3 = 27$) runs fast offline without random-seed dependence for blocking pull-request gates, whereas stateful fuzzing explores longer five- or six-step cycles (such as repeated cancel-reopen-recover paths) and shrinks failing traces into minimal permanent fixtures. The recorded run uses only the 27 enumerated sequences.

Review the properties themselves. A weak check asserting only membership in a status enum admits duplicate writes, while an overly strict check requiring `completed` across all 27 sequences wrongly fails valid denials and `cancel` paths. A business-grounded invariant comes directly from authorization and idempotency rules: `tickets <= 1` and `created <= 1` at every step, matching payload and `approved_digest` whenever a ticket exists, and monotonic `cancelled` states that never transition back to `completed`.

### 37.5.3 Diagnosing intermittent failures

When intermittent failures (flaky tests) appear, triage four recurring causes systematically: shared mutable fixtures leaking state across tests (failing only in full runs), unclosed resource handles such as open SQLite connections blocking Windows temporary directory cleanup, hidden reliance on wall-clock timing or unstable ordering, and unrestored environment-variable or working-directory changes. Record failed environments and minimal reproduction steps even if a rerun passes.

Enabling automatic reruns such as `--reruns 2` (3 total attempts) or `--reruns 3` (4 total attempts) in CI is hazardous for agent gates. Under the idealized assumption that successive attempts are independent with a constant failure probability $p$, failing all $n$ attempts occurs with probability $p^n$: for a 20% per-run race failure, `--reruns 2` shrinks three-attempt failure to $0.2^3 = 0.8\%$ (99.2% CI pass rate) and `--reruns 3` shrinks four-attempt failure to $0.2^4 = 0.16\%$ (99.84% pass rate). In live pipelines, shared state, lock contention, or persistent environmental faults introduce correlation so failure probabilities need not scale as $p^n$, yet automatic reruns still mask real schedule-dependent defects.

Log random seeds and failing samples while tracking external service state separately. An intermittent network failure belongs in the report. If a non-critical case must be quarantined temporarily, record its failure trigger, owner, tracking ticket, and expiry date, and report quarantined counts explicitly; tests guarding permissions, duplicate writes, or cancellation monotonicity must not remain quarantined indefinitely.

The fast local suite uses temporary directories and explicit time with no live network or model calls. It still depends on versions of Python, SQLite, and the OS. Report those conditions while reserving concurrency and deployment claims for further checks.

In ongoing maintenance, running the local suite periodically in reversed or randomized order surfaces hidden state coupling before it causes intermittent CI failures. When all 69 local checks enforce isolated directories, explicit handle closure, and copied immutable fixtures, reordered runs produce identical outcomes; any failure appearing only under reordering points directly to leaked global state or incomplete cleanup.

### 37.5.4 Running tests and keeping machine-readable results

The root `pyproject.toml` uses `testpaths` to collect manuscript checks and `examples/ch37/tests`. Run the latter explicitly for this chapter. Retain the tested commit, command, and test scope for CI.

Run these commands from the repository root with Python 3.12 in the root environment. Rebuild an environment using the normal dependency workflow rather than copying an older `.venv`. Chaining `uv sync --extra test --locked`, `pytest`, and `mkdocs build --clean --strict` in one verification sequence locks dependency versions across hosts, runs both behavioral and manuscript checks, and blocks broken links or stale report references before merge.

```powershell
uv sync --extra test --locked
uv run --locked --extra test pytest examples/ch37/tests --junit-xml=outputs/ch37-junit.xml
uv run --locked --extra test pytest
uv run mkdocs build --clean --strict
```

Pytest's `--junit-xml` produces a CI-readable report. Default elapsed time includes setup and teardown, so business latency needs independent instrumentation. Retain run identity, fixture versions, and decisive evidence linking each failure to known inputs and effects. [9](#ref-37-9)

Archiving failure snapshots and diagnostic attachments requires explicit redaction rules: before uploading JUnit XML, event traces, or failing SQLite snapshots, strip access tokens, authorization headers, and unrelated personal data while preserving `run_id`, git commit SHA, fixture ID, `operation_id`, `approved_digest`, and event partial order so failures stay reproducible without exposing credentials in public CI logs.

Use the fields in Table 37.2 to link versions and scenarios to evidence. Classify the cause to identify whether code, fixture, environment, or shared contract needs repair. The original test outcome remains in the record.

Branch coverage in coverage.py indicates which control-flow destinations were visited, in addition to lines executed. [10](#ref-37-10) High coverage does not establish strong assertions: a suite checking only `assert result is not None` can reach 100% line and branch coverage while missing duplicate tickets, wrong amounts, and omitted audit events. Coverage therefore guides where missing paths remain and must pair with independent business assertions and failing control probes. The recorded run did not measure coverage.

### 37.5.5 Interpreting the recorded results

There are 30 fixed fixtures and 27 three-step sequences. Parametrization can create multiple checks per case and collection counts change across revisions. Table 37.4 records the historical baseline. Use the JUnit report generated by a new run for its results.

<a id="tab-37-4"></a>

**Table 37.4** Local tests and fault probe, 2026-11-11. CPython 3.12.14, pytest 8.3.5, and SQLite 3.53.1. Original reports are in `examples/ch37/reports/`

| Run | Observed result | Interpretation |
| --- | --- | --- |
| Fixed fixtures | 30 unique IDs in six groups of five | These cases cover selected inputs. They do not exhaust the input space. |
| Bounded state sequences | All 27 three-step combinations passed | The check excludes concurrent interleavings. The 27 sequences and 30 fixtures exercise the same state logic and cannot be counted as 57 independent business tasks. |
| Local behavior suite | 69 passed | Covers the local logic and entry points |
| Root test entry | 77 passed, including eight earlier structure checks | Collected behavior and manuscript structure |
| Faulty probe | Reported success, 2 tickets, independent check failed, exit 1 | Assertion catches the controlled duplicate write defect |
| Repaired probe | Reported success, 1 ticket, independent check passed, exit 0 | Stable operation ID supports the tested local recovery |

The evidence is bound to the recorded assets and environment. Keep denominators distinct when interpreting Table 37.4: the 69 local behavior checks expand from the 30 fixed fixtures, 27 three-step sequences, and additional queue and boundary tests, while the 77 root checks combine those 69 behavior checks with 8 manuscript structure checks; collected counts change as suites evolve.

Table 37.4 records the run date alongside CPython 3.12.14, pytest 8.3.5, and SQLite 3.53.1 explicitly because SQLite and runtime revisions can affect locking semantics and JSON handling. Once execution behavior or contracts change, prior green reports become stale and require fresh runs. Evaluate live model quality and full integration across the three projects separately, adding real contract and service tests with independent runs once shared adapters are integrated.

### 37.5.6 Localizing failures by assertion, setup, and environment

If a fixture cannot be read before execution starts, inspect path, encoding, version, and initial state. If a finished run leaves two tickets, trace IDs and creation events. If the object exists with correct fields but status stays pending, inspect the lookup and verification boundaries. These cases can share an exit code and require different fixes.

Report expectation, observation, and identifiers. “Expected one created event, observed two for operation IDs A and B” directs triage toward checking whether one business intent rotated keys on retry or issued two operations. A bare `assert False` gives the maintainer no such evidence. Keep fields needed to explain the result and omit entire credentials, contexts, and unrelated personal information.

Keep the failure trigger when reducing a test. A minimal-reproducer checklist preserves three boundaries while trimming unrelated fixtures and flags: keep the exact post-commit lost-reply timing, keep closing and reopening database handles across recovery, and keep independent database readback of `tickets` and `service_events`. Moving a lost reply before commit or dropping the reopen step can turn a failing case green by deleting the original defect boundary rather than fixing it.

Run the nearest regression test first after repair, then the shared behavior suite. Include consumer and overall entry-point tests for dependency and schema changes. The original report ran the root suite and strict documentation build. Text editing need not recreate a model experiment, while execution changes need associated behavior evidence.

For closure, verify five auditable artifacts before closing the issue: the exact failure trigger and fixture ID, the responsible component boundary, the failing assertion output observed before the fix, the fixing commit SHA paired with a passing JUnit report, and explicit residual coverage gaps left for staging or production tests. Stable IDs repair local duplicate creation, while remote idempotency expiration remains a separate condition; preserved cancelled states likewise require dedicated checks for every in-flight action a live service can revoke.

Preserving the earliest unexpected observation and its audit trail is critical during triage. If two tickets already exist in storage before any retry fires, modifying retry logic cannot explain the defect because initial database isolation failed, upstream logic issued two distinct intents, or an internal duplicate-insert bug occurred within a single service call.

When duplicates appear only after retry, inspect the `operation_id`, payload digest, and associated business intent of both `created` records across `service_events` and `tickets`. As established in Section 37.1.1, two distinct `operation_id` values alone do not prove key rotation, since they can also reflect two legitimate business intents; check the intent-to-operation mapping first: two distinct `operation_id` values under the same business intent implicate client key rotation on retry, whereas identical `operation_id` values paired with two ticket rows implicate server-side idempotency or transaction enforcement.

## Chapter summary

Agent testing turns business contracts into persistent assertions independent of the implementation under test. Separating cumulative creation counts $N(k,t)$ from surviving live records $S(k,t)$ and reconciling append-only event histories by operation identifier catches duplicate writes and delete-then-recreate bugs hidden from text, session-status, and row-count-only checks.

Unit, integration, and end-to-end tests guard distinct boundaries: lower layers pin schema checks, revisions, and policy thresholds; integration tests verify authorization, idempotency, and handle-reopening recovery against real SQLite transactions; and end-to-end tests verify public entry points, manifests, and cross-process recovery. Fixed models, controlled clocks, and isolated fixtures eliminate incidental flakiness, while paired failing probes and bounded state-sequence enumeration verify the strength of the assertions themselves.

This chapter establishes single-task and project-level behavioral testing over local deterministic dependencies without yet covering multi-slice release gates, cross-version trajectory projections, or systematic sandbox fault injection. The next chapter ([Chapter 38](ch38_regression_fault_injection.md)) builds on this test foundation to develop evaluation regression suites, OpenTelemetry observability assertions, and controlled fault-injection drills.

## References

<a id="fn:r37-idempotency"></a>
<a id="ref-37-1"></a>

[1] Featonby M (n.d.) *Making retries safe with idempotent APIs*. AWS Builders' Library. Covers caller-provided IDs, atomic recording of effects and IDs, and new intent under the same ID. Accessed 11 November 2026. [Article](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/)

<a id="fn:r37-pyramid"></a>
<a id="ref-37-2"></a>

[2] Vocke H (2018) *The Practical Test Pyramid*, 2018-02-26. Ham Vocke's article on Martin Fowler's site, used here for layered organization. [Article](https://martinfowler.com/articles/practical-test-pyramid.html)

<a id="fn:r37-sqlite"></a>
<a id="ref-37-3"></a>

[3] SQLite (n.d.) [Transaction](https://www.sqlite.org/lang_transaction.html). Accessed 11 November 2026. Read and write transactions, including `BEGIN IMMEDIATE`.

<a id="fn:r37-mock"></a>
<a id="ref-37-4"></a>

[4] Python Software Foundation (n.d.) [unittest.mock — mock object library, Python 3.12](https://docs.python.org/3.12/library/unittest.mock.html). Accessed 11 November 2026. Object replacement, specifications, and where to patch.

<a id="fn:r37-fixtures"></a>
<a id="ref-37-5"></a>

[5] pytest developers (n.d.) [How to use fixtures, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/fixtures.html). Accessed 11 November 2026. Fixture scope and teardown.

<a id="fn:r37-flaky"></a>
<a id="ref-37-6"></a>

[6] pytest developers (n.d.) [Flaky tests, pytest 8.3](https://docs.pytest.org/en/8.3.x/explanation/flaky.html). Accessed 11 November 2026. System state, isolation, and order dependencies.

<a id="fn:r37-monkeypatch"></a>
<a id="ref-37-7"></a>

[7] pytest developers (n.d.) [How to monkeypatch/mock modules and environments, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/monkeypatch.html). Accessed 11 November 2026. Replacement and automatic undo after a test.

<a id="fn:r37-hypothesis"></a>
<a id="ref-37-8"></a>

[8] Hypothesis (n.d.) [Stateful tests](https://hypothesis.readthedocs.io/en/latest/stateful.html). Accessed 11 November 2026. Rules and invariants for multi-step tests. Used as background for a possible extension.

<a id="fn:r37-reports"></a>
<a id="ref-37-9"></a>

[9] pytest developers (n.d.) [Managing pytest's output, pytest 8.3](https://docs.pytest.org/en/8.3.x/how-to/output.html). Accessed 11 November 2026. JUnit XML output and timing conventions.

<a id="fn:r37-coverage"></a>
<a id="ref-37-10"></a>

[10] coverage.py (n.d.) [Branch coverage measurement, version 7.6.1](https://coverage.readthedocs.io/en/7.6.1/branch.html). Accessed 11 November 2026. Branch execution statistics.
