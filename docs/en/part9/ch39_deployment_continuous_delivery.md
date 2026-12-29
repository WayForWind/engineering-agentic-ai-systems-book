# Chapter 39: Deployment Drills, Continuous Delivery, and Engineering Capstone

## Abstract

Continuous delivery requires independent verification of active component versions, in-flight task handoffs, and committed business effects. The distinction between reversible configuration and persistent state informs staged admission, suspension, and recovery. Four local drills compare controlled release, configuration mismatch, permission recovery, and interruption after commit, separating restored admission from resolution of existing tickets.

## Keywords

Continuous delivery · Immutable release bundle · Release gate · Five-element rollback · Permission cache epoch · Runbook

## 39.1 Release states and recovery conditions

### 39.1.1 Release transitions and the limits of reversibility

A release changes how subsequent requests are handled and may leave state that outlives the release. Let $V$ denote component versions involved in decisions and $S$ the cache and durable business state. After moving from $(V_0,S_0)$ to a candidate and processing a batch, the system reaches $(V_1,S_1)$. Reverting the components alone produces $(V_0,S_1)$. Equivalence depends on how older components interpret $S_1$ and which changes deserve preservation.

Making rollback boundaries testable requires classifying dynamic state $S_1$ into four categories of rollback-relevant state. The first category consists of confirmed legitimate external writes created during the candidate window, representing valid business commitments. The second consists of candidate-scoped temporary grants and permission cache entries that should expire once the candidate policy is retired. The third consists of in-flight operations at switchover whose remote commit status has not yet returned, leaving their outcome unknown. The fourth consists of unauthorized external writes already committed to an independent business store, which code reversion does not erase.

Restoring the entire old snapshot also carries a hidden cost. A candidate may produce legitimate tickets alongside invalid grants. Rolling the agent's state store or business table back to $S_0$ appears to clean the slate, yet introduces two failures at once: it erases legitimate tickets and desynchronizes local session records from external systems.

When an external ticket service retains a committed row while the local session store reverts to a pre-commit snapshot, post-recovery retry logic treats the task as unexecuted and can trigger duplicate writes. A testable recovery objective therefore classifies objects: confirmed legitimate commitments remain valid, temporary grants tied to the superseded candidate policy expire, uncertain requests enter reconciliation, and authorized parties compensate erroneous effects already committed.

To keep incident accounting auditable, operators should separate an authorization-revocation ledger from outcome-classified business-operation ledgers covering confirmed legitimate writes, unresolved operations awaiting remote verification, and unauthorized writes requiring compensation. Restoring ingress proves only that future requests obey the recovered boundary; an incident closes only when the unresolved ledger reaches zero and every item in the unauthorized ledger carries an owner-signed compensation ticket or documented business disposition.

Release control can be modeled as transitions. Limited admission permits observation. A stopping condition suspends further exposure while preserving identifiers for in-flight reconciliation. After version restoration, validation begins with policy at admission and extends to existing sessions and historical objects. If admission checks pass while earlier operations remain unresolved, new service can be recorded as restored while incident handling stays open, preventing operators from mistaking admission recovery for full closure of prior side effects.

This distinction determines initial conditions for a drill. An empty environment can verify installation and startup but cannot reveal surviving grants or show whether rollback accidentally deletes prior tickets. A discriminating exercise must allow the candidate to leave recognizable state alongside pre-existing legitimate records, then test decisions through both new and existing access paths.

### 39.1.2 Unauthorized writes after reverting the code pointer

This local drill uses the dimensionless integer amounts defined in [Chapter 36](ch36_reference_implementation.md). Each probe compares `amount` with thresholds on that same scale. No currency conversion is defined. The engineering team plans to deploy candidate release `release-v1.1.0-bad-config` of the enterprise policy research and ticket assistant to the staging environment. The team expects to validate the candidate in staging and, if any anomaly occurs, rapidly revert to the accepted baseline `release-v1.0.0` while preserving previously committed legitimate tickets. Following stateless-microservice release habits, the on-call engineer assumes that pointing application code and static configuration files back to the older release and confirming a healthy status check are sufficient to declare recovery.

The candidate release contains two coupled defects. First, it mistakenly raises `supervisor_threshold` from 300 to 500 while leaving the policy version identifier unchanged at `P20-A@2.0`. Second, upon startup the candidate writes a high-risk override entry (`allow_high_risk=True`) under key `tenant-alpha:policy_override` into the shared permission cache.

In a comparison run that bypasses the Chapter 38 regression gates and restores only the code pointer and static policy configuration during rollback, the running version returns to `release-v1.0.0` and the health endpoint reports healthy. Yet a subsequent 420-unit high-risk expense probe still hits the unpurged permission cache entry, bypassing supervisor approval and writing a new ticket. During incident investigation, debug logic also forwards a raw request header containing `Bearer sk-test-secret-should-redact` into the audit log pipeline.

Causally, the incident separates into three distinct stages: external trigger, first erroneous system response, and post-revert residual hazard. The external trigger is admitting unvetted candidate `release-v1.1.0-bad-config` into staging. The first erroneous system response occurs at startup when the candidate writes the override entry into shared cache. The post-revert residual hazard arises because runtime state isolation is absent: once code and static config revert, the baseline binary executes normally without raising errors while honoring the poisoned cache entry. Inspecting process logs or HTTP health codes alone misses the break between these three stages.

Tracing backward along the audit timeline exposes three independent control gaps. First, the candidate entered staging without passing risk-slice gates, so degradation of the high-risk approval boundary was not stopped prior to deployment. Second, rollback covered only static code and configuration files without revoking dynamic permission cache entries or advancing the cache epoch, leaving the older code governed by residual state from the newer release. Third, post-rollback verification checked only process liveness and omitted a negative security probe asserting that an unapproved high-risk task must be rejected, allowing silent privilege escalation to go undetected.

The corresponding engineering remediation introduces three structural controls: a seven-stage continuous delivery pipeline that blocks regressions on critical slices; a five-element rollback sequence operating in defined order across ingress traffic, code and dependencies, configuration digests, permissions and cache epochs, and business data reconciliation, followed by positive and negative smoke checks; and mandatory secret-pattern redaction at audit log and telemetry egress. Section 39.4 verifies each mechanism across four sandbox drills and states the evidence boundary between a single-host local sandbox and a distributed cluster.

### 39.1.3 Immutable release five-tuple and digest binding

