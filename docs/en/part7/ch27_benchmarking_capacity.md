# Chapter 27: Benchmarking, Performance Analysis, and Capacity Planning

## Abstract

Capacity is the sustained load a service can handle for a given task mix, arrival process and service objective. This chapter compares open and closed workloads and derives throughput bounds from resource demand. A peak-load case connects queueing, tail latency, timeouts and cost per successful task to benchmark design, profiling and scaling decisions.

## Keywords

Benchmarking · End-to-end task latency · Throughput · Load testing · Profiling · Capacity planning

## 27.1 Workload models and capacity limits

### 27.1.1 Arrival processes and feedback

An open workload schedules arrivals by an external clock so a new request enters the system even while its predecessor is still running. A closed workload maintains a fixed population of active users or worker threads, each waiting for a response and a think interval before issuing the next request. Scheduled procurement reconciliation and asynchronous ticket jobs fit the open model, whereas interactive desks constrained by a fixed staff roster fit the closed model. Production services often carry both streams at once.

Closed workloads can mask overload when used to represent externally driven arrivals because they embed negative feedback. Suppose $N$ closed users operate with mean end-to-end response time $W$ and mean think time $Z$. In steady operation, the aggregate request issue rate follows the interactive response-time law:

$$
\lambda_{\text{closed}} = \frac{N}{W + Z}.
\tag{27.1}
$$

With $N = 10$ users and negligible think time ($Z = 0$), raising mean response time from 0.5 s to 2.0 s cuts the issue rate by Eq. (27.1) from 20 down to 5 requests per second. Even with $Z = 1.5\text{ s}$, latency degrading from 0.5 s to 2.0 s depresses arrivals from 5.0 down to roughly 2.86 requests per second. A slower service automatically relieves pressure on itself. If real external traffic continues arriving at 20 requests per second, a closed load test misses the rapid queue buildup and timeout cascade. Recording scheduled arrival times, client dispatch times, server receipt times, service start times, and completion times together separates genuine server capacity from a slowed load client or network transit delay.

### 27.1.2 Resource demand and shifting bottlenecks

Let $D_k$ denote the mean resource consumption per task on resource $k$: slot-seconds or connection-seconds summed across visits for an exclusive concurrency pool, or mean calls per task or tokens per task for a rate quota. Given available pool capacity or unit-time rate quota $C_k$, and ignoring queueing, retries, and cross-task interference, the long-run throughput ceiling of a multi-resource system is bounded by its tightest constraint:

$$
X_{\max} = \min_{k} \frac{C_k}{D_k}.
\tag{27.2}
$$

Suppose each task occupies one of two identical worker slots for 0.10 s on average, giving a worker ceiling of $2 / 0.10 = 20$ tasks per second. If each task also makes two calls to a shared external endpoint capped at 30 calls per second, that endpoint caps sustained throughput at $30 / 2 = 15$ tasks per second. By Eq. (27.2), system capacity is bounded above by 15 tasks per second, and adding worker slots alone cannot raise it. Once caching cuts endpoint calls, the bottleneck may shift to workers or databases, so every architectural change calls for recomputing bounds across all candidate resources.

The ideal bound in Eq. (27.2) omits bursts and queueing delay. Even when average arrivals over a window stay below $X_{\max}$, clustered arrivals push later tasks past business deadlines, and service-time variance widens waiting disparities near saturation. Deliverable effective capacity must therefore satisfy tail latency, failure rate, quality thresholds, and queue stability under representative arrival patterns.

A discrete-time recurrence compares two queues with the same mean arrival rate yet different burstiness. Let $B_t$ be the backlog just before $A_t$ tasks arrive at the start of second $t$. With capacity for 15 equal tasks per second, backlog evolves as $B_{t+1} = \max(0, B_t + A_t - 15)$. Starting empty, steady arrivals of $A = (12, 12, 12, 12)$ leave zero backlog at every second boundary, and every task finishes within its arrival slot. Delivering all 48 tasks in the first second as $A = (48, 0, 0, 0)$ leaves end-of-second backlogs of 33, 18, 3, and 0.

Both streams share the same four-second mean arrival rate of 12 tasks per second, the same average resource utilization of $48 / (4 \times 15) = 80\%$, and the same zero queue length at second four. Yet under a two-slot completion deadline, only tasks 1 through 30 finish on time in the burst group while the remaining 18 finish in slots three and four, producing a deadline miss rate of $18 / 48 = 37.5\%$. Sampling queue depth only at second four or inspecting four-second mean utilization misses the entire overload. For heterogeneous task sizes, replace task counts with remaining work at the bottleneck and pair the recurrence with scheduling order to identify which requests time out.

### 27.1.3 Long-tail failures during peak periods

Continuing the illustrative case from Chapter 26, suppose an enterprise opens its procurement agent across multiple departments. During the pilot, mean end-to-end task latency sits at 18 s, comfortably below the team's 25 s target. On low-traffic weekday mornings, staff move smoothly through catalog lookups, budget checks, and procurement draft generation, and dashboard model latency shows no unusual spike.

When month-end purchase requests arrive in a concentrated burst, users report pages stalling on “Checking quote.” Monitoring shows mean latency climbing only to 23 s, still near target, yet P95 jumps to 92 s and roughly 8% of tasks time out. Trajectory inspection reveals that model inference time barely changed; waiting piles up ahead of the quote tool, where the global connection pool is exhausted and incoming calls sit in local queues while a few long tasks fan out multiple supplier queries and keep holding connections.

A single mean conceals both the tail experience users face and the stage where time accumulates. Optimizing model inference or switching to a smaller model leaves the quote connection pool bottleneck untouched. Scaling out application replicas without resolving pool contention makes additional replicas compete for the same external tool quota, potentially worsening pool wait times and 429 throttling.

This incident shows why performance analysis needs to examine latency distributions, task composition, queue positions, failure rates, and shared resource ceilings together. The rest of this chapter builds the end-to-end timing and queueing quantities, designs reproducible load tests to locate knees and bottlenecks, and ties quality gates and cost per successful task into scaling decisions.

### 27.1.4 Why the mean cannot describe tails and timeouts

