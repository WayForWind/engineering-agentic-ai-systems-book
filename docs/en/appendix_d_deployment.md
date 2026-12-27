# Appendix D: Deployment Tiers and Acceptance Templates

Deployment acceptance poses two questions. May the current configuration accept new tasks? Can earlier operations still be reconciled with their recorded effects? This appendix compares single-host, queue-worker, and multitenant deployments. Four records from one local exercise cover launch, rejection of a misconfigured canary, restoration of routing, and retirement of the intake path.

The original examples, code, and fixtures use the repository's MIT license. They contain no real business or personal data. The method assumptions are described in [Chapter 30](part7/ch30_production_governance.md), [Chapter 33](part8/ch33_enterprise_adoption.md), [Chapter 36](part9/ch36_reference_implementation.md), and [Chapter 37](part9/ch37_agent_testing.md). [Chapter 39](part9/ch39_deployment_continuous_delivery.md) connects the release workflow. Keep independent-review status with each record and do not infer it from the author's self-check.

## D.1 Using deployment tiers and acceptance records

Choose a deployment tier from task scope, state ownership, isolation, and recovery requirements. Running on one machine does not limit the system to one role. A queue does not automatically provide reliable takeover. Adding a `tenant` field to a record does not implement real tenant authentication. List the boundaries that must be protected, then compare them with the capabilities and evidence of the implementation.

Bind every operation to an input version and actual evidence. At minimum, retain the operation ID, target boundary, source-code and data identity, configuration, preconditions, command, expected result, actual result, exit code, effect checks, stop conditions, responsibility, and outstanding work. A version name records what a maintainer calls a baseline. A content digest helps find drift. Neither alone proves that a release package is trusted or meets a supply-chain level. Chapter 36 explains locks and run manifests further.

The status of a record reflects its evidence. **Run** means the command and observations can be located. **Exercise setting** identifies a parameter chosen for this run. **Pending review** means the result still needs an independent check. **Unverified** indicates missing evidence. The execution record, independent review, and release approval are separate.

Table D.1 records the identity, effects, and review status of a deployment separately.

**Table D.1** Fields and local values in a deployment record

| Field | Value recorded here | What to check when using it |
| --- | --- | --- |
| Data and scenario | Enterprise policy research and simulated tickets, 8 original tasks, 2 policies | Do not present this as a real enterprise run or the book's formal dataset |
| Source identity | `source_inventory_digest` in the output root `report.json`, corresponding to `asset_inventory.json` | Inputs and source match the digest. This is not a signature |
| Environment | Python 3.12, standard library, and SQLite. Exact patch and platform are in the run record | Install from the lock and record the actual environment separately |
| License and materials | Original MIT materials, with no external tickets, accounts, or real personal data | Add source, version, and license for every new dependency or material |
| Executor | `trusted_local_driver`, called by the local command | This is only a trusted test boundary, not a real approver |
| Independent review | No independent review recorded | Record author self-check, team approval, and independent reproduction separately |

## D.2 Three reference deployment configurations

Record execution topology, tenant isolation, and environment stage separately. Single-host and queue-worker describe execution topology and can both serve multiple tenants. `local`, `test`, and `staging` in Chapter 39 describe environment stages. A “single-host, multi-tenant, test” deployment still needs query authorization and data-isolation checks. The table lists three reference configurations.

The same topology calls for different checks in development, testing, and staging (Table D.2).

**Table D.2** Checks by deployment configuration and environment

| Architecture tier | Local development | Test | Staging |
| --- | --- | --- | --- |
| Single-host | Minimal loop and fixed fixtures | Isolated copy, fault, and recovery tests | Rehearse with the same artifacts. Single-host does not provide disaster tolerance automatically |
| Queue worker | Explain the protocol with a local double | Verify claiming, redelivery, takeover, and durable identity | Re-accept under the target queue, storage, and network conditions |
| Multi-tenant | Use synthetic identities to explain boundaries | Verify independent test identities, data, quotas, and recovery paths | Verify with real controlled identities and isolation configuration. Do not reuse fixture conclusions |

These cells describe capabilities to check. They do not claim that all nine environment combinations have been verified in this book.

### D.2.1 Single-host deployment keeps state and effects explainable

A single-host tier suits teaching, development, and small boundaries. It keeps environment and fault variables local so the task, run manifest, and business effects can be checked first. Still state which information survives process exit, which database stores the business result, and whether recovery reuses the original operation ID. The local client state and simulated service state use separate stores. There is no transaction across the two databases, so an interruption can fall between their commits.

Use the existing `run.py` entry point. From the repository root, run the following command with a new output name that does not already exist.

```powershell
uv sync --project examples/ch36 --python 3.12 --locked
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/single-first
```

