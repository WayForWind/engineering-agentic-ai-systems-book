# Chapter 30: Production Deployment, Monitoring, and Governance

## Abstract

Production governance connects service objectives, active versions and accountability to individual tasks. This chapter compares three deployment tiers and examines admission, in-flight work, observability and retirement. An R17/R18 rollback exercise and CPU experiments illustrate how to verify and restore the effective configuration across code, models, prompts, tools, knowledge and caches.

## Keywords

Production deployment · Observability · Service level objectives · Canary rollouts · Rollback · Governance

## 30.1 Production governance and change control

### 30.1.1 Effective state and canary control

A service exposes three distinct states. Desired state records the approved release, deployed state records components loaded by each instance, and effective state records the combination a task actually used. During rolling updates, old instances may finish accepted work while new instances consume previously cached results. A deployment manifest alone cannot reconstruct the evidence behind each decision.

Release governance therefore connects tasks to their runtime composition. A long task can pin dependencies at admission or migrate at an explicit checkpoint. Pinning facilitates review but requires old dependencies to remain available. Migration shortens coexistence while requiring evidence that the new version interprets intermediate state correctly. Both strategies remain subject to current access restrictions after revocation.

A canary release limits exposure while gathering evidence. Random request assignment can balance traffic but split a session across versions. Tenant assignment preserves continuity, although a few large tenants can dominate results. Assignment units affect both the scope of failure and the number of statistically independent observations.

Suppose a thousand canary calls come from only two tenants, each sharing a knowledge configuration. If a configuration triggers failure, repeated requests from the same tenant add no configuration coverage. Expansion decisions should examine task volume, independent configurations and complete business cycles separately. Signals of irreversible harm warrant stopping rules that act before aggregate changes become statistically apparent.

Canary control must account for delayed outcomes. Suppose one hundred tasks arrive each minute, a tenth enter the candidate and business outcomes become observable ten minutes later. Even if the first task fails, about a hundred candidate tasks can enter before an outcome-based alarm becomes possible. Two more minutes to roll back add roughly twenty exposures under continued admission. Faster polling saves time only after outcomes appear.

A limit of twenty unverified exposures can instead be implemented as an in-flight cap. Each admission holds a slot until independent confirmation. Long delays stall expansion and slow evidence collection. For rare severe errors, early checks of policy versions and approval paths can pause expansion before outcomes arrive. Subsequent business results remain necessary to validate these leading indicators.

Comparing these two canary gates on the same numbers quantifies the trade-off between concurrent exposure and feedback speed. Continuous 10% admission sustains 100 concurrent unverified tasks over the 10-minute verification lag, reaching 120 cumulative exposures when a 2-minute rollback is added. Switching to a 20-slot in-flight cap cuts maximum concurrent unverified tasks fivefold (from 100 to 20) while cutting steady candidate throughput fivefold (from 10 to 2 tasks per minute), increasing the time required to collect a fixed number of observations by a factor of five while single-task verification latency remains 10 minutes. Governance policies must state explicitly whether exposure bounds or observation speed take priority.

Across a task's lifecycle, release timing, active index or policy versions, and in-flight task state define three key audit checkpoints. Admission at time $t_{\text{in}}$ binds the release manifest and immutable knowledge snapshot; deployment switching or rollback at $t_{\text{sw}}$ updates worker configurations and cache partitions; commitment or delivery at $t_{\text{out}}$ rechecks live authorizations and active security policies. Recording these checkpoints alongside traces for intermediate dependency changes is necessary to reconstruct behavior across a deployment boundary.

### 30.1.2 Responsibility for a Deployed Service

A customer service agent’s knowledge base receives a batch of new product documents. When the retrieval index is updated, entries for older products are incorrectly mapped to new models. Answer quality deteriorates within hours, but the monitoring system reports normal API availability. The team rolls back the most recent code deployment. The knowledge index and cache still use the new versions, so the errors persist.

The incident exposes two gaps. The release record omits the knowledge version, and the service objective measures only HTTP success. The team traces affected tasks to the faulty index, restores the knowledge snapshot, cache, and related prompts, then reruns those tasks to verify the answers.

Assign each agent release a unique `release_id` linking its code image, model identifier, prompt bundle, tool catalog, policies, knowledge snapshot, and data schemas. A change to any single component also creates a new release record.

Without coordinated version binding, rolling back one component often breaks cross-artifact contracts. Suppose new code `support-service@4.0.1` expects structured outputs conforming to `support-record@3` with a required `evidence_version` field, while an older prompt bundle `support-answer@4.1` omits that field. Reverting only the prompt bundle while the newer code parses its output triggers immediate deserialization and audit failures, turning a content regression into an end-to-end parsing outage.

The impact of a shutdown helps determine the deployment tier. When a departing instance holds the sole record of pending work in memory, a replacement restores admission capacity but loses that work. A durable shared queue preserves requests, yet the successor must identify external actions already completed. Identical replica counts can therefore require different recovery evidence.

### 30.1.3 Single Instances and Queue Ownership

Single instances suit teaching, personal use, and low-traffic internal tools. Model calls, tool adapters, and state management may all run in one process. This shortens the debugging path, but it creates a larger failure domain and limits scaling and isolation. Even in a single-instance deployment, separate user identities from service identities and restrict local credentials.

A teaching service can receive requests, make calls, and preserve state in one process, but it still needs separate logical identities. Users submit tasks, the service accesses models, tools use credentials to access business systems, and administrators publish configuration. Binding all these capabilities to one administrator account may simplify debugging, but an incident can then affect the entire environment.

Even a single instance needs a defined location for persistent state. After a crash, operators must be able to recover records of accepted tasks, submitted actions, and saved outputs. If conversations and steps exist only in memory, a restarted process cannot distinguish an action that never ran from one whose response was lost.

Backups should include the configuration and necessary data references. Restoring a code directory without the corresponding knowledge index, schemas, and prompt versions can produce a service that behaves differently from the pre-incident system. The recovery runbook should check the full manifest even after the program starts successfully.

Queues separate request intake from the execution of long-running tasks, making concurrency, retries, and cancellation easier to control. Worker processes can allocate resources by task type so that slow tools do not occupy every thread. Queue events need idempotency keys and a visible state machine. When a user cancels an operation, workers should stop any subsequent calls.

The intake service creates tasks and manages their deadlines; the queue delivers tasks, workers execute them, and the status database tracks progress. Define which component may update each field at each stage. If two workers receive the same task, use leases, conditional updates, or another coordination mechanism to prevent duplicate submission of the same intent. Choose the mechanism to fit the architecture.

A worker restart can interrupt calls in progress. During recovery, inspect task state and external results; do not infer business completion from whether the local process exists. Keep redelivery handling idempotent, and ensure that a worker whose lease has expired cannot submit further actions.

Queues can smooth peaks, but they can also hide delays: the intake interface may respond quickly while tasks remain queued. The service level objective should measure time from receipt to final result and distinguish queueing time from execution time. Otherwise, the system may appear highly available at the interface while missing users’ deadlines.

Define what it means to accept a task. After submission, return an accepted status only when the task and its required input references have been durably stored and can be tracked. If the service returns success before asynchronously writing to the queue, a write failure can leave the user with an unqueryable task ID. Separate intake events from execution events, and show whether each task is accepted, queued, running, awaiting confirmation, or complete. Keep recoverable records at every stage.

Worker ownership must cover the submission window. A lease identifies the worker scheduled to handle a task, but external tools must also verify the current task version and business idempotency key. If a paused worker resumes after losing ownership, it must not initiate writes. A replacement first reads persistent state to determine whether the original operation was not submitted, completed, or has an unknown outcome, then decides whether to continue. Redelivery does not mean every action should be repeated from scratch.

Plan capacity against users’ deadlines. Suppose a worker completes one task every 20 seconds on average. Four concurrent workers can complete about 12 tasks per minute under stable conditions; if 18 arrive per minute, the backlog will keep growing. Adding instances also requires headroom in shared tools and model quotas. Consider queue length, oldest-task age, and expected wait time; CPU utilization alone cannot show whether more tasks can be accepted.

Carrying those numbers forward quantifies how interface availability diverges from user deadlines. An excess of 6 tasks per minute accumulates 60 queued tasks in 10 minutes; at a processing rate of 12 tasks per minute, a task entering at the tail of that 60-item backlog waits about 5 minutes in the queue before execution starts. Throughout that interval, the asynchronous intake endpoint still returns success codes, leaving teams blind to widespread deadline misses if they monitor only intake availability.

Specify delivery terms for both synchronous requests and asynchronous tasks. Return short query results in the original response. When accepting a long report job, provide a task ID and specify how the user will be notified. Closing the page leaves the job running. Selecting Cancel creates a separate cancellation event. Deliver the finished material only through agreed channels. State the deadline, storage location, and notification scope at intake and honor them throughout the task.

### 30.1.4 Multitenant Boundaries and Shared Resources

The multi-tenant platform shares scheduling capabilities, model gateways, and observation infrastructure. However, tenant data, identities, keys, quotas, and audit records must be kept isolated. Tenant identifiers are essential for managing tasks, status, caching, vector indexes, and logs. Operations conducted by administrators across tenants require separate approval and documentation.

Table 30.1 shows how identity, data, and network boundaries change as a deployment grows from a single instance to a multitenant platform.

<a id="tab-30-1"></a>

**Table 30.1** Deployment tiers and operational boundaries

| Tier | Identity boundary | Data boundary | Network boundary | Minimum operational responsibilities |
| --- | --- | --- | --- | --- |
| Single instance | User and local service identities | Project directory and single store | Permitted model and tool domains | Ownership, backup, failure recovery |
| Queue workers | Gateway, queue, and worker identities | Task and event stores | Interservice traffic and external tools | On-call coverage, capacity, cancellation, retries |
| Multitenant platform | Tenant, platform, and administrator identities | Tenant-specific storage, caches, and indexes | Partitions, egress, and management plane | Platform SRE, security, and data owners |

Fig. 30.1 shows which components require isolation and how they communicate in each deployment.