Mean latency is easily pulled down by abundant short tasks. Across one hundred tasks where ninety take exactly 10 s and ten take 100 s, the arithmetic mean is only 19 s even though one in ten users waits more than five times that mean. P50 describes typical performance, P90, P95, and P99 capture tail behavior, and maxima alongside timeout rates expose extreme stalls [2](#ref-27-2).

Percentile reports pair each figure with its sample size, time window, and estimator. Under the nearest-rank convention with 60 ascending observations, P95 is the 57th value, matching the archived run convention in [Chapter 34](../part8/ch34_capstone_reference_architectures.md#tab-34-2) (Table 34.2); linear interpolation can yield a different figure on identical data.

Small sample sizes also make extreme percentiles unreliable: with only 20 valid runs in a slice, nearest-rank P95 lands on the 19th observation and P99 lands directly on the 20th observation, namely the sample maximum, so a single outlier can substantially alter the estimated tail percentile; even 100 observations yield only one expected exceedance above the true P99, so slice sample sizes depend on target precision and confidence. Aggregating an entire 24-hour day into one P95 likewise lets quiet overnight traffic dilute peak-hour congestion, so performance tables should slice percentiles by fixed window, task class, and terminal status.

Timed-out tasks belong inside latency summaries rather than disappearing from the denominator. When runs terminate at a 60 s cap, 60 s is the observed terminal-state latency while the latent uncensored completion time is right-censored. Reports should therefore separate observed terminal latency over all started runs, successful-completion latency, and timeout rate. As Section 26.6.3 demonstrated, reporting completed runs alone makes a timeout-prone regression appear faster on mean latency.

### 27.1.5 Model speed is not task speed

Agentic workflows chain or fan out multiple model calls, retrieval lookups, tool executions, approval waits, and state writes. Fast time to first token from the model does not imply fast supplier quote calls, and a 0.5 s tool call does not imply fast execution across ten serial steps plus two retries. End-to-end latency is governed jointly by call counts, dependency structure, and stage queueing.

Parallelism does not automatically cut tail latency either; it can trigger fan-out tail amplification. Suppose a task fans out to $k$ independent, identically distributed external tool calls, each exceeding a latency threshold $\tau$ with marginal probability $q$. At the join barrier waiting for all $k$ calls, the probability that at least one branch exceeds $\tau$ is

$$
P\Bigl(\max_{1\le j \le k} T_j > \tau\Bigr) = 1 - (1 - q)^k.
\tag{27.3}
$$

Setting the per-call exceedance probability to $q = 0.05$ (matching the single-call P95 under a continuous distribution), fanning out $k = 4$ independent quote calls raises the barrier exceedance probability to $1 - 0.95^4 \approx 18.55\%$; fanning out $k = 8$ calls pushes it to $1 - 0.95^8 \approx 33.66\%$. Contention for a shared pool can increase branch latencies and introduce dependence among them. Optimization therefore starts by mapping the critical path and bounding fan-out rather than launching every step concurrently.

End-to-end procurement tasks can also cross human approval steps. Business turnaround time spent awaiting supervisor review must be tracked separately from active platform processing and internal queueing. The former guides workflow alerts and staffing, while the latter guides compute sizing and external quotas; merging both prevents optimizing either effectively.

### 27.1.6 Benchmarking starts with a clear question

Every performance experiment begins by naming the engineering decision it resolves before choosing an arrival model, task mix, or metric set. Typical questions ask what arrival rate one instance sustains within P95 targets, whether adding replicas scales successful throughput linearly, which internal or external resource saturates first, how much queue buffering and backpressure a short burst needs, or whether cost per successful task stays inside budget. Distinct questions demand distinct load shapes: steady capacity requires stepped mixed load, whereas recovery checks require burst-and-drain profiles.

Even for the same procurement agent, three common engineering questions require distinct experiment setups. Single-instance sizing fixes one replica under an open-loop stepped sweep; horizontal scaling holds external quote and model quotas fixed while testing one, two, and four replicas on the same mixed workload to track qualified throughput and pool wait; burst resilience injects a 60-second threefold arrival spike on top of normal load and tracks queue drain through full cool-down. Keeping prompt length and tool counts unchanged mid-benchmark preserves attribution for observed shifts.

All benchmark comparisons bind directly to the quality conventions and hard gates of Chapter 26. Performance comparisons evaluate only configurations passing identical task success, approval compliance, and zero high-impact violation thresholds; otherwise a variant that skips authorization checks, truncates evidence, or aborts early looks deceptively fast. Raw records retain token, tool, and compute consumption from every failed, timed-out, and retried attempt so remediation overhead stays visible in cost accounting.

## 27.2 Basic quantities of end-to-end time and capacity

### 27.2.1 Time to first meaningful response and end-to-end task latency

Time to first meaningful response, defined as MET-042 in Appendix B, starts when the service accepts a request and ends when the user interface displays the first substantive feedback. In streaming interfaces, that feedback corresponds to the first comprehensible passage of text or a structured progress update tied to live execution; a static placeholder such as “Request received” emitted immediately by an ingress proxy does not qualify as a valid first response. End-to-end task latency (MET-043) spans request acceptance until the service commits a terminal state, including success, correct refusal, user cancellation, timeout, and system failure; user-perceived end-to-end latency including network delivery and front-end rendering should be labeled separately from backend terminal-state latency.

Model-layer time to first token (MET-041) cannot be equated directly with user-visible first response. Before model inference begins, a request may queue at the ingress gateway and task scheduler, then wait for context retrieval and permission validation; after the model emits its first token, output still traverses safety policy filters, streaming chunk buffers, and client networks. The first-response clock stops only after meaningful content reaches the front-end presentation layer and finishes rendering for the user.

For interactive workflows with longer execution chains, telemetry should also record intermediate milestone timestamps such as catalog retrieval start, supplier quote return, supervisor approval handoff, and draft persistence completion. Timely progress updates ease user uncertainty and enable mid-flight correction, yet they cannot replace bounded end-to-end duration and reliable final completion. Production interfaces must balance prompt initial feedback with dependable end-to-end delivery.

### 27.2.2 Service time, waiting time, and business time

Service time measures how long a request actively occupies a compute node or downstream interface to perform work, whereas waiting time measures how long it sits queued before acquiring that resource. Across multi-stage agentic pipelines, nearly every hop combines waiting and active service: model gateways queue before inference, tool connection pools wait for free slots before sending outbound calls, and event stores wait for database connections before committing transactions.

Active system duration can be decomposed into the sum of service time and waiting time across every stage on the critical path, plus cross-process transport and client rendering overhead. For parallel branches, end-to-end wall-clock duration is governed by the slowest required branch entering the join barrier, whereas cumulative machine service time sums resource occupancy across all concurrent branches; the two quantities carry different operational meanings and cannot be merged. Retries and fallback paths introduce extra execution segments that must be recorded along the actual trace as either critical-path latency or cumulative machine demand.

Human approval waits belong to business turnaround time rather than platform compute demand. Separating total duration cleanly into active system service time, internal system queueing time, and human waiting time gives infrastructure teams clear targets for queue and service hotspots while giving operations teams clear visibility into approval turnaround. The parallel calls in Fig. 27.1 illustrate how overlapping intervals occur and why summing every component duration overestimates end-to-end wall-clock time.

![End-to-end waterfall for an agent task showing scheduling waits, model calls, retrieval, parallel tools, verification, state writes, transport, and rendering, with service time and waiting time distinguished](../../images/part7/fig_27_01_end_to_end_waterfall-EN.svg)

<a id="fig-27-1"></a>

**Fig. 27.1** End-to-end time breakdown of an agent task

### 27.2.3 Model, retrieval, tool, and platform time

Model timing splits cleanly into four mutually exclusive sub-stages: inference gateway queueing, prompt processing, token generation, and response finalization, while reporting time to first token and total call latency separately as summary indicators. Because one agent task often invokes multiple planning, revision, and synthesis calls, reports pair per-call distributions with calls per task, input and output token totals, and cumulative model service time.

Under parallel model calls, cumulative model service time can exceed the elapsed wall-clock time of the model stage. Suppose a procurement task runs a 1.8 s budget-check call and a 2.2 s policy-check call concurrently, followed by a 1.6 s synthesis call: the model stage contributes $2.2 + 1.6 = 3.8\text{ s}$ to wall-clock duration, yet occupies $1.8 + 2.2 + 1.6 = 5.6$ concurrency-seconds of cumulative model service time. Wall-clock time shapes user wait, whereas cumulative service time captures slot occupancy, with monetary cost determined by the provider's billing rules such as token pricing.

Retrieval timing breaks down into query reformulation, lexical or vector recall, candidate reranking, and full source-passage fetching. Tool timing spans adapter argument validation, connection-pool acquisition wait, network round-trip latency, downstream server processing, retry delays, and structured response normalization. Platform scheduling covers task queue entry, worker lease acquisition, concurrency permit waits, and checkpoint persistence writes.

Cross-service transport and front-end rendering form hidden segments that profiling often omits. Cross-region network round trips, reverse-proxy streaming flush thresholds, large JSON payload serialization, incremental browser rendering, and constrained client links all extend perceived latency. Joining server-side completion timestamps with client-side render completion timestamps through shared correlation identifiers avoids assuming the two coincide.

### 27.2.4 Concurrency, throughput, and arrival rate

Concurrency is the number of in-flight tasks actively executing or queueing for resources at an instant; throughput is the rate at which tasks depart into terminal states; arrival rate is the rate at which tasks enter the service boundary. While resources remain unsaturated, raising concurrency hides external wait times and lifts throughput; beyond saturation, higher concurrency only inflates queues, timeouts, and retries while throughput flattens or drops.

Under approximate steady state, Little's law links mean in-flight task count $L$, mean effective entry rate $\lambda$, and mean residence time $W$ [8](#ref-27-8):

$$
L = \lambda W.
\tag{27.4}
$$

For example, if a procurement service receives and completes $\lambda = 2.0$ tasks per second in steady operation with a mean residence time of $W = 18\text{ s}$, Eq. (27.4) implies an average concurrency of $L = 2.0 \times 18 = 36$ in-flight tasks. This identity rests on two firm premises: statistical stationarity with no persistent queue growth inside the window, and identical boundary definitions for arrivals and departures. During overload where arrivals reach $\lambda_{\text{in}} = 3.0\text{ tasks/s}$ while completions cap at $\lambda_{\text{out}} = 2.0\text{ tasks/s}$, net in-flight work-in-progress grows by 1 task per second (matching waiting-queue growth when active in-service count stays constant), and Eq. (27.4) does not hold for sizing steady concurrency.

Throughput binds to defined event boundaries and completion criteria. Started tasks per minute are not throughput, and counting fast rejections as completions makes rapid failure look high-throughput. Standard reports distinguish actual arrival rate from server receipt events (MET-053), completion throughput from all terminal events (MET-054), and successful throughput from terminal events passing Chapter 26 quality gates (MET-055), accompanied by failure, timeout, and cancellation counts.

### 27.2.5 Utilization, saturation point, and backpressure

Utilization $\rho$ is the fraction of time that a resource is busy. For a single server with first-in, first-out service, assume independent renewal arrivals, independent and identically distributed service times independent of arrivals, finite second moments, and $\rho<1$. Let $c_a^2$ and $c_s^2$ denote the squared coefficients of variation of interarrival and service times and let $E[S]$ denote mean service time. Kingman’s heavy-traffic result [13](#ref-27-13) motivates the following GI/G/1 approximation for the stationary mean wait before service:

$$
E[W_q] \approx \frac{\rho}{1 - \rho} \cdot \frac{c_a^2 + c_s^2}{2} \cdot E[S].
\tag{27.5}
$$

While multi-slot connection pools follow multi-server queueing dynamics rather than the GI/G/1 single-server approximation directly, Eq. (27.5) highlights two drivers of mean-wait growth and tail pressure. First is the saturation factor $\frac{\rho}{1-\rho}$: with $E[S] = 1.0\text{ s}$, Poisson arrivals, and exponential service ($c_a^2 = c_s^2 = 1$), mean wait is 4.0 s at $\rho = 0.80$, yet a 10-point increase to $\rho = 0.90$ moves the factor from 4 to 9 and pushes mean wait to 9.0 s.

Variability matters even at the same utilization. Holding $\rho=0.80$ and $E[S]=1.0\text{ s}$ fixed while increasing both $c_a^2$ and $c_s^2$ to 4 gives an estimated mean wait of 16.0 s. The first two moments alone cannot establish a heavy tail or determine the 99th percentile. To locate the bottleneck, compare queue growth and utilization at each resource, including the CPU, model quota, tool connections, and database locks.

Backpressure is the primary mechanism against unbounded queue growth. Under downstream congestion, the service caps queue depth, enforces wait deadlines, returns retryable rejections, or switches to degraded paths. Without backpressure, requests sit in queues past client deadlines while workers continue spending model tokens and tool quota on abandoned work.

Active cancellation is equally part of capacity control. When a user disconnects or a task reaches its global deadline, cancellation propagates across the scheduler, model stream, tool adapters, and state stores so slots and connections release promptly, with cancellation release latency (MET-067) tracked as a capacity metric.

### 27.2.6 Percentiles, windows, and statistical units

Percentiles are nonlinear statistics, so cross-instance reporting cannot average per-node P95 values. Suppose node A serves 900 short queries all completing within 5 s (P95 of 5 s), while node B serves 100 long workflows all exceeding 5 s with a 50th sorted observation of 60 s and a P95 of 85 s. Averaging those two P95 figures yields 45 s, yet when all 1,000 runs are sorted together, the nearest-rank global P95 is the 950th value, namely node B's 50th observation of 60 s rather than 45 s. Cross-instance aggregation requires pooling raw samples or merging compatible quantile sketches and bounded-error histograms whose buckets span the high-latency tail rather than collapsing extreme values into one overflow bin.

Fixed measurement windows keep comparisons consistent across load steps. Protocols separate warm-up, steady-state measurement, and cool-down windows: primary capacity metrics draw from the steady window alone, while burst tests preserve full second-by-second series to track peak backlog and drain duration.

Task duration class, terminal status, and risk slice all shape latency distributions. Short-query P95 does not represent multi-tool workflows, and fast 50 ms rate-limit rejections artificially depress pooled latency. Every performance summary displays task mix, sample counts, and terminal status filters together.

### 27.2.7 The critical path determines the end-to-end time of parallel tasks

After unfolding loops and retries into distinct execution instances, an observed execution trace forms a directed acyclic dependency graph: serial stage durations add, while parallel branches preceding a join barrier take the wall-clock duration of the slowest required branch. Consider a concrete procurement request waterfall: the request waits 1.2 s in the scheduling queue, spends 2.4 s in the planning model call, then fires a catalog lookup (1.8 s) and a supplier quote call (4.6 s) in parallel, followed by rule verification (1.1 s), draft persistence (0.4 s), and front-end rendering (0.3 s).

With both queries running concurrently without pool contention, backend terminal-state latency upon draft persistence equals $1.2 + 2.4 + 4.6 + 1.1 + 0.4 = 9.7\text{ s}$, user-perceived end-to-end wall-clock latency including rendering equals 10.0 s, and cumulative queue-plus-service time across all stages sums to 11.8 s.

Production traces frequently reveal work written as parallel yet executed serially. If the catalog lookup and quote call share a single-connection pool or a per-tenant concurrency lock, the two calls execute back to back and stretch user-perceived wall-clock time to 11.8 s. During month-end quote-pool congestion, if the quote branch stretches from 4.6 s to 18.0 s, total user-perceived task latency jumps immediately to 23.4 s. Likewise, wiring an optional logging call or secondary recommendation into the main join barrier needlessly lengthens the critical path. Waterfall charts should plot both logical prerequisites and actual start timestamps so hidden serialization stands out immediately.

Performance tuning should focus on stages along the longest dependency chain first. In the 10.0 s baseline trace above, shrinking the 1.8 s noncritical catalog lookup to 0.5 s saves 1.3 s of cumulative resource time without trimming the 10.0 s end-to-end latency by a single millisecond. End-to-end wall-clock latency drops only when tuning shortens a critical branch itself or releases shared connections and token quotas contended by that branch.

### 27.2.8 Service demand supports an initial capacity estimate

Service demand $D_k$ quantifies average consumption of resource $k$ per task, bridging single-task profiling and cluster sizing. For a medium procurement task making 3 model calls on average at 2.0 s of inference concurrency each, model demand is $D_{\text{model}} = 3 \times 2.0 = 6.0$ concurrency-seconds. If it makes 2 quote-tool calls averaging 0.8 s each, connection demand is $D_{\text{tool}} = 2 \times 0.8 = 1.6$ connection-seconds. Both values are measurable under uncontended low load and quickly estimate resource ceilings.

Applying Eq. (27.2) identifies which resource is likely to saturate first. With $C_{\text{model}} = 60$ model concurrency slots, the model ceiling is $60 / 6.0 = 10.0$ tasks per second. With a global limit of $C_{\text{tool}} = 8$ quote-tool connections, the tool ceiling is only $8 / 1.6 = 5.0$ tasks per second. Even before running stress tests, the calculation flags the quote connection pool as half the capacity of model concurrency and the prime bottleneck candidate.

The assumptions underlying this bound must stay explicit. Equation (27.2) assumes a stable task mix, balanced slot utilization, no additional unmodeled rate limits, and zero retries or batching delays. In live execution, heavy tails, bursty fan-out, cache-hit swings, and retry backoff push sustainable throughput below the ideal ceiling. Capacity models treat service-demand ceilings as experimental starting points rather than production guarantees.

## 27.3 Designing reproducible load experiments

### 27.3.1 Load models derive from actual arrivals and task mix

A load model specifies the arrival time distribution, layered concurrency caps, short-medium-long task proportions, test duration, user pause behavior, retry policies, and burst pulses. Closed workloads can mask overload when used to represent externally driven arrivals, because slower server responses automatically throttle virtual users and hide queueing collapse. Adopting an open arrival model that dispatches requests on an independent schedule tests how well the service absorbs genuine external traffic [11](#ref-27-11).

Consider month-end procurement traffic of 120 requests per minute tested instead with 20 closed threads and zero think time. When mean response time is 10 s, Eq. (27.1) gives an aggregate issue rate of $20 / 10 = 2.0$ requests per second, or 120 per minute. As congestion stretches response time to 30 s, those 20 closed threads automatically self-throttle to $20 / 30 \approx 0.67$ requests per second, or 40 per minute, slashing offered load by two-thirds just as overload begins and making benchmark curves appear artificially calm.

Production access logs provide the preferred empirical basis for arrival rate curves, peak-to-mean ratios, and task-class proportions, after scrubbing incident retry storms, automated health probes, and anomalous batch spikes so accident traffic is not mistaken for normal baseline load. When a new service has not yet launched and lacks logs, estimate initial workload from business transaction forecasts, month-end submission windows, and active user headcounts, tagging every input as a planning assumption in the capacity model until pilot telemetry calibrates it.

### 27.3.2 Locating the performance knee with seven load levels

The staircase protocol in this chapter uses seven load levels: an idle baseline plus six ratios relative to expected peak $R$, namely $0.1R$, $0.3R$, $0.6R$, $1.0R$, $1.3R$, and $1.6R$, covering low, normal, elevated, expected-peak, over-peak, and limit loads. Exact multipliers adapt to API cost and risk, provided the sweep spans the linear uncontended zone, queueing onset, and explicit overload.

Each level runs through warm-up, fixed steady-state measurement, and cool-down or reset phases. Windows that are too brief are skewed by cold caches, connection handshakes, and individual random long tasks; windows that are too long inflate token costs and increase exposure to external service drift. The protocol pins per-level duration, concurrency limits, arrival pattern, random seed, and minimum sample counts.

As load steps upward, track successful throughput, P50, P95, P99, queue length, stage wait times, error rates, timeout rates, and resource utilization together. When actual arrival rate keeps rising while successful throughput flattens or drops and P95 and timeouts climb steeply, the service has passed its effective capacity knee. Table 27.1 maps each load level to its primary diagnostic signals.

<a id="tab-27-1"></a>

**Table 27.1** Load levels and primary observation targets

| Level | Relative to expected peak | Primary purpose | Key signals |
| --- | ---: | --- | --- |
| Idle baseline | Near zero | Measure single-task and fixed overhead | Stage service time, cold start |
| Low load | 0.1R | Establish an uncontended baseline | P50, call counts, cost |
| Normal load | 0.3R | Simulate daily operation | Successful throughput, resource utilization |
| Elevated load | 0.6R | Observe the onset of queueing | P95, queue waiting |
| Expected peak | 1.0R | Verify the planning target | SLO, error rate, margin |
| Over-peak load | 1.3R | Identify the knee and backpressure | Saturated resources, rejections, and timeouts |
| Limit load | 1.6R | Verify protection and recovery | Queue limit, degradation, recovery time |

### 27.3.3 Short, medium, and long tasks enter the experiment together

Procurement workloads span three structurally distinct task classes: short tasks execute one model call paired with a single catalog or policy query; medium tasks run two to four model calls alongside modest parallel tool lookups; long tasks combine multi-step planning, cross-system supplier quote comparisons, supervisor approval handoffs, and exception recovery. Classification should rest on trajectory structure, tool call counts, and resource service demands rather than post-hoc duration labels drawn from a single run.

Running each class separately under uncontended low load establishes clean single-class service demand baselines, whereas combining all three classes under mixed load reveals cross-class resource interference. Production head-of-line blocking frequently arises when a small fraction of long tasks repeatedly fans out quote queries or holds worker slots long enough to stall dozens of short sub-second queries behind them in shared queues. Performance reports should therefore present per-class slice metrics alongside aggregate mixed figures.

Task pools and class weights stay frozen across all candidate versions and load levels. If a high-load run accidentally samples a higher proportion of short queries, rising throughput becomes an artifact of lighter workload rather than genuine scaling efficiency. Recording the task pool manifest, class weight vector, and random seed inside the load profile removes this confounding factor.

### 27.3.4 Step, burst, mixed, and cold-start experiments

Four complementary experiment shapes examine distinct sides of a capacity model. Step load raises the arrival rate at fixed intervals to map successful throughput, tail latency, and error curves across the linear regime and into the saturation knee. Each step holds long enough to approach equilibrium; if queue depth grows minute after minute, inflows exceed capacity and that step's transient output cannot be reported as sustainable steady-state capacity.

Burst load injects a brief multi-fold arrival spike on top of normal traffic before dropping back to baseline, evaluating queue absorption, backpressure rejection cutoffs, autoscaling responsiveness, and post-spike congestion recovery. Core measurements include peak queue depth, active rejection rate, spike-window P95 degradation, scale-out activation time (MET-068), and queue drain time back to the baseline band (MET-066).

Mixed load preserves realistic short, medium, and long task proportions while incorporating controlled high-risk approval and write workflows. Because it reproduces cross-department contention over shared pools and quotas, mixed load supplies the primary foundation for capacity commitments, whereas single-task microbenchmarks isolate individual tool or model behaviors for targeted diagnosis.

Cold-start experiments run from empty caches, closed connection pools, freshly launched application instances, or unestablished model sessions, measuring cold-start added latency (MET-051) against steady baselines. This test uncovers a subtle failure mode in which slow instance startup and warm-up cause autoscaling during a spike to worsen tail latency by competing for shared databases and quotas before new capacity stabilizes.

### 27.3.5 Fixed experiment windows and environment configuration

Performance measurements react sensitively to minor environment shifts. Every load test should persist a machine-readable configuration snapshot covering code commit hash, model identifier and inference endpoint, system prompt version, tool implementation, data snapshot, instance type and count, connection-pool caps, queue limits, layered concurrency permits, timeout and retry policies, network region, and external service quotas. Omitting any single constraint breaks reproducibility and cross-version comparability.

Schedule test windows outside known cloud maintenance or scheduled batch windows while logging live upstream dependency health and throttling counts. Compare candidate versions in interleaved or randomized order within the same window so one candidate does not run consistently during quiet periods while another faces peak upstream congestion. Whenever telemetry shows noticeable external drift mid-experiment, invalidate and rerun the full paired comparison.

Before launching the full seven-level staircase sweep, run a brief preflight dry run to verify three environment preconditions: clean network paths and socket headroom from load generators to ingress with zero packet loss, clock synchronization skew across participating hosts within documented bounds, and reliable reclamation of isolated write namespaces after write tasks complete. Without preflight checks, teams may discover telemetry errors only after the test has consumed hours of API quota.

Deploy load generators physically or logically isolated from the system under test, provisioning ample CPU, memory, file descriptors, and outbound sockets. When the load generator saturates first, planned arrival rate climbs while server receipt rate plateaus and server utilization appears comfortable, creating a misleading capacity ceiling.

### 27.3.6 Quality checks run throughout performance experiments

Every run executed under load stress remains subject to the task success definitions, environment assertions, and permission constraints established in Chapter 26. Under resource contention, systems can keep latency low by quietly dropping context, skipping secondary verification checks, or returning truncated empty templates; without concurrent quality gating, degraded runs masquerade as fast throughput.

A constructed overload comparison aligned with the 160 and 180 load levels in Sect. 27.5.7 shows how raw completion counts mislead. Suppose at a steady 160 tasks per minute arrival rate (counting terminal runs and excluding in-flight work), 4 runs end in rejection or cancellation while the remaining 156 complete and pass every quality and permission check, giving a qualified successful throughput of 156 tasks per minute.

Raising arrival load to 180 tasks per minute leaves 10 runs ending in timeout or rejection while returning 170 raw completions per minute (comparing raw completions against qualified throughput, while all-terminal throughput MET-054 still counts every terminal run per Sect. 27.2.4), an apparent 9% gain. Yet trajectory checks reveal 28 disjoint runs that skipped pre-approval guards under congestion (a control failure even before an unauthorized write commits) plus 14 disjoint runs that returned unsupported empty templates after context truncation. Removing both invalid classes cuts effective successful throughput to $170 - 28 - 14 = 128$ tasks per minute, below the 160-level rate.

Every load level should report task success rate (MET-004), approval compliance (MET-008), evidence sufficiency (MET-027), and state consistency alongside latency and throughput. Effective capacity (MET-064) is defined as the highest sustained successful throughput achievable while quality and hard risk thresholds, latency and error-rate objectives, and queue stability all hold, reported separately from the highest passing arrival rate. High raw response rates accompanied by control failures, missed checks, or empty outputs must stay outside capacity commitments.

### 27.3.7 Warm-up, steady state, and cool-down require separate observation

The three phases of a load test perform distinct measurement duties and stay separated. Warm-up establishes persistent connections, populates caches, completes runtime compilation, and brings autoscaling to initial equilibrium. Pooling warm-up runs into steady windows distorts low-load baselines with initialization spikes, while discarding warm-up altogether hides the cold-start experience real users face after restarts or failovers. Archive and report warm-up separately, reserving the protocol's steady window for primary capacity comparisons.

Steady state does not mean every second of throughput or latency traces a flat horizontal line; rather, actual arrival rate, completion throughput, and queue depth show no persistent one-way statistical drift across the measurement window. If queue depth grows every minute, inflow persistently exceeds outflow and the workload will exhaust buffers and trigger widespread timeouts over longer runs even when window-average throughput appears steady. Extend the window or step load down until queue balance is confirmed.

Cool-down follows load cessation and checks whether backlogs drain within expected bounds, tool and database connections release cleanly, timed-out or canceled tasks stop background execution immediately, and scale-in proceeds smoothly. Heavy model or tool traffic continuing minutes after load stops indicates unpropagated cancellations or retry queues lacking global deadlines. Cool-down traces directly inform post-burst recovery assessments.

### 27.3.8 The measurement system itself requires validation

Accurate bottleneck attribution depends on reliable clocks and correlation chains. Clients, ingress gateways, schedulers, model gateways, and tool services propagate shared task and run identifiers end to end. Within a single host, compute stage durations from differences on a monotonic clock: Python's `time.monotonic()` resists system-clock adjustments, though its reference point is unspecified and readings from different hosts are not directly comparable [6](#ref-27-6). When building cross-service waterfalls, preserve each node's clock-skew bound so synchronization offset is not misread as a child call starting before its parent.

Telemetry sampling directly shapes tail visibility. Recording full payloads and fine-grained traces for every request under high load can become costly, yet request counts, terminal states, error codes, and latency histograms covering the full tail stay 100% unsampled. Sampling only successful runs or dropping rare slow traces uniformly omits the exact paths driving tail latency; tail-based sampling that prioritizes slow and failed executions preserves diagnostic power.

Instrumentation itself consumes CPU, memory, network bandwidth, and storage I/O. Before formal capacity runs, compare full tracing against production sampling at the same load level to quantify monitoring overhead. Even when overhead is visible, mandatory permission-audit and security events stay enabled during benchmarking so measured capacity matches compliant production operation.

## 27.4 Locating bottlenecks from curves and traces

### 27.4.1 Model service bottlenecks

Model service bottlenecks appear through lengthening inference-gateway queues, rising time to first token, token quotas nearing exhaustion, and increased upstream 429 throttling responses. Diagnosis must examine per-call duration, model calls per task, and average output tokens together: sometimes inference nodes still have ample headroom, while an unguarded reflection loop turns three intended calls into eight and exhausts the token quota.

A token-quota calculation quantifies how quickly call inflation erodes capacity. Suppose a model endpoint enforces a 300,000 tokens-per-minute quota. Under normal three-step procurement execution averaging 4,500 tokens per task, the ideal token-quota ceiling reaches $300{,}000 / 4{,}500 \approx 66.7$ tasks per minute. If an uncontrolled reflection loop expands execution to eight steps carrying accumulated history, per-task consumption jumps to 16,000 tokens and the ceiling under the same quota collapses to $300{,}000 / 16{,}000 = 18.75$ tasks per minute, a 71.9% capacity drop. Buying higher quota before fixing loop termination rules wastes inference spend linearly.

Once a model bottleneck is confirmed, trim unnecessary demand before expanding quotas or swapping models. Practical steps include pruning redundant reasoning passes, compressing repeated context, capping intermediate structured outputs, merging adjacent classification steps, and routing tasks across model tiers under bounded concurrency. Any switch to a faster model or shorter system prompt must re-pass the quality and risk thresholds of Chapter 26 before rollout so speed gains do not hide missed checks.

### 27.4.2 Tool and external service bottlenecks

Tool and external service bottlenecks manifest as climbing wait or service time for one tool, connection-pool occupancy pinned near 100%, rising external 429 responses, and synchronized spikes in timeouts and retries. Even when a quote endpoint averages a few hundred milliseconds per call, a tight requests-per-minute quota or global concurrency ceiling on that single endpoint caps the throughput of the entire agent cluster.

Tool-layer optimizations must honor business semantics. Read-only catalog and historical reference lookups that tolerate bounded staleness benefit from TTL-backed shared caches, whereas inventory reservations, budget locks, and purchase submissions require live state checks rather than cached answers.

Using the workload assumptions introduced in Sect. 27.5.7 (1.80 quote calls per task on average), suppose 60% of those calls are cacheable read-only catalog lookups inside the quote tool and a shared cache hits on 75% of them. External quote calls per task fall by $0.60 \times 0.75 = 45.0\%$ to $1.80 \times 0.55 = 0.99$ calls. At 0.75 s occupancy and 8 global connections, connection demand drops from 1.35 to 0.7425 connection-seconds, lifting the ideal ceiling from roughly 356 to 646 tasks per minute, provided single-flight refresh locks guard against hot-key stampedes and jittered TTLs prevent synchronized mass expiry.

Batching consolidates fragmented round trips to save connections, yet introduces batching wait and widens the scope of a single failure. Caching, batching, and bounded concurrency all need to preserve permission isolation, freshness bounds, and write idempotency.

### 27.4.3 Queue, worker, and connection pool bottlenecks

A scheduling-queue bottleneck shows steady backend service time paired with steadily growing wait between enqueue and execution start. Two orthogonal signals isolate the exact choke point: if scheduling queue wait climbs with local workers pinned near 100% while the quote connection pool sits at 40% utilization, local worker slots are scarce; if workers spend 95% of their time blocked waiting to acquire a pool connection while downstream quote service time stays flat, the local connection-pool cap is binding. Queue telemetry should record five timestamps per task: enqueue, lease acquisition, execution start, completion release, and timeout expiration.

Connection-pool sizing balances local waiting against downstream stability. A pool that is too small stalls requests locally while the backend sits idle; an oversized pool overwhelms databases or external quote services during bursts.

Sizing must account for horizontal replica multiplication: if each application replica holds 8 quote connections, scaling out to 4 replicas exposes $4 \times 8 = 32$ concurrent connections. Against a downstream cap of 8 concurrent connections, four busy replicas generate fourfold contention and widespread connection timeouts. Shared external endpoints therefore require global distributed concurrency caps alongside per-replica pool limits.

### 27.4.4 Throttling, timeouts, and failures form feedback loops

External throttling, retries, and timeouts can couple into a self-reinforcing positive feedback loop. Suppose initial external quote demand arrives at 100 calls per minute and downstream congestion triggers 40% 429 throttling. With up to 2 retries and no global retry budget, assuming a constant 40% throttle rate, total outbound traffic amplifies to $100 \times (1 + 0.4 + 0.4^2) = 156$ calls per minute, adding 56% extra pressure. That extra volume pushes throttling higher and spawns further retries until a retry storm locks up the service. Performance reports should count initial calls and retries separately and track retry amplification factor (MET-079).

Breaking retry storms requires three coordinated controls: exponential backoff with jitter, a service-wide retry budget, and clear separation between retryable and non-retryable error codes. Every retry must also check remaining end-to-end deadline: if a procurement task carries a 25 s deadline and 19 s have already elapsed when a tool call times out, a 10 s retry timeout exceeds the remaining deadline. Cap the retry timeout at the remaining budget, allowing time for finalization and backoff. Derive stage timeouts from normal-load P99 durations, remaining task deadlines, and recovery rules; when an external write times out with an unknown outcome, query ledger state by idempotency key before issuing another write.

### 27.4.5 The load generator can also become a bottleneck

When a load test shows a flat throughput plateau, rule out load-generator saturation before attributing the ceiling to the system under test. A client harness running on one host can hit event-loop blocking, CPU saturation, ephemeral-port exhaustion, or file-descriptor caps and fail to maintain its planned schedule. Generators must record planned send time, actual send time, send lag, and client socket errors per request, publishing load generator achievement rate (MET-070) in the main report.

Consider a common client-side misdiagnosis: a benchmark schedules 160 open-loop procurement tasks per minute, yet a single-host generator hits local socket and scheduler limits and dispatches only 118 tasks per minute while send lag climbs, yielding a load generator achievement rate of $118 / 160 = 73.75\%$. Meanwhile, server CPU holds at 35% and quote-pool wait remains near zero. Without inspecting generator metrics, teams easily misreport 118 tasks per minute as the service's effective capacity ceiling.

Scaling load tests calls for distributed generators synchronized on time with globally unique task identifiers. Compute server arrival rate and queueing from server receipt events and completion or successful throughput from server terminal events, while retaining client timestamps to measure end-to-end network and user-facing delay.

### 27.4.6 Joint curves identify effective capacity

Inspecting throughput alone overstates usable capacity because raw throughput can still edge upward while tail latency and error rates breach business limits. Plot planned arrival rate, successful throughput, P95 latency, timeout and error rates, and queue depth along one shared load or time axis.

Figure 27.2 divides load response into four regimes: in the linear region, successful throughput rises in step with arrivals while P95 stays flat; in the queueing region, throughput still climbs while pool and queue waiting bend the tail upward; at the saturation knee, successful throughput flattens as timeouts and 429 responses emerge; in the protection region, active backpressure sheds excess arrivals to protect admitted work, whereas unbounded queues let effective throughput fall. The plotted curves depict qualitative trends, and concrete boundaries must be measured under the target hardware, quotas, and task mix.

![Successful throughput, P95 latency, and error rate curves across load levels, marking the linear region, queueing region, saturation point, and protection region](../../images/part7/fig_27_02_load_capacity_curves-EN.svg)

<a id="fig-27-2"></a>

**Fig. 27.2** Relationship among load, successful throughput, P95 end-to-end task latency, and error rate. The curves show qualitative trends

The recommended operating limit (MET-065) sits below the measured saturation knee to absorb traffic spikes, node degradation, and upstream jitter. Headroom should not default to one arbitrary percentage; size it from task deadlines, peak-to-mean ratios, scale-out activation latency, and the business cost of timeouts.

Growing queues can stem from very different resource constraints. Table 27.2 pairs seven common bottleneck signals with single-factor verification tests and engineering mitigations so teams test hypotheses rather than adjust configurations by guesswork.

<a id="tab-27-2"></a>

**Table 27.2** Common bottleneck signals and verification experiments

| Candidate bottleneck | Main signals | Verification method | Possible measures |
| --- | --- | --- | --- |
| Model service | Model queueing, rate limiting, slower first token | Fix tool load and vary model concurrency | Call reduction, context control, routing |
| Tool service | Rising P95 and 429 responses for a specific tool | Step load on one tool, quota checks | Bounded concurrency, caching, batching |
| Scheduling queue | Stable service time, growing waiting time | Compare enqueue and start times | Backpressure, priorities, more workers |
| Connection pool | High pool wait while downstream has spare capacity | Change the pool limit and observe downstream | Pool tuning, connection reuse |
| Database | Rising query and lock waits | Query profiling, index and lock checks | Indexes, shorter transactions, read/write separation |
| External throttling | 429 responses and retries growing together | Rate-limit experiments, quota checks | Global rate limiting, backoff, quota requests |
| Load generator | Actual sends below plan | Client resources and send delay | Distributed generators, connection tuning |

### 27.4.7 Controlled experiments verify bottlenecks rather than relying on correlation

Two metrics climbing together generate a hypothesis rather than proof of causation. Rising model queueing alongside end-to-end P95 may signal scarce inference concurrency, or a retry-policy edit may have doubled model calls per task. Confirming a bottleneck follows the hypothesis, prediction, and controlled-test loop of performance analysis [3](#ref-27-3): vary one constraint at a time, such as fixing calls per task while doubling model concurrency, or holding model capacity steady while trimming tool fan-out. When multiple factors interact, Jain's experimental design framework separates main effects from interactions [5](#ref-27-5).

Verification criteria should be fixed ahead of the run. If relaxing a suspected resource lifts successful throughput, trims wait at that stage, and leaves sibling resources within safe utilization bounds, the bottleneck diagnosis gains direct support; if end-to-end metrics remain flat, co-binding bottlenecks, insufficient load, or a non-binding accompanying symptom may explain the result. Every verification run holds task mix and Chapter 26 quality gates constant so reduced workload or relaxed checks cannot masquerade as optimization.

CPU or memory hot spots flagged by profilers must likewise be read in task and compliance context. A function consuming 30% of CPU may perform required permission validation or sensitive-data redaction, and heavy disk writes may satisfy mandatory audit logs. Sound optimizations batch writes, offload non-blocking persistence, precompile policy rules, or reuse connections without deleting required security and audit checks.

## 27.5 Cost, concurrency options, and capacity boundaries

### 27.5.1 Cost per successful task

Evaluating agent operating economics centers on cost per successful task (MET-072) rather than per-call API pricing or cost per started run. It divides all relevant expenditure across the observation window by the number of tasks passing the success and risk gates of Chapter 26:

$$
C_{\text{succ}} = \frac{C_{\text{total}}}{N_{\text{succ}}}.
\tag{27.6}
$$

The numerator $C_{\text{total}}$ includes every dollar spent across successes, failures, timeouts, and retries; summing only successful runs hides the true bill generated by failed attempts. When $N_{\text{succ}} = 0$, Eq. (27.6) is undefined and the report lists total window spend alongside zero successes.

A constructed two-candidate comparison illustrates how this metric alters selection. Candidate A runs a lightweight single-pass workflow costing $0.09 per started task, yet passes all quality and approval gates on only 60 of 100 procurement tasks (60% success). Total window spend is $9.00, so Eq. (27.6) gives $9.00 / 60 = \$0.15$ per successful task. Candidate B adds a pre-check and evidence verification pass that raises cost per started task by 20% to $0.108, while lifting qualified completions to 90 of 100 (90% success). Total spend rises to $10.80, yet cost per successful task drops to $10.80 / 90 = \$0.12$, making Candidate B 20.0% cheaper per valid outcome.

Complete cost accounting aligns with Table 27.3's five cost categories plus total per successful task: model calls, tools and retrieval (including third-party API fees), compute resources, storage and network, and human processing. Fixed compute costs allocate consistently across the window alongside marginal variable spend to support scaling extrapolations.

<a id="tab-27-3"></a>

**Table 27.3** Reporting conventions for cost per successful task

| Cost item | Scope | Allocation method | Notes |
| --- | --- | --- | --- |
| Model calls | All attempts and retries | Actual usage per run | Record input, output, and cached pricing |
| Tools and retrieval | All requests | Per call or service billing | Failed external calls may still be charged |
| Compute resources | Full measurement window | Allocated by instance time | Includes idle headroom and scale-out delay |
| Storage and network | Trajectories, state, and transport | Per window or actual usage | Long trajectories increase downstream cost |
| Human processing | Approval and error correction separated | Estimated by role time | Normal approval is not mixed with rework |
| Per successful task | Sum of the costs above | Divided by verified successful tasks | Failures and timeouts must not be removed from the numerator |

### 27.5.2 Serial execution, bounded concurrency, and unbounded fan-out

Concurrency control for multi-tool agents spans three distinct patterns. Serial execution issues one external call at a time, keeping resource usage steady and traces linear while avoiding intra-task contention, yet accumulating high end-to-end latency when workflows query several suppliers or verify inventory and budget jointly.

Bounded concurrency permits a capped number of independent branches in parallel, such as at most two quote calls concurrently, shortening the critical path while leaving headroom in shared connection pools. Unbounded fan-out fires every eligible call at once, looking fastest in idle tests yet saturating connection pools, amplifying fan-out tail latency as in Section 27.1.5, and triggering 429 throttling under peak traffic.

Consider a long procurement task querying 4 supplier quotes where each uncontended call takes 0.75 s. Serial execution requires $4 \times 0.75 = 3.00\text{ s}$ while holding at most 1 connection per task; bounded concurrency capped at 2 executes two waves totaling $2 \times 0.75 = 1.50\text{ s}$, halving quote-stage time while capping per-task pool demand at 2 connections; unbounded fan-out finishes in 0.75 s in isolation, yet 3 simultaneous long tasks request $3 \times 4 = 12$ connections against an 8-connection global pool, leaving 4 calls waiting 0.75 s and stretching the stage to 1.50 s while amplifying queue contention under sustained load.

Reliable concurrency control layers caps across five boundaries: fan-out per task, concurrent tasks per user, tool connections per instance, global external request rate across the service, and provider account quotas. Throttling inside individual workers alone lets horizontal scale-out breach global downstream ceilings through replica multiplication.

Compare concurrency designs under one frozen mixed workload, task pool, and Chapter 26 quality gate, reporting P50, P95, successful throughput, timeout rate, cost per successful task, and downstream connection utilization together. The sound engineering choice typically sits where further fan-out yields minimal P95 reduction before queueing and throttling escalate.

### 27.5.3 Queue capacity and task deadlines

Before sizing multi-node clusters, a single-slot example clarifies how burstiness breaks deadlines at identical average utilization. Suppose one execution slot finishes 1 equal task per second starting from an empty queue. Five tasks arriving evenly every 2 seconds over 10 seconds encounter zero wait. When the same five tasks arrive together at $t = 0$ and all execute without being dropped, the first starts immediately while tasks two through five wait 1, 2, 3, and 4 seconds respectively. Both streams share a 10-second mean arrival rate of 0.5 tasks per second and 50% average utilization, yet under a 2-second waiting-time target the fourth and fifth burst tasks miss that target. Equal mean utilization admits different timely volumes depending on arrival clustering.

Within a fixed queue boundary, net queue change equals actual enqueues minus total departures. Departures count both tasks dispatched to execution and tasks canceled or expired while waiting. Below the queue cap, sustained net inflow grows backlog continuously. Even when a full queue begins rejecting arrivals and holds queue depth numerically steady, reviewers must still inspect successful throughput, rejection rates, and quality gates instead of mistaking rejection clipping for healthy steady state.

For a statistically stable queue, multiplying long-run total departure rate by mean queue wait time estimates average queue size, provided canceled and expired entries are counted consistently in both terms. Set queue caps from allowed waiting deadlines, scheduling policy, and burst test curves: attach an absolute deadline to every task on enqueue so the scheduler rejects or degrades tasks early whenever predicted start time already misses that deadline.

Priority queues separate interactive procurement lookups, background reconciliations, and high-impact recovery workflows, but sustained high-priority inflows can starve low-priority tasks over long periods. Pair priority tiers with weighted fair scheduling or wait-age promotion, reporting wait percentiles and completion rates by priority slice rather than only in aggregate.

### 27.5.4 Scale-out gain and shared bottlenecks

Scale-out gain measures the incremental successful throughput delivered per added compute replica, worker, or quota unit, evaluated alongside P95 latency, error rate, and cost per successful task. Warehouse-scale services must be analyzed across servers, interconnects, and shared downstream dependencies as one coupled system [1](#ref-27-1).

A constructed multi-replica profile illustrates how shared bottlenecks erode scaling efficiency. Suppose one application replica sustains 45 qualified successful tasks per minute within P95 and quality gates. Scaling to 2 replicas lifts successful throughput to 84 tasks per minute, a scaling efficiency of $84 / 90 = 93.3\%$ against the ideal 90.

Doubling again to 4 replicas pushes the shared quote connection pool close to saturation: successful throughput reaches only 112 tasks per minute, cutting per-replica output from 45 down to 28 tasks per minute and dropping scaling efficiency to $112 / 180 = 62.2\%$ while tool wait doubles. That pattern locates the binding limit outside stateless compute, inside shared model quotas, quote pools, database locks, or global rate limiters; confirm the binding constraint via Table 27.2 before provisioning more instances.

Horizontal scale-out also multiplies local per-replica resources. Beyond the connection-pool amplification analyzed in Section 27.4.3, fresh replicas trigger cold-cache misses that hammer retrieval indexes and databases while raising instantaneous concurrency against model gateways. Capacity models list per-replica and cluster-wide shared resources separately, computing ceilings for each before taking the minimum via Eq. (27.2). Formal scaling acceptance should cover at least one, two, and multiple replicas to plot scaling efficiency and pinpoint diminishing returns.

Autoscaling triggers need to match the actual bottleneck. For agent services constrained by external token quotas or quote concurrency, default CPU-based rules react poorly: queues can saturate below 25% host CPU, or adding replicas during external throttling worsens 429 errors. Queue wait time, in-flight task count, token consumption rate, and tool throttling rate provide sharper triggers for scaling or shedding load, and trigger thresholds account for scale-out activation time (MET-068) and cold-start warm-up.

### 27.5.5 Measured scope and extrapolation assumptions

Capacity conclusions apply only to the tested configuration snapshot, task mix, arrival pattern, and dependency environment. A staircase run tested up to 100 tasks per minute cannot substantiate a claim of 1,000 tasks per minute. Although the NIST cloud computing definition highlights on-demand self-service, resource pooling, and measured service as core properties, elastic infrastructure does not erase shared quotas, lock contention, or queueing nonlinearity [10](#ref-27-10).

Linear extrapolation relies on three demanding assumptions: constant per-task resource demand, negligible cross-replica contention, and proportional expansion of all external quotas. In practice, queueing delay accelerates nonlinearly near saturation as Eq. (27.5) shows, while slight shifts toward long tasks, cache-hit drops, or retry waves break proportionality. Time-horizon extrapolation carries parallel blind spots: a clean 10-minute test does not rule out slow memory leaks, growing trajectory tables, daily vendor quota exhaustion, or accumulating approval queues over an 8-hour workday, so pre-launch validation must pair staircase sweeps with sustained soak tests. Planning models may extrapolate provisionally, provided every assumption is logged in the capacity sheet and verified at target load prior to major traffic ramps.

Capacity tables should report four figures separately: measured effective capacity ceiling, recommended operating limit after headroom, current planned peak, and unverified long-term targets. The recommended operating limit derives jointly from quality gates, P95 budgets, error caps, and safety margins rather than the highest load at which the service barely stayed alive.

### 27.5.6 Capacity models turn demand into resource plans

A capacity model translates business traffic forecasts into concrete provisioning and configuration plans that teams can procure and deploy. Its inputs cover normal and peak arrival rates, burst multipliers, short-medium-long task proportions, per-class resource service demands, Chapter 26 quality gates, end-to-end and stage latency budgets, external provider quotas, organic growth forecasts, and failure margins. Its outputs specify application instance counts, worker counts, layered concurrency caps, queue limits, connection-pool settings, model and tool quota reservations, cost-per-successful-task budgets, and autoscaling trigger thresholds.

Modeling proceeds iteratively across three steps: measuring single-task demand at low load, calibrating resource contention under mixed stepped load, and verifying congestion recovery under bursts. Gunther organizes capacity planning as a continuous cycle of measurement, modeling, and validation [4](#ref-27-4), while Menascé et al. provide analytical methods for modeling software contention across locks, thread pools, and shared connections [9](#ref-27-9). Every discrepancy between model prediction and load-test observation feeds back to update model parameters. Table 27.4 maps core planning inputs to the provisioning outputs verified against load experiments.

<a id="tab-27-4"></a>

**Table 27.4** Core inputs and outputs of capacity planning

| Category | Core fields | Source |
| --- | --- | --- |
| Business load | Normal, peak, burst multiplier, growth rate | Business plan, production logs |
| Task mix | Short, medium, and long proportions; tool distribution; risk slices | Chapter 26 task set, trajectories |
| Service demand | Model, tool, retrieval, and state service time | Low-load profiling |
| Quality constraints | Success rate, approval, state consistency | Chapter 26 metric dictionary |
| Performance targets | Time to first meaningful response, P95 end-to-end task latency, timeout, throughput | Performance budget |
| External constraints | Model tokens, tool rate, connection limits | Provider and platform configuration |
| Resource outputs | Instances, workers, concurrency, queues, connections | Capacity model |
| Economic outputs | Cost per successful task, peak cost, margin cost | Billing and load experiments |

### 27.5.7 An estimation example for a constrained tool scenario

The procurement agent scenario provides a complete planning calculation and clarifies how planned ceilings differ from measured throughput. Suppose expected weekday peak arrival rate is 120 tasks per minute, with short, medium, and long task shares fixed at 50%, 35%, and 15%, averaging 1, 2, and 4 quote-tool calls respectively. At 0.75 s average connection occupancy per call, weighted average calls per task equal $0.50 \times 1 + 0.35 \times 2 + 0.15 \times 4 = 1.8$, giving an average connection service demand of $D_{\text{tool}} = 1.8 \times 0.75 = 1.35$ connection-seconds.

With a global cap of $C_{\text{tool}} = 8$ concurrent quote connections, Eq. (27.2) yields an ideal connection-pool ceiling of $8 / 1.35 \approx 5.93$ tasks per second, or roughly 356 tasks per minute, assuming no tails, retries, or competing limits. Although 356 tasks per minute sits well above the 120 tasks per minute peak, it does not guarantee sufficient capacity. External quote endpoints often enforce requests-per-minute caps, long tasks making 4 parallel calls can occupy half the pool in a burst, and the ideal ceiling omits both queueing wait and model execution stages.

Contrasting this planning estimate against load-test traces directly guides scaling actions. If mixed load keeps all 8 connections saturated with waits piling up ahead of pool acquisition, adding application replicas amplifies contention as shown in Section 27.4.3 without lifting effective throughput. Conversely, if connections show spare headroom while local workers stay busy and scheduling queues lengthen, hold tool quotas constant, add one application replica, and verify that both qualified successful throughput and tail latency improve together.

A hypothetical mixed-load threshold pair illustrates headroom calculation. Suppose mixed load under frozen weights and Chapter 26 quality gates passes all quality, latency, and queue-stability criteria at 160 tasks per minute, while stepping up to 180 tasks per minute pushes tool P95 past budget and triggers 429 responses. That makes 160 tasks per minute the highest verified passing arrival level in this scenario, distinct from the recommended operating limit after subtracting safety headroom; it leaves 40 tasks per minute above the 120 tasks per minute peak, a $(160 - 120) / 160 = 25.0\%$ margin relative to that passing ceiling. Each load level must still report measured successful throughput passing quality gates separately as defined in Section 27.2.4.

If business forecasts push peak demand to 170 tasks per minute in six months, exceeding the 160 tasks per minute tested boundary, capacity planning compares four concrete options: requesting higher quote-tool quotas, adding bounded-freshness caching for read-only lookups, shifting background reconciliations off peak windows, or integrating a second quote provider. Each option requires re-testing result consistency, cost per successful task, and failover semantics.

### 27.5.8 Failure margin and growth margin should be kept separate

Growth margin and failure margin address distinct hazards and cannot collapse into one generic headroom percentage. Growth margin absorbs gradual organic traffic increases and seasonal swings over coming months, whereas failure margin keeps critical paths within service targets when an instance crashes, an availability zone drops, or an external service degrades. Leaving 20% idle capacity may cover six months of steady growth, yet in a two-zone deployment losing one zone removes 50% of compute immediately, overwhelming a 20% buffer.

Multi-zone failover math makes failure-margin sizing concrete. To keep serving a 120 tasks-per-minute peak after losing one availability zone, a two-zone deployment provisions 120 tasks per minute of effective capacity per zone, totaling 240 tasks per minute (100% failover overhead). Spreading the same workload across three active zones requires any two surviving zones to cover 120 tasks per minute, lowering per-zone capacity to 60 tasks per minute and total provisioned capacity to 180 tasks per minute (50% failover overhead), provided shared model endpoints and quote quotas remain reachable from the surviving zones.

Capacity models should enumerate available resources and permitted task classes separately for normal, peak, and degraded states. Under degradation, backpressure and priority controls can defer background batch jobs, narrow long-task fan-out, or route high-value procurement writes into human review queues, while preserving authorization checks, approval gates, and state consistency standards intact.

Failure margins also account for correlated dependencies. Multiple stateless replicas sharing one model provider and account quota cannot resist provider throttling or regional outages; tool adapters across two zones sharing one primary database do not achieve full fault isolation. Capacity planning and Chapter 28's fault-domain analysis therefore share one resource dependency graph to expose single shared failure points.

## 27.6 Performance budgets and reusable assets

### 27.6.1 Allocating performance budgets along the critical path

Performance engineering allocates response-time goals into verifiable stage budgets during architecture design rather than patching after failed load tests [12](#ref-27-12). This chapter distributes the end-to-end budget across eight stages: ingress, scheduling, model inference, retrieval, tool execution, verification, state persistence, and front-end rendering. A budget sets monitorable limits for P50, P95, timeouts, and errors across each stage rather than demanding identical duration on every single call.

Consider a 25.0 s critical-path budget for the procurement assistant along its primary serial chain: 2.0 s for ingress and scheduling queues, 9.0 s for planning and synthesis model calls, 2.5 s for catalog and policy retrieval, 8.0 s for quote-tool calls, 2.5 s for permission checks and draft persistence, and 1.0 s for transport and rendering, summing to 25.0 s. Stage P95 quantiles do not add linearly: under low load, independent stage tails rarely peak simultaneously, whereas under shared-pool overload correlated queues peak together. Stage budgets therefore drive routine alerting and ownership, while end-to-end P95 compliance must be verified jointly on full mixed-load traces.

First-response budgets and end-to-end budgets should be defined and alerted separately. A multi-step procurement agent may take 15 to 25 s to finish quote comparisons and checks, yet its UI can return meaningful progress within 2 s, provided progress events tie to actual state transitions rather than synthetic progress bars hiding a stall. Unattended background jobs instead focus budgets on completion deadlines, successful throughput, and queue wait limits.

Budgets also stratify by short, medium, and long task classes. Applying a 5 s short-query budget to multi-tool workflows generates constant noise, while applying a 30 s long-task budget to single lookups conceals queueing regressions on simple queries. When an overall service-level objective is needed, combine slice latency distributions by traffic weights to recompute overall percentiles, or weight per-slice deadline attainment, rather than take a weighted average of slice P95 values.

### 27.6.2 Three dedicated assets

Turning one-off profiling runs into repeatable capacity baselines depends on three versioned assets accessible via [companion resources](../asset_contract.md).

`capacity_model.md` records task-mix weights, per-call connection occupancy, mean service demand, ideal ceiling derivations, and margin calculations for the quote-tool scenario, tagging which inputs are illustrative assumptions and which require replacement by live measurements.

`load_profile.yaml` codifies the open arrival model, seven load ratios, short-medium-long task weights, per-level durations, warm-up and cool-down lengths, layered concurrency caps, burst pulse definitions, and random seeds. Both load generators and reporting scripts read this single configuration to prevent input drift.

`profiling_report.md` registers the local example entry point alongside collection conventions for full procurement load tests. After formal execution, the report links configuration snapshots, timing waterfalls, joint load curves, controlled bottleneck verification results, Chapter 26 quality outcomes, cost per successful task, and capacity bounds.

The local open-loop load runner in [companion resources](../asset_contract.md) logs scheduled dispatch, server receipt, service start, and completion timestamps separately, enforcing distinct window boundaries for two core metrics. Suppose a task enters the queue near the end of warm-up and succeeds inside the main measurement window: it enters the window's successful-throughput numerator yet stays outside the latency cohort defined by arrivals inside that window.

Conversely, tasks arriving near the end of the measurement window must be tracked to completion even during cool-down so the longest-queued tail samples are not dropped. The local harness simulates quote calls with timed sleeps and supports proportional time-scale compression across interarrival intervals, simulated waits, and window durations to reproduce queue buildup and pool contention quickly on one machine. Because operating-system timer granularity and local event-loop scheduling overhead do not scale down proportionally, compressed local runs serve to validate queueing mechanics and cohort window accounting, whereas formal capacity sign-off still requires unscaled measurements against real staging dependencies.

### 27.6.3 Performance reports use a unified structure

A capacity claim can be audited only when task composition, quality gates, and runtime configuration appear alongside performance numbers. Table 27.5 unifies these preconditions, timing waterfalls, bottleneck checks, and cost accounting into one eight-section report schema.

<a id="tab-27-5"></a>

**Table 27.5** Suggested structure of a profiling report

| Section | Main content | Key evidence |
| --- | --- | --- |
| Objective and scope | Decision question, target, tasks, quality thresholds | Protocol and Chapter 26 benchmark card |
| Environment configuration | Versions, instances, concurrency, queues, connections, quotas | Configuration snapshot |
| Load design | Levels, durations, arrival model, task mix | `load_profile.yaml` |
| Time breakdown | Time to first meaningful response, end-to-end task latency, service time, and waiting time | Correlated events, waterfall chart |
| Load results | Throughput, percentiles, errors, queues, utilization | Raw time series |
| Bottleneck analysis | Candidate bottlenecks, verification experiments, conclusions | Stage metrics, trajectories |
| Cost and capacity | Cost per successful task, ceiling, margin, extrapolation | Billing, capacity model |
| Improvements and retesting | Measures, expected impact, retest conditions | Owners and acceptance metrics |

Every curve and percentile in the report should rebuild deterministically from archived raw time series without manual editing. Tests executed against simulated fixtures and tests calling live external providers must be labeled separately so measurements from local timed-wait stubs are not mistaken for production vendor throughput commitments.

Live production monitoring and offline capacity analysis can share raw observation records and metric definitions while preserving aggregation temporality. In the OpenTelemetry metrics data model, delta aggregation and cumulative aggregation carry incompatible time semantics and cannot be added directly [7](#ref-27-7), so exported telemetry records retain both temporality labels and exact window start and end timestamps to keep offline recomputations consistent with live dashboards.

### 27.6.4 From performance budgets to operational governance

A load-calibrated capacity model feeds five operational parameters directly into Chapter 30's production monitoring and governance framework: recommended operating limits, autoscaling trigger thresholds, queue backpressure and fast-rejection boundaries, alert thresholds for external model and tool quotas, and cost-per-successful-task budgets. After launch, observed production arrival rates, short-medium-long task shares, and stage service demands should flow back into the capacity model weekly or monthly so provisioning plans evolve with actual business traffic rather than freeze at pre-launch assumptions.

Timeouts, retry storms, sluggish cancellation release, and unknown external write outcomes uncovered during load stress testing hand off directly to Chapter 28's reliability and failure engineering workflows. Performance and reliability couple tightly in live production: localized downstream faults generate extra retry load, while overload induces cascading timeouts and state inconsistencies, requiring both evidence streams to be reviewed together at release gates.

Model version upgrades, substantial system prompt revisions, newly added tools, connection-pool reconfigurations, or shifts in business task mix can all invalidate prior capacity limits. Engineering teams should maintain a change-impact matrix specifying which edits require only low-load single-task microbenchmarks, which edits require targeted single-tool stress tests, and which changes require rerunning the full seven-level staircase and burst capacity suite.

During peak retesting, replaying production access logs with their original interarrival intervals alongside an evenly spaced stream carrying the exact same minute total isolates burst effects cleanly. If both streams share identical per-minute request counts and average resource utilization yet only the original arrival stream develops long tails and timeouts, investigation should immediately turn to second-level queue depth, transient connection-pool occupancy, and downstream rate-limit replenishment windows, because minute-level averages cannot reconstruct that fine-grained congestion timeline.

## Chapter summary

End-to-end agent performance emerges from model inference, retrieval, tool execution, scheduling queues, network transport, and client rendering, shaped by the feedback differences between open and closed arrival models. Because mean latency and ideal resource ceilings conceal burst backlogs and fan-out tails, reporting must combine P50, P95, P99, timeout rates, and separate terminal-state and successful-completion latency slices while separating service time, waiting time, and human turnaround along the critical path.

Reproducible capacity validation pairs open arrival generators, seven-level staircase sweeps, mixed short-medium-long workloads, and step, burst, mixed, and cold-start tests while enforcing Chapter 26 quality gates across distinct warm-up, steady, and cool-down windows. Confirming bottlenecks across models, tools, queues, connection pools, external quotas, or load generators requires joint curves and single-factor controlled tests rather than raw correlation.

Accounting for failures and retries inside cost per successful task, distinguishing analytical demand ceilings from measured effective capacity and separating growth from failure margins, and maintaining versioned capacity models, load profiles, and profiling reports connect offline load testing directly to production governance and reliability engineering.

## References

<a id="ref-27-1"></a>

[1] Barroso L A, Clidaras J, Hölzle U (2013) The Datacenter as a Computer: An Introduction to the Design of Warehouse-Scale Machines, 2nd edn. Morgan & Claypool. <https://doi.org/10.1007/978-3-031-01741-4>.

<a id="ref-27-2"></a>

[2] Dean J, Barroso L A (2013) The Tail at Scale. Communications of the ACM 56(2):74–80. <https://doi.org/10.1145/2408776.2408794>.

<a id="ref-27-3"></a>

[3] Gregg B (n.d.) [Performance Analysis Methodology](https://www.brendangregg.com/methodology.html). Scientific Method.

<a id="ref-27-4"></a>

[4] Gunther N J (2007) Guerrilla Capacity Planning: A Tactical Approach to Planning for Highly Scalable Applications and Services. Springer. <https://doi.org/10.1007/978-3-540-31010-5>.

<a id="ref-27-5"></a>

[5] Jain R (1991) The Art of Computer Systems Performance Analysis. Wiley. [Publisher description and table of contents](https://www.wiley.com/en-us/The+Art+of+Computer+Systems+Performance+Analysis%3A+Techniques+for+Experimental+Design%2C+Measurement%2C+Simulation%2C+and+Modeling-p-9780471503361).

<a id="ref-27-6"></a>

[6] Python Software Foundation (n.d.) [Time access and conversions](https://docs.python.org/3.11/library/time.html#time.monotonic). Python 3.11 documentation.

<a id="ref-27-7"></a>

[7] OpenTelemetry (n.d.) [Metrics Data Model](https://opentelemetry.io/docs/specs/otel/metrics/data-model/). Sums and aggregation temporality.

<a id="ref-27-8"></a>

[8] Little J D C (1961) A Proof for the Queuing Formula L = λW. Operations Research 9(3):383–387. <https://doi.org/10.1287/opre.9.3.383>.

<a id="ref-27-9"></a>

[9] Menasce D A, Almeida V A F, Dowdy L W (2004) Performance by Design: Computer Capacity Planning by Example. Prentice Hall. [Publisher’s catalog](https://www.informit.com/store/performance-by-design-computer-capacity-planning-by-9780130906731)

<a id="ref-27-10"></a>

[10] NIST (2011) The NIST Definition of Cloud Computing. Special Publication 800-145. <https://doi.org/10.6028/NIST.SP.800-145>.

<a id="ref-27-11"></a>

[11] Schroeder B, Wierman A, Harchol-Balter M (2006) Open Versus Closed: A Cautionary Tale. In: Proceedings of the 3rd USENIX Symposium on Networked Systems Design and Implementation, pp 239–252. <https://www.usenix.org/conference/nsdi-06/open-versus-closed-cautionary-tale>.

<a id="ref-27-12"></a>

[12] Smith C U, Williams L G (2001) Performance Solutions: A Practical Guide to Creating Responsive, Scalable Software. Addison-Wesley. [Publisher’s catalog](https://www.informit.com/store/performance-solutions-a-practical-guide-to-creating-9780201722291)

<a id="ref-27-13"></a>

[13] Kingman J F C (1961) The single server queue in heavy traffic. Proceedings of the Cambridge Philosophical Society 57(4):902–904. <https://doi.org/10.1017/S0305004100036094>.