The [Chapter 36](part9/ch36_reference_implementation.md) base entry point `run.py` uses the same application in all three projects. PRJ-2 executes verification steps in sequence and records a research-evidence verification event. That event alone does not show that a lost worker can complete a handoff. The PRJ-3 slice interrupts after the service commit and starts another client process to recover. It tests a specific interruption window and stable operation ID. It does not test a highly available platform and provides no evidence for host failure, power loss, disk damage, or network partition.

### D.2.2 Queue workers give claims, handoffs, and results durable identity

A queue tier adds task claiming, leases, candidate submission, acknowledgments, and takeover. When a member disappears, do not simply create another worker to repeat the work. Before takeover, determine when the old grant expired, how to fence its result, and whether an effect that already occurred can be queried. Task and receipt state transitions need an explicit local atomic boundary. Business tools still need their own idempotency records.

The `run_study.py project2` extension introduces a SQLite authoritative task board and an independent business service for PRJ-2. Research, execution, and verification run in separate child processes, and the driver schedules them by dependency. The observation covers only a local persistent queue. It cannot establish the parallel throughput of a distributed message broker. Each lease lasts 6 virtual ticks, each work item allows at most 3 claims, the root RPC request budget is 240, and the project deadline is 10,000 ticks. These are parameters of this exercise.

```powershell
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run_study.py project2 --output outputs/project2-first
```

Eight tasks pass through 24 role work items. The first executor exits with code 42 after the service has committed but before it returns the result. After the lease expires, a new process queries and resumes the same operation, with exit code 0. The final service contains three tickets that meet the allowed conditions. The other tasks retain their rejection reasons. The engineering entry point, task identity, and independent reads are in `examples/ch36/src/book_reference/project2.py`.

### D.2.3 Multi-tenant deployment requires separate checks for identity, data, and quotas

A multi-tenant tier connects trusted identity, object scope, data isolation, quotas, audit, and administrative access. Recheck access to the target object on every create, query, and recovery. Do not verify `tenant` only during initial creation. Backups, logs, and administrator paths can also cross the boundary and must be included in deployment verification.

The local probe checks only limited properties of the simulated service. `course-A` and `course-B` can store objects under the same operation ID, while a grant for A cannot create a new object for B. The trusted local driver supplies identity, and the grant is an in-memory object rather than an authentication token. This evidence does not establish real IAM, row-level database security, cross-machine isolation, tenant quotas, or real secret revocation.

Table D.3 separates behavior already checked locally from capabilities that still need testing in the target environment.

**Table D.3** Evidence for single-host, queue-worker, and multitenant deployments

| Item | Single-host | Queue worker | Multi-tenant |
| --- | --- | --- | --- |
| Current entry | `run.py reproduce` | `run_study.py project2` | Tenant probe in `run_study.py deploy` |
| Processes and scheduling | Local client, with a separate process for recovery | Three independent role processes, scheduled in sequence | Two trusted tenants in one local simulated service |
| State location | One SQLite file for the client and one for the service | An authoritative task board, receipts, and budget in addition to the service state | Service keys include `tenant`, with two test grants |
| Checks run | Fixed task, unique effect, and interruption recovery | 24 handoffs, leases, submission receipts, and business verification | Same-key partitioning and rejection of a grant from the wrong tenant |
| Unverified boundaries | Host damage, disaster tolerance, capacity, and performance | Multi-host concurrency, real network proxy, and production scaling | Real authentication, quotas, TLS, and administrator/log isolation |
| Evidence to add before selection | Task/data boundary and backup-recovery requirements | Message persistence, clocks, takeover, and queue operations | Identity source, end-to-end access, and audit ownership |

The three configurations are maintained separately in `fixtures/study/deploy_profiles.json` and use the same version as the report. Capacity cannot be inferred from “3 workers.” To claim throughput, latency, or resource guarantees, fix load, machines, faults, and statistical definitions separately and use the measurement conventions from Chapter 27.

### Fillable acceptance record

Table D.4 provides a record for an independent review. Each pending check needs a status and a named owner.

**Table D.4** Deployment acceptance record template

| Item | Record for this run |
| --- | --- |
| Release identity and scope | |
| Topology, tenant mode, and environment stage | |
| Preconditions and command | |
| Expected result, actual result, and exit status | |
| Business effects and evidence location | |
| Observation window, minimum sample, and stop conditions | |
| Recovery target and unresolved work | |
| Executor, approver, and reviewer | |

## D.3 Launch and canary acceptance

### D.3.1 Launch acceptance covers a matching set of artifacts

Launch checks confirm that code, dependencies, tasks, policies, prompts, schemas, and configuration refer to the same baseline, and that rejection, timeout, recovery, and cancellation remain explainable. Never write secrets into the manifest or raw experiment record. Production credentials come from a controlled facility. The basic teaching path reads no real credentials. Record environment construction separately from execution. Obtaining Python or dependencies may require network access during setup, while the example run needs no network.