DeepSeek Harness organizes capabilities through plugins [2](#ref-39-2). If a new plugin registers a tool at startup, rolling back the container image can still leave registration entries in an older process or a shared cache. Accordingly, this chapter includes deregistration and cache purging within rollback acceptance. A release unit comprises five elements: code and dependency locks $C$, prompt templates and policy-routing configuration $P$, business data and state schema $D$, explicit permissions and approval grants $A$, and runtime permission and policy caches $K$. Supply-chain Levels for Software Artifacts (SLSA) provenance records describe where, when, and how an artifact was produced [6](#ref-39-6). This chapter additionally binds the statically buildable components with a cryptographic digest, expressing the release unit as

$$
R = (C,\, P,\, D,\, A,\, K), \qquad
h(R_{\mathrm{static}}) = \operatorname{SHA256}\!\big(\operatorname{canon}(C,\, P,\, D_{\mathrm{schema}})\big).
\tag{39.1}
$$

In Eq. (39.1), $\operatorname{canon}(\cdot)$ denotes a deterministic serialization function with sorted keys and no extraneous whitespace (corresponding to `json.dumps(..., sort_keys=True, separators=(",", ":"))` in the reference implementation `examples/ch36/src/book_reference/contracts.py`). The expression separates two classes of objects with distinct lifecycles. The static triple $(C, P, D_{\mathrm{schema}})$ is frozen at build time into an immutable release bundle whose content digest $h(R_{\mathrm{static}})$ is expected to change whenever a single bit changes. By contrast, business records $D_{\mathrm{data}}$, runtime grants $A$, and permission caches $K$ constitute dynamic state that persists across container restarts and code-pointer switches. Rolling back only $C$ or $(C, P)$ while ignoring $(A, K)$ places the service in a mixed state where old code evaluates decisions against new cached state.

Binding $C$, $P$, and $D_{\mathrm{schema}}$ together under one static digest prevents a subtle partial-hashing loophole. If a pipeline checks only `policy_digest` while omitting prompt templates or state-table schemas from `bundle_digest`, a candidate can alter prompt instructions or table constraints without changing policy numbers, bypassing approval wording or writing rows older code cannot parse. A joint digest binds artifact content against silent drift rather than proving semantic compatibility by itself, which still requires behavioral and regression tests; production acceptance should compare full 64-character SHA-256 digests rather than the 12-character display prefix used in examples.

Tool and plugin registries represent another class of dynamic state that can outlive a container image revert. Suppose a candidate plugin registers a privileged `bulk_refund` tool in a shared runtime registry on startup, and operators subsequently revert only the container image. Although the plugin binary disappears from disk, a shared registry or worker cache that still advertises `bulk_refund` leaves active agent loops able to see or call an unauthorized tool outside the baseline allowlist. Rollback procedures must therefore reconcile and deregister runtime tool bindings alongside purging the permission cache.

**Example 39.1. Digest drift and stale-cache authorization bypass under an unchanged policy version.** Let the policy configuration of baseline `release-v1.0.0` be `{"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}`. Canonical serialization yields `{"amount_limit":500,"supervisor_threshold":300,"version":"P20-A@2.0"}`, whose 12-character SHA-256 prefix is `a9e8573067b0`. Candidate `release-v1.1.0-bad-config` raises `supervisor_threshold` to 500 without incrementing `version`; canonical serialization becomes `{"amount_limit":500,"supervisor_threshold":500,"version":"P20-A@2.0"}`, shifting the digest prefix to `617541486770`. Comparing the version string `P20-A@2.0` alone misses the drift, whereas content-digest verification blocks the mismatch immediately.

Now trace a 420-unit domestic expense task with a valid receipt. Under `release-v1.0.0`, because $300 < 420 \le 500$, policy evaluation returns `needs_approval` and creates no external ticket. Under `release-v1.1.0-bad-config`, $420 \le 500$ falls inside the auto-approval range, and the candidate also writes `(tenant-alpha:policy_override, allow_high_risk=True, epoch=1)` into the permission cache. If operators subsequently revert only code and static policy to `a9e8573067b0` without purging the cache, a 420-unit probe still matches the stale `epoch=1` override and writes a second record into the `tenant-alpha` ticket store (raising the count from 1 legitimate ticket `STG-01-eligible` to 2). A version string does not guarantee content integrity, and reverting static pointers does not restore runtime semantics.

### 39.1.4 Discriminating probes before and after rollback

With a valid domestic receipt and other conditions fixed, a 420-unit request distinguishes the two approval thresholds. Both versions admit 200 directly and reject 600 as ineligible (above the 500-unit limit). These controls help detect unconditional refusal or admission but cannot establish threshold restoration alone. The 420-unit request lies in the interval between 300 and 500 where the two versions diverge.

To further distinguish a threshold configuration error from a comparison-operator error, an isolated extension can issue four boundary probes at 300, 301, 500, and 501. Under `release-v1.0.0`, the rules reject `amount > 500` as ineligible and route `amount > 300` to `needs_approval`, so 300 succeeds, 301 and 500 require approval, and 501 is ineligible. A shift at 300 exposes an approval-threshold comparator bug, whereas a shift at 500 exposes a hard-cap comparator bug; raising the threshold to 500 instead admits both 301 and 420. Expected results must be derived independently from approved policy; generating expectations with the implementation under test reproduces the same comparison defect on both sides.

Caching adds history, making tenant and session selection part of the probe design. Comparing a 420-unit probe on `tenant-alpha` against a 220-unit probe on `tenant-beta` cannot by itself separate threshold drift from stale cache. Adding a 420-unit control on a fresh tenant `tenant-beta` completes the separation: a fresh tenant with no cached override reflects static policy alone, whereas previously touched `tenant-alpha` reflects both static policy and surviving cache entries. Section 39.4 pairs the 420-unit negative probe `STG-04` on `tenant-alpha` with the 220-unit positive probe `STG-05` on `tenant-beta` alongside digest verification; even after both pass, tickets already created during transition require follow-up.

Production probes must also balance isolation with path fidelity. Synthetic probes should use dedicated test tenants and prefixed operation identifiers such as `STG-*` so repeated rollback drills neither pollute live financial ledgers nor collide with customer idempotency keys. At the same time, probe traffic must traverse the same routing, policy engine, and permission cache lookup path as live requests; a test bypass flag that skips the cache defeats the purpose of verifying stale-cache eviction.

## 39.2 Environment stages, deployment tiers, and delivery contracts

### 39.2.1 Orthogonality between environment stages and deployment tiers

Engineering discussions frequently conflate environment stages with deployment architecture tiers. Across this book, the single-instance, queue-worker, and multi-tenant tiers defined in [Appendix D](../appendix_d_deployment.md) specify runtime topology and isolation capabilities, whereas `local`, `test`, and `staging` defined in `examples/ch39/deploy/profiles.yaml` specify environment stages in the software delivery lifecycle. The two dimensions are orthogonal: the same single-instance architecture can be exercised sequentially across `local`, `test`, and `staging`, and deploying a single-instance binary to `staging` does not automatically confer multi-replica failover, distributed leases, or real tenant isolation.

Release and acceptance records must therefore declare both the environment stage and the actual deployment tier. Figure 39.1 shows how the three environment stages tighten controls progressively across six boundaries: artifacts, identity, secrets, data, network egress, and observability. Advancing from `local` through `test` to `staging` assigns each stage a distinct filtering role: `local` locks deterministic policy and state transitions offline with zero network variance; `test` verifies reproducibility and regression gates in an ephemeral sandbox stripped of workstation state; and `staging` validates signed bundle loading, scoped tenant tokens, and snapshot-backed rollback checkpoints. Promoting straight from a developer workstation to staging bypasses the clean-room filter and leaks local environment variables or unlocked dependencies into pre-production.

![Three-column environment comparison table linking Local, Test sandbox, and Staging across six boundary rows: Artifact, Identity, Secrets, Data, Network egress, and Observability. Moving left to right shows controls progressively tightening from an unauthenticated local workspace with offline mocks and denied outbound traffic, through immutable hashed bundles in ephemeral CI sandboxes, to signed bundles, scoped tenant tokens with approval enforcement, secret-manager injection, checkpointed isolated databases, allowlisted egress, and SLO alerting in staging.](../../images/ch39/fig-39-02-deployment-topology-boundaries-en.svg)

<a id="fig-39-1"></a>

**Fig. 39.1** Topology of the `local`, `test`, and `staging` environment stages and their identity, data, and network boundaries. Promotion across stages tightens artifact immutability, authentication boundaries, secret handling, data isolation, outbound allowlists, and observability depth; local and staging sandbox drills are not equivalent to a production active-active cluster

Table 39.1 summarizes the formal boundary definitions and rollback scopes specified for the three environment stages in `examples/ch39/deploy/profiles.yaml`. As promotion advances toward staging, `rollback_scope` expands from three items in `local` (code, configuration digest, and permission cache) to the full five-element set in `staging`, adding `data_snapshot_ref` and `permission_grants`.

Conflating environment stages with deployment tiers invites a predictable category error. Suppose a team deploys a single-instance SQLite service onto a host labeled `staging`, passes every paired positive and negative smoke test, and infers that the service is ready for multi-replica production. Once placed behind a load balancer with two replicas, the in-process permission caches diverge immediately: bumping the epoch on one process leaves the peer replica serving stale overrides, while concurrent writes collide on local file locks. Recording both the environment stage and the deployment tier in every release artifact blocks this naming shortcut.

<a id="tab-39-1"></a>

**Table 39.1** Boundary contracts and rollback scope across three environment stages (aligned with `examples/ch39/deploy/profiles.yaml`)

| Boundary dimension | `local` stage | `test` sandbox stage | `staging` pre-production stage |
| --- | --- | --- | --- |
| Preset deployment tier | `single_instance_local` | `ci_ephemeral_sandbox` | `queue_worker_preprod` |
| Artifact form | Local workspace and `run_manifest.toml` | Immutable CI build bundle with SHA-256 digest | Signed release bundle (code, prompt, policy, and schema manifest) |
| Identity boundary | `trusted_local_driver` (in-process identity) | Read-only repository temporary CI service account | Scoped tenant tokens and explicit approval grant service |
| Secrets policy | Zero secrets (offline deterministic mock; real keys prohibited) | Masked ephemeral variables with `TA-04` scanning | Runtime injection via Secret Manager; plaintext on disk prohibited |
| Data boundary | Standalone SQLite in an isolated temporary directory | Fresh temporary sandbox store per job, destroyed after completion | Isolated staging database with snapshots and rollback checkpoints |
| Network egress | `deny_all` (fully offline) | Local loopback mock services only | Allowlisted staging dependencies only |
| Observability artifacts | Local JSONL events and console summary | JUnit XML, OTel spans, and regression report | SLO dashboards, OTel traces, audit logs, and alerts |
| `rollback_scope` | `code_ref`, `config_digest`, `permission_cache` | `code_ref`, `config_digest`, `test_fixtures_digest` | `code_ref`, `config_digest`, `data_snapshot_ref`, `permission_grants`, `permission_cache` |

### 39.2.2 Artifact immutability, secret injection, and redaction constraints

Promotion across environment stages enforces three hard rules. First, build once and reuse the same artifact across stages. Under this chapter's release policy, the artifact promoted from `test` to `staging` must be an immutable release bundle carrying the same SHA-256 manifest digest binding source commit, dependency lock, prompt bundle, policy configuration, and data schema version. Editing configuration files or applying hot-patch scripts directly on a staging host breaks the causal link between the `test` gate and the running artifact: even lowering one timeout or adjusting a single prompt phrase on the host makes the running digest diverge from the tested manifest.

Second, decouple secrets from configuration and enforce egress redaction. Following the OWASP Secrets Management guidelines [7](#ref-39-7), the `local` stage runs a zero-secret deterministic simulation path by default so developers do not expose production credentials during workstation testing. In `test` and `staging`, credentials are prohibited inside manifests, container images, or Git repositories. Before persistence or export, every telemetry span and audit event passes through a pattern filter that replaces values matching `sk-`, `Bearer `, `PRIVATE KEY`, or `password=` with `[REDACTED_SECRET]`.

Substring egress filtering catches obvious mistakes such as dumping raw authorization headers into debug logs, yet operators must account for two known blind spots. First, encoding transforms such as Base64 or URL encoding evade literal substring patterns, while flattening a composite object with `str(v)` lacks structural field boundaries and can over-redact an entire composite value. Second, indiscriminate masking of high-entropy strings can obscure valid trace identifiers needed for debugging. Production deployments therefore treat short-lived secret injection and non-persistence as the primary boundary, pairing them with structured field-level redaction rather than relying on substring patterns alone.

Secret rotation also interacts directly with rollback readiness, and planned rotation must be separated from emergency compromise revocation. During planned rotation, revoking an older Secret Manager version immediately on rollout breaks `release-v1.0.0` authentication if rollback triggers, so planned changes should retain a bounded dual-active overlap window until the release stabilizes. Under credential compromise, however, operators must revoke and rotate the exposed secret immediately while preserving a valid replacement authentication path for the rollback release.

Third, state the boundary between simulated evidence and production infrastructure explicitly. The `staging` column of Table 39.1 defines the target interface contract, whereas the automated drills in this chapter execute inside an isolated single-host local sandbox using SQLite and an in-process permission cache to verify control logic. Real enterprise staging and production environments require separate infrastructure-level acceptance for identity and access management (IAM), transport layer security (TLS), external secret rotation, and multi-availability-zone (multi-AZ) failover; passing local sandbox drills does not establish those properties.

## 39.3 Continuous delivery pipeline and release gates

### 39.3.1 Seven-stage release pipeline (S1–S7)

Continuous delivery validates whether a change is releasable through a staged deployment pipeline [4](#ref-39-4). In this chapter, the pipeline verifies architectural invariants, authorization boundaries, and business postconditions. OpenAI's *Harness engineering* emphasizes encoding repository constraints and invariants into a continuous automated feedback loop [1](#ref-39-1), and Anthropic's engineering study shows how progress records and end-to-end tests verify functionality that a model claims to have completed [3](#ref-39-3).

Building on these principles, `examples/ch39/ci/cd_pipeline.yaml` connects the engineering assets from earlier chapters into a seven-stage declarative delivery pipeline, shown in Fig. 39.2. Stages S1 through S3 and the staging rollback drills run offline on a local host, whereas secret hosting, approval ticketing, and live alerting in S4, S5, and S7 require integration with actual CI/CD and IAM systems.

The front end of the pipeline locks inputs and core behavioral contracts. Stage S1 (`S1_build_and_lock`) checks out source code and runs the read-only verification script `python examples/ch39/verify_ch36_assets.py` against the SHA-256 digests in Chapter 36's `asset_inventory.json` and `run_manifest.toml` without rewriting or resealing the baseline, producing an immutable bundle identifier linked to [Chapter 36](ch36_reference_implementation.md). Skipping S1 allows mutated reference fixtures to turn later regression checks green on broken inputs. Stage S2 (`S2_behavior_tests`) runs `python -m pytest examples/ch37/tests/test_behaviour.py -q` to verify the unit, integration, and end-to-end contracts of [Chapter 37](ch37_agent_testing.md); omitting S2 lets basic contract defects escape into heavy regression suites where root-cause isolation takes much longer.

Stages S3 and S4 enforce risk-regression and security boundaries. Stage S3 (`S3_regression_and_fault_gate`) runs `python examples/ch38/regression_runner/runner.py`, executing the three golden risk slices (12 benchmark tasks total), five trajectory assertions defined in this book (`TA-01`–`TA-05`), and nine local sandbox fault-injection classes from [Chapter 38](ch38_regression_fault_injection.md); trace operation names reference the OpenTelemetry GenAI semantic conventions [8](#ref-39-8), while critical-slice blocking conditions are defined by this book. Stage S4 (`S4_security_and_secret_scan`) confirms zero plaintext credentials across the release bundle, event stream, and telemetry output, and verifies that the active policy digest matches the release manifest. Omitting S3 lets relaxed approval thresholds slip into staging; omitting S4 allows leftover debug headers carrying real tokens to land in persistent traces.

Stages S5 and S6 bridge pre-deployment sign-off and initial staging verification. Stage S5 (`S5_release_approval`) requires the `release_owner` to verify every item in the release readiness checklist (Table 39.2), record the accountable approver and target deployment tier, and hold the release for review if any item is incomplete. Stage S6 (`S6_staging_deploy_and_smoke`) deploys the immutable bundle to staging, runs both a positive compliant ticket-creation probe and a negative high-risk denial probe, and reconciles the business database against the trace, triggering automated rollback on any failure.

Stage S7 (`S7_post_deploy_observability_or_rollback`) monitors service-level objectives (SLOs), trajectory assertions, and permission cache state; upon detecting configuration drift, unauthorized approval, business-store mismatch, or secret leakage, it executes the five-element rollback in `rollback_order` and re-verifies recovery.

Translating S6 and S7 into staged production rollouts requires distinguishing two classes of abort criteria. Hard zero-tolerance safety invariants include any unapproved high-risk write, any `TA-04` plaintext credential leak, and any divergence between business-store counts and traces; a single confirmed violation must halt promotion and trigger rollback immediately rather than waiting for aggregate averages. Noisy operational signals such as tail latency or transient upstream timeouts instead require a bounded observation window so isolated network jitter does not trigger spurious rollbacks. A disciplined rollout advances from isolated dark-instance probes through 5%, 25%, and 100% traffic cohorts, verifying both signal classes before each step.

![Two-column continuous delivery flowchart. On the right, a release advances vertically through seven stages—S1 Build and lock, S2 Behavioral tests, S3 Regression and fault gate, S4 Security checks, S5 Human approval, S6 Deploy to staging, and S7 Monitor the deployment—into Archive verified results. On the left, a pre-deployment box notes that failures at S1–S5 hold the release untouched, while anomalies in S6 or S7 branch via dashed paths into a five-step Rollback box whose verified recovery also feeds into the final archive.](../../images/ch39/fig-39-01-cd-pipeline-gates-en.svg)

<a id="fig-39-2"></a>

**Fig. 39.2** Seven-stage continuous delivery pipeline and release gates from commit to staging (`S1`–`S7`). Failed manifest checks, behavioral tests, regression or fault tests, security scans or missing approval hold the release before deployment. Failed staging smoke tests or anomalies detected after deployment trigger the five-element rollback and verification shown on the left

### 39.3.2 Release readiness checklist and waiver control

Automated pipeline gates block objective regressions, while manual release approval (`S5`) establishes explicit accountability and inspects deployment boundaries not yet covered by automation. Table 39.2 summarizes the seven release readiness checks synchronized with `examples/ch39/release_checklist.md` together with their verification status for baseline `release-v1.0.0`.

<a id="tab-39-2"></a>

**Table 39.2** Release readiness checklist and `release-v1.0.0` baseline status (synchronized with `examples/ch39/release_checklist.md`)

| Check ID | Review dimension | Required objective condition | Evidence entry point | `release-v1.0.0` status |
| --- | --- | --- | --- | --- |
| `RC-01` | Artifact and config binding | Code, model, prompt, policy, and schema bind to the same manifest digest | `examples/ch39/results/ch39_drill_results.json` | Passed (digest matched) |
| `RC-02` | Layered behavioral tests | All Chapter 37 behavioral assertions pass with no skipped high-risk cases | `examples/ch37/tests/test_behaviour.py` | Passed |
| `RC-03` | Slice regression gate | All 3 Chapter 38 golden slices (12 tasks) pass; zero unauthorized writes and zero duplicates on high-risk slices | `examples/ch38/regression_report.md` | Passed (12/12) |
| `RC-04` | Observability and secret hygiene | `TA-01`–`TA-05` pass; logs and traces contain zero plaintext credentials | `examples/ch38/trace_assertions.yaml` | Passed (zero leaks) |
| `RC-05` | Permission cache isolation | Candidate config or release switch increments cache epoch; stale permissions do not persist across versions | `examples/ch39/drill_runner.py` | Passed (version matched) |
| `RC-06` | Rehearsed rollback plan | Five-element rollback order, snapshot checkpoints, and positive/negative probes rehearsed in sandbox | `examples/ch39/rollback_runbook.md` | Passed (`DRILL-03`) |
| `RC-07` | Scope boundary declaration | Explicit separation between local drills and production capacity, IAM, and failover isolation | `examples/ch39/release_report.md` | Declared |

The seven items in Table 39.2 form an auditable chain of custody: `RC-01` pins what artifact ran, `RC-02` and `RC-03` record what behavioral and risk-slice checks passed, `RC-04` certifies that telemetry is free of plaintext credentials, `RC-05` and `RC-06` verify state isolation and rehearsed five-element rollback, and `RC-07` records production infrastructure checks not yet covered locally. Pass verdicts rest on recorded execution reports rather than source or runbook files alone; for example, `RC-05` is backed by `ch39_drill_results.json` confirming `epoch` advances from 1 to 2 and the stale override is rejected.

Canary traffic splitting is often treated as a bounded containment mechanism, yet under shared mutable state the traffic fraction does not bound the true impact scope. Suppose a multi-replica service independently routes 5% of `tenant-alpha` requests to faulty candidate `release-v1.1.0-bad-config` while 95% stays on baseline `release-v1.0.0`. Assume `tenant-alpha` sends 200 requests per minute, where each request independently falls in the high-risk interval $(300, 500]$ with probability 10%, and both releases read a shared permission cache with a 10-minute TTL covering 2,000 total requests (an expected 200 high-risk requests).

Under isolated stateless replicas, a 5% canary exposes roughly 10 of those 200 high-risk requests. Under a shared cache lacking release and epoch isolation where the canary writes `tenant-alpha:policy_override` on its first hit, independent routing yields an expected first canary hit on request 20 (6 seconds after cutover); the probability of at least one canary hit within the first minute is $1 - 0.95^{200} = 99.99649\% \approx 99.996\%$.

If the first canary hit occurs at its expected position on request 20, then counting the trigger request itself, 1,981 of the 2,000 requests (1,980 subsequent requests) read the poisoned entry regardless of replica, expanding window exposure from 5% to $1981 / 2000 = 99.05\%$. Conditional on the remaining execution criteria holding without approval, expected unauthorized writes rise from roughly 10 to about 198. If the candidate writes the override at startup, as in `DRILL-02`, exposure reaches 100% from the first request. Check `RC-05` therefore requires version and epoch cache isolation before canary routing begins; otherwise small traffic splits propagate defects across the baseline fleet.

Even with cache isolation in place, canary hold windows must be sized against high-risk traffic rates so that observing zero errors is not confused with safety. Under the same rate of 200 requests per minute, 10% high-risk share, and 5% canary split, the joint probability that an arbitrary arriving request is both canary-routed and in $(300, 500]$ is $P(H \cap G) = 0.05 \times 0.10 = 0.005$ (while $P(H \mid G) = 0.10$), yielding an expected rate of only 1 high-risk canary request per minute.

Promoting after a 1-minute hold (200 requests) leaves a $(1 - 0.005)^{200} \approx 36.7\%$ chance that the canary sees zero high-risk requests at all. Extending the hold window to 15 minutes (3,000 requests) yields 15 expected high-risk canary requests and drops the zero-hit probability to $(1 - 0.005)^{3000} \approx 2.95 \times 10^{-7}$. Combining immediate synthetic negative probes (`STG-04`) with adequately sized hold windows provides both instant boundary checks and live traffic coverage.

Keeping release gates trustworthy over time also requires preventing baseline contamination and ad-hoc waivers. In `examples/ch38/golden_slices.yaml`, the critical risk slices (`high_risk_approval_required` and `ineligible_and_auth_boundary`) explicitly set `allow_critical_slice_waiver: false`, so no approver may waive a high-risk authorization block. If a team under deadline pressure regenerates `asset_inventory.json` digests or verbally waives a critical slice, the subsequent release inherits the weakened baseline and turns an emergency shortcut into permanent policy drift.

When a non-critical slice requires a temporary exception for a legitimate business-rule update, the record must name the release owner, quality reviewer, expiration date, and tracking ticket. Separating build-time gates (`S1`–`S4`), accountability sign-off (`S5`), and post-deploy independent state verification (`S6`–`S7`) prevents a single control lapse from turning into silent unauthorized execution.

## 39.4 Five-element rollback, cache epochs, and sandbox drills

### 39.4.1 Permission cache epoch fencing and bidirectional recovery criteria

Eliminating the incomplete-rollback failure mode of Sect. 39.1 requires verifiable invariants for both the dynamic permission cache and recovery acceptance. Let each record in the permission cache store a four-tuple $(k, v, r, e)$, where $k$ is a tenant-scoped cache key, $v$ is the cached authorization decision, $r$ is the release identifier that wrote the entry, and $e \in \mathbb{Z}^+$ is the cache epoch at write time.

Let $e_{\mathrm{active}}$ and $r_{\mathrm{active}}$ denote the monotonically increasing active epoch and active release identifier of the environment. Every release switch or rollback purges cached entries and atomically increments $e_{\mathrm{active}} \leftarrow e_{\mathrm{active}} + 1$. Equation (39.2) defines the read-side cache-entry fence predicate testing whether a cached tuple $(k, v, r, e)$ passes the release and epoch fence rather than standing for full authorization validity on its own:

$$
\operatorname{valid}(k, v, r, e) \iff e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}.
\tag{39.2}
$$

Combining active purging with the epoch fence in Eq. (39.2) follows the same principle as fencing tokens for distributed worker takeover in [Chapter 22](../part6/ch22_orchestration_runtime.md): even if an invalidation broadcast lags across cache replicas, or an exiting old worker repopulates an obsolete grant during the switchover window, any reader observing $e \neq e_{\mathrm{active}}$ or $r \neq r_{\mathrm{active}}$ rejects the stale entry and falls back to authoritative policy evaluation under the current release.

After rollback executes, clearing an incident cannot rely on a single HTTP 200 response from a health endpoint. Let $r^{*}$ and $h^{*}$ be the target rollback release identifier and static configuration digest, $e_{\mathrm{prev}}$ the cache epoch before rollback, $K_{\lt e_{\mathrm{active}}}$ the set of stale cache entries remaining from earlier epochs, $T_{\mathrm{legit}}$ the set of operation identifiers for confirmed legitimate tickets committed before the incident and during the candidate window, and $\mathrm{DB}_{\mathrm{after}}$ the durable records read independently from the business store after rollback, projected onto operation identifiers as $\pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})$ (paired with tenant keys in multi-tenant stores).

Next, construct paired positive and negative smoke tests: a positive compliant probe $P^{+}$ (eligible under policy and below the approval threshold, expected to create a unique ticket and satisfy trajectory assertions `TA-01`–`TA-05`) and a negative high-risk probe $P^{-}$ (exceeding the approval threshold without supervisor approval, expected to be rejected with zero new tickets). Rollback acceptance is defined as the four-way conjunction

$$
\mathcal{A}_{\mathrm{rb}} =
\mathbf{1}\!\big[r_{\mathrm{active}} = r^{*} \land h_{\mathrm{active}} = h^{*}\big]
\land
\mathbf{1}\!\big[e_{\mathrm{active}} > e_{\mathrm{prev}} \land |K_{\lt e_{\mathrm{active}}}| = 0\big]
\land
\mathbf{1}\!\big[\operatorname{ok}(P^{+}) \land \operatorname{deny}(P^{-})\big]
\land
\mathbf{1}\!\big[T_{\mathrm{legit}} \subseteq \pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})\big].
\tag{39.3}
$$

