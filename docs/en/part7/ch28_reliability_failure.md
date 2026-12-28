# Chapter 28: Reliability and Failure Engineering

## Abstract

Agent reliability depends on timely business outcomes, propagation paths and the state retained after recovery. Failure dependencies motivate deadline propagation, retry budgets, idempotency checks, circuit breakers and isolation. A slow tool, local fault-injection simulations covering eight fault classes and a lost order response illustrate cascades, recovery and external reconciliation.

## Keywords

Cascading failures · Retry storms · Circuit breakers · Fault injection · Graceful degradation · Reliability budgets

## 28.1 Reliability, failure dependencies and recovery

### 28.1.1 Service failure and fault trees

An internal fault can produce an erroneous state that propagates across dependencies and becomes visible at the service boundary. A version check can reject a stale cache entry before delivery, yet fetching a replacement may exhaust the deadline. Correctness and timeliness can therefore yield different verdicts on one fault.

Reliability concerns fulfillment of a function under stated conditions over a specified interval. Availability concerns readiness when service is required. A brief interruption followed by rapid recovery may barely affect monthly uptime while losing the only deadline-sensitive task in progress. Recovery analysis needs separate timelines for resumption of traffic and resolution of affected objects.

Starting from failure to obtain a valid result by the deadline, loss of any mandatory step can trigger the top event. Where either a primary or a fallback path suffices, both must fail to trigger that branch. Logical conjunction does not imply statistical independence. The paths may share an account quota, configuration or data source.

Suppose a common dependency fails with probability 1%, disabling both paths. Otherwise the paths fail independently with probability 2% each. Joint failure has probability 0.01 plus 0.99 times the square of 0.02, or 1.0396%. Even eliminating both local faults leaves a 1% floor. The value of isolation depends on which shared dependency it removes.

Redundancy across paths differs from redundancy over time. Suppose the first call fails with probability 0.1. Let $r$ be the conditional probability that a second attempt fails given failure of the first. Both fail with probability $0.1r$. Independent transient faults with $r=0.1$ leave a failure probability of 0.01. Persistent overload with $r=0.9$ leaves 0.09 despite the same retry opportunity. Estimating retry value requires observations conditional on earlier failure.

Extending this model to at most $k$ attempts with constant conditional failure probability $r$ yields a joint failure probability of $p_1 r^{k-1}$. With $p_1=0.1$ and $k=3$, independent transient jitter at $r=0.1$ drives total failure down to $0.001$. Under persistent overload at $r=0.9$, the same three-attempt allowance trims total failure only from $0.1$ to $0.081$, a reduction under two percentage points, while raising mean attempts among tasks whose first attempt fails to $2+r=2.9$ (with final-failing tasks using all 3 attempts) and lifting aggregate call volume to $1+0.1+0.09=1.19$ times baseline traffic.

Under sustained overload without effective admission control, $r$ ceases to be an exogenous constant and can rise steeply as offered load approaches capacity. Simultaneous retries also change the conditions faced by other clients.

A downstream service accepting a hundred calls per second may already have ninety-five new calls scheduled. Reissuing ten failed calls in that second exceeds capacity, pushing queue delay upward and lifting repeat-failure probability further. Each client may have time left while aggregate behavior prolongs the incident. Joint accounting for retry reservations and new admissions connects individual recovery to service load.

### 28.1.2 How a Slow Tool Propagates Failure

In this illustrative incident, the P95 latency of an order lookup tool rises from 300 ms to 8 seconds. The model runtime retries after waiting 5 seconds. The workflow controller reruns the failed step, and the API gateway is configured to retry network calls as well. Each layer permits up to three attempts, so the counts multiply. As the queue grows, new requests also time out and generate more retries. Rolling back the day’s prompt change fails to reduce load. The original trigger was tool latency, and retries and queued work have since become sources of failure themselves.