Deployment acceptance checks business effects as well as the exit code. The local PRJ-2 extension uses separate database connections to read the session state, tickets, and `created` events. For each task, the final check takes only the `decision` field from `project_expected.json`. It derives the expected status and counts from that decision. A correctly rejected task must leave no new ticket or creation event.

To check the stored fields and approval digest, the verifier builds the expected payload from the task using the same `payload_for(task)` function as the execution path. An error in that shared mapping can therefore escape detection. Record task completion and launch acceptance separately.

### D.3.2 A canary needs a scope and stop conditions

Record the candidate version, allowed objects, observation window, stop conditions, and recovery target. The local example routes candidate `local-v2` only to `T-DEMO-01` and deliberately declares a policy, `P20-A@9.9`, that is absent from the current baseline. The configuration check finds the mismatch and blocks it before new business work is assigned. It does not expand the candidate to the other seven tasks. This canary scope is local routing, not live production traffic.

Do not choose stop conditions after seeing an error. This exercise preregisters four conditions. A source digest mismatch, policy mismatch, unclosed role work, or incorrect unique-effect count stops the rollout. Production error rates, latency thresholds, and observation periods must be defined by the team according to business risk. The local fixtures provide none of those performance or capacity thresholds.

Table D.5 compares a launch that was allowed with a canary that was blocked as intended. Both checks can pass, but only the first permits deployment to continue.

**Table D.5** Launch and canary acceptance records

| Field | D-LAUNCH-01 | D-CANARY-01 |
| --- | --- | --- |
| Operation and target | Launch local `local-v1` | Candidate `local-v2`, limited to `T-DEMO-01` |
| Input configuration | Current source digest, `P20-A@2.0`, 3 roles, trusted local identity | Same source digest, incorrect policy declaration `P20-A@9.9` |
| Preconditions | Input digest passes, new directory, no real service | Existing `local-v1` and service snapshot retained |
| Expected | 24 role work items close, 3 tickets, zero effects for rejected tasks | Intake check blocks the candidate without a new effect |
| Actual | Project checks passed. All 24 role work items closed and 3 tickets were created. | `release_contract_mismatch`, business snapshot unchanged |
| Execution and exit | `run_study.py deploy`, overall exit 0 | Expected rejection captured by the same command, not an unhandled exception |
| Evidence | `deploy/launch-project/report.json`, events, and service database | Candidate and canary record in `deploy/report.json` |
| Status and responsibility | Local driver executed, author self-check | Expected block passed. No claim that the candidate is launch-ready |

## D.4 Rollback, recovery, and compensation

State which artifact combination the rollback should restore, then handle effects that already occurred. Switching back to old code or configuration does not delete tickets created earlier or retract notifications already sent. If state schemas, task inputs, and policy versions are no longer compatible, switching a pointer may not restore service. Establish compatibility conditions, backups, and a human handling path before the change.

The rollback exercise removes the local candidate route `local-v2-canary`, keeps `local-v1` current, rechecks the original configuration and source digest, and compares business snapshots before and after rollback. The 3 existing tickets and 3 creation events remain unchanged. The example does not change the database schema or delete tickets. It therefore proves only route recovery and effect preservation.

This is distinct from the task recovery in Chapter 36. Task recovery asks whether an earlier request took effect. Release rollback asks which version should receive subsequent work. Both can need stable business identifiers, but successful task restart does not substitute for a release drill. The local rollback also does not show that downgrading to every older version is safe. Check production compatibility for each actual change.

Table D.6 separates the change of version from verification of the existing tickets.

**Table D.6** Local rollback record D-ROLLBACK-01

| Field | Completed record |
| --- | --- |
| Trigger | Candidate policy declaration disagreed with the controlled policy, so canary intake rejected it |
| Original state and target | `local-v2-canary` was registered; target is the locally checked `local-v1` |
| Compatibility precondition | Source and business data were not migrated. Current original policies, tasks, and SQLite schema remain in use |
| Action | Transactionally update `active` and `canary` in the local control database, then recheck `local-v1` configuration |
| Effect check | Tenant, operation ID, payload digest, and creation-event count match before and after rollback |
| Actual result | `active` is `local-v1`, `canary` is empty, and the 3 existing tickets remain |
| Command and exit | Rollback phase of `run_study.py deploy`, overall exit 0 |
| Remaining limits | No schema downgrade, cross-host switch, external-service compensation, or real-traffic recovery was exercised |
| Review and evidence | Local self-check passed. Independent review is pending. No release approval is recorded. Verify against `deploy/report.json` and `deploy/release.sqlite`. |