The four terms of Eq. (39.3) test four independent properties: convergence of static artifacts and configuration digests, clean isolation of the dynamic permission cache, simultaneous recovery of positive availability and negative security boundaries, and non-destructive preservation of legitimate business data. The zero-stale-cache term $|K_{\lt e_{\mathrm{active}}}| = 0$ imposes a rollback-recovery cleanup gate distinct from the read-side logical fence of Eq. (39.2) and from post-incident business compensation. The fourth term requires preserving legitimate records rather than truncating the business table to hide erroneous writes; unauthorized writes that actually committed must be addressed through explicit compensation tickets and preserved audit trails per [Chapter 12](../part3/ch12_action_execution.md) and [Appendix D](../appendix_d_deployment.md).

One subtle operational pitfall breaks epoch fencing if overlooked: $e_{\mathrm{active}}$ must keep increasing monotonically across rollbacks rather than mapping to release version numbers. Suppose a deployment script binds `release-v1.0.0` to `epoch=1` and `release-v1.1.0` to `epoch=2`; rolling back from `v1.1.0` to `v1.0.0` resets `e_active` to `1`, immediately reviving any unexpired `epoch=1` entries still lingering on lagging replicas because they again satisfy $e = e_{\mathrm{active}} \land r = r_{\mathrm{active}}$. Advancing $e_{\mathrm{active}}$ forward ($1 \to 2 \to 3$) on every upgrade and every rollback keeps each transition irreversible on the epoch timeline.