![Identity, network, data, and operational boundaries across a single instance, queue workers, and a multitenant platform.](../../images/part7/fig_30_01_deployment_tiers-EN.svg)

<a id="fig-30-1"></a>

**Fig. 30.1** Three deployment tiers and their isolation boundaries

Carry the tenant ID through task state, object storage, caches, retrieval indexes, approvals, and audit records. Even with correct database filters, a cache key that omits the tenant can expose one tenant’s data to another. Trace tenant isolation through the entire data flow, starting with authentication at login.

A frequent cross-tenant leakage counterexample arises in shared result caches. Even when row-level database security and vector-index namespaces isolate tenants properly, a caching layer that hashes only the normalized query string without `tenant_id` and `knowledge_snapshot` breaks isolation. When tenant T1 queries a proprietary warranty exception and populates the cache, an identical phrasing from tenant T2 hits that entry and exposes T1's private summary, bypassing every downstream authorization check.

Record platform administrators’ troubleshooting permissions separately. Administrators may view operational metrics without having default access to all tenant content. Access to content, when necessary, should be controlled and audited. Platform operations do not replace user delegation, and service accounts must not use their technical capabilities to expand a user’s scope.

Shared model quotas and worker pools also affect availability isolation. A tenant’s long-running tasks can exhaust shared resources and affect others. Define enforceable rules and exceptions for quotas, scheduling, and resource pools; high-priority tasks remain subject to total capacity. If promised demand exceeds capacity, adjust the service commitment rather than hiding the shortfall through model routing.

Trace tenant isolation through one report. Task Q belongs to T2 and reads T2’s index. Its result cache key includes T2, and the report resides in T2’s object namespace. At download time, check the current principal’s permissions for T2 again. Omitting tenant scope at any step can create a cross-tenant access path. Test with similar documents bearing distinct IDs in two tenants. Query each tenant and verify the scope of every read and generated artifact.

Make shared-resource allocation rules enforceable. If one tenant submits 100 long reports while another submits one short query, a single FIFO queue may leave the short query waiting. Set per-tenant concurrency limits, queue shares, and maximum task budgets, and schedule at the task level when needed. Priority changes how scarce resources are allocated; it does not bypass authorization or data boundaries. Record the reason and duration of quota changes so a temporary increase does not become permanent occupation of shared capacity.

Applying the four-worker pool at 20 seconds per task quantifies that FIFO congestion immediately: 100 long reports from tenant A consume 500 seconds (8 minutes and 20 seconds) of pool time, forcing a 5-second short query from tenant B behind them to wait over 8 minutes. Enforcing a two-slot per-tenant cap or reserving an interactive lane with idle-capacity borrowing keeps short-query wait times bounded.

Observability and backups are also part of isolation. Metrics can usually be aggregated, while detailed traces may contain object IDs or business data. Tenant administrators should read only their own authorized events. If a backup restores T1’s index into T2’s namespace, online authentication may work correctly while still returning the wrong data. In recovery drills, use synthetic tenants to verify storage, indexes, caches, and download paths, and confirm that post-recovery boundaries match the intended ones.

### 30.1.5 Control Plane and Execution Plane

Publication, configuration, and permission management belong to the control plane; processing and tool calls belong to the execution plane. If the control plane is temporarily unavailable, whether already-approved low-risk tasks may continue depends on configuration validity periods and authorization requirements. Keep high-risk tasks pending when current permissions cannot be established.

When the execution plane fails, the control plane must still be able to throttle traffic, stop operations, and roll back. If both depend on the same unavailable service, operators may have no way to intervene. List emergency control paths and their dependencies during architecture review. Keep the ability to stop operations outside the failure domain it controls.

Keep the emergency stop path short and document its dependencies. During an incident, it may be impossible to disable an outbound tool if shutdown relies on the failing model or an unavailable business database. Provide the execution gateway with access-controlled switches for individual actions and time-limited configurations. On-call staff operate them according to the runbook; execution processes confirm which settings they loaded. Record each change, its propagation, and instances that have not acknowledged it. A dashboard showing “off” is not sufficient evidence.

Once the control plane recovers, reconstruct the sequence of operations during the outage. Refreshing an old configuration after disabling a tool could reenable it. The release controller should compare versions and reject stale updates. Use the historical release ID to reconstruct which model and prompt a task used. Apply current restrictions to decide what it can still do. Keeping these decisions separate preserves reproducibility without extending revoked permissions for tasks pinned to an older release.

A concrete counterexample shows the risk of omitting monotonic policy revisions in an independent recovery domain. Suppose an on-call engineer disables an outbound email tool via an emergency switch at 10:05, and a storage fault at 10:12 restores the configuration database to its 10:00 snapshot. Unless the monotonic revision counter and emergency-disable log reside in an independent recovery domain and are replayed after restoration, the 10:00 snapshot silently overwrites the 10:05 kill switch and reopens high-risk outbound actions.

Define disaster recovery objectives in the deployment plan. The recovery time objective (RTO) sets the maximum time from disruption to restoration of essential functions. The recovery point objective (RPO) sets the maximum acceptable data loss, expressed as a time interval. An internal reporting service might require recovery within 45 minutes and tolerate losing at most 15 minutes of draft edits. RTO governs restoration time; RPO informs backup frequency. A single “recovered” flag cannot demonstrate both. Independently verify committed external actions if their local records are lost.

Suppose a backup is saved at 10:00 and the database becomes corrupted at 10:12. Restoring the backup recovers tasks from before 10:00, but tasks accepted during the following 12 minutes may be lost. External emails and orders, however, are unaffected by restoring the database to its 10:00 state. Reconcile using intake logs, business idempotency records, and external status checks. Confirming that the database file opens is not enough to close recovery; otherwise, side effects from that interval may remain unaccounted for.

Back up the versions needed to interpret the data. An older state store may be unreadable with only a new schema parser. Restoring a knowledge index without its access filters may expose the wrong scope of data. Link the backup manifest to immutable references for schemas, prompts, tools, and required configuration. Use controlled references to a secret manager and keep raw keys out of the manifest. During recovery, retrieve credentials that are currently permitted. Restoring an old backup must never reactivate expired permissions.

Run a recovery drill in an isolated tenant. Create a report, start a task that remains in flight, and record an external submission. Restore a snapshot taken before the submission. Check whether the original task ID still supports verification, whether the submission was repeated, and whether tenant boundaries held. Record the actual recovery time, data gaps, and outcomes so the service owner can revise objectives and procedures. A successful backup job and a working end-to-end recovery path require separate acceptance checks.

## 30.2 Startup, Shutdown, and Runtime Configuration Identity

### 30.2.1 Startup Probes and Traffic Admission