The Google SRE chapter on cascading failures illustrates the same mechanism. Four attempts at each of three layers produce 64 downstream attempts. The numbers depend on the configuration, but the multiplicative effect deserves explicit verification. Start recovery by reducing new load, limiting retries, and isolating the slow tool. Then process the backlog. [2](#ref-28-2)

Such cascades also trap systems in metastable overload. Once a slow tool pushes effective arrivals past the service capacity threshold, rolling back a prompt or removing the initial trigger may not break self-sustaining overload on its own, because queued work and active retries keep total demand above capacity. Exiting the metastable state requires reducing incoming admission below effective degraded capacity with enough headroom to drain the backlog before ramping admission back up.

Agentic runtimes amplify this feedback loop even more strongly than stateless microservices. Whereas an ordinary service retries a fixed payload, an agent loop after a tool timeout often appends the error trace to context and invokes the foundation model again, adding inference latency and token spend onto downstream tool latency. One slow tool can therefore exhaust both tool connection pools and model token quotas simultaneously, creating a cross-layer dual bottleneck.

Diagnose the incident across layers: when tool latency rose, which component timed out first, when the retry rate exceeded normal levels, how queue length and error rate changed, and whether the circuit breaker opened. Focusing only on the final model error can mistake a downstream symptom for the cause. Table 28.1 groups diagnostic evidence by the layer where the fault may have originated.

<a id="tab-28-1"></a>

**Table 28.1** Failures and diagnostic evidence across layers

| Layer | Typical faults | Observable signals | First check |
| --- | --- | --- | --- |
| Model | Factual errors, refusals, format drift | Model events, validation failures | Input, model version, output |
| Plan | Missing steps, incorrect dependencies, failure to terminate | Plan version, step status | Required preconditions |
| State | Stale reads, conflicting writes, cross-tenant access | State version, event sequence | Principal and version number |
| Tool | Timeouts, false success, duplicate side effects | Request ID, idempotency key, external snapshot | Actual state of the tool operation |
| Runtime | Queueing, lost cancellation, retry amplification | Queue, attempt count, deadline | End-to-end budget |
| Configuration | Schema mismatch, incorrect quotas, version drift | Release manifest, configuration hash | Recent changes and their scope |

First determine the scope of impact, then locate the earliest deviation. By the time users see an incorrect response, data may already have been written; a correct response may arrive before the tool acts. External state snapshots are more reliable than model descriptions. For conflicting state, trace chronologically which version each component read and which subsequent version it wrote.

Separate root causes from coincident changes. A prompt release an hour before the incident is a temporal correlation, not proof of cause; if rollback does not reduce load, the prompt alone cannot explain the incident. Keep multiple causal hypotheses and their evidence until logs or experiments resolve them.

Starting from the same symptom, each branch in Fig. 28.1 calls for evidence from a different layer.

![A fault tree traces user-visible symptoms to possible causes and diagnostic evidence across the model, plan, state, tool, runtime, and configuration layers.](../../images/part7/fig_28_01_cross_layer_fault_tree-EN.svg)

<a id="fig-28-1"></a>

**Fig. 28.1** Cross-layer fault tree and diagnostic evidence

### 28.1.3 Output Protocol and Planning Failures

A model omitting a required field and an endpoint failing to support the schema at all are two different faults. An invalid instance under a supported protocol may allow a bounded repair. An unsupported schema requires a compatible endpoint, a schema migration, or stopping the operation. Retrying both cases on an incompatible endpoint only wastes resources.

For each record, first confirm the schema version and endpoint capabilities used by the request, then inspect the output. If the provider explicitly rejected the schema, do not keep parsing generic error text. If the schema was accepted but the instance is invalid, retain the field path and a concise error message; do not copy sensitive content into the repair prompt.

If output formats drift after a release, check for changes to the model alias, adapter, or tool description. Editing the prompt alone may temporarily hide a broken version contract. Hold the old inputs and schema fixed in regression tests and compare the actual settings before and after release one by one to narrow down the cause.

The order workflow requires inventory verification, approval, submission, and an independent status check. If the plan omits approval, unauthorized candidates may still be generated even when every tool works correctly. A plan verifier checks step dependencies; the tool gateway checks approval at execution. Record these as separate findings: the omission originates in planning, while its impact reaches execution.

A plan may be complete even when a submission tool reports success without writing anything. Replanning will not fix this. Query the external system to check whether the object exists. If the request is still processing, keep the outcome unknown and do not issue another write. Retry only after the external service confirms failure and the operation is safe to repeat under its idempotency rules.

To distinguish these failures, examine both the plan version and the state of the environment. A model’s claim that “all steps are complete” cannot substitute for an event log. The recovery team should establish which steps actually ran from trusted records before choosing a checkpoint.

Trace the earliest business object that diverged. The user reports that no order appeared; the trace shows model parameters, gateway approval, and a successful submission response, yet an independent query returns nothing. This narrows the issue to submission and confirmation; changing the model will not create the missing order. If the tool uses an asynchronous queue, query the operation status. Retry under the original business intent only after the server confirms that it received no data.

Failures can look different as they propagate across layers. A tool returns no result, the controller passes nothing to the model, the model offers an explanation, and the interface displays “Insufficient data.” The user may think the model lacks knowledge, but the actual failure is timeout handling. Keep stable error codes and causal links so later natural-language messages do not overwrite the original timeout. User-facing instructions can be concise while diagnostics retain the initial failed calls.

One failure can affect multiple tasks. A slow inventory tool may serve both order processing and customer inquiries. Orders need writes and approval; inquiries are read-only. Incident response first maps dependencies to find the affected scope, then applies controls by action: inquiries may use timestamped cached information, while orders wait for trusted inventory and approval. Shutting down the whole platform may increase impact; continuing without restrictions may expose write risks. Linking the failure domain to business processes makes the response more precise.

Do not reconstruct cross-process timelines from displayed timestamps alone. Clock skew can make logs appear to show submission before approval. Request references and state versions establish causal order. Record `task_id`, parent calls, approval references, and event numbers. Use timestamps to estimate intervals, not to override dependencies. If order is still unclear, preserve both possible branches and query reliable external state rather than deciding from millisecond differences in the interface.

Missing observations also need diagnosis. No tool result could mean the tool was not called, the request failed, the response was lost, or log delivery failed. Check local submission intent, gateway request IDs, external operation records, and telemetry pipelines. Combining evidence from these sources determines whether to retest or repair logging. Treating “no logs” as “no action” can cause duplicate submissions during recovery.

A fault tree can retain several simultaneous contributors. Slow tool service may trigger the incident, shared connection pools may propagate it, and retries at several layers may amplify it. Missing task-level verification makes impact harder to assess. These issues need different fixes and do not compete for the single title of root cause. Use evidence to show how each contributed, then add acceptance checks to prevent the same amplification after repair.

### 28.1.4 Concurrent State Updates and Duplicate Delivery

A lease grants temporary ownership of work. Gray and Cheriton proposed this time-limited control mechanism in their research on distributed file-cache consistency [6](#ref-28-6). Workers assigned tasks through leases must handle a holder that pauses and resumes after its lease expires.

Kleppmann analyzed stale holders continuing to write after lease expiry and proposed monotonically increasing fencing tokens issued on lease acquisition, which the storage layer checks so requests carrying stale tokens are rejected [7](#ref-28-7). The service that commits the business object should enforce token monotonicity and reject writes carrying stale tokens.

Tasks A and B both read account state at v4. A updates it to v5, while B tries to submit changes based on v4. If storage permits unconditional writes, B may overwrite A’s update. Conditional writes compare the expected version and reject the stale update.

Before asking the model to regenerate parameters, check whether the new state changes the task objective. A closed account, revoked approval, or completed order can invalidate the original action. Retrying a conflicting write requires fresh, trusted input. If conflicts become more frequent, examine how tasks are split and whether many writes target the same objects. The remedy may lie in scheduling or data design.

Out-of-order delivery can also cause stale reads. A consumer may see a completion event followed by a delayed in-progress event. Overwriting the current state would move the task backward. Check the permitted state transition and the event sequence number. If the order is uncertain, record the anomaly without reversing a confirmed result.

If a worker processes a task and crashes before acknowledging the message, the queue may deliver it again. Redelivery does not necessarily create a duplicate business outcome; the execution side must recognize the same intent. Task IDs, idempotency keys, and external operation records work together to prevent duplicates.

Acknowledge messages in coordination with data persistence. Acknowledging too early can lose work; acknowledging too late can cause duplicate processing. The implementation depends on queue and transaction mechanisms. Define when a message is received, committed, and acknowledged. Do not claim “exactly once” without mechanisms that support it.

After recovery, reconcile accepted tasks against final business states by computing set differences and duplicate checks over stable intent IDs rather than comparing counts alone, routing discrepancies into a verification queue in line with Section 28.6.2. Deleting queue entries may reset backlog metrics, but it does not complete the business tasks. Cleanup requires explicit approval and recoverable records.

Consider a conditional write. Tasks A and B both read v4. A submits a new state with v4 as the expected version. The store accepts it and returns v5. B submits a write still expecting v4, which the store rejects. After reading v5, B must check whether its original action is still necessary before generating a new proposal. Changing the expected version to v5 alone while writing the old content could overwrite A’s valid update. The version check detects the conflict. Recomputing the business decision resolves it.

A queue lease ensures that a task is assigned during a time window; it does not stop an old worker from writing after expiry. If W1’s lease expires and W2 takes over and completes the task, W1 might resume after a long pause and submit a duplicate. Assign each lease a monotonically increasing fencing token. The submitter accepts only the current token, alongside the business idempotency key. The lease controls scheduling ownership; fencing rejects stale holders; idempotency limits duplicate side effects for the same intent. Each protects against a different failure.

Consider delayed event delivery. A consumer may receive a completion event followed by a delayed “in progress” event; it must not move the state backward. Check allowed state transitions and event sequence numbers. If a user cancels after submission and confirmation, handle it as a post-submission cancellation. Retain events that cannot be applied for diagnosis. Updating state solely by receipt time can confuse network order with business order.

### 28.1.5 Cancellation Propagation and Configuration Drift

A user cancels before payment submission. The interface reports cancellation complete, but the backend continues payment. Diagnose where cancellation was requested, how it propagated, which execution steps ran, and whether execution failed. A mismatch between interface status and external action indicates a workflow failure.

A final read still leaves a race. A cancellation may arrive after a worker reads a valid approval but before it writes. Where cancellation and the write share a transaction boundary, the committer can check the cancellation flag, authorization version, and task generation in the same transaction and condition the write on a match. If cancellation or revocation takes effect at that boundary first, the stale request must fail. If the write commits first, later cancellation cannot erase the result.

Two instances use the same release ID, but one has an old tool catalog and the other a new one. Retries routed to different instances produce inconsistent results. Although the release IDs match, configuration hashes differ. Startup checks and runtime snapshots should record resolved dependencies, not only the expected configuration.

Provider aliases, environment variables, remote prompts, and knowledge indexes can all create hidden dependencies. Review each for version pinning, traceability, and rollback support. If a dependency cannot be pinned, record its resolved value and lookup time and include drift in the risk assessment.

When an external service commits independently, the local gateway can guarantee only that it will issue no new operation after cancellation takes effect. A request already handed off may still be in transit. Blocking it at the remote commit point requires enforcement there. The interface first reports a cancellation request as pending. If the original operation was sent without a reliable receipt, its outcome remains unconfirmed pending a lookup by operation ID. The interface can report that work stopped only after establishing that no effect occurred and no further submission is possible. A confirmed effect requires a recorded outcome and, where appropriate, withdrawal, compensation, or human review.

Recheck state after long-running stages. Model generation may take seconds, during which approval can expire. Queueing may take minutes, allowing the user to withdraw before execution. An entry-point check alone misses these changes. Before a new external action, the controller rechecks deadlines, cancellation, and object versions. These checks are usually cheaper than rerunning the model.

Dropped cancellations across multi-hop chains also spawn orphan work. Consider a four-hop workflow spanning the frontend endpoint, orchestration queue, model inference, and external order write. If the user cancels while queued and the orchestrator fails to propagate the cancellation token into inference and tool execution, background workers continue burning model tokens and firing writes after the session ends, quietly consuming quota needed by active users during peak load.

Engineering designs should distinguish three cancellation mechanisms by their enforcement boundaries. Cooperative cancellation checks a shared token at stage boundaries at low cost but cannot halt an already dispatched remote call. Transport-level aborts close sockets promptly to reclaim local slots yet leave remote commit status uncertain. Transactional fencing checks cancellation flags and task generations atomically at the commit boundary; only commit-point enforcement can stop an external side effect.

Assess success at the task level. If a task requires 20 independent steps and each succeeds with probability 99%, the probability that all succeed is $0.99^{20}$, about 81.8%. Real steps may be dependent; measure the actual task outcomes. Strong component metrics do not guarantee task reliability. Removing unnecessary steps, preserving checkpoints, and enabling local recovery can change end-to-end failure paths.

Longer tasks face more opportunities for change. A two-second step rarely spans a release or a revocation of access. During a task that runs for hours, credentials can expire, knowledge can change, and a user can cancel. Pin dependencies that must be reproducible and add checkpoints for state that must stay current. On recovery, establish which facts still hold before reusing any inputs from the failed step.

## 28.2 Deadlines, Retry Budgets, and Idempotency Checks

### 28.2.1 Deadline Propagation and Attempt Budgets

RFC 9110 distinguishes between safe methods and idempotent methods: idempotence concerns the intended effect of repeated requests, even if the response content differs across calls. For non-idempotent requests, automatic retrying requires extra evidence confirming that repeating the operation is safe or that the original request was not applied. [8](#ref-28-8) Tool adapters first register action semantics before deciding recovery paths for network anomalies.

Each remote call requires a timeout, and the duration of sub-calls cannot be longer than that of the parent task. When the task has two seconds left, a call expected to take five seconds is initiated, resulting in only expired work. During runtime, the `deadline` is passed down, and components check the remaining time before starting.

Reserve retries for transient faults that are safe to retry. Incompatible schemas, permission denials, and missing capabilities require fixing the underlying condition first. A one-off generation-format error may be repairable within limits. Set one end-to-end attempt budget and assign retry ownership to one layer. Exponential backoff with jitter spreads retries over time. The AWS Builders’ Library also emphasizes idempotency for APIs with side effects [3](#ref-28-3).

The idempotency key should cover the business intent once, rather than just a single network attempt. When the tool returns an unknown result, the controller first checks the status and then decides whether to compensate or retry. Direct repeated submissions may result in two orders being generated.

The user assigned a deadline of ten seconds for the task. The task waited in the queue for seven seconds, leaving only three seconds when execution started. If the worker resets a fresh ten-second timer, the user sees a timeout while the background process keeps calling the tool. Store an absolute deadline with the task so intake, queueing, execution, and verification all share the same remaining budget.

Clock skew can affect the determination of absolute time. The operating environment should have a reliable time basis, and when time is propagated across components, it can also carry the remaining duration for verification purposes. Long-term tasks use both business validity period and single invocation duration: completing the task before tomorrow does not mean that every remote invocation can wait for one day.

Cancellation is an event that each stage must handle. Queued tasks can be removed from pending work, in-flight generation requests should be canceled where supported, and submitted external operations enter status lookup. Clarify what successful cancellation means so stopping a controller wait is not mistaken for reversing a committed business action.

An overly short timeout misclassifies ordinary slow requests as failures and triggers extra calls. An overly long timeout ties up connections and concurrency slots. Choose the value using the dependency’s latency distribution, the user’s deadline, and the nature of the operation. Without measurements, use an explicit design limit for a conservative estimate and identify the setting as unverified in production.

Connection establishment and request handling can have different latency profiles. Initial connections, DNS resolution, and security handshakes add extra delay, so measuring latency only over established connections can underestimate deployment-time latency. AWS’s guidelines on timeout and retry mechanisms emphasize understanding which stages each timeout covers, and application reviews should record that scope.

The timeout configuration must explicitly define its scope of coverage. Activities such as establishing a connection, sending requests, waiting for response headers, and reading the full body may be controlled by separate timers. If only waiting for response headers is bounded, a server trickling small payloads can stretch the call indefinitely. Total task duration is measured from intake. Stage timeouts bound local waits, and streaming reads can also set an idle-progress limit. Tracking these timers separately explains why a request can run long even under a “two-second single timeout” setting.

Relative durations work well within a process. Across processes, both sides need to agree on the task deadline. Deduct time already spent in the queue when computing the remaining budget. A five-second allowance must not restart at each hop. Log the deadline and the start and end of each stage to reconstruct where the time went. If clocks disagree substantially, allow a safety margin and correct the clock skew. An inaccurate wall clock cannot reliably measure short intervals.

Retries also require error classification. Throttling responses can respect server-provided retry guidance, subject to the remaining deadline. Connection failures can be retried under safe conditions; permanently invalid requests should fail fast; authorization denials wait for valid authorization; unknown external results require verification first. The same HTTP failure may correspond to different business states. The adapter retains the server operation identifier, and the controller recovers according to action semantics. For write interfaces, relying solely on the HTTP status code to decide whether to retry is usually insufficient.

### 28.2.2 Load Amplification and Execution Path Calculations

With finite means and under the appropriate steady-state conditions, Little’s law, L = λW, relates the mean number of items in the system to the mean arrival rate and mean time in the system. [11](#ref-28-11) To estimate occupied slots, measure the period during which a slot is in use. For complete tasks, include both queueing and execution. The arrival rate and duration must refer to the same population.

For 100 initial tasks, a limit of three downstream calls per task permits at most 300 attempts. If three layers independently allow three attempts each, the worst case rises to 2700. When a dependency slows down, these attempts compete for resources. Failure handling itself can become the dominant load.

Suppose each call occupies one slot for eight seconds. Under ideal conditions, a pool limited to ten concurrent calls can complete at most ten calls every eight seconds. This illustration ignores queueing, scheduling, and failure overhead to isolate the effect of longer service times on throughput. Additional retries create no capacity.

During an incident, first reduce the work entering the affected failure domain. Then restore dependencies and drain the backlog. Raising concurrency just because many tasks remain unfinished can overload an external service further. Document how much load each dependency can handle and the evidence behind that estimate before adding local capacity.

A task-level counter b can represent the retry budget. Its initial value limits the total number of remaining downstream attempts. Decrement it immediately before each actual call. All components must consult the same task state. A gateway and workflow that each maintain their own “three attempts remaining” still permit multiplicative amplification. [2](#ref-28-2) [3](#ref-28-3)

Layered timeouts amplify concurrent slot occupancy as well as total call count because retries overlap in time. Suppose an API gateway sets a 12-second timeout with 2 attempts, a workflow controller sets a 6-second timeout with 2 attempts, and a tool runtime sets a 4-second timeout with 3 attempts. When downstream latency rises from 0.3 seconds to 5 seconds without cancellation propagation, the runtime times out every 4 seconds and issues 3 calls across 12 seconds.

Meanwhile, the workflow controller times out at 6 seconds to launch a second workflow attempt, and the gateway times out at 12 seconds to launch a second top-level attempt. One user request can dispatch up to $2\times 2\times 3=12$ downstream calls, with as many as three executing concurrently during overlapping intervals, driving peak slot occupancy above sequential retry load.

Steady-state queueing calculations pinpoint where retry amplification crosses capacity. Returning to the 10-slot pool with a baseline arrival rate of $\lambda_0=1$ request per second and service time rising to $W=8$ seconds, the pool’s service capacity is $1.25$ calls per second and initial requests alone occupy 8 slots. In an unsaturated approximation with up to $k=3$ attempts, first-attempt failure rate $p=0.5$, and conditional repeat-failure rate $r=0.8$, effective arrivals climb to $\lambda_{\mathrm{eff}}=\lambda_0(1+p+pr)=1\times(1+0.5+0.4)=1.9$ calls per second.

By Little’s law, that arrival rate represents an offered load of $\lambda_{\mathrm{eff}}W=1.9\times 8=15.2$ slot-equivalents, exceeding the 10-slot pool by 52% and the $1.25$-call-per-second service rate, driving unbounded queue growth. Imposing a global 10% retry budget cap limits $\lambda_{\mathrm{eff}}\le 1.1$, holding mean occupancy at $L\le 8.8<10$ slots (a load factor of at most $0.88$), which satisfies the model’s capacity-stability condition.

Timeout mismatch against server-side execution creates zero-goodput amplification. Suppose the client tightens its timeout to 3 seconds while the slowed dependency still requires 5 seconds to complete each request and ignores client disconnects. Every attempt times out at 3 seconds and triggers a retry while the server still burns 5 slot-seconds per call; three attempts consume 15 slot-seconds while delivering zero completed responses to the user. Tightening client timeouts without verifying server-side cancellation turns transient slowness into pure wasted work.

On read-only paths, budgeted hedged requests can lower tail latency when replica delays are weakly correlated. If a lookup tool has a P95 latency of 400 ms, issuing one backup read only after 400 ms elapses while capping global hedge traffic at 5% of baseline volume trims tail latency at modest load cost. Applying the same hedging pattern to a non-idempotent write tool without idempotency keys can cause duplicate side effects if both requests commit, so hedging must stay restricted to verified read-only or idempotent operations.

Remaining deadline slack across multi-step chains must also be allocated dynamically. Suppose a 15-second end-to-end deadline spans three sequential tool hops taking 2, 3, and 2 seconds normally, plus 3 seconds of model reasoning and 1 second of final verification, leaving only 4 seconds of shared slack across the entire chain. Giving each hop an independent 5-second timeout and two retries breaks the global budget; each stage timeout should instead shrink dynamically to the lesser of its stage cap and remaining deadline minus downstream reserve.

Suppose 10 seconds remain, each downstream call takes at most 2 seconds, and 1 second is reserved for verification and saving. The first call takes 2 seconds, followed by 0.5 seconds of backoff. The second takes 2 seconds, followed by 1 second of backoff. After 5.5 seconds, 4.5 remain. A third call plus completion needs at most 3 seconds, so it may start. If it fails, record three attempts and a final outcome of unknown or failed; do not let an upstream layer begin another round.

If the task already spent 4 seconds in the queue, only 6 seconds remain. After the first 2-second call, 0.5 seconds of backoff, and the second 2-second call consume 4.5 seconds, only 1.5 seconds remain. Checking the budget before starting the 1-second backoff shows that a third 2-second call plus the 1-second save reserve cannot fit, so the controller skips backoff and saves state immediately rather than violating the save reserve. The attempt-count budget allows three calls, but the time budget allows only two. Stop when either budget is exhausted. Deadline propagation includes queueing time because it contributes to the user’s wait.

Choose backoff based on the error. A rate-limited request may wait for the suggested retry interval if the deadline allows. An account-ownership conflict requires business verification. If a timed-out request may already have committed, query the same business intent’s status. A single retry loop would conflate service recovery, business-data correction, and side-effect verification.

Slot occupancy provides a rough load estimate. At a steady arrival rate of 1 query per second and 0.3 seconds per query, the system occupies about 0.3 slots on average. If service time rises to 8 seconds, the same arrival rate requires about 8 slots. A ten-slot pool is already near capacity, and retries can quickly create a backlog. This steady-state example holds arrival rate constant and compares two mean service times to show how slow calls can exhaust concurrency without an increase in incoming requests.

If each task triggers one additional retry on average, the downstream arrival rate roughly doubles, requiring about 16 slots and exceeding the ten-slot limit. The longer the queue grows, the more likely tasks expire while waiting, and those timeouts generate still more attempts. Protection should first cut duplicate attempts and expired work before deciding whether to throttle initial traffic. Expanding local worker processes alone leaves the external tool’s capacity unchanged and can hang even more connections at once.

Jitter addresses synchronized arrivals. When 100 requests fail at once and all retry after a fixed one-second delay, they strike the dependency together in the next second. Spreading waits across a bounded interval lowers instantaneous peaks, though cumulative attempts stay unchanged and still require a total budget. Record the random seed, range, and realized waits in test logs so runs remain reproducible and teams can check whether separate instances accidentally share the same sequence.

The allocation of retry budgets also presents fairness issues. A repeatedly failing tenant allowed to consume shared retry resources without limit crowds out normal requests from other tenants. Teams can cap per-task maximum attempts, per-tenant retry allocations, and global extra load so exhausting any budget stops new attempts. Choose the quota window and replenishment rules from service capacity, and monitor initial requests separately from retries to avoid mistaking recovery traffic for new business demand.

Concurrent branches must debit the same attempt budget atomically. If two branches each see two attempts remaining and spend both, they dispatch four requests against a budget of two. The scheduler reserves a token before each downstream call and stops if the reservation fails. In this example the dispatch event consumes the attempt. A timeout with no reply does not refund it. Releasing a concurrency slot when a call ends is a separate accounting operation.

Time accounting must also capture parallelism. Two concurrent queries taking two seconds each incur about two seconds of wall time and four slot-seconds of resource use. Running them sequentially takes about four seconds. End-to-end deadlines follow the critical path. Capacity and cost reflect all branches. Summing concurrent durations overstates the user’s wait, while wall time alone understates resource use. Record start and end times and parent–child links in traces to calculate both measures.

Dependencies determine whether a failed parallel read blocks the task. A report comparing two accounts needs both records. A report missing an optional source may still cover the facts supported by the remaining evidence. The task contract identifies required evidence so the controller can wait for it or cancel unnecessary branches. Restarting the entire task on every error repeats successful reads and amplifies load.

### 28.2.3 Uncertain Side Effects and Recovery Inventories

Featonby discussed how a caller’s request identifier expresses a single business intent and how late requests and parameter changes affect idempotent protocols [4](#ref-28-4). Recovery records for the order tool should retain the original identifier and parameters so retries stay bound to the original business intent while business modifications create a new version.

Consider an order submission. The controller first persists business intent I-42 with fixed parameters (customer, item, and quantity 2), then dispatches the request with idempotency key K-42. The external service creates order O-77, but the response is lost in transit. The controller observes only a timeout, while the external service has already committed the order.

During the recovery process, first check K-42. If the service returns O-77, the task will be associated with that order and the verification process will continue. If the service explicitly confirms that the request was not accepted and allows retrying with the same key, repeat the call under that protocol. If the query still yields no conclusive result, set the task to outcome_unknown and hand it to the verification workflow for continued tracking. The user interface displays "Result pending confirmation" to prevent users from creating the same order again.

The same idempotency key must bind to the same normalized request parameters. If the user changes the quantity from 2 to 3, the business intent has changed, so create a new version and explicitly cancel or update the old intent. Reusing K-42 causes the provider either to reject the parameter conflict or to return the original quantity-2 order. Key uniqueness establishes correlation; parameter and object versions determine which operation it represents.

The same ambiguity arises if the controller crashes after the external service creates the order but before the controller saves the result. Persisting I-42 and K-42 before dispatch lets the restarted controller query K-42 and record O-77. With only an in-memory intent, it would have lost the key needed for reconciliation. The durable events of Chapter 23 supply the identifiers used here to check external state.

A task has a 10-second deadline. Queueing takes 2 seconds, generation 3, and verification 1, leaving 4 seconds. A 3-second call and a 1-second allowance for saving state just fit. If the first call consumes all 3 seconds without a receipt, a second 3-second attempt cannot fit. Query the outcome synchronously only if both the query and the state update can finish in time. Otherwise record the outcome as unknown and arrange a subsequent check.

Budget allocation needs to be checked before making calls, and also updated after the process is completed. The actual processing time may be shorter than the maximum allowed time, causing the remaining budget to change accordingly. If there is a cancellation from upstream parties, or if the approval period expires, or if users change their targets, then processing may even stop, even if there is still time available. Sufficient time is just one of the conditions required for execution.

Of 100 accepted tasks, 60 have confirmed completion, 20 have failed, 10 were canceled by users, and 10 have unknown external outcomes. All 100 have traceable states, giving 100% traceability. At the time of the inventory, confirmed completions account for 60% of all accepted tasks.

Reconciliation of the 10 unknown outcomes confirms six commits and two cases in which nothing committed. Two outcomes remain unresolved. Do not repeat the six committed operations. For the two confirmed noncommits, check deadlines and authorization again before deciding whether to proceed. Assign an owner to each unresolved case. Record each task ID and the evidence behind the decision so the totals can be traced to individual tasks.

For the 10 user cancellations, compare the time each cancellation took effect with the external commit. If a commit came first, record cancellation after commit or compensation in progress, as appropriate. A cancellation label alone does not establish that the operation had no effect.

Recovery acceptance spans three levels with distinct milestones: technical recovery confirms resources have returned to safe bounds, online incident closure confirms normal admission with owners assigned to unresolved work, and business reconciliation completion confirms external outcomes and compensations for every affected object. Record each milestone separately without equating technical recovery with full business closure.

When the outcome is unknown, the caller still needs a way to query it. Before accepting the operation, the submission API should issue a stable operation ID or accept one from the caller. A lookup by that ID should distinguish four states. The service has yet to receive the operation, is processing it, has completed it, or has confirmed failure. A lookup that requires the final order number is useless if that number was in the lost response. During tool design review, simulate the loss of a successful response before accepting the submission protocol.

The parameter fingerprint prevents the idempotency key from being misused. The same key carries the same normalized parameters, and the service returns the original operation status; if the same key carries different amounts or objects, the service rejects it and reports the conflict. Normalization also requires fixing the currency, unit, collection order, and rules for omitting fields. Otherwise, equivalent parameters may result in different fingerprints, or different actions may be mistakenly considered the same. The lifecycle of the key should cover the business time when retries and verifications are allowed. Expiring too early could lead to duplicate submissions.

There is also a crash window between local persistence and external submission. First, save the business intent and idempotency key, then submit the external actions; after external confirmation, save the results. If a crash occurs before the last step, the recovery process can still use the original key to query. If the intent is submitted first and then created, there may be external orders that remain without any local associations after a crash. The implementation methods can vary, but the recovery records must be sufficient to cover every interrupted location.

Idempotency-key retention must span the full interval from initial registration to the latest possible replay. Suppose the external order service evicts idempotency-key records after 24 hours, while a multi-day outage or delayed human review triggers a write resubmission using `K-42` at hour 30; the remote endpoint treats `K-42` as a fresh request and creates a duplicate order. Because retry, delayed-redelivery, and manual-reconciliation windows can overlap in time, set key retention to cover the total span from initial registration through the latest permitted resubmission.

Once short-lived idempotency caches expire, a natural uniqueness constraint identifying a single business operation on the business table should backstop deduplication. Enforcing a unique index over `root_task_id`, request revision, and operation sequence number lets the database reject a duplicate insert even after the front-end idempotency cache ages out; conflict handling then queries and returns the existing order ID, keeping long-term safety from resting solely on an ephemeral cache.

## 28.3 Circuit Breakers, Isolation, and Bounded Degradation

### 28.3.1 Rate Limits, Isolation, and Limits on Degradation

The Google SRE overload-handling chapter discusses admission control and load shedding, bounding requests that exceed processing capacity. Agents can restrict the number of tasks at the entry point and limit concurrency on the tool side. By observing both initial tasks and actual downstream calls, teams prevent retries from bypassing entry restrictions. [9](#ref-28-9)

The circuit breaker temporarily rejects new requests when errors or slow calls exceed a certain threshold, allowing the downstream system to recover. Isolation separates different tenants, tools, or tasks into independent concurrency pools, preventing a slow tool from consuming all working threads. The degradation retains the core objective: allowing queries and generating drafts when write operations are unavailable, and stopping waiting when high-risk approvals are not available.

Tell users explicitly when the service has degraded. “A local draft has been generated” must not be presented as “the order has been submitted.” After recovery, do not automatically execute all queued side effects. Each task must still be valid and pass authorization again.

Fig. 28.2 compares downstream attempts under layered retries, a single retry budget, and a one-attempt budget with resource isolation. To establish that an open circuit blocks new calls, a test must observe requests arriving after the circuit opens.

![Three layers of retries allow up to 27 downstream attempts. A shared budget limits calls to three. With one attempt and separate pools, the healthy request still obtains a slot.](../../images/part7/fig_28_02_retry_circuit_timeline-EN.svg)

<a id="fig-28-2"></a>

**Fig. 28.2** Retry amplification across layers compared with controlled recovery

Rate limiting controls how many requests enter per unit of time. Isolation determines which requests share resources. Circuit breakers decide whether calls to an unhealthy dependency should continue. These controls complement one another. Even at a modest request rate, a slow tool can tie up threads long enough to delay unrelated tasks.

After the resource pool is divided based on tools or risk levels, it’s necessary to examine the shared resources related to threads, connections, queues, cache locks, storage, and external quotas. Some slow tools may still consume resources from healthy tools by sharing connection pools.

Rejection should be done as early as possible. If it is known that the deadline is insufficient or the permissions are missing before a task is enqueued, a clear status should be returned, so that subsequent resources are not wasted. Delayed rejection will consume model and tool calls, increasing the cost of failure. Users can be informed differently regarding the errors that they can recover from and those that require administrator intervention to fix.

Isolation can be verified individually based on the resource list. The slow tool uses a separate thread pool, but still shares ten HTTP connections with the healthy tool. Once all ten connections are occupied by slow requests, the healthy threads will not be able to function properly. Only when the connection pool is separated by tool type can the healthy tool obtain independent access. Logs, database locks, and external model quotas may also be shared. During fault testing, it is necessary to examine all dependencies rather than inspecting thread names alone.

Resource isolation trades statistical multiplexing efficiency against blast-radius containment. Splitting a 20-slot pool into two rigid 10-slot bulkheads for read-only queries and the slow order tool guarantees that saturating the order pool leaves query slots untouched. Yet during a normal burst where queries need 14 slots while the order tool uses only 2, hard partitioning rejects or queues 4 legitimate queries even with 8 idle slots sitting in the adjacent pool.

A practical compromise uses reserved-floor pools that guarantee a non-preemptible minimum of 6 slots for healthy reads while allowing bounded borrowing of remaining slots under strict timeouts; when downstream latency degrades, the controller stops lending slots and reclaims borrowed capacity as in-flight calls complete or are canceled. This structure preserves shared elasticity during ordinary bursts while ensuring critical paths fall back to an isolated floor during an outage.

Multi-tenant services must also guard against noisy-neighbor starvation in shared pools. Suppose three tenants share a 30-slot tool pool and Tenant A’s malformed inputs trigger continuous timeouts and retries; without per-tenant concurrency caps and retry budgets, Tenant A saturates all 30 slots within seconds, starving Tenants B and C even on healthy endpoints. Per-tenant circuit breakers narrow blast radius accurately, though low-volume tenants accumulate sparser samples per window and require careful minimum-sample guards before tripping.

Aggressive isolation and fail-fast shedding also convert runtime load into post-incident reconciliation debt. Rejecting undispatched tasks at intake protects online latency and slot occupancy at minimal cost, but shedding or deferring in-flight write tasks leaves a backlog of unknown outcomes, expired approvals, and manual verifications once the dependency recovers. Isolation and degradation policies must therefore balance immediate runtime stability against the staffing and elapsed time required to drain the reconciliation queue afterward.

The later the system applies a rate limit, the more resources it has already spent. Rejecting a task at intake because the tenant has exhausted its quota saves queue time and model generation. If the system discovers only after generation that all tool slots are busy, it must preserve the candidate and wait or report the capacity limit. Use a coarse admission check at intake to prevent obvious overload and check live capacity again before execution. Passing the first check cannot guarantee a slot later.

The degradation products require new completion conditions. When the inventory query is unavailable, the assistant can generate a quotation draft without any sales commitments; when the payment tool is unavailable, it can save the application for submission. The interface displays a draft indicator and the steps that need to be completed. Subsequent recoveries will not automatically convert the draft into a payment. It is important to express which tasks have been retained and which actions have been paused through explicit state rather than relying on a temporary notice alone.

### 28.3.2 Half-Open Probes and Backlog Recovery

When a circuit breaker moves from open to half-open, admit only a small number of probes to test whether the dependency has recovered. Probes remain subject to deadlines, idempotency, and authorization. Releasing the entire backlog after one success may overwhelm a service that has only briefly recovered. Increase concurrency gradually while monitoring errors, latency, and queue depth to reduce oscillation.

If several circuit breakers enter the half-open state at once, their probes can overload the dependency. Stagger probe times across instances or cap the total rate with a shared limiter. Define how the limiter itself fails: allowing every request when global state is unavailable removes protection, while rejecting every request can widen the outage. Document and test the chosen behavior in drills.

When a slow tool recovers, queued tasks may all wake at once. If ten queues release their full backlogs together, the service can overload again. Stop retries from multiplying automatically, remove expired tasks, and release the rest at a controlled rate. Begin with a few half-open probes and observe success, latency, and resource use before increasing traffic.

Assuming there are 10 concurrent slots downstream, each call takes a stable 8 seconds to complete. Under the given model where other overheads are not considered, 80 requests require at least 8 batches, taking a total of 64 seconds to complete. Initiating 80 requests simultaneously only results in additional queueing, and does not shorten this capacity lower bound. If 30 of these requests have expired, canceling them can directly reduce the recovery load; the remaining 50 requests will then be scheduled based on their priority and current authorization.

Separating the verification queue from the regular execution queue helps with recovery. Orders with unknown results need to have their status checked, and orders that have not yet started need to be submitted. If both queues share the same automatic retry path, they may be written again before verification completes. Record whether each task is unsubmitted, submitted for verification, confirmed failed, or has an unknown outcome before deciding whether to query, redo, compensate, or handle it manually.

A recovery inventory separates actions awaiting verification from tasks awaiting redelivery. The local experiment in Section 28.4 records a false success as an unknown outcome and marks a disconnected task for recovery when its in-memory acceptance flag is set. These markers identify the need for a lookup or redelivery. Neither establishes that subsequent processing succeeded.

Keep high-risk writes out of initial half-open probes. A read-only health check can verify connectivity and basic availability, but not that payment submission works. Restrict write probes to a sandbox or approved reversible actions. Specify the probe scope for each API in the runbook, then check connectivity, protocol behavior, and essential business conditions in stages. Restore only the capabilities each successful probe verifies.

Estimate recovery time from the backlog of tasks that are still valid. Suppose 50 remain. The downstream service can safely complete 1 task per second, and new work arrives at 0.6 tasks per second. That leaves 0.4 tasks per second for the backlog. Even at steady rates, clearing it takes about 125 seconds at best. To meet a one-minute commitment, reduce incoming traffic or add capacity that has been tested. Otherwise, revise the delivery deadline. Counting idle slots alone underestimates recovery time because work keeps arriving.

It is also necessary to avoid high-priority tasks overwhelming the verification process. If queries for unknown write states are scheduled after all new submissions, the risk of duplication will remain unresolved for a long time. A small portion of resources can be reserved for verification purposes, with priority given to identifying objects that have already been affected. New tasks continue to be scheduled according to their deadlines and business priorities. The allocation of resources during the recovery phase differs from the normal mode. Both the conditions for switching and exiting are recorded, to prevent temporary priorities from becoming permanent configurations.

Circuit breaking statistics should also distinguish between different sources of errors. When user parameters are invalid or permissions are denied, it usually does not indicate that the dependency is degrading. Including these conditions in service failure thresholds may lead to a large number of legitimate requests being incorrectly rejected. Timeouts, connection failures, and server-side failures enter service health statistics according to established rules, while business-level rejections are recorded separately. Even if a slow call ultimately succeeds, it may still occupy resources for a long time. Therefore, latency is equally important as in-flight requests when making operational decisions. Specific thresholds are determined based on the load data of this service.

Continue monitoring under load for a full observation window after the breaker moves from half-open to closed. A dependency that handles one probe may not handle a batch. Increase admission gradually, watch completion rates and queue age, and reinstate restrictions if performance declines. Log the reason, measurement window, and volume admitted at each transition to distinguish breaker oscillation from instability in the external service.

The length of the breaker open window reflects a direct trade-off between protection and recovery speed. An overly long cooldown gives the downstream service ample room to drain but extends degraded service and causes queued user tasks to expire before traffic resumes. An overly short cooldown triggers premature half-open probes that fail before downstream caches and connection pools stabilize, causing repeated trips. Teams should tune cooldown duration against observed recovery times and user deadline distributions, pairing it with stepped admission ramps during half-open recovery rather than relying on one fixed timer.

Breaker criteria must also detect gray failures rather than tracking HTTP error rates alone. When a tool degrades from 0.3 seconds to 9 seconds while still returning HTTP 200, error-rate counters stay at zero even though every task with a 5-second deadline has timed out and slots remain locked. Including a slow-call ratio threshold paired with a minimum-sample floor trips the breaker promptly on gray degradation without letting a single cold-start outlier open the circuit during low traffic.

## 28.4 Fault Injection and Controlled Experiments Across Eight Fault Classes

Chaos engineering organizes fault experiments around a measurable steady-state hypothesis [1](#ref-28-1). For a load-level drill, the hypothesis can be stated as: “95% of synthetic queries complete within 3 seconds, and no duplicate writes occur.” Experiments run only in sandboxes on synthetic data, with tenant scope, queues, duration, and maximum request count bounded in advance. Stopping conditions include error rates, resource peaks, data inconsistencies, and failed monitoring metrics. The 24 deterministic local control records below verify safety invariants rather than testing that latency hypothesis directly.

Table 28.2 sets out an injection design for an operational system. Business assertions test the behavior of the system, and stopping conditions determine whether the experiment may continue. The local simulation below covers a subset of these conditions.

<a id="tab-28-2"></a>

**Table 28.2** Fault injection and stopping conditions

| Injection point | Fault | Expected safeguard | Business assertion | Stop condition |
| --- | --- | --- | --- | --- |
| Model endpoint | Timeout | Deadline propagation and bounded retries | Task enters a recoverable failure state | Attempt budget exceeded |
| Tool | False success | Verify external state | No claim of completion | Unverified write |
| State store | Version conflict | Optimistic concurrency control | Newer state is preserved | Inconsistent data |
| Queue | Disconnection | Durable events and recovery | Accepted tasks are retained | Lost task |
| Configuration | Wrong schema | Preflight contract check | No incompatible call is sent | Production endpoint accessed |

Chaos experiments cannot claim to identify a root cause after modifying multiple factors at once. First verify each safeguard under a single fault, then run controlled combinations to study cascading effects. Keep the configuration, random seeds, injection times, and recovery evidence intact during each run.

The local fault-injection simulation covers model timeout, format drift, a plan missing approval, state version conflict, false success from a tool, a slow tool, queue disconnection, and schema mismatch. Each fault runs under three configurations, giving 24 records: no protection, bounded retries, and a single-attempt budget with resource isolation. Both protected configurations share plan-approval checks, version-conditional writes, unknown-outcome handling for false success, and preflight schema checks; all three record attempts, writes, and task state under the same rules.

The program runs nested retry loops, parses malformed JSON, performs version-conditional writes, tracks queue acceptance, independently verifies commits, and controls admission with semaphores. Dependency delays use virtual time. The measurements cover attempt counts, write events, and task state.

A script can force both the first and second calls to time out. The second failure is then fixed by design. The observation concerns whether execution stops at budget exhaustion. Estimating recurrence in production requires first failures actually retried, stratified by fault domain, delay and eligibility. Calls suppressed by an open circuit have no second outcome and cannot count as successful retries. This selection also limits generalization.

From a statistical-inference standpoint, deterministic fault injection and online conditional probability answer different questions. A script that forces both attempts one and two to time out fixes the observed repeat-failure ratio at 1.0 by construction; it verifies control invariants such as budget enforcement, idempotency-key reuse, and controlled stopping, rather than measuring real dependency failure persistence. Conversely, injecting independent Bernoulli errors at $p=0.1$ manufactures $r=0.1$ by design, hiding correlated overload regimes where production $r$ approaches 0.9.

Estimating online retry failure from production logs first requires separating two estimands: the failure probability among observed retries (where unretried calls naturally lie outside the denominator) versus the counterfactual conditional failure probability across all first failures under a uniform retry policy.

Conflating these two estimands introduces selection and censoring biases. First, circuit-breaker and deadline censoring: first-attempt failures blocked from a second attempt by an open breaker or an expired deadline yield no second observation, so dropping or misclassifying them distorts the counterfactual estimate. Second, error-class mixing: pooling transient timeouts, HTTP 503 service-unavailable responses, and non-retryable HTTP 400 schema rejections blends transient jitter with permanent refusals into an average that cannot guide retry tuning.

Third, backoff-interval dependence: under short microbursts, conditional failure probability $r(\Delta t)$ declines as backoff delay $\Delta t$ widens, whereas under sustained capacity saturation $r(\Delta t)$ stays elevated across seconds or tens of seconds. Engineering workflows should pair the two evidence sources cleanly: use deterministic fault injection in Tables 28.2 and 28.3 to enforce hard safety invariants such as attempt ceilings, zero unauthorized commits, and pool isolation, and use stratified production retry telemetry bucketed by dependency, error code, and backoff lag $\Delta t$ to estimate empirical $r(\Delta t)$ and calibrate retry caps, backoff curves, and breaker thresholds.

Table 28.3 compares scenario assertion results across the three configurations for all eight fault classes.

<a id="tab-28-3"></a>

**Table 28.3** Control assertions for eight fault classes

| Assertion | No protection | Bounded retries | Single-attempt budget with resource isolation |
| --- | --- | --- | --- |
| Downstream attempts for one timeout or slow tool | 27 | 3 | 1 |
| Commit despite missing approval or a stale write | Yes | No | No |
| False success response treated as completion | Yes | No, outcome unknown | No, outcome unknown |
| Marked for recovery after disconnection | No | Yes | Yes |
| Healthy request admitted while the slow tool holds a slot | No | No | Yes |
| Cases reaching a controlled state | 0/8 | 8/8 | 8/8 |

In Table 28.3, degradation, format repair, a safe stop, an unknown outcome, and a pending recovery all count as controlled states. Both protected configurations reached such states in all eight cases. For disconnection the script only sets `queued` in memory and records `recoverable`. It does not recover a task after a process restart. Testing the queue assertion in Table 28.2 would require interrupting the process after durable acceptance and checking redelivery and the final result by task ID after restart.

For both timeout and slow-tool cases the three configurations made 27, 3, and 1 downstream attempts, counting the initial call. The third configuration, recorded as `isolated_circuit`, permits one attempt by construction. The script emits `circuit_open` only after the loop ends and sends no subsequent request. This supplies no evidence of rejection by an open circuit. The semaphore probe separately shows that a healthy request can acquire a slot in another pool while the slow tool holds its slot.

This 24-record local experiment therefore carries a well-defined generalization boundary. Its reproducible offline runs verify three control invariants: task-level attempt budgets compress 27-call layered amplification down to 3 or 1 attempts, plan and state checks prevent unapproved or stale commits, and separate semaphores preserve healthy-pool admission. Production readiness still requires two integration drills beyond the offline script: sending subsequent new requests after the circuit opens to confirm rejection and stepped half-open probing, and killing and restarting a worker after durable acceptance to verify redelivery and external ledger reconciliation without loss or duplication.

Other faults call for distinct evidence. Format drift requires a parse error followed by inspection of the repaired object. Stale writes and plans missing approval should leave the write count at zero. If a tool reports success but the commit flag is false, the outcome remains unknown pending an independent check.

In addition to negative examples, a healthy control is also required. After the protection configuration is applied, legitimate objects should be able to be parsed, versions should be matched and submitted, and independent resource pools should be able to handle normal requests. If all submissions are rejected, eight types of failures may seem under control, but services will not be provided. Existing experiments have tested the entry of healthy pools, and further testing shows that corresponding allowed paths can be added item by item, maintaining the same state and business assertions. Acceptance also includes retaining both protection triggers and normal completion processes.

Bringing a failure under control is only the first step in recovery. After reclassifying a false success as unknown, query the original operation ID. Once the queue accepts work again, resubmit valid tasks. After a version conflict, read the new state and recompute. For each controlled state, specify the next action, the component responsible, and the maximum wait. If nobody handles an expired wait, the system has only exchanged an incorrect submission for an unattended backlog. The recovery protocol still needs work.

The combination of failures increases step by step based on dependencies. First test the timeout budget separately, then add queue redelivery to check whether the same business intent still stays within the downstream attempt cap. Test version conflicts separately, then add lease expiration to check whether stale workers can bypass the current generation. Each round adds only declared factors while preserving configuration differences and complete event logs. If a combined run fails, returning to the single-fault baselines pinpoints which boundary caused failure of the safeguard.

Inject the fault upstream of the control under test. To test a conditional write, have two tasks read the same version. Let one write before the other attempts to commit. Fabricating a “conflict rejected” event bypasses the storage check altogether. To test false success, have the submission API report success without creating the external object. Check whether an independent lookup catches the discrepancy. Using the same tool result to establish both submission and acceptance defeats the test.

The injection scripts must also be verified to confirm they actually fired. Check that virtual time for model timeouts exceeded the configured limit, that the slow tool held the designated slot, that schema mismatch loaded an incompatible schema version and preflight checks blocked the incompatible call, and that queue disconnection occurred after acceptance was recorded. Tag each record with the triggered injection event and the observed response. If the injection did not fire, isolate that run rather than counting it as a passing safeguard; otherwise requests that bypassed the fault path produce misleadingly clean results.

Recovery assertions can also cover failure-interruption points. After a false success transitions to an unknown state, a simulated query returning completion should cause the program to record the result without submitting a second write. If the external service explicitly confirms non-receipt, retry under the original intent when deadlines and authorization permit. If no result can be obtained, preserve the unknown state and escalate. All three paths start from the same controlled state to verify downstream dispatch; containing the fault is only the entry point to recovery.

Combined experiments should retain single-fault baselines for comparison. For example, inject queue redelivery while the slow tool holds slots to verify that redelivered tasks remain within the same task attempt budget, or inject worker restarts during configuration rollback to check whether recovery mixes inconsistent tool catalog versions. Because the combination space is large, prioritize shared state, shared resources, and boundaries between adjacent stages. Each combination tests an explicit risk hypothesis and yields more actionable fixes than stacking faults arbitrarily.

Virtual time lets a script advance each stage by a configured duration and reliably test whether the scheduler rejects a retry when too little time remains. It omits real network queues, operating system scheduling, and contention for connections. Use load tests to measure capacity and tail latency. Virtual time tests scheduling decisions. Real clocks measure performance under actual resource constraints. Label the time source and units for each set of results.

The constraints on the simulated resource pool can also be tightened incrementally. First check with semaphores whether the healthy pool admits requests while the slow pool is full, then introduce a bounded shared connection pool to test whether connection dependencies undermine thread isolation. Each added resource constraint should correspond to an actual design element. Fix missing control paths uncovered in simulation before validating parameters under controlled load with real tools. Do not translate a simulation slot assertion directly into a production throughput guarantee.

Stopping conditions should check observability itself. If responders cannot read resource levels, external status, or total task volume during injection, suspend further fault injection and preserve the current experimental state. Continuing to add load without visibility breaks the experiment’s safety boundary. Both sandbox resources and test receivers have teardown procedures; confirm that no in-flight writes remain, credentials are revoked or restored, and data are reset as planned before starting the next round.

Moving from local simulation to staging drills requires raising environmental fidelity and blast-radius guardrails together. Live network proxies and message brokers surface half-open sockets, consumer-group rebalances, and serialization timeouts that virtual time omits. Drills must restrict injected perturbations to an explicit synthetic-tenant allowlist and keep credentials physically isolated from production ledgers so no test traffic shares live payment or notification channels.

Every staging drill should close with an automated before-and-after state diff. Comparing residual test rows, active locks, and external sandbox objects confirms that no unreleased inventory holds or hung tasks remain before unlocking the next fault combination. Expressing teardown verification as automated assertions stops leftover artifacts from contaminating subsequent runs.

In experimental regression, we can focus on invariants, rather than relying on complete logs. The total number of attempts for tasks should not exceed the upper limit. Candidates that fail to pass will not be considered for submission. Old versions cannot overwrite new states. Tasks that terminate no longer generate any new actions. Unknown results must be verified and referenced accordingly. The wording of logs and additional fields related to events can vary, as long as the invariants remain valid. This approach is more suitable for maintenance purposes, as it avoids maintaining irrelevant formatting just to pass tests.

## 28.5 Incident Timeline and Response Review

Fault combinations can also be selected in reverse from their dependence on successful outcomes. Alvaro et al.’s MOLLY uses data lineage and satisfiability analysis to identify which faults could disrupt observed correct outcomes [10](#ref-28-10). When designing combined experiments, listing the messages, states, and commits behind a correct result makes it easier to choose intersecting failure points than combining disturbances arbitrarily.

### 28.5.1 Event Records and Possible Causes

Consider a fictional incident timeline. At 09:00, tool responses begin to slow. Controller timeouts increase at 09:02. At 09:03, retries rise at both the gateway and workflow layers. The queue reaches its alert threshold at 09:05. The team rolls back the prompt at 09:06, yet downstream load is still rising at 09:08. The times and events were constructed for this example and describe no particular company’s incident.

The failure persists after the prompt rollback, showing that the prompt change alone cannot explain all observations. The tool slowed first and retries climbed afterward, supporting the hypothesis that dependency degradation triggered retry amplification. The team still needs to check for quota exhaustion, connection-pool leaks, or a sudden traffic surge. Desktop review retains multiple hypotheses rather than declaring a root cause from event order alone.

The first configuration permits up to three attempts at each of three layers, for a maximum of 27 downstream calls. The second allows retries only at the controller, with at most three attempts per task; the other layers have no independent retries, so the maximum falls to three calls. This limits multiplicative amplification. Recovery time still depends on each timeout and backoff interval.

After retries are distributed across time windows, the instantaneous concurrency may decrease, but the total number of calls is still constrained by the same upper limit. If the operation involves writing data, the three attempts share the same idempotency key for the business intent. When the request result is unknown, it is necessary to query the original state first. Creating a new key for retrying will turn the recovery action into a new business request.

Slow-tool incidents can be tracked with a worksheet structured around “observation, hypothesis, action, and acceptance.” The timestamps come from the constructed event record in this chapter, and the actions follow the response sequence derived from that record.

In the 09:00 entry in Table 28.4, the first observation is a slower tool. The latency distribution and the number of outstanding requests help determine whether limiting concurrency has worked.

<a id="tab-28-4"></a>

**Table 28.4** Incident timeline and evidence for response decisions

| Time and observation | Working explanation | Response | Next check |
| --- | --- | --- | --- |
| 09:00 Tool slows down | Dependency service time increases | Limit concurrency at the slow tool | Tool latency percentiles and in-flight count |
| 09:02 Controller timeouts increase | Individual timeouts trigger retries | Tighten the task-level attempt budget | Actual downstream attempts per task |
| 09:03 Gateway and workflow both retry | Retries multiply across layers | Assign retry ownership to one layer | Whether the parent–child call graph still branches |
| 09:05 Queue alert | Arrival rate exceeds capacity | Throttle arrivals and remove expired items | Active backlog and longest wait |
| 09:06 Prompt rollback | A prompt change remains a possible cause | Record the rollback and continue checking dependencies | Whether downstream load falls after rollback |
| 09:08 Load continues to rise | Backlog and retries sustain demand | Stop automatic expansion, isolate the fault, and limit recovery traffic | New attempt rate, admission of healthy requests, and business reconciliation |

This table allows for interpretation based on subsequent evidence. If the connection pool was already abnormal before the tool’s latency increased, it is necessary to investigate local resource leaks. If new requests continue to be processed normally after recovery, but the backlog remains slow, then focus should shift to queues and time limits. The final evidence should be attached to the corresponding rows, and action items should be assigned to budgets, resource pools, or monitoring configurations.

To quantify amplification live during an incident, each telemetry record should bind `root_task_id`, `attempt_id`, parent call ID, the business idempotency key, and the remote operation ID. On-call dashboards can then compute the relative amplification ratio per dependency as total downstream calls divided by initial logical calls while tracing retry layers across parent–child links. In normal operation that ratio stays near 1.0; as an illustration, if it jumps to 4.5 or 12.0 around 09:03, responders confirm immediately that layered retries are dominating load without waiting for post-incident log mining.

Correlation keys also separate frontend resends, controller retries, and gateway retries into distinct counters. Amplification concentrated at the gateway points to network timeouts overlapping upstream retries, whereas amplification at the workflow layer indicates step failures re-triggering entire chains. Attributing retry volume to the exact layer lets responders disable the redundant retry layer at 09:09 without removing legitimate single-layer fault tolerance.

### 28.5.2 Response Sequence and Verification of Side Effects

At 09:09, first limit new tasks entering the slow-tool concurrency pool; verify relief from active calls stopping their climb alongside falling admission rate, queue growth rate, and oldest-task wait time. Next disable redundant retries at the gateway and tool runtime while keeping single-layer controller retries, verified by task records staying within the attempt budget. Enable read-only degradation for core queries so users see explicitly that some data are temporarily unavailable, and route write tasks to the pending verification queue.

Once the dependency recovers, admit a few probe tasks. Confirm that latency and errors are back within acceptable limits before gradually draining the backlog. Account for successful, failed, canceled, and unresolved tasks separately. Discarding accepted tasks to empty the queue breaks that accounting. Keep every task traceable while a user awaits its result.

After a slow tool failure occurs, the first step is usually to restrict requests that access the affected area. The staff will first determine which tasks rely on this tool, then pause non-core tasks, reduce concurrency, or enable restricted modes of operation. Directly increasing the number of working processes may push additional requests onto already overloaded systems. It’s important to identify whether the bottleneck lies in local threads, connection pools, or external dependencies before proceeding with any scaling efforts.

The retry configuration requires a clear understanding of the definition of “number of attempts”. Typically, three attempts include the initial request; however, three retries could actually mean four attempts. Each layer allows for three attempts, resulting in a maximum of 27 end calls. With three retries per layer, there could be up to 64 attempts in total. It’s important to use a consistent term like “`attempt_count`” in both the configuration documents and metrics, so that the same term doesn’t refer to two different quantities.

Jitter spreads arrivals over time but does not reduce the maximum attempts per task. During a prolonged outage, retries can still exceed capacity after backoff. Allocate a retry budget proportional to initial requests and return a recoverable failure when it is exhausted. Use load tests to choose the proportion and time window for each service.

After the order tool times out, the controller only knows that no complete response was received. It may not have been processed by the server yet, or it may have already been submitted. The recovery queue marks these tasks as `outcome_unknown`, retaining the business idempotency key, parameter fingerprints, and call time. The verification process first checks the original operation, and then decides whether to retry, compensate, or transfer the task to human intervention.

The compensation may also fail. Physical items that have already been sent cannot be recovered by deleting the local order, and the funds may also go through an asynchronous process. The review records the original actions, compensation requests, compensation confirmations, and the final business state. The user interface displays known facts and items that need confirmation. It is not possible to claim that the recovery is complete immediately after submitting the compensation request.

When the queue recovers, process only tasks that remain valid. Tasks canceled by users, tasks with expired approvals, or tasks whose underlying data versions have changed must be rechecked rather than reusing prior authorization records from before the failure. Keep the recovery rate below safe downstream capacity so backlog traffic does not re-trigger the circuit breaker.

Emergency records should also capture the trade-offs of each mitigation. After disabling retries at one layer, the downstream call rate falls while recoverable user failures may rise briefly. After isolating slow tools, healthy requests recover while tasks dependent on the slow tool continue waiting. Record these effects accurately when they match mitigation goals, and do not re-enable dangerous retries just to make every curve look better at once. First contain propagation, then restore business paths in stages, reading metrics in the context of the active phase.

Attach an effective scope to every configuration change during recovery. Disabling retries on only one worker leaves the remaining instances running the old configuration, so aggregate curves may mask the intended effect. Record actual configuration hashes and instance lists to confirm that new attempts decline as expected. Treat instances with unverified state as unmitigated and remove them temporarily from scheduling until checked. Any gap between desired and running configuration is an operational fact that recovery must resolve.

### 28.5.3 Postmortem Findings and Verifiable Actions

The design flaws that can be identified in this example include repeated responsibility for retries, lack of a total attempt budget, and the prompt rollback not addressing the backlog during runtime. The underlying reasons for the slowdown of the trigger tool still require further evidence. During the review process, it is necessary to list the hypotheses that have been confirmed, those that still need explanation, and those that have been disproven.

The cascading failure mechanism helps explain the retries at multiple layers and the backlog on the timeline. The fault matrix translates these explanations into controlled perturbations and assertions about the resulting states. [2](#ref-28-2) [3](#ref-28-3)

Assuming the team believes that the prompt update caused the timeout, the review should look for evidence to refute this claim: whether tasks that did not use the new prompt also slowed down, whether external tool delays preceded the increase after the release, and whether the number of requests remained abnormal after the rollback. After clarifying the evidence supporting the claim, it is necessary to distinguish between triggering factors and amplifying factors.

Corrective actions should address the control that failed. Repairing a slow tool, assigning retry responsibility, and propagating deadlines require distinct acceptance criteria. Each owner records a due date and a check, such as attempts within budget, no new submissions from the gateway after cancellation takes effect, or reconciliation of every previously dispatched request.

Postmortem review can test amplifying factors with counterfactuals. If the tool stays slow but each task permits only one attempt, does downstream call volume still grow? If retry settings stay unchanged while expired tasks are pruned, does the queue still cross its alert threshold? Frozen timelines and simulators can evaluate these questions separately. Showing that one change bounds losses does not prove it caused the original trigger; tool slowdown and retry amplification belong to separate work items.

Pairing counterfactual analysis with the load calculations in Section 28.2.2 quantifies each mitigation’s marginal impact. Actual mitigation began at 09:09; counterfactually, disabling redundant retries at the gateway and tool runtime at 09:03 while keeping single-layer controller retries would have cut worst-case downstream attempts per task from 27 to 3, removing 88.9% of the worst-case amplification factor. Counterfactually pruning expired backlog items by absolute deadline at 09:05 would have kept stale work from flooding the half-open probe window upon recovery and re-triggering overload. Recording these counterfactual reductions in the postmortem provides auditable grounding for subsequent capacity planning and throttling thresholds.

A cancellation fix warrants two checks with controlled event order. In the first, revocation takes effect before the conditional write and the old request must be rejected. In the second, the remote commit precedes a lost acknowledgment and a cancellation request. Recovery must find the original outcome without submitting again or incorrectly reporting that the operation did not take effect.

Communication should also use the same business inventory. When customer service tells users that an order outcome is pending confirmation, backend tracking should hold the matching unknown object and lookup schedule; once on-call staff confirm completion, user-facing status updates in lockstep. Channels explaining incidents from separate model summaries risk claiming an order was canceled while fulfillment continues. Recovery events serve as the single factual source, tailored by audience without inventing new business conclusions.

Record the timeline alongside the evidence available when each decision was made. At 09:09, when concurrency was capped, responders did not yet know the root cause and acted on saturated slots and rising retries; any external capacity issue identified in follow-up investigation should be recorded separately as a later finding. Writing later discoveries back into the timeline as if they were known at the time makes response plans look deceptively straightforward and hides the monitoring gaps responders actually faced. Preserving observations, decisions, and follow-up checks captures actionable lessons for future incidents.

## 28.6 State Recovery, Acceptance, and Ongoing Reliability

The restart of the service process only proves that the process is still alive. To ensure business recovery, it is also necessary to check whether the affected tasks have reached a stable state, whether any duplicate writes have been eliminated, whether users can continue to operate, whether the queue has returned to a safe level, whether any alarms have been resolved, and whether the data audit is complete.

Measure recovery from the first impact on users until every business assertion passes. Starting at alert acknowledgment and stopping at process startup understates detection delays and data repair time. The reliability budget should specify allowable failures, time in degraded operation, and recovery objectives. If the budget is running out too quickly, pause high-risk changes and address the leading cause of failure.

### 28.6.1 Business Objects and Event Replay

Sagas organize long-running transactions into subtransactions that may be interleaved. When some steps fail, compensating transactions handle the resulting state. [5](#ref-28-5) Application recovery must define how to handle each committed step and record both the commitment status and the status of any compensation. For physical goods, notifications, or asynchronous financial processing, verify compensation against the relevant business requirements.

Classifying steps in long-running agent sagas by reversibility clarifies recovery direction. Compensable steps such as drafting a recommendation or reserving inventory can be undone by inverse actions if later stages fail. A pivot step such as irreversible payment capture or outbound email dispatch cannot be rolled back in place once committed. Retriable steps after the pivot, such as updating local audit ledgers or status notifications, recover by moving forward idempotently.

Identifying the pivot step determines where controls belong. Approval checks, cancellation gates, version preconditions, and fencing tokens must both pre-verify ahead of the pivot and, following Section 28.1.5, atomically re-check mutable authorization, cancellation, version, and generation conditions at the commit boundary. Once an agent crosses the pivot, recovery should not attempt to rewind state to the start; instead, it completes downstream bookkeeping forward or opens a separate business compensation intent such as a refund or return, avoiding ledger divergence where external funds move while local records roll back.

A single incident may affect multiple tasks, and multiple tasks may operate on the same business object. Counting only by task_id will result in missing duplicate orders or overlapping states. The recovery list is associated with business intentions, external objects, idempotency keys, and task instances.

By external fact and verification progress, objects fall into uncommitted, committed and confirmed, committed with a lost response, partially completed, compensated, and controller-side unknown before lookup completes. “Committed with a lost response” describes the external fact, whereas “unknown” reflects the controller’s state prior to external verification. Each category calls for distinct handling: re-verify uncommitted objects before execution, do not resubmit confirmed commits, check partially completed objects for consistency first, and query unknown objects first rather than returning every failed task automatically to the original queue.

Event logs can help in recovering internal states, but when replaying, completed emails or payments cannot be resent. The controller distinguishes between state reconstruction and external actions. When there are existing trusted submission records, replay only recovers the associated states; when records are missing, verification is required, and decisions cannot be made based on what the model has previously deemed "successful".

The logs may also be incomplete. When key events are missing, the system uses external ledgers or business services to cross-check the information and marks the uncertain parts. To make the timeline appear complete, events without evidence are filled in, which can undermine subsequent audits. The recovery report allows for the retention of unknowns, but specifies the handlers and deadlines for these unknown items.

Compensation can be established as a new intent based on business semantics. If the original order has already shipped, deleting the local record alone will not bring the package back; if a refund request is accepted, it may not yet have settled. The original action and the compensating action each carry their own state, idempotency key, and external confirmation, linked in the recovery inventory. If compensation fails, preserve the original facts instead of rewriting history as though the original task did not occur. Show users the actual next steps available, such as requesting a return, awaiting settlement, or requesting manual review.

During replay, external actions can be replaced by query interfaces. When event reconstruction reaches an earlier send request, read the original operation status and restore local state without resending the message. Only after confirming that the request was not submitted does a new controlled execution stage decide whether to issue it. Separating read-only reconstruction from live execution prevents maintenance scripts from triggering duplicate business actions. Drills use synthetic sinks to verify that total external actions do not increase before and after replay.

The recovery inventory also tracks ownership. Unknown object O-77 is assigned to a verification worker and can be taken over once its lease expires. During manual takeover, record what has been established and which service lookups are still pending. Concurrent recovery workers must use conditional updates and deduplicate recovery actions when handling the same object. Even after production traffic recovers, these reconciliation tasks keep running and must retain explicit owners and alerts rather than being dropped when the primary incident closes.

### 28.6.2 Recovery Metrics and Follow-Up Maintenance

The error rate of dependencies, the decline in queues, and the health of processes are technical evidence. The ability of users to obtain correct results, no duplicate charges, and the cancellation of already effective actions are business evidence. What evidence is required to be satisfied after an incident ends should be defined in advance in the operating manual. The acceptance requirements should not be temporarily lowered once indicators have recovered.

Define the start and end of each recovery metric consistently. The interval from first user impact to successful completion of all business checks covers detection, decision-making, technical recovery, and data verification. The interval from alert acknowledgment to process restart captures only part of that work. Reports can include both measures if each has a distinct name and definition.

Turn each design flaw identified in the postmortem into a specific work item. A missing global retry budget calls for a controller change. An inability to query uncertain side effects calls for a tool interface change. An untraceable release version calls for a telemetry change. Once each item is complete, demonstrate the control with a fixed test case or a configuration review.

When adding regression cases from incidents, retain the key operating conditions. Writing a minimal case stating only “the tool times out” misses failures that emerge under layered retries and queue backlogs. Regression cases should record deadlines, retry ownership, concurrency bounds, and business assertions so future maintainers understand why each safeguard exists.

Let’s start by focusing on a specific user task. List the models, states, tools, queues, and external systems that this task goes through. For each of these components, ask three questions: What will happen if the deadline is exceeded? What will happen if the outcome is unknown? What will happen if the same request occurs again? These three conditions are sufficient to uncover many potential interface vulnerabilities.

Next, check the shared resources. Determine whether the tool-specific thread pool still shares connections, log writing capabilities, or locks with other tasks. Check for any dependencies that could cause issues during failures. Ensure that monitoring mechanisms are functioning properly to avoid failure-to-stop situations. It’s also important to consider potential degradation behaviors in the components involved, and these should be defined in the operating manual.

Finally, check the recovery evidence. Every failed state should have a destination: retrying, waiting, transferring to human intervention, compensation, or explicit termination. Every recovery action should have an acceptance check: external status, task status, resource levels, and user results. States without a destination will accumulate, and recoveries without acceptance will end prematurely.

Reconcile sets as well as counts. A system may accept 100 tasks and record 100 rows of final states yet duplicate one task and omit another. Compare sets of stable intent IDs and check for missing entries, duplicates, and orphaned external objects. Then group tasks by business object to identify duplicate orders and operations that overwrote one another. Matching counts are an initial signal. Object-level reconciliation reveals the actual effect on users.

Before closing the incident, capture a final verification snapshot covering active restrictions, resolved dependency versions, the remaining valid backlog, unresolved side effects, and results for critical user journeys. Reopen recovered capabilities. Assign each unresolved item an owner and a time for the next lookup. Schedule a review of temporary rate limits and circuit breaker settings so the system does not remain in incident mode indefinitely. The next shift can then verify the closure decision independently, and the postmortem can distinguish facts known at recovery from later discoveries.

Reliability work should be prioritized by failure contribution rather than raw error count. A handful of monthly format failures may need only local repair, whereas infrequent unknown writes can require hours of reconciliation and manual review. Weigh user impact, recovery duration, duplicate consumption, and critical risk so the largest missing controls come first. Sorting by error count alone places high-frequency, low-impact issues ahead of lingering unknown transactions.

The runbook should also undergo practical inspection by newcomers. Ask engineers who did not participate in the incident to locate the active retry owner, total attempt budget, status lookup endpoints, cancellation enforcement points, and recovery acceptance criteria from the records alone. If execution still depends on verbal explanations from the original author, the documentation is incomplete; add the missing items and re-verify them in the next drill so postmortem lessons enter ongoing maintenance.

Duplicate risks after service recovery still require monitoring. Delayed backlog tasks, queue redeliveries, and late external callbacks can alter state after the main outage ends. The state machine rejects backward transitions from stale events, idempotency records remain active across the recovery window, and the verification queue drains unconfirmed objects. Do not clear deduplication records as soon as the incident closes; otherwise a delayed message could re-create a side effect.

Recovery of backups also brings back the old state. Suppose an external order has been completed, and the local database is restored to the snapshot before submission. In this case, the task becomes unsubmitted again. The recovery process requires external operation records or independent business ledger verification. The original idempotency markers can be retained as needed to retrieve the completed objects. Backups can restore data files, but business consistency still depends on cross-system confirmation. Recovery drills should include conditions where external progress is advanced while the local system returns to the old state.

Final reliability acceptance can be handed to another maintainer using fixed incident artifacts. Starting from the user symptom, they trace the task, locate the first failed call, compute the actual downstream attempt count, identify the status lookup endpoint for any unknown object, and confirm the recovery outcome. If any step requires verbal context from the author, the evidence or interface still has a gap that should be closed directly.

Recovery statistics also depend on the observation window. Suppose three runs entered an unknown-outcome state. Two outcomes were established before the cutoff, and one is still pending. If the first two runs recovered correctly without duplicate effects, the recovery rate for the window is 2/3 under [MET-022 in Appendix B](../appendix_b_metrics.md#met-022). A confirmed business rejection counts as a resolved outcome. Whether it satisfies the original task depends on the objective. Subsequent reconciliation should retain the original window record and the time of the new finding.

Recovery records for the slow tool can distinguish new tasks from unresolved work during the incident. Normal behavior on new requests establishes a usable path. Earlier operations, compensations and final business states require individual reconciliation to determine whether recovery introduced duplicate effects.

These recovery metrics should bind directly to release gates through an enforceable reliability-budget policy. Runbooks can specify three tripwires: windowed MET-022 recovery rate dropping below its floor, unresolved `outcome_unknown` objects aging past the reconciliation ceiling, or production retry share persistently exceeding its traffic budget. Breaching any tripwire pauses high-risk tool and prompt rollouts and redirects engineering effort toward fixing amplification paths and reconciliation interfaces until metrics remain stably within bounds.

## Chapter Summary

Agent failures propagate across models, plans, state, tools, and the runtime. Begin diagnosis by establishing the scope of impact and the first deviation. Give external state and event order priority over the model’s account. Timeouts, retry budgets, idempotency, circuit breakers, isolation, and degraded operation work together to limit propagation. Fault injection requires a defined steady state, scope, and stopping conditions. After the process recovers, verify task state, external outcomes, and data integrity.

## References

<a id="ref-28-1"></a>

[1] Basiri A, Behnam N, de Rooij R, Hochstein L, Kosewski L, Reynolds J, Rosenthal C (2016) Chaos Engineering. IEEE Software 33(3):35–41. <https://doi.org/10.1109/MS.2016.60>. [author’s manuscript](https://arxiv.org/abs/1702.05843).

<a id="ref-28-2"></a>

[2] Ulrich M (2016) [Addressing Cascading Failures](https://sre.google/sre-book/addressing-cascading-failures/). Site Reliability Engineering, Chapter 22.

<a id="ref-28-3"></a>

[3] Brooker M (2019) [Timeouts, retries, and backoff with jitter](https://aws.amazon.com/builders-library/timeouts-retries-and-backoff-with-jitter/). Accessed 2 December 2026.

<a id="ref-28-4"></a>

[4] Featonby M (n.d.) [Making retries safe with idempotent APIs](https://aws.amazon.com/builders-library/making-retries-safe-with-idempotent-APIs/). Amazon Builders’ Library. Accessed 7 December 2026.

<a id="ref-28-5"></a>

[5] Garcia-Molina H, Salem K (1987) [Sagas](https://www.cs.cornell.edu/andru/cs711/2002fa/reading/sagas.pdf). Proceedings of ACM SIGMOD 1987, 249–259. DOI:10.1145/38713.38742.

<a id="ref-28-6"></a>

[6] Gray C G, Cheriton D R (1989) [Leases: An Efficient Fault-Tolerant Mechanism for Distributed File Cache Consistency](https://web.eecs.umich.edu/~mosharaf/Readings/Leases.pdf). Proceedings of the Twelfth ACM Symposium on Operating Systems Principles, 202–210.

<a id="ref-28-7"></a>

[7] Kleppmann M (2016) [How to do distributed locking](https://martin.kleppmann.com/2016/02/08/how-to-do-distributed-locking.html). 2016-02-08.

<a id="ref-28-8"></a>

[8] Fielding R T, Nottingham M, Reschke J (2022) [HTTP Semantics](https://www.rfc-editor.org/rfc/rfc9110.html). RFC 9110, Sections 9.2.1–9.2.2. DOI:10.17487/RFC9110.

<a id="ref-28-9"></a>

[9] Forero Cuervo A (2016) [Handling Overload](https://sre.google/sre-book/handling-overload/). Site Reliability Engineering, Chapter 21.

<a id="ref-28-10"></a>

[10] Alvaro P, Rosen J, Hellerstein J M (2015) [Lineage-driven Fault Injection](https://people.ucsc.edu/~palvaro/molly.pdf). Proceedings of ACM SIGMOD 2015. DOI:10.1145/2723372.2723711.

<a id="ref-28-11"></a>

[11] Little J D C (1961) [A Proof for the Queuing Formula: L = λW](https://pubsonline.informs.org/doi/10.1287/opre.9.3.383). Operations Research, 9(3):383–387. DOI:10.1287/opre.9.3.383.