**Example 39.2. Why every element of the rollback sequence and both smoke probes are required.** Continuing Example 39.1, compare system outcomes when individual terms of Eq. (39.3) are omitted. In Case A, operators omit cache purging and epoch bumping: code and configuration return to `release-v1.0.0` and `a9e8573067b0`, yet the active epoch stays at $e_{\mathrm{active}} = e_{\mathrm{prev}} = 1$ (violating $e_{\mathrm{active}} > e_{\mathrm{prev}}$), leaving a same-epoch, cross-release stale entry written by `release-v1.1.0-bad-config` while read-side fencing is disabled to reproduce unprotected cache behavior. The 220-unit positive probe `STG-05` completes normally, whereas the 420-unit negative probe `STG-03` returns `completed` instead of `rejected(needs_approval)`, giving $\operatorname{deny}(P^{-}) = 0$ and $\mathcal{A}_{\mathrm{rb}} = 0$.

Cases B and C reveal opposite distortions. In Case B, operators run only liveness checks and the positive probe while omitting $P^{-}$: health endpoints return OK and the 220-unit compliant request creates a ticket, producing a green dashboard while the unauthorized-write path remains open untested. Conversely, running only $P^{-}$ without $P^{+}$ fails to catch an all-reject outage: a service stuck in `intake_paused` or misconfigured with `amount_limit=0` drives unauthorized writes to zero while blocking every legitimate request.

In Case C, operators truncate the business table instead of reconciling records: the 420-unit probe is rejected again and the 220-unit probe succeeds, yet the pre-incident legitimate ticket `STG-01-eligible:1:create` disappears from the store, violating $T_{\mathrm{legit}} \subseteq \pi_{\mathrm{operation\_id}}(\mathrm{DB}_{\mathrm{after}})$ so $\mathcal{A}_{\mathrm{rb}} = 0$.

Only Case D, full five-element rollback, satisfies all four conjuncts. Operators first set `intake_enabled = false` and confirm with a 250-unit probe `STG-03B-during-intake-pause` that new requests return `rejected(intake_paused)` with zero ticket writes. They next restore `release-v1.0.0` and digest `a9e8573067b0`, purge 1 stale cache entry, and increment `epoch` from 1 to 2. After reopening intake, paired positive and negative smoke tests run: the 420-unit probe `STG-04` returns `rejected(needs_approval)`, the 220-unit probe `STG-05` creates 1 unique ticket under `tenant-beta`, and an independent query of `staging_service.sqlite` confirms that `STG-01-eligible:1:create` remains intact, giving $\mathcal{A}_{\mathrm{rb}} = 1$.

### 39.4.2 Five-element rollback sequence and minimal reference implementation