If an erroneous business effect occurred, the record must say that compensation is required and list affected objects and approval boundaries. Do not hide compensation inside a rollback script, and never empty the service database just to make a test pass. The local executor rejects reuse of an existing output directory by default so that original evidence is not overwritten.

## D.5 Retirement and responsibility handoff

Retirement stops new intake, drains in-flight work, revokes applicable permissions, archives necessary data, and hands responsibility over. Draining requires checking actual state and unresolved effects. A worker process exiting is not enough. An external request with an unknown result still needs a query and human-handling owner even after automatic processing stops.

The local example first confirms that all 24 role work items are closed and that no role work remains pending. It then disables the local intake and test-grant switches. A real intake check returns `release_retired`. Finally, the SQLite backup interface saves the control record. This closes the local driver's intake path. It does not revoke any real organizational account or cloud credential.

The exercise record remains in the local output directory for review, and the script does not delete it automatically. A data owner must decide retention and deletion for real data under the applicable policy and professional review. The example supplies no universal retention period. A backup must also state its access scope and recovery verification. Copying one file is not enough to declare archival complete.

Table D.7 distinguishes stopping intake, accounting for work in progress, and preserving records.

**Table D.7** Local retirement record D-RETIRE-01

| Field | Completed record |
| --- | --- |
| Scope | This local PRJ-2 configuration exercise. No remote or real business is involved |
| Stop entry | Control database sets `intake=0` and `grants=0`; new intake returns `release_retired` |
| In-flight check | 24 coordination items are closed. Unclosed, canceled, and escalated work count is 0 |
| Existing effects | Retain 3 legitimate simulated tickets. Retirement is not cancellation of those effects |
| Permission handling | Disable the local driver's test-grant entry point. Real credential revocation is unverified |
| Data and archive | SQLite backup saves `retired-control.sqlite`; original records remain and are not deleted automatically |
| Handoff owner | The service maintainer retains the record. A real deployment must name the business and data owners |
| Command and exit | Retirement phase of `run_study.py deploy`, overall exit 0 |
| Acceptance | No role work remains, new intake is rejected, and the archive is locatable. Production retirement is outside this run |

## D.6 Reproduction, evidence, and extension

Full reproduction covers the local projects, the three chapter studies, and the lifecycle exercise above.

```powershell
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run_study.py all --output outputs/study-first
uv run --python 3.12 --locked --extra test pytest
```

To run only this appendix, replace `all` with `deploy` and use another new output directory. The root `report.json` from `all` records the environment, data inventory, and source digest. Each child report lists actual results. `deploy/report.json` summarizes the four lifecycle operations. `launch-project/` retains role events, task state, and the business database. `release.sqlite` stores route and intake state. `tenant-probe.sqlite` stores the limited tenant check. The repository provides shareable JSON and JSONL records in `examples/ch36/reports/study_20261120/`. Rebuild raw SQLite state with the same versioned command. Do not require a user's local directory.

The basic path uses no network and no secret at run time. Data and rules are original fictional material. Distinguish execution time, virtual time, and production recovery time. Repeated deterministic runs are not independent samples automatically. If a real model, network service, or external queue is added, create a new experiment card and record endpoint, version, budget, repetitions, variation, and permissions.

Table D.8 identifies the additional evidence needed to extend the local exercise to a live deployment.

**Table D.8** Scope of local checks and evidence required for production

| Check area | Material currently traceable | Evidence still needed before a real deployment |
| --- | --- | --- |
| Identity and authorization | Trusted process, test grants, rejection of the wrong tenant | Real identity verification, read/write/query permissions, revocation, and administrator paths |
| Messages and state | SQLite leases, receipts, candidates, and atomic state events | Actual broker configuration, network faults, redelivery window, clocks, and recovery compatibility |
| Release and rollback | Local version routes, configuration-mismatch block, and preserved effect snapshot | Real traffic, image/artifact identity, schema migration, and approved business compensation |
| Capacity and monitoring | Bounded tasks and raw event-by-event records | Load, resources, tail latency, thresholds, alerts, and named owners |
| Independent reproduction | Author's same-machine run in a new directory and tests | Independent reproduction, issue closure, and approval records |

In the release drills in [Chapter 39](part9/ch39_deployment_continuous_delivery.md), the original operation ID locates earlier effects. The target version identifies the configuration for new work after recovery. Any item that cannot be reconciled remains open.

### Materials and evidence note

The counts and outcomes come from running `deployment_study.py` on local fixtures. Review requires matching versions of the inputs and reports. [Chapter 36](part9/ch36_reference_implementation.md) describes environment locks and manifest checks. [Chapter 37](part9/ch37_agent_testing.md) explains how a separate connection verifies the effects stored in SQLite.