A running process has not exited. Completed initialization means the model adapter and required configuration are available. Accepting new traffic also depends on queues, dependencies, and local capacity. Kubernetes distinguishes startup, liveness, and readiness probes, which control these states in different ways. [7](#ref-30-7)

Readiness criteria for an agent service can include a loaded release manifest, a verified schema version, reachable mandatory dependencies, and assurance that recovering tasks will not block new work. Loose criteria admit traffic to partially initialized instances. Overly strict criteria can take every instance out of service when just one optional dependency fails. Design readiness checks together with the policy for degraded operation.

Treating a temporary outage of an external model as a liveness failure can send every instance into a restart loop. Restarts cannot repair the remote dependency and may discard local connections and caches. A liveness check determines whether the process needs a restart. A readiness check determines whether the instance can accept tasks now. Business SLOs measure user outcomes separately.

Conflating probe roles can trigger cascading restarts. Suppose a 10-replica support service places upstream model-endpoint latency inside its HTTP liveness probe. During a 45-second provider brownout, repeated timeouts can trigger near-simultaneous container restarts across replicas if the configured failure thresholds are reached, flushing local connection pools and creating a synchronized cold-start surge the moment the provider recovers.

At startup, resolve release_id, load all dependencies, and check the schemas and tool catalog before declaring the instance ready. If some configuration values load while others fall back to defaults, record the anomaly and apply the compatibility rules. Silent defaults can leave instances running different combinations of versions.

At startup, warm up essential connections with synthetic or read-only requests. Record the scope and cost of those calls. Readiness checks establish whether the connections and configuration are usable. Separate business regression tests assess task quality.

Keep expensive business tasks out of probes. Generating a full report every few seconds consumes model quota and adds load when downstream services slow down. Liveness probes check whether the process can continue working. Readiness probes check essential initialization and local admission conditions. Use separate regression tests and less frequent probes for complex contracts and business quality. Whether a dependency failure makes an instance unready depends on whether the service can still handle a restricted set of tasks. [7](#ref-30-7)

Before marking an instance ready, verify that prompt hashes match the manifest, schemas load, the tool catalog contains no unknown versions, and the state store accepts intake records. If an optional tool is unavailable, the instance can advertise limited capabilities and accept tasks that do not depend on that tool. The router reads this status. If readiness is a single Boolean, upstream services still need a capability check to avoid sending unsupported requests to the instance.

### 30.2.2 Shutdown and In-Flight Tasks

When an instance is terminated, it first stops accepting new tasks and tells the gateway or queue that it is no longer ready. It then handles in-flight work. Kubernetes Pods have a termination grace period before the process is killed; applications must perform their own cleanup during this period. [8](#ref-30-8)

Allow short tasks to finish and pass verification within the grace period. Checkpoint longer tasks and release or transfer their leases. Leave verification records for actions with unknown external results. Tasks that exceed the grace period rely on persistent state to recover, and submitted actions continue to be tracked for external results.

The grace period should correspond to the actual task duration. The platform is set to give 30 seconds, and it is expected that a certain report task will take another five minutes. The workflow cannot wait for it to complete naturally. It first stops receiving new tasks, saves the input reference, candidate states, and submitted actions at the recoverable checkpoint, and then releases or transfers the lease. If the result of the ongoing external action is unknown, the verification flag is saved and handed over to the recovery process for investigation. Recording only "task failed" would erase evidence of possible external effects.

Operational shutdown budgets therefore front-load persistence inside the grace window, which also includes any `preStop` hook duration. Facing a 30-second grace period with five minutes of work remaining, this example allocates the first 5 to 10 seconds as a checkpoint budget: the worker stops initiating new tool calls immediately upon receiving the termination signal, flushes its latest verified checkpoint to storage, tags any unconfirmed outbound call as `pending_external_reconciliation`, and releases its queue lease after persistence completes. Reserving headroom prevents forced process termination from truncating state writes.

The shutdown may also be interrupted while the checkpoint is being saved. The intention and submission identifiers of critical tasks should be persisted before the call, and the final shutdown action only supplements the latest state. In this way, even if the grace period expires, the recovery process can still distinguish between tasks that have not yet started and those that need confirmation. The experiment can be terminated after receipt, before calling, after successful external completion, and before local confirmation, and then each task's recovery status can be checked again.

### 30.2.3 Release Identity and Resolved Dependencies

A long-running task can span a deployment. A task that reads the old prompt in the morning and loads the new tool catalog when it resumes that afternoon may run with an untested combination. Pin the release ID at intake and resolve all later dependencies from the same manifest. If an in-flight task must migrate, record the old and new versions and the results of compatibility checks.

A task can use a fixed model and prompt version while checking current authorization at execution time. Revoked security policies, invalid tool credentials, or changed data permissions should trigger a stop or reconfirmation. The release manifest preserves historical configuration; the authorization system determines the currently permitted scope of execution.

The cache key includes the tenant, knowledge snapshot, retrieval configuration, and necessary permission scope. After the knowledge is rolled back, the old answer cache needs to be invalidated or rechecked. Switching the index alias alone does not process the cache, so users may still see answers from failed versions. The recovery experiment covers both new tasks and tasks that have already started during the failure period; these two types of behaviors may differ.

The release manifest records the intended configuration. Workers must also record what they actually resolve at startup. A model alias may point to a new service version, a knowledge alias may have switched indexes, and the tool catalog may have been updated in place. Record the manifest ID, resolved versions, configuration hashes, and load times together to detect differences between instances running the same release.

Set R17 to declare C4, M2, P8, T3, and K11. After worker W1 loads its manifest, all resolved dependencies match; however, W2 still retains K12 in its cache. Both have a release_id of R17, but only W1 meets the dependency checks required for this release. To determine readiness, W2 will be excluded from the new task traffic. After reloading, acceptance will be checked again. Errors are aggregated based on the release_id, which hides any differences between instances.

Long tasks pin their dependency list at admission and read those original records during recovery. Task Q7 has obtained evidence E12 from K12 before the platform switches back to K11. The recovery policy may let Q7 retain its original binding and suspend execution pending review, or, if resuming under R17, invalidate K12-derived evidence and re-retrieve from K11. Both options require keeping an event record indicating from which checkpoint the recovery was performed, as well as which candidates were discarded.

Process permission revocations separately in real time. Retaining an older prompt for a task does not extend an earlier approval. Workers read current authorization before critical actions. Configuration versions support reproduction of the generation process. Authorization state governs what can happen now. Store these objects separately and check both during rollback.

Fixed dependencies still leave external facts that can change. Model services may expose only aliases, knowledge sources may update in real time, and permissions may be revoked at any moment. Record the resolved versions and read times where available, and specify which facts a task must keep current. Preserve acquired evidence at checkpoints when appropriate, and reauthorize before critical actions. Freezing every object can extend expired permissions; always reading the latest version can mix evidence in a long-running task. Define the contract for each object type.

Configuring drift monitoring allows for a comparison of the actual snapshots of the instances. The targets in R17 have the same configuration. W1 loads K11, while W2 loads K12. The management interface should directly expose any differences between the two. W2 does not currently receive new tasks that rely on knowledge retrieval. After fixing the issue, confirm the reference to K11 using known queries, and then restore the capability. Restarting the process without checking the actual dependencies may lead to another instance of loading K12 from the same incorrect alias, resulting in a cycle of repeated restarts without any real recovery.

Mapping release switch time $t_{\text{sw}}$, active index or policy versions, and in-flight task state identifies four operational cases: three time-ordered cohorts plus an orthogonal authorization-revocation check. The first cohort completed before $t_{\text{sw}}$ under pure R17 or pure R18, requiring retrospective impact review for any task that cited faulty K12. The second cohort was admitted under R18 before $t_{\text{sw}}$ and remains in flight at rollback, such as task Q7 holding K12-derived evidence E12; it can retain its original binding while suspended for review, or if resumed under R17 must rebind to K11 and invalidate derived artifacts.

The third cohort arrives after $t_{\text{sw}}$ and should run under R17 with K11, yet can still receive K12 answers if it hits an unpartitioned cache or a lagging worker like W2, creating a false recovery. Orthogonal to these three time cohorts is live authorization revocation: regardless of admission timing, any task whose active permissions or policies are revoked before $t_{\text{out}}$ keeps reproducible generation metadata while obeying current execution restrictions. Auditing all four operational cases prevents one group's recovery from masking another's failure.

## 30.3 Business Observability, Service Level Objectives, and Alerts

OpenTelemetry defines traces, metrics, and logs as telemetry signals that can be correlated [5](#ref-30-5). Agents also require model events, tool calls, approvals, state transitions, and verification results. All events share `trace_id`, `task_id`, `tenant_id`, and `release_id`. Sensitive fields are redacted in accordance with data policies.

Logs capture individual events and errors. A trace shows how one task moved across components over time. Metrics reveal aggregate trends and trigger alerts. Diagnosing a task often requires several signals. When error rates rise, use traces to locate the affected component. When answer quality declines, examine evaluation tasks and the sources of evidence. Table 30.2 links each alert condition to an owner and a criterion for recovery.

<a id="tab-30-2"></a>

**Table 30.2** Service level objectives and alert ownership

| Service objective | Metric and window | Alert criterion | Owner | Recovery criterion |
| --- | --- | --- | --- | --- |
| Core task success | Success rate for risk-sensitive tasks over a rolling 24 hours | Rapid error budget consumption | On-call product staff and model engineering | Recovery on the regression suite and production slices |
| Constraint compliance | Count of high-risk unauthorized actions | Any severe incident | On-call security staff | Blocking rules effective and impact assessment complete |
| Task latency | End-to-end P95 | Budget exceeded in consecutive windows | Runtime platform team | Queue and downstream latency recover |
| Cost | Cost per successful task | Sustained departure from baseline | Service owner | Effects of retries, routing, and pricing accounted for |
| Evidence completeness | Proportion of traceable tasks | Below audit threshold | Data and platform teams | Missing events restored or release restricted |

An SLO states a target for a time window and allows a limited error budget. Google SRE guidance emphasizes defining SLOs with user-perceived measures [1](#ref-30-1). Agent services should include successful tasks that comply with constraints in their objectives, while retaining interface availability as a component metric.

Every alert should lead to action. Specify an owner, the first check, the escalation path, and the recovery criteria. Frequent alerts that require no response cause alert fatigue. Move them to a dashboard or combine them into a more useful signal.

### 30.3.1 Defining Task Metrics and Calculating Service Level Objectives

The success rate of tasks requires defining a starting point, an ending point, a denominator, and a determination delay. It’s important to distinguish between situations where the task is canceled by the user, system failures due to unauthorized actions, external dependencies that fail, and errors in output results. Both the success rate of service tasks and the proportion of cases handled in accordance with policies should be reported separately. However, both metrics use their own defined denominators for calculation purposes.

Some tasks take several hours to have their results verified. The real-time dashboard displays the tentative status first. After the verification is completed, the final status is updated, and the revision time is retained. When there is no mechanism for updating the status, the tool is considered to have succeeded just after returning a success message. Subsequent failures disappear from the statistics. The aggregate report indicates the number of tasks that have not yet been verified.

The service level objective is measured by the amount of failures allowed in a budget. In this teaching example, there are one hundred thousand tasks within a window that meet the statistical criteria. The target success rate is 99%, and the allowed number of failures is one thousand. If eight hundred failures have already occurred, the remaining budget is two hundred failures. This budget applies only to these measurement criteria and window. Do not directly add different task volumes or risk levels together.

First, define the success of tasks: The product passes business checks, is delivered within the specified time frame, and complies with required authorizations. The statistics are based on each task that has been accepted. Retries and model upgrades still count as part of the original task. Requests rejected due to incorrect format before receipt are recorded in separate metrics to avoid mixing unaccepted requests with failed executions.

There is an acceptance window with 10,000 tasks that have been accepted. Among these, 9,850 tasks have been successfully verified, 120 tasks have failed outright, and 30 tasks have results pending verification. The success rate is 98.5%, the failure rate is 1.2%, and the unknown proportion is 0.3%. If the target is 99%, then 100 tasks can fail; just 120 outright failures already exceed the budget. The unknown tasks will continue to be tracked.

If it is confirmed later that 20 out of the 30 items were successful and 10 failed, then the total number of successful items would be 9870, while the number of failed items would be 130. The denominator remains at 10000 throughout all stages of the process. Only the status is updated during subsequent verifications. If we temporarily exclude those items that are unknown, we would get approximately 98.80% success rate, which is 9850/9970. As the denominator changes over the course of the investigation, it becomes impossible to accurately interpret trends using this dashboard.

Alerts should also account for burn rate. Suppose 60 confirmed failures occur in the first four hours. Only 40 failures remain in the budget for that same fixed window. On-call staff should check whether failures cluster around R18, older-model queries, or a particular tenant, then limit the affected traffic according to policy. Error budgets help prioritize reliability work; serious unauthorized incidents still follow separate suspension procedures.

Aggregate latency and cost using the same task relationship. Task Q7 calls the model three times internally, and all three calls are recorded, but the final count is one task. Retain costs incurred by failed tasks as well. Use traces to inspect individual retries, metrics to observe rates, and business verification events to determine final task status. Link all three through `task_id` and keep the aggregation rules consistent.

Delayed outcomes also need a complete measurement definition. If the target is a report that users can read within two minutes of submission, timing includes intake, queueing, generation, tool processing, approval waits, and storage. If business rules pause the clock during human approval, define that explicitly and report the wait separately. Measuring only model calls ignores the queue while users are still waiting. Set different targets for different task types; combining short queries and hour-long reports into one P95 metric is difficult to interpret.

Error budgets can be used to determine the level of urgency based on consumption rates. The target allows for a 1% failure rate; if the failure rate within a certain observation window reaches 5%, the observed failure rate is five times the allowable rate. If the task structure remains stable and this rate is maintained, the budget will be exhausted much faster than planned. Short windows are used to detect sudden deteriorations, while longer windows are used to assess ongoing effects. Using both types of windows together can reduce the occurrence of accidental failures due to small samples, while also avoiding masking problems that occur recently over time.

Translating burn rate into time-to-exhaustion makes on-call urgency concrete. Assuming steady traffic and a full-period budget over a 30-day (720-hour) window with a 99% objective, a sustained 5% failure rate (5x burn) consumes the entire 1% error budget in 6 days (144 hours), while a 10% failure rate (10x burn) exhausts it in 3 days (72 hours). Aggregate metrics also dilute localized failures: if legacy-product queries represent 5% of volume and fail at 20% under K12 while current-product queries (95% of volume) fail at 0.2%, aggregate failure is 1.19% (98.81% overall success), which already exceeds a 1% budget yet masks severe legacy-slice degradation unless alerts slice by product version.

Pairing multi-window burn-rate alerts balances detection speed against noise filtering. A 1-hour primary window paired with a 5-minute confirmation window at 14.4x burn catches sudden service-wide regressions within minutes, while a 6-hour primary window paired with a 30-minute confirmation window at 6x burn filters brief spikes without missing slow drift. Meanwhile, unauthorized outbound writes bypass error budgets altogether and trigger immediate zero-tolerance stop alerts on any confirmed occurrence.

Track service outcomes and security incidents separately. Correctly refusing an unauthorized request can count as compliant handling even when it produces no business deliverable. An unapproved disclosure must trigger its own incident even if the report was generated successfully. Define metrics around actual task goals and document the numerator, denominator, and treatment of each status. A single score may be convenient to display. Retain the underlying categories so that on-call staff can identify which capability to disable.

### 30.3.2 Alert Runbooks and Event Correlation

For quality degradation alarms, first compare the task slices with the released version, then check the source of evidence and changes in the verifier. For latency alarms, first look at the queue time and dependent processing times, then check for retries. For cost alarms, verify the actual usage, route upgrades, and price snapshots. Although these three types of alarms may occur simultaneously, the first checks are not identical.

In the R18 knowledge regression, cross-signal correlation shortens root-cause localization sharply. While HTTP availability metrics remain flat, business-verification failure metrics climb on the legacy-product slice. On-call staff sample affected `task_id` records from that slice, pivot via `trace_id` into retrieval spans resolving `knowledge_snapshot=K12` under `release_id=R18`, and run a paired K11-versus-K12 retrieval comparison on the same task to confirm the index mismatch without opening unredacted user content.

The alert message includes information such as the affected range, start time, notification identifier, related dashboards, and entry points for corresponding procedures. It is important to avoid copying complete user inputs or sensitive attachments into the notifications. Staff members should have access to the tracking pages only through authorized identifiers. If telemetry data is missing, the procedure should specify restrictions on high-risk operations. Batch submissions should not be continued unless the execution results are visible.

A single user task can involve multiple model calls, tool actions, and approvals. The field task_id identifies the business task, trace_id links the events in one end-to-end run, call_id identifies an individual call, and release_id records the version used. When resuming or retrying a task, keep the link to the original task and assign a new execution ID to preserve the history of earlier attempts.

The event records at least the time of occurrence, component involved, type, status, and necessary identifiers. Text content, keys, and complete attachments are not automatically included in the telemetry data. Investigators can access necessary evidence through controlled references, while standard dashboards only display aggregated information. The design of telemetry ensures that both diagnostic capabilities and minimal disclosure requirements are met.

The OpenTelemetry specification provides models and mechanisms for tracking traces, metrics, and logs. However, applications still need to define the semantics of business events. The completion of a span does not necessarily mean that the task is completed, and the tool's success does not necessarily mean that the independent acceptance criteria are met. By breaking down these stages into separate records, we can identify cases where components succeed while users fail.

Task traces must bridge asynchronous boundaries. The intake service creates Q7 and a worker handles it later. The task may cross process and queue boundaries and be redelivered. Events retain a common task link. Each new attempt receives its own ID, and tool calls link to that attempt. This captures the user’s full wait while keeping two actual calls distinct rather than merging them into a fictitious single request.

Quality evidence is usually delayed compared to transmission events. When the model span ends, the output has not yet been verified; when the submission span ends, external orders may still be in processing. Users have already received the page, but business verification may take a day to complete. Telemetry saves data from these stages, and ultimately, the task status is updated based on the business events. The dashboard displays results associated with tasks, and we cannot assume that a task is successful just because one span was successful.

Test alerts in a drill. Point a synthetic task at a stale K12 cache entry. Confirm that the quality check emits an event, the alert reaches the responsible person, and the runbook helps them locate task_id and release_id. The mere presence of a monitoring rule tells you little about whether event fields, labels, and notification routes work together. After the drill, verify that the reporting pipeline identifies synthetic events as required so that test traffic cannot distort business metrics.

### 30.3.3 Sampling, Unknown Outcomes, and Metric Labels

High-traffic systems may only retain some details of the traces, while aggregated metrics cover all requests. When investigating rare security incidents, the details that are omitted can be crucial. Telemetry policies can help preserve necessary evidence for high-risk actions, rejects, and abnormal states. However, it’s also important to control the scope of sensitive data and the duration of its retention.

Voluntary feedback often concentrates on a few task types. Missing feedback and insufficient evidence are different observations. A task can count as a verified success or failure without a user rating if business acceptance, authorization, and timing records establish the outcome. Only insufficient evidence warrants an unknown outcome, which remains in the original denominator. Provisional results need follow-up, and inapplicable tasks are reported separately.

By including the hash values of each user, task, and file in the metric labels, high time-series cardinality will be generated, and identities may be leaked. Metrics are aggregated by service, version, task type, and specific error codes. Detailed information is stored in controlled logs or traces. Investigations can be conducted by identifying tasks based on their identifiers, without relying on an infinite combination of labels.

Telemetry loss caused by excessive label cardinality is most dangerous during incident spikes. Traffic surges multiply distinct `task_id` values while retry storms multiply per-call and event identifiers; a metrics collector that runs out of memory or drops new time series creates gaps or artificially low failure curves right when degradation peaks. Confining metrics to low-cardinality version and slice dimensions while storing `task_id` links and evidence digests in controlled traces keeps telemetry reliable under load.

The granularity of version slicing must also be carefully controlled. Release identifiers can be used for short-term comparisons, while long-term reports should be aggregated based on stable versions or release dates. It’s important to retain necessary records and audit evidence before deleting historical time series, to avoid sacrificing historical insights in order to reduce storage requirements.

The sampling strategy requires a list of events that must be retained. Information related to the approval, submission, and verification of high-impact actions, as well as severe failures and abnormal migrations, can be stored as necessary. Detailed information regarding numerous successful operations is reduced according to the policy. Aggregated counts cover all tasks, while detailed traces are used for diagnosis purposes. If a task does not have a complete trace retained, it is still possible to identify the basic status and related factors. Thus, the absence of detailed records should not be interpreted as indicating that nothing occurred at all.

There are also indicators related to the completeness of records. Among the tasks that have been accepted, the proportion of tasks that have undergone publication, verification, necessary approvals, and final status determination can indicate whether there are any breaks in the audit process. If a model is called correctly, but related events continue to be lost, high-risk actions should be put into restricted mode and issues should be resolved promptly. The responsibilities assigned to the observation system must be explicitly defined in the service contract: identify which deficiencies only affect troubleshooting, and which deficiencies prevent ongoing actions from continuing. We cannot wait until an incident occurs before determining whether log discrepancies are significant.

The unknown results will be continuously updated during the verification process. The report should retain information for two different time periods. The time at which the task occurred determines which batch it belongs to, while the verification time determines when the final status can be known. It has been confirmed today that the tasks last week failed. Therefore, the final quality of last week’s batches has been updated. At the same time, the verification events are recorded today. If the data is collected based solely on the verification date, it is possible that some failures that did not occur today may be mistakenly reported as new issues. It is important for the staff on duty to avoid making incorrect judgments about these issues.

Concrete counts clarify why dual timestamps prevent misattribution. Suppose 40 tasks admitted on Monday fail delayed human review on Thursday alongside 5 genuine Thursday failures. Aggregating by verification date plots 45 failures on Thursday, tempting on-call staff to blame and roll back a benign Thursday release; anchoring outcomes to intake cohorts keeps those 40 failures attached to Monday's `release_id` and directs triage accurately.

It is also necessary to record the source of samples when conducting quality inspections. Active complaints often tend to favor failed tasks, while random sampling approaches are closer to representing the entire population. Safety inspections may also tend to focus on high-risk actions. Each type of sample has its own purpose and should not be mixed together to create a single success rate. Total counts, verified samples, and unknown tasks should be displayed separately. When calculating the overall population, it is important to use a clear measurement criteria. Changes in feedback channels may also affect the observed proportions, and these should not be interpreted as changes in the model's capabilities.

Use the same task cohorts for cost targets and business outcomes. Include model and tool charges for failed tasks. For unresolved tasks, record known costs now and append settlement adjustments later. When few tasks finish in a month, the cost per success may rise because tasks span months or because more tasks failed. Recalculate by intake cohort before drawing conclusions. A clear definition of the denominator saves operators from reconstructing it after every alert.

## 30.4 Coordinated Versioning, Canary Rollouts, and Release Gates

Sculley and others pointed out that data dependencies, configurations, and hidden consumers in machine learning systems can lead to long-term maintenance costs. [9](#ref-30-9) The release manifest explicitly records these dependencies, and the knowledge, prompts, and patterns used in evaluations become traceable assets, preventing the use of only code images to represent the entire service.

The synthetic manifest below pins the data schema in `data_schema`. The `approval_ref` field points to the change record, `approved_by` identifies the authenticated approver, and `approved_at` records the approval time. The change record must link that principal to the release content covered by the approval.

```yaml
release_id: support-agent-2026-12-02.3
code_image: support-service@4.0.1
model: support-model@2.1
prompt_bundle: support-answer@4.2
tool_registry: support-tools@7
knowledge_snapshot: products@2026-12-02T08:00Z
policy_bundle: support-policy@5
data_schema: support-record@3
evaluation_set: support-regression@9
approval_ref: change-1842
approved_by: principal/release-approver-07
approved_at: "2026-12-02T09:15:00Z"
rollback_to: support-agent-2026-11-28.6
production_release: false
```

Shadow evaluation feeds copied traffic to a candidate version without allowing external actions. It tests output and resource use. A canary rollout initially routes a small share of low-risk tasks to the candidate, then expands gradually. Apply the same criteria and task slices to the candidate and baseline. Monitor quality, risk, latency, cost, and escalation to human reviewers.

Roll back to a complete release manifest. Restoring a knowledge index requires handling caches. Restoring a tool catalog requires checking in-flight calls. Rolling back a schema requires confirming storage compatibility. Data migrations that cannot safely be reversed require a forward fix and verified backups.

Kubernetes Deployment provides a rolling update and version rollback mechanism, enabling it to manage workload images. It does not automatically determine whether the prompt and knowledge snapshots match. The application release controller still needs to verify five types of versions. [3](#ref-30-3)

Fig. 30.2 shows the five versions tracked in the rollback simulation. They form a subset of the manifest above. An operational release must also check the data schema and policy versions and confirm that approval covers the change.

![A release links code, model, prompt, tools, and knowledge. Simulated rollback alone gives 0 of 60 correct answers. Clearing stale cache entries and rebinding the in-flight task gives 60 of 60.](../../images/part7/fig_30_02_linked_release-EN.svg)

<a id="fig-30-2"></a>

**Fig. 30.2** Coordinated release and rollback of five configuration components

### 30.4.1 Error Budgets and Canary Progression

A 99% success objective allows a 1% failure rate. If failures reach 2% during an observation window, the error budget burn rate is twice the allowed rate. With stable task volume and measurement rules, the budget will run out faster. This example illustrates the ratio. Each service needs its own alert thresholds.

The policy can specify that when the budget runs out, the process of adding new features should be paused, with priority given to addressing reliability issues. However, security-related fixes or changes that reduce risks may need to continue. It’s not feasible to freeze all operations mechanically. An illustrative SRE error-budget policy pauses routine feature releases when the budget is exhausted, while keeping exceptions for urgent security fixes and repairs addressing the cause of excess errors [2](#ref-30-2). The responsibility for granting approval for these changes lies with the project leaders.

Error budgets do not permit a quota of severe unauthorized actions. Some risks are hard stop conditions, and related capabilities are limited immediately upon triggering them. Business quality, latency, and major security incidents use separate measurement criteria; they cannot be averaged together.

When the shadow version reads task copies, real-world external writes are prohibited. The output must be subjected to comparison and review processes. Replicating real data still requires compliance with data policies. The shadow environment cannot have a wider access range just because it is not intended for user interaction. Tool actions should only generate candidate solutions or be simulated in isolated environments; they should not be executed without proper consideration.

Two recurring counterexamples illustrate how shadow and canary triage fail in practice. In the first, a shadow environment blocks the primary submission endpoint while an auxiliary notification helper remains wired to a live webhook, sending duplicate emails to real customers before canary admission is approved.

In the second, a canary routes 1,000 queries from two large tenants whose catalogs contain only current product models, posting 100% canary accuracy while masking a 20% failure rate on legacy SKUs until full rollout. Shadow runs therefore require end-to-end write interception, and canary progression requires explicit coverage across product and risk slices.

A canary release affects real users, so define the scope of risk, stopping conditions, and rollback path. Selecting by traffic share alone may admit high-impact tasks too early. First restrict task types, data classification, and reversibility of actions. Document the evidence for each expansion.

The canary rollout still needs to handle task differences. When the candidate version receives tasks that are easier to handle, apparent quality may be higher. Comparisons under the same conditions should be performed when paired cases are available; when online slicing does not match exactly, it indicates a difference. If there is no evidence, no improvement percentage should be recorded.

Before a canary rollout, fix the candidate version, task slices, observation window, and stopping rules. For a knowledge update, include older models, new models, discontinued models, and cases with missing documentation. Evaluate the candidate and baseline on the same verifiable questions. Check the evidence version before the answer to distinguish retrieval errors from generation errors.

During shadow evaluation, the candidate receives copies of tasks and records only proposed external actions. During the canary phase, eligible live tasks actually reach the candidate. If users are assigned randomly, pin the version at task start to avoid switching versions between steps in one session. Before increasing the share, check whether critical slices have sufficient observations. Supplement sparse traffic with targeted regression cases.

The stop rules apply to specific events. For example, if an old model’s answer references a new model’s clause in K12, rollout expansion should be paused. If unauthorized outbound transfers occur, the related actions should be immediately terminated. If costs increase, we first track changes in calls and caching. Each rule corresponds to a source of observation and an executable action. Staff members don’t need to improvise when explaining what “significant quality decline” actually means.

The rollback record includes the actual traffic range, operational list, verification results, failed tasks, and decision-makers. When a rollback occurs, this record is directly used to identify the affected tasks, clean up the corresponding caches, and handle in-flight work. Canary rollout generates both the basis for going live and the recovery list at the same time.

It is best to perform canary rollout based on stable business objects. If the same session's requests are randomized each time, using R17 in the first step and R18 in the second step may lead to quality differences due to mixed configurations. When tasks are received, the version should be fixed, and subsequent events should reference the same list. If migration is necessary, clear checkpoints should be used. When distributing traffic based on users or tenants, attention should also be paid to task distribution. The concentrated traffic from a major customer may make the candidate groups different from the baseline groups.

The number of observations needs to cover key slices. The candidate has processed ten thousand ordinary queries, but no discontinued models have been encountered yet. Therefore, it is still not possible to confirm the recovery of this path based on this information. Discontinued models, missing data, and old version contracts should be included in the targeted regression process. The canary rollout will be checked again to identify actual changes. Sample counts and errors for each slice should be recorded separately, and the scope should be expanded based on actual coverage. For paths with low traffic but high impact, it is better to retain manual confirmation rather than releasing them early based on the average of all data.

The comparison objects for shadow evaluations should also be fixed. When candidates read different knowledge snapshots compared to the baseline, the differences in answers may come from retrieval; when the same evidence is read but the prompts are different, it is closer to a prompt comparison. The evaluation can be broken down into retrieval regression, fixed-evidence generation regression, and complete-task regression, each targeting different failure points. The complete canary rollout reflects the overall performance of the service, while hierarchical regression helps in pinpointing issues. Together, these two approaches form the basis for release evaluation.

### 30.4.2 Change Approval and Data Compatibility

The approver has confirmed the purpose, evidence, and risks involved in the changes. The executor will carry out the changes according to the approved list. However, during execution, it was found that the actual version did not match the list. Therefore, the process was stopped, and a review was conducted again. No changes were made to the version that seemed similar to the list. The release system records the immutable identifier of the approved objects, thereby preventing any further changes after approval.

In a small team, one person may prepare and deploy a release. Define how the work will be reviewed and add independent review or a post-release audit for high-impact changes. Assign duties according to risk and team capacity. Job titles alone leave important questions open. Record who may halt the rollout, who handles the impact on data, and who informs users.

Code rollback requires the previous application version to remain compatible with stored data. If the new version deletes old fields or changes units, even if the old program is restarted, it may still misinterpret the data. Before release, specify the compatibility range between the new and old versions. First, increase the compatibility for reading, then migrate the data, and finally discontinue using the old representation as planned.

Irreversible migrations require a forward repair plan and verified backups. The rollback runbook identifies components that can be restored directly, compatibility layers that must remain in place, and data requiring manual verification. Before restoring an old database snapshot, identify legitimate transactions added since migration and arrange to reapply them.

Data changes can be implemented in a phased manner with compatibility. Assume that the old objects only have product_id, while the new version requires both product_id and product_version. First, deploy programs that can read both types of objects. Then, allow new writes to carry the version information. Verify whether the old records can be supplemented from reliable sources. Finally, tighten the requirements. When it is impossible to determine the version of the old records, they should be retained for verification purposes. It is not appropriate to always use the current product version. Adding new fields to the schema may seem simple, but in reality, it involves issues related to historical meanings and rollback capabilities.

Before rolling back, check for legitimate work created since the release. Reports written under R18 may use fields that R17 cannot read. Restoring an old database snapshot could erase those reports. Plan separately for the application, stored data, and new writes. Preserve read compatibility or deploy a forward fix where necessary. Recovery is complete when user-visible results agree with system state, even if some components must remain on newer versions.

Keep the approved release immutable. The change request specifies the manifest and evaluation results, and the operator may deploy only that combination. If the knowledge snapshot is missing or a tool schema is incompatible, halt deployment and reopen the review. Substituting the latest available version would put the deployment outside the scope of approval. Record the dependencies actually resolved and compare them with the approved manifest item by item. Any mismatch fails the release gate.

Check for changes in tool permissions at the release gate. A catalog update that permits reads from arbitrary paths or adds an outbound transfer parameter expands the service’s capabilities even if the code is unchanged. Adding internal documents to a knowledge base also changes the scope of accessible data. List both kinds of change in the release request and have the relevant owners reassess permitted tasks. An approval process limited to container images will miss changes introduced through natural language configuration, indexes, and tool catalogs.

Dependency integrity can be verified through the checklist. During the build phase, source versions and artifact digests are recorded, and this combination is used for evaluation. After approval, the same combination is deployed. If the content pulled by the deployer does not match the recorded digest, deployment stops rather than continuing with a same-named file. If an asset is dynamically provided by a remote system, resolved dependency versions are recorded, and if necessary, its variable range is limited. Matching names only provide addressing; matching content digests establish that the evaluated object is the same as the deployed object.

Substituting a mutable alias for a pinned snapshot ID and content digest opens a silent-change gap between approval and deployment. As a hypothetical mutation of the pinned `change-1842` manifest above, suppose the manifest had listed the mutable alias `products@latest` at 09:15Z rather than the pinned snapshot `products@2026-12-02T08:00Z` and its content digest. If an upstream indexing job ran at 09:40Z, the 10:00Z deployment would ship unreviewed data under a valid approval ticket without passing regression gates.

Protect approved releases against later edits. Freeze the manifest and evaluation references at approval so that the operator cannot silently replace a knowledge snapshot. If a change is necessary, create a new version and rerun the relevant checks. Emergency fixes may follow a predefined expedited process. Record the actual changes, decision maker, rationale, and follow-up verification even then. Without that history, the next rollback may lack a trustworthy target.

Forward repair and rollback follow the same business acceptance criteria. If a release involving schema changes produces a data structure that cannot be rolled back, the team may deploy a newer compatible version to read and correct the issue, rather than forcing a return to the older program. Both recovery paths require verification of resolved dependencies, cache invalidation, in-flight evidence consistency, and external effects. The plan lists the scope of rollback options and alternative paths for each component. Staff members can choose based on this plan, rather than making arbitrary guesses about whether old versions can read new data during an incident.

Deciding between direct rollback and shipping a forward fix turns on whether storage changes followed expand-and-contract compatibility. Unlike R18, which modifies only the knowledge snapshot, in a separate hypothetical release involving storage changes, reverting directly is shortest if the release added only nullable columns that older readers safely ignore. Once a release drops legacy columns or alters monetary units, reverting the older program would corrupt newer records, making a forward fix that preserves dual-schema readers while restoring faulty components the safer choice.

## 30.5 A Knowledge Regression and Its Rollback Experiment

### 30.5.1 Knowledge Version Mismatch and Full Rollback

R17 comprises code C4, model M2, prompt P8, tool T3, and knowledge K11. R18 changes only the knowledge snapshot to K12. The new index maps old products to new models. Given three questions and the corresponding correct product information, readers can directly check the evidence cited in their answers, without the need for an online model to participate.

The first query asks about the warranty period for an older model, but the candidate answer cites the new model’s terms. The second asks about a feature of the new model and cites the correct source. The third asks about spare parts for a discontinued model. The answer describes unavailable parts as orderable. Grouping by product version exposes the two distinct knowledge mismatches.

If only the code image is rolled back, the application will still read K12 from the knowledge alias, and the cache will still retain the R18 answers. The R17 image does not carry the K11 index. The deployment platform indicates that the old code is ready, which only proves that the workload version has been recovered, but it cannot prove that the answers are based on the recovery.

To roll back the release, point `release_id` to R17 and check that the resolved dependencies include knowledge snapshot K11, prompt P8, and tool T3. Invalidate retrieval results and cached answers bound to K12. A task that already read K12 must obtain fresh evidence from K11 or pause for review. Reusing the old evidence would mix two versions in one generation.

Configuration checks compare each loaded version with the target manifest. Known queries test the provenance of the evidence. Task checks cover new requests and long-running tasks that resume after rollback. Authorization checks must show that revoked approvals and expired credentials remain invalid. The audit record should identify who took each action, when, why, and on what evidence.

If one of the tasks fails, the limited state should be retained. For example, if knowledge has been rolled back but the cache still outputs old answers, a quality issue cannot be closed; if core tasks are recovered but the results for a small number of tasks are unknown, those tasks should also be handed off to the responsible person. Recovery records need to show the unresolved issues, rather than stating "rollback succeeded" alone.

During the rollback process, the release manifest, dependencies, operation sequence, and acceptance criteria are reviewed and retained. Each step corresponds to input evidence, expected states, and possible failure scenarios. Subsequent runs will be checked based on these criteria.

Kubernetes is responsible for workload updates and rollbacks. The application release manifest further integrates knowledge, prompts, and tools. The staff follows the recovery steps based on the same manifest and then conducts acceptance checks according to the actual tasks. [3](#ref-30-3)

This chapter establishes the governance contracts and acceptance invariants linking release timing, active index and policy versions, and in-flight task state. Chapter 39 builds on these invariants with concrete rollback runbooks, automated release gates, and end-to-end verification drills in a continuous-delivery workflow. Defining the contract boundaries first ensures that the operational drills in Chapter 39 have auditable pass criteria.

The rollback sequence can be arranged based on whether new errors continue to occur. First, suspend admission for affected task classes or enable restricted responses, and freeze the R18-related evidence. Then switch to the complete R17 manifest, ensuring that all instances load the target dependencies. Next, handle the cache and in-flight tasks. Finally, run a fixed regression suite for acceptance. After each step is completed, save the actual state. If any instance still resolves K12, it should not be allowed to continue receiving such tasks. Recovery actions should prevent further delivery of incorrect results during version mixing.

The cache key determines the scope of invalidation. A versioned cache can switch to the target namespace while the affected partition is retired. If the key omits the version and no other record identifies entries derived from K12, recovery requires broader invalidation and additional checks. Include affected answers, retrieval results, and derived summaries. Preserve data for tenants and snapshots known to be unaffected. Version identifiers therefore influence recovery cost.

Encoding tenant ID, knowledge snapshot, prompt bundle, and policy version directly into the cache key turns a disruptive global flush into an instant namespace switch. Upon rolling back to R17, new requests immediately target the K11 partition and bypass K12 entries while healthy tenants retain their hit rates. Background jobs can then evict the isolated K12 partition under retention policy without destabilizing origin traffic.

### 30.5.2 Caches, In-Flight Tasks, and CPU Experiments

The local simulation represents R17 and R18 by five version fields for code, model, prompt, tools, and knowledge. Only the knowledge version differs, K11 versus K12. The initial cache holds wrong K12 results for 60 queries. One additional task in flight is bound to K12. Table 30.3 compares version state, correct answer counts, and the knowledge binding of that task under four configurations.

<a id="tab-30-3"></a>

**Table 30.3** CPU results for four rollback configurations

| Configuration | Quality alert | Five versions match | Correct answers | In-flight task rebound to K11 | Simulation criterion met |
| --- | --- | --- | ---: | --- | --- |
| Quality alerts disabled | No | No | 0/60 | No | No |
| Code rollback only | Yes | No | 0/60 | No | No |
| Full version rollback | Yes | Yes | 0/60 | No | No |
| Versions, caches, and in-flight tasks addressed | Yes | Yes | 60/60 | Yes | Yes |

The cache keys in Table 30.3 consist solely of query IDs (`Q0` through `Q59`), with no knowledge version. A hit returns the stored result. On a miss, the simulator supplies a preset answer for the active knowledge version. The last column requires both 60 correct answers and an in-flight task whose knowledge field is K11.

The third configuration restored all five versions but reused the same keys, retrieving the wrong K12 answers for all 60 queries. With the versioned keys described in Section 30.2, a new request after rollback would look in the K11 partition. Entries confined to K12 would yield a miss. The third row does not predict the outcome under that design.

The fourth configuration cleared the cache. All 60 lookups missed and the simulator supplied the preset correct K11 values. The records retain the version combinations, cache entry count, alert, aggregate correct count, and result of the in-flight binding check. They contain no per-query retrieved documents or model answers.

The script calls the in-flight task `old-inflight`. The following discussion retains the architecture example's name Q7 for this task. It is distinct from the query with cache key `Q7`. The extra task does not enter the denominator of 60 or receive a separate answer score.

The third configuration leaves the in-flight binding at K12. The fourth sets it to K11. The script computes `inflight_restored` solely by comparing this field with K11. The fourth configuration passed the version rebinding check. It did not test invalidation of earlier evidence, fresh retrieval, or resumption of execution.

In production, cache partitions or versioned keys can separate R17 and R18 artifacts. After a switch, new tasks read only the target version’s partition. Clean up older partitions according to the retention policy. Cache keys must still include the tenant, task semantics, and necessary state versions. Returning another tenant’s answer from the correct version is also a recovery failure.

Finish acceptance by checking external business effects. Restoring a knowledge version cannot retract notifications or cancel submitted orders. Inventory these effects separately and correct or compensate for them as needed. Obtain separate sign-offs for configuration restoration, answer recovery, and external remediation. At handoff, list the outstanding objects and their owners.

In an operational system, rebinding Q7 to K11 also calls for invalidating results derived from K12. Paragraphs, citations, and candidate answers may still depend on old evidence. The controller should resume at the retrieval checkpoint and repeat retrieval, generation, and verification. Identity checks independent of the knowledge version may be retained while valid.

Further acceptance tests should compare the expected version, cache partition, evidence identifier, and answer content for each query. Even the right version can carry incorrect product data. To isolate the effects of cache clearing and rebinding, each intervention should also be tested alone after version restoration, with separate observations for new queries and work in flight.

Reading the four rows of Table 30.3 side by side highlights distinct rollback failure points. Row 1 lacks quality alerts, leaving degradation undetected. Row 2 serves as a no-effective-change control: because R17 and R18 both run code image C4, redeploying unchanged C4 without restoring K11 leaves answers uncorrected.

Row 3 restores all five version fields yet still serves 60 wrong K12 answers through unversioned cache keys while leaving the in-flight task bound to K12. Row 4 combines version restoration, cache clearing, and in-flight rebinding to reach 60/60 in the simulation; production recovery must add K12 derived-evidence invalidation and checkpoint replay on top of Row 4.

An acceptance report should distinguish the checks performed by the script from the business conditions still awaiting confirmation. If new queries use the target version but older tasks still cite invalid evidence, those tasks should remain isolated until the new checks establish that they can proceed.

### 30.5.3 Acceptance, Handoff, and Outstanding Tasks

During the rollback process, first confirm the recovery of dependent components, then verify the data and tasks. Release operators record the actual values of images, models, prompts, tools, knowledge, and strategies, and compare them with the target list item by item. For data migration that cannot be rolled back, perform separate forward repairs or compatible reads, and keep backup recovery evidence.

The handoff record should list tasks with unknown outcomes, temporary rate limits, pending manual approvals, outstanding compensating actions, and the next check time. The incoming shift needs to know which safeguards remain active and which were enabled specifically for the incident. Define criteria for lifting restrictions so that the service can return to full functionality after recovery.

External corrections should be handled separately. If the error warranty period has been sent via email, the rollback process will not revoke the email. If an order is triggered by an error in inventory management, it is necessary to verify the corresponding parties and take appropriate actions. The recovery list should include details about the errors, the scope of acceptance, the business entities involved, and the responsible persons. Then, corrections or compensations should be made according to the planned procedures. The recovery process for new inquiries can be carried out concurrently with the investigation of historical impacts. The completion times of each process should be recorded separately, and neither process can be signed off on by one process alone.

User communication also comes from known states. It can indicate that the current query has been recovered, and some historical results are being verified. It should also provide a way to access the queries that were affected. Avoid promising that all historical answers have been corrected, unless there is evidence available for each case. The communication materials should specify the scope and timing of their release. Customer service staff should use the same facts, to reduce contradictions in the descriptions of the recovery status across different channels.

After the cache is recovered, it is still necessary to monitor the origin load. Requests previously served from cache may now require both retrieval from K11 and model inference, increasing origin load and risking renewed queueing. It is possible to invalidate parts of the system, preheat a small number of high-frequency public queries, or limit the concurrency of origin requests. However, this solution is still subject to data and version constraints. It is not advisable to continue returning incorrect K12 answers in order to reduce pressure; only restricted descriptions, queued requests, and cached versions that have been verified are allowed as recoverable results.

Two post-rollback governance failures warrant explicit guardrails. The first is a cache-avalanche relapse: flushing all K12 entries at once restores answer accuracy yet sends a burst of origin traffic into the K11 index and model M2, breaching latency targets and pressuring operators to re-enable stale cache entries.

The second is premature incident closure: in an extended production context, declaring recovery when new queries return to 60/60 while external emails carrying wrong warranty terms and in-flight task Q7 remain unresolved. Requiring separate sign-offs for new-query accuracy, in-flight re-verification, and external remediation keeps aggregate recovery from hiding residual impact.

The acceptance of the content of the same knowledge snapshot cannot be based solely on the name. If the actual index pointed to by the K11 alias is overwritten, even if the release manifest seems correct, the answer may still be incorrect. Save immutable snapshot identifiers or content summaries, and compare the original materials with the retrieval results using known product issues. Version checking ensures that the target assets are selected correctly, content checking confirms that the assets meet expectations, and business checking finalizes the answer. Three types of evidence reveal different breakpoints.

## 30.6 Auditing, Accountability, Handoff, and Retirement

The governance table distinguishes between roles such as change approvers, release executors, service owners, security officials, data controllers, independent auditors, and incident commanders. Small teams can have multiple roles assigned to a single person, but it’s still important to ensure that no one role is left unreviewed. [4](#ref-30-4)

Audit records contain information on who approved which releases at what time, the evaluations used, the data accessed, any high-risk actions taken, the retention periods, and how they were deleted. The retention periods are determined by business requirements, contracts, and applicable laws. They cannot be uniformly defined as "permanent storage" or "global compliance".

The EU’s Artificial Intelligence Regulation, Regulation (EU) 2024/1689, establishes obligations based on roles and risks involved. During the verification process, it is necessary to determine the purpose of the system, the regions where it will be deployed, as well as the role of the provider or deployer. Then, responsibilities must be assigned according to applicable provisions and timelines. [6](#ref-30-6)

Retirement includes stopping new traffic, revoking credentials, processing in-flight tasks, exporting necessary records, deleting data according to policies, disabling alarms and dependencies, and notifying users. When a model endpoint is decommissioned, it also needs to be removed from the routing registry to prevent re-calls during failover.

### 30.6.1 Data Lifecycle and Retirement Checks

The model inputs, tool results, approval records, and audit logs may require different retention periods. It’s important to specify where each type of data is stored, who has access to it, when it will be deleted, and any legal or contractual obligations that govern its handling. Storing all data together indefinitely increases the risk of exposure, while deleting all data immediately might not be sufficient to mitigate potential issues.

The deletion process also includes removing cache, indexes, derived summaries, and copies from the backup cycle. Once a business deletion request is received, the system records the scope of processing and exceptions, and executes the process according to policies. This means that not just a single message on the interface is deleted. Audit summaries that can be retained are processed separately from the original documents that must be deleted, thereby avoiding unnecessary retention due to audit reasons.

After a retired endpoint is removed from the primary route, it is necessary to check whether the backup route, scheduled tasks, old workflows, and recovery scripts still reference it. Deleting an entry alone may still cause traffic to be sent back to the old service during a failover. The dependency list and the release manifest are used together to perform the inspection.

Revoke credentials, drain queues, handle unknown tasks, and retain necessary evidence in a safe sequence. Revoking all query access first may prevent verification of unknown side effects; deleting logs first may leave audits without evidence. The retirement runbook should state the prerequisites and acceptance criteria for each step. The service owner ultimately confirms that no reachable path remains.

The deletion request should be processed along the data path. After the original attachments are deleted, the retrieval index, answer cache, and summary may still contain content; task logs may also retain fragments. The system records the original objects and derived references, and performs deletions or invalidations according to various storage policies, while retaining necessary processing records that are allowed to be retained. Backups are processed at scheduled intervals, and during recovery, the effective deletion status is re-applied to avoid old backups bringing back previously withdrawn data into service.

Backup-driven resurrection of deleted records is a common data-lifecycle failure. Suppose a customer requests deletion of a sensitive attachment on Monday and the system purges the file and its index entries, then a storage incident on Wednesday requires restoring Sunday night's object storage and index snapshots (or rebuilding the index from restored source data). If recovery reopens traffic without replaying a durable deletion tombstone log, the withdrawn attachment re-enters the K11 index and surfaces in future answers, violating deletion commitments.

Before retirement, stop new admissions first, and then verify the existing responsibilities. Tasks that haven’t been completed yet can be finished, canceled, or transferred to another process. Tasks with unknown outcomes can retain their query capabilities until they are verified. The revocation of credentials should be carried out according to specific procedures: first, new writes should be stopped in coordination with draining permitted in-flight writes, followed by maintaining limited read-only states for reconciliation. Ultimately, all credentials should be revoked in full. The actual sequence of actions is determined by the tool’s protocol and predefined plans. The key is to ensure that every task has a clear destination; we must avoid treating “service closed” as an automatic disappearance of tasks.

Reversing the credential-revocation order blinds final reconciliation. If a platform revokes all external API keys at once before draining the `pending_external_reconciliation` queue, operators cannot query whether pre-shutdown tickets or orders actually landed, forcing manual cross-system audits. Following a strict three-stage order (stop new writes while draining permitted in-flight writes, reconcile unknown outcomes next, and revoke read-only credentials last) closes every path cleanly without orphaned side effects.

Verify retirement against a reverse dependency inventory. Primary and backup routes, scheduled jobs, offline evaluations, legacy workflows, and incident recovery scripts must all exclude the retired endpoint. Use synthetic requests to verify that it is unreachable, then check monitoring, billing, and network egress for residual calls. Preserve historical registration details to explain prior records while excluding the endpoint from current selection. Removing a button cannot disable these background paths.

### 30.6.2 Service Scope and Launch Criteria

Model Cards recommend documenting intended use, evaluation conditions, and relevant performance so users can judge whether a model fits a scenario. [10](#ref-30-10) Application launch materials should also describe the actual users, data, tools, and permitted actions, and enforce those boundaries in configuration. Model documentation informs model selection; the service review checks the full application call chain.

During the review, it is necessary to specify who the user is, what the task is, where the data comes from, and which external actions are allowed. Subsequently, a list of versions, deployment boundaries, service level objectives, plans, and responsible persons should be provided. The generalized concept of "safe and secure agent platform" cannot replace the actual conditions of a specific service.

Each requirement corresponds to specific evidence. For example, rollback capabilities are associated with a target list, data compatibility instructions, and acceptance steps; traceability is related to event fields and associated examples; data isolation is associated with query and caching ranges; approvals are associated with action bindings. When there is no evidence for a material, it is marked as missing, and the scope of use is limited or additional evidence needs to be provided.

One service may be allowed to process public data and read-only tasks. Outbound transfers and writing operations are not allowed for now. Another service can generate drafts, but the submissions must be manually confirmed. It is decided to incorporate these restrictions into the actual configuration and user instructions. They cannot be stored solely in the review report.

Expanding the scope can be considered as a new change. Any addition of sensitive data, new tools, new tenants, or new regions requires re-evaluation of relevant evidence. Parts that remain valid from previous evaluations can be reused, while those affected by the changes need to be rejudged. This approach prevents the need to start from scratch each time, and also avoids perpetuating outdated conclusions indefinitely.

The conditions for going online must correspond to the actual switches. Evaluation allows for public research, but outbound transfers are not allowed. The tool directory removes the ability to send messages, and the gateway continues to reject outbound transfers. The interface also does not display any information indicating that sending is allowed. Only a single restriction is mentioned in the report, while the service still retains the same permissions. This cannot be considered as complete implementation. Acceptance involves using one task for public research and one candidate for outbound transfer, to check the normal results and rejected events separately.

Begin a service expansion by reviewing what changes. Suppose the original service reads only public web pages and the new version adds internal summaries. New data flows now connect business storage to the model, the model to artifacts, and artifacts to logs. Existing public-page tests remain useful, but internal subject filtering, data classification, and output disclosure require fresh evidence. If outbound transfers are added, include approvals and destinations as well. Focus the review on these changes and limit earlier approvals to their original scope.

Differential launch gates translate those added risks into concrete release checks. Expanding a read-only public-docs assistant into internal retrieval and email drafting reuses existing public-parser regressions, yet requires three incremental gates: cross-tenant retrieval isolation tests, separation between draft creation and outbound send permissions, and binding verification for human approval receipts. Without all three, the expanded scope cannot ship under routine change procedures.

The responsibilities for review and daily operations must be well-connected. Once the approver grants a certain scope of permission, the service owner ensures that the configuration matches this scope. The on-duty personnel have the authority to stop operations according to the predefined plan. The data owner handles the deletion or retention of data, while the independent reviewer verifies the evidence. In case of R18 knowledge degradation, the on-duty personnel do not need to reapply for the closure of the affected slices. Recovery and reopening are approved according to established thresholds. Clear decision-making processes can reduce the time spent waiting for multiple inquiries during incidents.

### 30.6.3 Decision Rights, Handoffs, and Ongoing Monitoring

The service owner is responsible for the service level objective and residual risks. The executors operate according to the approved content. The security owner handles permissions and incidents. The data owner is responsible for retaining and deleting data. The duty officers handle matters according to the emergency plan. Independent reviewers check the evidence. Each type of responsibility requires explicit stop/go authority along with an escalation path.

When personnel are absent, there should be a proxy arrangement in place. Finding someone to approve the rollback after a failure occurs will prolong the impact. The scope and duration of proxy authority should be defined, and the person who actually makes the decision should be recorded. Small teams do not need complex organizational charts; they also need clear decision-making sources.

The project handoff provides the current release manifest, known limitations, alarms and plans, unfinished tasks, data lifecycle, and dependency retirement plans. Maintainers can use this information to explain individual tasks, locate changes, stop tools, and recover versions. Whether the documentation is useful can be determined by examining these specific issues.

In the R17/R18 case, the release manifest, knowledge index, cache, and in-flight tasks are connected into a rollback path. By checking each of these states individually, it is possible to identify breakpoints where "the version has been recovered, but the tasks still use old evidence".

Table 30.4 distinguishes who approves, who executes, and what acceptance evidence is required. One person may hold several roles in a small team. Record the individual involved in each decision and the basis for it.

<a id="tab-30-4"></a>

**Table 30.4** Release and governance responsibilities

| Activity | Approval and accountability | Execution | Acceptance evidence |
| --- | --- | --- | --- |
| Enable a new tool or expand data scope | Service owner and, when required, security lead | Configuration maintainer | Permission tests and permitted scope |
| Release knowledge and prompt updates | Change approver | Release operator | Fixed regression suite, canary results, and manifest resolution |
| Roll back after a quality incident | Incident commander authorized by the runbook | On-call staff and release operator | Versions, caches, in-flight tasks, and answers |
| Data access, retention, and deletion | Data owner | Storage and platform maintainers | Access audit and records of derived data removal |
| Retire the service | Service owner | Platform and data maintainers | New traffic stopped, credentials revoked, tasks reconciled |

The handoff for duty revolves around the unfinished work. When the configuration has been rolled back and the two external results remain unknown, the handoff record includes the object identifier, the last evidence, the time for the next query, and the person responsible. The person taking over takes over the steps that can be executed, not just a statement like "The fault has basically been recovered."

Once all instances are ready, continue to monitor the business quality, costs, number of approvals, and error budgets within the agreed window. For functions with low traffic, supplement the critical paths through targeted regression, and then decide whether to expand the traffic.

After the observation window ends, check the business results against the acceptance checklist. Save the actual version, known issues, and the basis for handling them. Tasks with unresolved outcomes and temporary degradations should be handed over to the next responsible person.

Test the handoff with a practical drill. Using the documentation, the incoming operator should locate the manifest and evidence versions for Q7, identify the tools currently restricted, explain the first response to an alert, roll back a synthetic task, and determine which stores of derived data a deletion request covers. These actions expose missing links, expired permissions, and unusable runbooks more readily than a signed checklist. Turn the findings into specific revisions. Page counts tell you little about whether a handoff is complete.

The continuous observation also has its own end conditions. The candidate meets the threshold within the agreed-upon task segments and windows. Key dependencies are matched, unknown tasks have been handed over, temporary exceptions have a scheduled expiration date, and the responsible person will confirm that this change is completed. Subsequent new models, new knowledge, and new tools each go into a new release record. The historical reviews retain the valid parts, and the changed elements are re-accepted. Only when the production system maintains an explainable version relationship during continuous updates can it be considered effective.

A complete handoff can also be traced back to the decommissioning of old endpoints. Old endpoints need to be removed from service, and maintenance personnel should be able to list all dependent tasks, the last allowed time of receipt, in-flight handling methods, credential revocation plans, data retention criteria, and verification requests. If these cannot be listed, the daily release manifest may be missing references. The gaps exposed by decommissioning checks should be addressed through the registry and release process, so that the next change can automatically identify affected consumers.

The use of the same object identifier for release, incidents, and decommissioning can reduce duplicate registrations. release_id refers to the configuration combination, task_id refers to the business process, artifact_id refers to the specific output, and approval reference refers to the allowed actions. Different records are associated through these keys. Owners can trace errors back to tasks, evidence, and versions, and also retrieve unfinished calls from decommissioned endpoints. Therefore, governance materials have a practical query interface, not just signatures and conclusions.

The operating permissions also need to be handed off to a verifiable state. Maintenance personnel should be able to read necessary metrics, deactivate certain tools, and perform approved rollbacks. The original data and management credentials should be requested separately as needed. When an employee leaves or their position changes, the old permissions should be revoked. The validity period of delegation records is also important. The handoff documentation does not include keys; it only specifies the controlled access points, approved scope, and emergency procedures, to prevent the documents themselves from becoming long-term copies of the credentials.

The service has not been modified for a long time, and it is still necessary to regularly check dependencies. The backup model may be retired, certificates and tokens may become invalid, and the knowledge sources and interfaces may change. Low-risk synthetic testing is used to verify the basic path, while business-related checks are performed to review key materials and patterns. Responsible parties review exceptions and data retention. Each inspection has a clear target and frequency basis. Any changes are recorded in new release or maintenance documents, eliminating the need for an old acceptance report to continue serving as a guarantee.

Periodic dependency-decay audits for low-change services, such as quarterly reviews adjusted to credential lifetimes and provider deprecation notices, should inspect at least three silent drift vectors: confirm that primary and backup model aliases have no pending provider deprecation dates, verify that tool OAuth scopes still match the current active approval, and compare live knowledge-snapshot content digests against the pinned manifest. Writing audit outcomes back into the governance ledger prevents unchanged services from failing silently over time.

In the R17/R18 exercise, reconstructing versions at task admission, component transition and final commitment can expose sessions still using stale caches after new requests recover. Aggregate success can recover before affected objects do. Closing the incident requires checking their final disposition.

Connecting these three version checkpoints, the three time cohorts with orthogonal authorization-revocation checks, and the three independent recovery sign-offs turns production governance from static documentation into an executable release contract. Chapter 39 carries this exact manifest and acceptance framework into live deployment drills, rollback procedures, and continuous-delivery verification pipelines.

## Chapter Summary

Multiple component versions jointly determine how a production agent behaves. Deployment tiers change the boundaries of identity, data, networks, and operational responsibility. Observability links tasks and releases to telemetry. Service objectives cover task success and compliance with constraints. Alerts identify owners and recovery criteria. Canary rollouts and rollbacks operate on the full release manifest. Auditing, compliance, and retirement depend on the roles, jurisdictions, and data policies involved.

## References

<a id="ref-30-1"></a>

[1] Jones C, Wilkes J, Murphy N, Smith C (2016) [Service Level Objectives](https://sre.google/sre-book/service-level-objectives/). Site Reliability Engineering, Chapter 4.

<a id="ref-30-2"></a>

[2] Beyer B, Jones C, Petoff J, Murphy N R (eds) (2016) Site Reliability Engineering: How Google Runs Production Systems. O’Reilly Media, Appendix B, Error Budgets. [online edition](https://sre.google/sre-book/example-best-practices/).

<a id="ref-30-3"></a>

[3] Kubernetes (n.d.) [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/). Accessed 2 December 2026.

<a id="ref-30-4"></a>

[4] NIST (2023) [Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://doi.org/10.6028/NIST.AI.100-1).

<a id="ref-30-5"></a>

[5] OpenTelemetry (n.d.) [OpenTelemetry Specification](https://github.com/open-telemetry/opentelemetry-specification/blob/v1.63.0/specification/overview.md). Version 1.63.0. Accessed 2 December 2026.

<a id="ref-30-6"></a>

[6] European Union (2024) [Regulation (EU) 2024/1689 (Artificial Intelligence Act)](https://eur-lex.europa.eu/eli/reg/2024/1689).

<a id="ref-30-7"></a>

[7] Kubernetes (n.d.) [Liveness, Readiness, and Startup Probes](https://kubernetes.io/docs/concepts/workloads/pods/probes/). Accessed 2 December 2026.

<a id="ref-30-8"></a>

[8] Kubernetes (n.d.) [Pod Lifecycle](https://kubernetes.io/docs/concepts/workloads/pods/pod-lifecycle/). Accessed 2 December 2026.

<a id="ref-30-9"></a>

[9] Sculley D, Holt G, Golovin D, et al. (2015) [Hidden Technical Debt in Machine Learning Systems](https://papers.neurips.cc/paper/2015/hash/86df7dcfd896fcaf2674f757a2463eba-Abstract.html). Advances in Neural Information Processing Systems, 28:2503–2511.

<a id="ref-30-10"></a>

[10] Mitchell M, Wu S, Zaldivar A, et al. (2019) [Model Cards for Model Reporting](https://arxiv.org/abs/1810.03993). Proceedings of FAT* 2019, 220–229. DOI:10.1145/3287560.3287596.