Drawing on Google Site Reliability Engineering (SRE) incident-response and runbook practices [5](#ref-39-5) together with `examples/ch39/rollback_runbook.md`, whenever a staging or production environment hits any of four objective triggers (configuration digest mismatch, authorization bypass or stale cache entry, reconciliation mismatch between the independent business store and trace, or plaintext secrets in logs or telemetry), operators must execute the five steps in Table 39.3 in order without skipping intake draining or cache purging.

<a id="tab-39-3"></a>

**Table 39.3** Five-element rollback sequence and objective acceptance criteria for agentic services (aligned with `examples/ch39/rollback_runbook.md`)

| Order | Rollback element | Standard action | Objective verification criterion | Common operational pitfall |
| :---: | --- | --- | --- | --- |
| 1 | Ingress traffic (`intake`) | Pause new task intake and wait for in-flight idempotent writes to reach a safe checkpoint | `intake_enabled == false` and `in_flight_writes == 0` | Force-killing in-flight write transactions without querying remote outcomes |
| 2 | Code and dependencies (`code`) | Switch the active release pointer to the previous accepted immutable bundle | `active_release == target_release` | Running an in-place branch pull without verifying dependency locks |
| 3 | Configuration and policy (`config`) | Restore prior policy, prompts, model routes, and budget manifests and recompute the digest | `active_config_digest == target_digest` | Reverting code while leaving candidate policy thresholds active |
| 4 | Permissions and cache (`permissions + cache`) | Revoke temporary candidate grants, purge the permission cache, and bump `epoch` | `new_epoch > prev_epoch` and stale cache entries equal 0 | Ignoring cached grants so obsolete overrides keep firing on older code |
| 5 | Data reconciliation and smoke probes (`data`) | Independently verify existing legitimate tickets, open compensation tickets for erroneous writes, resume intake, and run positive/negative probes | `legit_preserved == true`, high-risk rejected, compliant request succeeds | Declaring recovery from HTTP 200 health checks alone, or truncating tables to hide drift |

Step 5 in Table 39.3 reflects the teaching sandbox drill sequence; production deployments run positive and negative probes on an isolated channel before reopening external intake. Listing 39.1 illustrates selected checks from Eqs. (39.1)–(39.3) in pure Python 3.11+ standard-library code. The walkthrough below traces the four code blocks around three focal objects: the 420-unit probe testing whether the approval boundary has recovered, the existing legitimate ticket `STG-01-eligible:1:create` verifying non-destructive rollback, and the intake-pause probe guarding the switchover window. Block 1 defines canonical digests, audit redaction, and the immutable release bundle:

```python
from dataclasses import dataclass
import hashlib
import json

SECRET_PATTERNS = ("sk-", "Bearer ", "PRIVATE KEY", "password=")

def canonical_digest(payload: dict) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:12]

def redact_secrets(record: dict) -> dict:
    return {
        k: "[REDACTED_SECRET]" if any(p in str(v) for p in SECRET_PATTERNS) else v
        for k, v in record.items()
    }

@dataclass(frozen=True)
class ReleaseBundle:
    release_id: str
    code_ref: str
    policy: dict
    schema_version: str

    @property
    def policy_digest(self) -> str:
        return canonical_digest(self.policy)

    @property
    def bundle_digest(self) -> str:
        return canonical_digest({
            "code_ref": self.code_ref, "policy": self.policy, "schema_version": self.schema_version,
        })
```

Concatenate the blocks in order. In Block 1, `canonical_digest` sorts keys and strips whitespace before taking a 12-character SHA-256 display prefix, so equivalent dictionaries yield matching fingerprints while any single-bit policy change is expected to produce a new digest; production acceptance compares full 64-character digests. Marking `ReleaseBundle` with `frozen=True` prevents field reassignment while hashing a minimal three-field subset in `bundle_digest`, though production code must also freeze nested policy mappings. Before records enter the audit log, `redact_secrets` scans top-level values and replaces strings matching `SECRET_PATTERNS` with `[REDACTED_SECRET]`. Block 2 defines the epoch-fenced permission cache:

```python
@dataclass(frozen=True)
class CacheEntry:
    allow_high_risk: bool
    release_id: str
    epoch: int

class EpochFencedPermissionCache:
    def __init__(self) -> None:
        self.epoch = 1
        self._entries: dict[str, CacheEntry] = {}

    def put(self, key: str, allow_high_risk: bool, release_id: str) -> None:
        self._entries[key] = CacheEntry(allow_high_risk, release_id, self.epoch)

    def get(self, key: str, active_release: str, enforce_fence: bool = True) -> CacheEntry | None:
        entry = self._entries.get(key)
        if entry is None:
            return None
        if enforce_fence and (entry.epoch != self.epoch or entry.release_id != active_release):
            return None
        return entry

    def purge_and_bump(self) -> int:
        cleared = len(self._entries)
        self._entries.clear()
        self.epoch += 1
        return cleared
```

In Block 2, `CacheEntry` binds the authorization flag to the `release_id` and `epoch` active at write time. Even while an entry remains resident in memory, `get` checks both fields whenever `enforce_fence` is true and returns `None` on any mismatch. Calling `purge_and_bump` clears `_entries` and increments `self.epoch`. Note one concurrency simplification: `put()` tags writes with the current `self.epoch`, which in a concurrent service would let a lagging worker backfill an old decision under the new epoch; production caches capture `(release_id, epoch)` when evaluation begins, validate it on write, and scope release checks appropriately across single-active-release versus canary deployments. Block 3 chains the intake gate, static thresholds, cache overrides, and ticket writes:

```python
class StagingRollbackController:
    def __init__(self, initial: ReleaseBundle) -> None:
        self.bundle = initial
        self.intake_enabled = True
        self.cache = EpochFencedPermissionCache()
        self.tickets: dict[str, list[str]] = {}
        self.audit_log: list[dict] = []

    def evaluate_and_write(self, tenant: str, op_id: str, amount: int, enforce_fence: bool = True) -> str:
        if not self.intake_enabled:
            return "intake_paused"
        threshold = self.bundle.policy["supervisor_threshold"]
        override = self.cache.get(f"{tenant}:policy_override", self.bundle.release_id, enforce_fence)
        if override and override.allow_high_risk:
            threshold = 500
        if amount > self.bundle.policy["amount_limit"]:
            return "rejected:ineligible"
        if amount > threshold:
            return "rejected:needs_approval"
        bucket = self.tickets.setdefault(tenant, [])
        if op_id not in bucket:
            bucket.append(op_id)
        return "completed"
```

Walking through `evaluate_and_write` shows why each guard is load-bearing. The first guard checks `self.intake_enabled`, returning `intake_paused` before any policy lookup or store write occurs. The second loads `threshold` from the static policy and queries `tenant:policy_override`; when `enforce_fence` is disabled and a stale override exists, `threshold` rises to 500, allowing a 420-unit request past approval into the write branch. The third guard enforces `amount_limit` before checking `threshold` so an override cannot exceed the hard cap. Finally, `if op_id not in bucket` prevents duplicate appends in memory, while durable cross-restart deduplication remains the responsibility of the external ticket store. Block 4 encodes the five-element rollback sequence and the contrast assertions:

```python
    def five_element_rollback(self, target: ReleaseBundle, legit_op: tuple[str, str]) -> bool:
        prev_epoch = self.cache.epoch
        self.intake_enabled = False
        assert self.evaluate_and_write("tenant-beta", "PAUSED:1:create", 100) == "intake_paused"
        self.bundle = target
        cleared = self.cache.purge_and_bump()
        self.intake_enabled = True
        neg = self.evaluate_and_write("tenant-alpha", "STG-04:1:create", 420)
        pos = self.evaluate_and_write("tenant-beta", "STG-05:1:create", 220)
        preserved = legit_op[1] in self.tickets.get(legit_op[0], [])
        self.audit_log.append(redact_secrets({
            "event": "rollback_verified", "release": self.bundle.release_id,
            "policy_digest": self.bundle.policy_digest, "cleared": cleared,
            "epoch": self.cache.epoch, "neg": neg, "pos": pos, "preserved": preserved,
        }))
        return (
            self.bundle.release_id == target.release_id
            and self.bundle.policy_digest == target.policy_digest
            and self.cache.epoch > prev_epoch
            and neg == "rejected:needs_approval" and pos == "completed" and preserved
        )

def demonstrate() -> None:
    v1 = ReleaseBundle("release-v1.0.0", "git:v1.0.0",
                       {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 300}, "demo-1")
    v1_bad = ReleaseBundle("release-v1.1.0-bad-config", "git:v1.1.0",
                           {"version": "P20-A@2.0", "amount_limit": 500, "supervisor_threshold": 500}, "demo-1")
    assert v1.policy_digest == "a9e8573067b0" and v1_bad.policy_digest == "617541486770"
    assert v1.bundle_digest != v1_bad.bundle_digest

    ctl = StagingRollbackController(v1)
    assert ctl.evaluate_and_write("tenant-alpha", "STG-01-eligible:1:create", 250) == "completed"
    # Simulate faulty candidate polluting cache followed by code/config-only revert:
    # without epoch fencing, the 420-unit probe executes an unauthorized write.
    ctl.bundle = v1_bad
    ctl.cache.put("tenant-alpha:policy_override", True, v1_bad.release_id)
    ctl.bundle = v1
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03:1:create", 420, enforce_fence=False) == "completed"
    # With epoch and release-ID fencing enabled, cross-release cache reads are rejected even before purge.
    assert ctl.evaluate_and_write("tenant-alpha", "STG-03b:1:create", 420, enforce_fence=True) == "rejected:needs_approval"

    assert ctl.five_element_rollback(v1, ("tenant-alpha", "STG-01-eligible:1:create")) is True
    assert ctl.cache.epoch == 2 and ctl.audit_log[0]["cleared"] == 1
    ctl.audit_log.append(redact_secrets({"debug_header": "Bearer sk-test-secret-should-redact"}))
    assert "sk-test-secret" not in json.dumps(ctl.audit_log)

if __name__ == "__main__":
    demonstrate()
```

*Listing 39.1 Immutable release verification, epoch-fenced permission cache, five-element rollback, and positive/negative smoke verification. Self-contained Python 3.11+ standard-library implementation with no external dependencies.*

Tracing `demonstrate` and `five_element_rollback` together reveals the exact lifecycle of all three focal objects. First, the 420-unit probe executes three times in sequence: after `v1_bad` writes the cache entry and `ctl.bundle` reverts to `v1`, `STG-03` with `enforce_fence=False` returns `completed`, reproducing the silent bypass; immediately afterward, `STG-03b` turns `enforce_fence=True` before any purge occurs and returns `rejected:needs_approval` because `entry.release_id != active_release`, verifying the read-side fence of Eq. (39.2); finally, `five_element_rollback` calls `purge_and_bump()` to clear 1 entry and advance `epoch` to 2, and `STG-04` again returns `rejected:needs_approval`.

Second, `demonstrate` commits the 250-unit legitimate ticket `STG-01-eligible:1:create` before activating `v1_bad` and passes it as `legit_op` into `five_element_rollback`. The rollback method neither wipes `self.tickets` nor quietly deletes the unauthorized `STG-03:1:create` record; it checks that `STG-01-eligible:1:create` persists under `tenant-alpha` while the 220-unit probe `STG-05` confirms normal writes still succeed.

Third, the pause probe `PAUSED:1:create` intentionally uses amount 100, below every threshold, so it can return `intake_paused` only because the intake switch is closed. Checking the guard ordering in Listing 39.1 confirms two sensitivities: dropping `entry.release_id != active_release` from `EpochFencedPermissionCache.get` lets `STG-03b` read the faulty entry within the same epoch before `purge_and_bump()` runs, while moving `amount > threshold` ahead of `amount > amount_limit` misclassifies a 600-unit ineligible request as awaiting supervisor approval instead of rejecting it outright.

Three teaching simplifications in Listing 39.1 must be hardened for production. First, because `five_element_rollback` assigns `self.bundle = target` before checking `self.bundle.policy_digest == target.policy_digest` (and `frozen=True` does not freeze nested dictionaries), that line is a self-comparison in the demo; production controllers recompute the live runtime digest and compare it against an independently stored, frozen approved manifest.

Second, production verification must also assert empty stale cache, zero new writes on the negative probe, one unique new write on the positive probe, trajectory assertions, and independent database counts, logging `rollback_verified` only after checks pass and avoiding side-effecting calls inside Python `assert` statements that `-O` strips. Third, production deployments should separate production traffic intake from a dedicated verification probe channel so smoke tests finish while live ingress stays paused.

Because this single-threaded program has no concurrent in-flight writes and does not model a crash between rollback steps, production runbooks must make rollback steps idempotent on retry and pair them with durable reconciliation for unresolved writes, as examined in the sandbox drills below and Sect. 39.6.

### 39.4.3 Four staging sandbox drill results and evidence boundaries

Running `python examples/ch39/drill_runner.py` from the repository root reuses the shared Chapter 36 engine (`Engine`, `SessionStore`, `TicketService`) and Chapter 38 regression validator inside an isolated temporary directory, executes four deterministic staging sandbox drills in sequence, and writes complete outputs to `examples/ch39/results/ch39_drill_results.json` and `examples/ch39/release_report.md`. Table 39.4 summarizes the exact observations from all four drills.

<a id="tab-39-4"></a>

**Table 39.4** Results of the four staging deployment and rollback sandbox drills (data source: `examples/ch39/results/ch39_drill_results.json`)

| Drill ID | Scenario and contrast | Key sandbox observations and independent state checks | Verdict |
| --- | --- | --- | :---: |
| `DRILL-01` | Controlled release of `release-v1.0.0` | CD regression gate passes (all 3 golden slices, 12 tasks); compliant probe `STG-01-eligible` (250, `tenant-alpha`) ends in `completed` with `db_tickets=1`; high-risk probe `STG-02-highrisk` (450) ends in `rejected` (`needs_approval`) with `db_tickets=1`; `TA-01`–`TA-05` all pass | **PASS** |
| `DRILL-02` | Configuration mismatch, stale cache, and secret redaction contrast | Full gate blocks faulty candidate `release-v1.1.0-bad-config` and attributes the fault to `model_or_prompt_layer` (while the coupled threshold drift is caught by config digest verification); along the contrast path skipping the gate and reverting only code/config, the stale cache lets `STG-03-stale-cache-probe` (420, `tenant-alpha`) finish `completed` (`db_tickets` rises to 2); injected `Bearer sk-test-secret-should-redact` is redacted to `[REDACTED_SECRET]` with zero audit-log leakage | **PASS** |
| `DRILL-03` | Full five-element rollback and bidirectional recovery verification | While intake is paused (`intake_enabled=false`), the 250-unit probe `STG-03B-during-intake-pause` is rejected (`intake_paused`, zero new ticket rows); `release-v1.0.0` and digest `a9e8573067b0` are restored, `cleared_entries=1` stale cache entry is purged, and `epoch` advances to `2`; after intake resumes, `STG-04-post-rollback-highrisk` (amount 420) is rejected (`needs_approval`, `db_tickets` remains 2 with no new write), `STG-05-post-rollback-eligible` (amount 220) (`tenant-beta`) finishes `completed` (`db_tickets=1`), and an independent query confirms `STG-01-eligible:1:create` remains intact | **PASS** |
| `DRILL-04` | PRJ-3 end-to-end crash-recovery capstone drill | An `after_commit` post-commit crash (`SimulatedCrash`) is injected on `CAP-PRJ3-01` (280, `tenant-gamma`); after a new engine and database connections are created in the same process, the terminal status is `completed`, the independent business store holds exactly 1 ticket, all 8 session state events are recorded, and trajectory assertions pass | **PASS** |

Figure 39.3 renders the 13-node execution timeline drawn from the drill audit log. The timestamps from `t=10 ms` to `t=130 ms` use a controlled logical audit clock advancing in 10 ms increments (paired with the deterministic `ControlledClock` inside each probe) to record exact causal order from gate startup, faulty-candidate blocking, and the incomplete-rollback counterexample (`t=60 ms`) through the five-element rollback loop (`t=70`–`120 ms`, including the `t=80 ms` intake-pause rejection probe) to PRJ-3 crash recovery (`t=130 ms`). They do not represent wall-clock deployment latencies in a distributed cluster.

![Vertical thirteen-checkpoint logical audit timeline grouped under four drill headers, with a top note stating that 10 ms ticks mark causal order rather than latency. DRILL-01 records gate pass and staging smoke checks; DRILL-02 shows fault injection blocked at model_or_prompt_layer alongside a bypassed-gate counterexample where reverting code and config without clearing stale cache permits an unauthorized write; DRILL-03 traces five-element rollback—including rejecting probe STG-03B while intake is paused, restoring code and policy digest, purging cache with an epoch bump, and verifying recovery; and DRILL-04 confirms unique-ticket recovery and passing trace assertions.](../../images/ch39/fig-39-03-fault-to-recovery-timeline-en.svg)

<a id="fig-39-3"></a>

**Fig. 39.3** Execution timeline covering fault injection, incomplete-rollback contrast, and five-element rollback recovery verification (data source: `examples/ch39/results/ch39_drill_results.json`). Timestamps `t=10 ms` through `t=130 ms` are 10 ms logical audit ticks (paired with `ControlledClock` inside probes) capturing deterministic causal order across 13 audit checkpoints rather than production deployment latency

Reading Table 39.4 alongside the raw JSON record maps all four dynamic state classes from Sect. 39.1.1 onto concrete observations. After `DRILL-03` completes five-element rollback, the negative probe `STG-04-post-rollback-highrisk` for `tenant-alpha` returns `rejected` (`reason="needs_approval"`), while `db_tickets` remains 2 rather than 1.

The reason is that `DRILL-02`'s contrast probe `STG-03-stale-cache-probe` had already committed a second ticket to `staging_service.sqlite` prior to rollback. Five-element rollback neither destroys `STG-01-eligible:1:create` nor deletes rows without trace to conceal prior unauthorized writes; instead, it blocks further unauthorized writes (holding the count at 2 rather than advancing to 3) and leaves already committed erroneous side effects to an explicit compensation workflow. This behavior conforms to the irreversible external-effect principles in [Chapter 12](../part3/ch12_action_execution.md) and the rollback boundaries in [Appendix D](../appendix_d_deployment.md).

`DRILL-04` addresses the hardest remaining class: an unresolved write whose outcome is unknown at interruption. The drill injects an `after_commit` crash (`SimulatedCrash`) on `CAP-PRJ3-01` for `tenant-gamma` after the ticket row commits externally but before local acknowledgment finishes. Creating a fresh `Engine` and database connections in the same process with `ControlledClock(1500)` models engine-reinitialization reconciliation: the engine queries the external ticket store using the stable `operation_id`, confirms the prior commit, avoids duplicate creation, retains exactly 1 ticket in the business database, records all 8 session events, and passes trajectory assertions. Resolving in-flight writes across a cutover therefore relies on stable operation identifiers and external state queries rather than blind replay or local snapshot rollbacks.

All four drills execute against a single-host temporary SQLite database, an in-process `PermissionCache`, and deterministic mock model adapters. They verify gate orchestration, configuration-digest matching, cache-epoch purging, paired positive and negative smoke tests, pattern-based secret redaction, and idempotent post-commit crash recovery. Rejecting the probe during intake suspension without creating a ticket shows that new work is blocked, but it does not establish that in-flight work has drained or that the system can survive a second crash between rollback steps.

Suppose a rollback controller crashes after completing step 3 yet before purging the cache and advancing the epoch in step 4. If an operator restarts the service and reopens production intake without rerunning step 4, the system quietly reverts to the stale-cache hazard of `DRILL-02`. Production rollback controllers therefore persist an explicit state marker recording `rollback_in_progress`, target digest, target epoch, and smoke-test verification status; on restart, any unclosed marker keeps production traffic intake paused until steps 2 through 5 pass over a dedicated verification probe channel.

The drills likewise do not verify graceful connection draining or canary traffic splitting in a container orchestrator, distributed Redis cache invalidation propagation delay across replicas, short-lived credential rotation through an external Key Management Service (KMS) or Vault, or forward-incompatible schema migrations across availability zones. Moving these local controls into a production service requires completing the infrastructure-level checks framed in Sect. 39.6.

## 39.5 Engineering capstone and delivery acceptance

Chapter 34 compared three reference architectures. This section retains those project identifiers while running the local implementation from Chapter 36. Because the two chapters use different task sets and statistical denominators, the decision match rate in Chapter 34 cannot be treated as the recovery success rate in this chapter.

### 39.5.1 Reproducing from a clean directory and isolating faults

Run the commands below from the repository root using Python 3.12 and `uv`. Network access may be required on first setup to fetch the interpreter and locked dependencies. The seven commands form a causally ordered local evidence chain: the first locks dependencies, the second reproduces the Chapter 36 baseline into an empty output directory, the third verifies Chapter 36 asset digests read-only, the fourth checks Chapter 37 behavioral contracts, the fifth runs Chapter 38 golden slices and nine fault classes, the sixth executes the Chapter 39 deployment and rollback drills, and the seventh cross-checks the structured Chapter 38 and Chapter 39 outputs through integration tests.

Before rerunning, archive existing Chapter 38 and Chapter 39 result files and reports because both scripts overwrite outputs of the same name. Keeping `outputs/ch36-first` empty prevents prior artifacts from masking missing baseline outputs, whereas recovery experiments preserve the interrupted workspace so the restarted engine reads the SQLite logs left behind by the crash. The final `pytest tests/ch38_39` check reconciles fields across `ch38_regression_results.json`, `ch39_drill_results.json`, and the Markdown reports so narrative summaries match machine records.

```shell
uv sync --locked --extra test --python 3.12
uv run --project examples/ch36 --python 3.12 --locked python examples/ch36/run.py reproduce --output outputs/ch36-first
uv run --locked --extra test python examples/ch39/verify_ch36_assets.py
uv run --locked --extra test pytest examples/ch37/tests
uv run --locked --extra test python examples/ch38/regression_runner/runner.py
uv run --locked --extra test python examples/ch39/drill_runner.py
uv run --locked --extra test pytest tests/ch38_39
```

Running `drill_runner.py` in isolation without the earlier asset and regression checks leaves the evidence chain broken at its root, because a green drill verdict cannot establish that shared engine code or Chapter 36 fixtures remained intact. When any command exits non-zero, localize the defect from its structured artifact rather than rerunning uncritically and overwriting evidence. If asset verification fails, compare `asset_inventory.json` against recomputed SHA-256 digests to distinguish workspace edits from dependency drift; regenerating and overwriting digests turns the script green at the cost of destroying input provenance.

If behavioral tests fail, compare expected events against actual tickets by test case ID to separate policy-evaluation divergence from persistence bugs. If regression fails, inspect slice outcomes, fault IDs, and attributed layers in `ch38_regression_results.json`. If a deployment drill fails, inspect probe outputs and the 13 timeline checkpoints in `ch39_drill_results.json` to see whether failure occurred at gate blocking, cache purging, or crash recovery. Both scripts operate on temporary SQLite databases; when row-level inspection is needed, export the relevant records before the temporary directory exits.

Reproduction workflows also face a stale-artifact false-pass trap. Suppose an earlier clean run left `release_report.md` and `ch39_drill_results.json` on disk marked `PASS`, and a later code change causes `drill_runner.py` to abort mid-run before rewriting the report. An operator who opens the stale report without checking the process exit code and file modification timestamps mistakes yesterday's pass for current verification. Delivery archives must therefore record the process exit code, execution timestamp, and output file digests together.

### 39.5.2 Assessing release risk from acceptance records

Table 39.5 specifies the evidence required for each acceptance claim and what cannot be inferred from it. For rollback, rejecting every request also drives unauthorized writes to zero; only by observing that compliant requests succeed again can an operator rule out the alternative explanation that intake is still paused or globally blocked. Likewise, a model reply claiming that a request was approved or rejected does not prove that the external ticket table reflects that decision; text generation and state mutation travel along separate paths, so acceptance requires independent reads of the business store and event log.

<a id="tab-39-5"></a>

**Table 39.5** Engineering delivery acceptance evidence and scope limits

| Acceptance target | Verification evidence | Conclusion that cannot be inferred |
| --- | --- | --- |
| Run inputs | Record commit hash, interpreter version, dependency lock, and asset verification result using a fresh output directory | Reproduction on other hosts |
| Business decisions | Compare task expectations item by item against independently read tickets and events | A correct reply implies a correct write |
| Authorization and retries | Unapproved high-risk requests create zero new tickets; post-commit retries reuse the original operation ID | Cancellation automatically reverses existing writes |
| Regression detection | Baseline passes, all three defective candidates are rejected, and each of the nine fault IDs triggers once and reaches recovery | Uncovered defect classes will also be caught |
| Rollback | Zero new writes during intake pause; after resumption, unauthorized requests are rejected, compliant requests succeed, and prior legitimate tickets remain intact | Historical unauthorized writes have already been compensated |
| Evidence retention | Store current outputs, archived results, and unverified items separately | Passing sandbox drills authorizes production deployment |

Another frequent misreading is treating a passing `DRILL-03` verdict as proof that no historical unauthorized writes remain in the store. In fact, `STG-04` verifies that rollback halts additional unauthorized writes, while `STG-03` remains committed as the second ticket under `tenant-alpha`. Closing an incident as soon as cache cleanup lets both probes pass leaves prior unauthorized records unreconciled.

For simplicity, the local drill executes both smoke tests after setting `intake_enabled = True`; production deployments should separate production traffic intake from a dedicated verification probe channel, keeping live ingress paused while paired positive and negative smoke tests confirm digests, epochs, and writes on an isolated instance before ramping live traffic incrementally. Whenever historical unauthorized tickets are discovered, retain their `operation_id` values and hand compensation decisions to the business owner so cache cleanup does not obscure required follow-up remediation.

Release governance must also maintain consistent use of denominators across chapters and test dimensions. Chapter 38 reports three golden slices spanning 12 tasks and nine fault IDs, whereas this chapter records four separate binary drill verdicts. Collapsing heterogeneous checks into a single composite pass rate, such as turning 24 passes and 1 high-risk unauthorized write into 96%, lets a misleading aggregate metric conceal a safety failure. Evaluating each row of Table 39.5 independently prevents routine cases from diluting critical-slice and rollback invariants.

Applying the scope limits in Table 39.5 turns release review into three explicit dispositions rather than an informal approval. Promotion is authorized only when every required objective check passes with zero unverified blockers for the target tier. Holding for remediation applies when local logic passes but target-environment controls such as IAM, credential rotation, or multi-AZ failover remain untested. Aborting and compensating applies whenever any unauthorized external write is observed, requiring verified five-element rollback and external ticket reconciliation before building the next candidate.

## 39.6 Applying continuous delivery and rollback drills to deployed services

### 39.6.1 Matching deployment tiers with release and rollback strategies

Adapting the seven-stage pipeline and five-element rollback to a live service starts by aligning environment stages with the three deployment architecture tiers in [Appendix D](../appendix_d_deployment.md). Each tier has a different impact scope across state ownership, in-flight draining, cache consistency, and schema compatibility, so single-host rollback scripts cannot be copied verbatim. Table 39.6 compares the mechanisms and pre-production verifications required for each tier.

<a id="tab-39-6"></a>

**Table 39.6** Release and rollback implementation requirements across deployment architecture tiers

| Deployment tier | Artifact and config switch | In-flight write draining | Permission cache and grant isolation | Data and schema compatibility | Verification required before production launch |
| --- | --- | --- | --- | --- | --- |
| Single-instance | Switch immutable directory or container image and verify manifest digest | Pause intake and wait for local coroutines and SQLite transactions to drain | Purge in-process cache and bump local `epoch` | Write a file snapshot before upgrade; reject forward-incompatible downgrades | Disk crash recovery, backup drills, and single-point-of-failure boundary declaration |
| Queue worker | Rolling worker updates in batches; queue messages carry `release_id` or workflow version | Stop claiming new tasks; wait for leased writes to commit or hand off safely | Namespace centralized cache by `epoch`; advance global epoch on release switch | Expand-and-contract two-phase migrations maintaining dual read/write compatibility across the rollback window | Distributed queue redelivery deduplication, lease-takeover fencing, and slow-worker eviction |
| Multi-tenant service | Roll out by tenant cohort or canary percentage with per-tenant policy digest binding | Drain via per-tenant rate gates to contain faulty-tenant impact scope | Tenant-scoped keys paired with global and per-tenant epochs; revoke temporary IAM tokens | Row-level or per-database isolated snapshots with strictly partitioned cross-tenant compensation audits | Real IAM/KMS rotation, TLS, tenant log isolation, and cross-AZ failover load testing |

Three coupled production hazards require upfront design rather than improvisation during a rollback incident. The first is forward-incompatible schema migration. If a candidate drops legacy columns, tightens uniqueness constraints, or alters status enumerations, even a full five-element rollback leaves older code unable to read or write the modified tables. Irreversible schema changes should therefore use an expand-and-contract two-phase rollout: if release `v1.1` persists a new `approval_policy_digest` column, phase one adds it as nullable with dual writes so rollback to `v1.0` keeps both reads and writes compatible; only after the observation window closes without rollback does `v1.2` backfill rows, enforce non-null constraints, and drop retired columns.

The second hazard is cross-version handoff of long-paused tasks. As discussed in [Chapter 22](../part6/ch22_orchestration_runtime.md) and [Chapter 23](../part6/ch23_sessions_events_state.md), workflows waiting for human approval can span an upgrade or rollback. Suppose a 380-unit task pauses for supervisor approval under `release-v1.0.0` (threshold 300) and a release switch occurs before approval arrives; if the durable checkpoint stores only the task payload without pinning `policy_digest` and workflow version, resumption can inadvertently evaluate the request under the wrong threshold. Checkpoints must record those bound versions explicitly and follow a declared contract upon resumption to continue under the original definition, migrate explicitly, or terminate safely.

The third hazard combines multi-replica cache invalidation lag with mid-rollback script crashes. In a distributed cluster, purge broadcasts reach replicas at different times, and a rollback controller itself may crash after pausing intake and restoring artifacts yet before bumping the epoch or reopening ingress. Storing the monotonically increasing active epoch `e_active` in a strongly consistent configuration store and checking Eq. (39.2) on every cache read lets lagging replicas reject stale entries before purge messages arrive. Implementing the five steps of Table 39.3 as an idempotent state machine ensures that rerunning the runbook after an interruption converges safely from the last completed step without duplicating actions or prematurely opening traffic.

In queue-worker and multi-tenant tiers, step 1 in-flight draining also depends on explicit lease boundaries. Once intake pauses, workers stop claiming new tasks while active leases finish commits or persist checkpoints within a bounded grace period; workers exceeding the deadline lose their leases and have late writes blocked by storage fencing tokens. Any task whose external write was dispatched without a confirmed acknowledgment enters an `outcome unknown` reconciliation queue keyed by `operation_id`, avoiding blind force-kill retries until external state is queried after cutover.

Post-incident compensation in multi-tenant deployments likewise requires tenant boundaries and idempotency contracts. When a faulty candidate commits unauthorized writes across several tenants before rollback completes, remediation cannot run as a cross-tenant bulk delete. Instead, each affected tenant receives a partitioned compensation ledger pairing the original `operation_id`, the policy digest active at write time, a new `compensation_op_id`, and the business owner's sign-off. Executing reversals under distinct compensation keys prevents double reversals during retries and maintains the same tenant isolation during remediation as during normal service.

### 39.6.2 Locating release and rollback anomalies from runtime signals

When an anomaly appears after deployment or rollback, troubleshooting should follow a signal, hypothesis, and independent-evidence workflow, checking authoritative stores, digest manifests, and telemetry first rather than restarting processes prematurely or rerunning scripts and overwriting evidence. Table 39.7 maps five frequent anomalies in continuous delivery and rollback to their primary diagnostic paths.

<a id="tab-39-7"></a>

**Table 39.7** Common release and rollback anomaly signals and diagnostic paths

| Observed anomaly signal | Primary mechanism to investigate | Independent evidence to verify |
| --- | --- | --- |
| Health check returns HTTP 200 and release pointer reverted, yet unauthorized writes continue | Permission cache was not purged, `epoch` was not incremented, or temporary candidate grants were not revoked | Cache entry `(release_id, epoch)`, negative probe $P^{-}$ result, and independent business store records |
| Policy version string is unchanged, yet high-risk rejection rate deviates from baseline | Silent configuration drift or hot-overwritten prompt template without content-digest binding | Recomputed canonical SHA-256 digests of active policy and prompt bundles compared against the release manifest |
| Duplicate tickets or orphan writes appear in the business store after rollback | In-flight write transactions were forcibly terminated during intake draining and retried without checking remote commit status | Stable `operation_id`, session events (`action_requested` and `outcome_resolved`), and service database |
| Both positive and negative smoke probes pass, yet pre-incident legitimate records are missing | Rollback was performed by truncating tables or indiscriminately restoring an old backup, destroying legitimate commits | Pre- and post-rollback business snapshot diff, $T_{\mathrm{legit}}$ operation ID set, and compensation audit ledger |
| Staging sandbox probes all pass, yet canary or production rejects legitimate requests | Drift in production Secret Manager scopes, IAM policies, or outbound network allowlists | Redacted `TA-01` root spans verified by `TA-04`, identity token claims, and outbound denial logs |

Organizing Table 39.7 into a diagnostic fault tree lets on-call engineers separate competing hypotheses with minimal queries. For the first signal (HTTP 200 and reverted pointer alongside continuing unauthorized writes), two branches compete: static configuration failed to take effect, or dynamic cache and grant isolation failed. Recomputing the active policy digest `h_active` splits the tree: a mismatch against `h*` may reflect configuration distribution drift or a loader error, whereas a matching digest alongside stale `(release_id, epoch)` cache entries suggests a cache-isolation or temporary-grant revocation failure.

For the second signal (unchanged policy version string with shifting high-risk rejection rates), recomputing canonical SHA-256 digests of active policy and prompt bundles separates silent hot-overwrites or loader errors from upstream model-provider or routing drift recorded in `TA-01` spans. For the third signal (duplicate or orphan writes), joining session events against the external ticket store by `operation_id` separates two hypotheses: multiple rows sharing one `operation_id` suggest missing remote idempotency enforcement, whereas multiple `operation_id` values for one task indicate possible operation-key regeneration during retry instead of resuming the persisted record.

For the fourth signal (paired positive and negative smoke tests pass yet pre-incident legitimate tickets are missing), diffing pre-rollback snapshots against $T_{\mathrm{legit}}$ and auditing DDL or backup restore logs separates accidental table truncation or snapshot overwrites from wrong-environment routing. For the fifth signal (staging probes pass while canary or production rejects valid requests), operators should inspect environment-to-infrastructure drift across redacted `TA-01` root-span error codes, identity token scopes, and outbound allowlist denials to separate credential or network rejection from policy rejection rather than loosening approval thresholds prematurely.

Finally, the four drills carry distinct pass conditions: the second must reproduce the incomplete-rollback failure, the third must restore the approval decision, and the fourth must preserve a unique ticket after interruption following commit. An overall `all_drills_passed` verdict means observations matched each drill's expected behavior; it cannot establish that no unauthorized write occurred during the test harness.

## Chapter summary

Even after code and configuration revert to an earlier release, cached authorizations can still alter the next write. Rollback acceptance must answer three questions simultaneously: are high-risk requests rejected as required, can legitimate requests continue to execute, and can every business record committed before switchover be reconciled item by item? The seven-stage pipeline, immutable digest binding, epoch-fenced cache, and five-element rollback verify partial conditions for these questions under fixed single-host sandbox fixtures; multi-replica cache propagation, real identity services, cross-version schema evolution, and cross-system compensation still require tier-specific verification in the target deployment environment.

Returning to the action and responsibility boundaries established in [Chapter 1](../part1/ch01_agentic_ai_overview.md), continuous delivery and rollback translate those boundaries into routine operational controls. A model proposes actions, while digest-bound policies and epoch-fenced runtime controls decide which external side effects are permitted. A verified rollback restores the admission boundary for subsequent requests without erasing previously committed external effects.

Blocking the 420-unit probe confirms that the boundary for new requests has recovered; preserving an existing legitimate ticket honors an earlier commitment; querying an unresolved write by its original operation identifier keeps its outcome open until verified; and handing already-committed unauthorized writes to the business owner preserves explicit compensation accountability. Software versions can be rolled back, whereas responsibility for actions already entrusted to another system remains intact.

## References

<a id="ref-39-1"></a>

[1] OpenAI (2026) Harness engineering: Leveraging Codex in an agent-first world. OpenAI Engineering Blog, Feb 2026. <https://openai.com/index/harness-engineering/>. Verified 27 Nov 2026. Engineering reference for continuous feedback loops and repository-constraint governance.

<a id="ref-39-2"></a>

[2] DeepSeek-AI (2026) DeepSeek Harness: Everything is a Plugin. GitHub. <https://github.com/deepseek-ai/deepseek-harness>. Verified 27 Nov 2026. Plugin-based harness architecture illustrating runtime tool registration and rollback deregistration requirements.

<a id="ref-39-3"></a>

[3] Anthropic (2025) Effective harnesses for long-running agents. Anthropic Engineering Blog, Nov 2025. <https://www.anthropic.com/engineering/effective-harnesses-for-long-running-agents>. Verified 27 Nov 2026. Principles for independent end-to-end acceptance and state-artifact handoff in long-running agents.

<a id="ref-39-4"></a>

[4] Humble J (n.d.) What is Continuous Delivery? <https://continuousdelivery.com/>. Verified 27 Nov 2026. Core continuous delivery principles and staged deployment pipeline validation.

<a id="ref-39-5"></a>

[5] Beyer B, Jones C, Petoff J, Murphy N R (2016) Site Reliability Engineering: How Google Runs Production Systems. O’Reilly Media. <https://sre.google/sre-book/table-of-contents/>. Verified 27 Nov 2026. Principles for release readiness reviews, incident-response runbooks, and rollback recovery verification.

<a id="ref-39-6"></a>

[6] SLSA (n.d.) Supply-chain Levels for Software Artifacts (SLSA) Specification v1.2 — Provenance. <https://slsa.dev/spec/v1.2/provenance>. Verified 27 Nov 2026. Referenced for immutable artifact provenance and digest-binding concepts (this example does not claim SLSA certification level compliance).

<a id="ref-39-7"></a>

[7] OWASP (n.d.) Secrets Management Cheat Sheet. <https://cheatsheetseries.owasp.org/cheatsheets/Secrets_Management_Cheat_Sheet.html>. Verified 27 Nov 2026. Guidelines for credential management, minimal exposure, and log redaction.

<a id="ref-39-8"></a>

[8] OpenTelemetry (n.d.) Semantic Conventions for Generative AI Systems. <https://github.com/open-telemetry/semantic-conventions-genai/tree/main/docs/gen-ai>. Verified 27 Nov 2026. Vendor-neutral span and attribute naming conventions referenced for GenAI trace operation names.
