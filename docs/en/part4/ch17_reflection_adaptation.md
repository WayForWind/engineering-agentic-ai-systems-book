# Chapter 17: Reflection, Self-Correction, and Continuous Adaptation

**Author:** Ke Wang

## Abstract

Reflection proposes explanations for failures. Self-correction revises a current candidate, while continual adaptation changes the decision rules applied to subsequent tasks. This chapter relates these processes to feedback sources, the scope of an update, and the distribution of evaluation tasks. It examines how to detect regressions, distinguish environmental drift from the effects of an update, and set rollback conditions. Thirty scripted program-repair tasks expose the gains and losses that different acceptance rules produce on the same candidates.

## Keywords

Self-critique · External verification · Learning from experience · Runtime adaptation · Regression testing · Continual learning

## 17.1 Feedback, correction and policy updates

### 17.1.1 The target of an update determines the scope of verification

A single failure can trigger changes at different layers, and the target of change dictates how broad verification must be. When a model misreads a numeric limit from a clause, rereading the original paragraph may suffice to repair the current answer, confining the impact to one request. When similar expense requests repeatedly omit an approval precondition over several days, maintainers may revise the extraction prompt, update evidence selection rules, store a procedural memory, or gather offline training data. Changes of that second kind reshape a population of future decisions; a flawed rule spreads across the entire tenant.

Let $\pi$ denote the agent's decision policy. An execution trace records the inputs, retrieved passages, candidate actions, and external outcomes available at decision time. Feedback supplies an evaluation of that trace, such as a failed unit test, a staff correction, or a delayed settlement receipt. An update mechanism proposes a candidate policy $\pi'$, and an acceptance gate decides whether to release $\pi'$ to a designated scope.

Feedback rarely identifies a unique fault location. A mistaken reimbursement denial might stem from a stale index, a parser swapping pre-tax and post-tax amounts, or a valid rule applied to the wrong department principal. Without isolating where the divergence first arose, editing prompts masks underlying retrieval or authorization defects.

Offline updates build candidates from frozen logs so $\pi$ and $\pi'$ can be compared on identical inputs. Online updates absorb live feedback during operation, where changing behavior alters which samples subsequently receive labels and introduces selection bias.

Consider a constructed daily illustration over 1000 requests in which human review supplies ground-truth labels. Before an update, 200 borderline requests go to human review, which catches 20 automatic misclassifications (a 10% observed error rate on reviewed cases); assuming zero errors among the 800 auto-processed requests, the overall pre-review error rate is $20/1000=2.0\%$. After tightening automatic rejection, only 80 borderline requests reach human review, revealing 6 errors (a 7.5% observed error rate).

Assuming both rules evaluate the same traffic and the other 800 auto-processed claims remain unchanged and error-free, if 30 of the 120 newly auto-rejected requests that no longer enter review are valid claims wrongly denied, the overall pre-review error rate rises from 2.0% to $(6+30)/1000=3.6\%$. Monitoring only labeled review samples mistakes a regression for progress. Controlling selection bias requires logging routing paths and auditing a fixed independent sample of automatically accepted and rejected traffic.

### 17.1.2 Paired comparisons and stability of improvement

For a fixed set of inputs with prespecified labels, let $L_i(\pi)$ be the loss of the old policy on input $i$, with lower values preferred. Evaluating the new policy $\pi'$ on identical inputs gives the mean improvement

$$
\widehat{\Delta}=\frac{1}{n}\sum_{i=1}^n
\bigl[L_i(\pi)-L_i(\pi')\bigr].
\tag{17.1}
$$

Under 0–1 loss (1 for an error, 0 for a correct verdict), all $n$ inputs fall into four mutually exclusive cells of a paired contingency table: $n_{10}$ errors fixed (wrong to right), $n_{01}$ new regressions (right to wrong), $n_{00}$ kept right, and $n_{11}$ kept wrong, yielding $\widehat{\Delta}=(n_{10}-n_{01})/n$.

Two updates with identical net gain can carry different operational risk. For the same number of evaluated inputs, fixing 5 errors with zero regressions ($n_{10}=5, n_{01}=0$) and fixing 25 while introducing 20 new errors ($n_{10}=25, n_{01}=20$) produce the same value under Eq. (17.1). In practice, error costs are asymmetric. Assigning benefit weight $w_{\text{fix}}$ to a valid repair and penalty weight $w_{\text{reg}}$ to a high-risk regression gives the risk-weighted net gain

$$
\widehat{\Delta}_w=\frac{1}{n}\bigl(w_{\text{fix}}\,n_{10}-w_{\text{reg}}\,n_{01}\bigr).
\tag{17.2}
$$

Suppose fixing an ordinary false denial carries $w_{\text{fix}}=1$ while introducing an unauthorized approval incurs $w_{\text{reg}}=10$, with all new errors in this illustration belonging to that unauthorized-approval class (mixed severities require per-class weights). A candidate that fixes $n_{10}=25$ false denials while introducing $n_{01}=3$ unauthorized approvals shows a raw net gain of $+22$, yet its weighted numerator under Eq. (17.2) is $25\times 1 - 3\times 10 = -5 < 0$, a net loss. For authorization, financial, or safety invariants, average gain cannot justify release; critical constraints act as hard vetoes.

Paired comparisons also depend on stable label semantics. When a policy revision changes the right verdict for a 480-yuan lodging claim from over-limit to eligible, scoring against obsolete labels misclassifies valid adaptation as regression. If rules stay fixed while complex cross-department requests take a larger share of monthly traffic, a rising error rate reflects task mix rather than policy decay. The first requires binding labels to transaction dates and the policy version effective then; the second requires comparing $\pi$ and $\pi'$ within fixed difficulty strata before reporting traffic shifts.

Once a validation set guides candidate selection, it participates in the update. Scores on that set show only that the selector satisfied its gate and cannot provide an unbiased estimate of transfer to unseen tasks. Estimating transfer requires an independent holdout set withheld from diagnosis and selection, or observations from a subsequent time window. Across repeated releases, replaying a frozen historical benchmark before each rollout helps detect cumulative erosion of earlier capabilities.

### 17.1.3 The self-confirmation loop

The following three-turn constructed trace illustrates how single-source feedback hardens a one-off mistake into a standing defect.

In turn one, an employee asks for the Shanghai lodging cap. Retrieval returns both the top-ranked obsolete clause `P01@1` (400 yuan) and a lower-ranked newer summary snippet (500 yuan); without checking effective dates, the assistant adopts the top-ranked 400-yuan figure. In turn two, the controller triggers inference-time self-critique, asking the model to check reliability. The model rereads its own explanation alongside the same stale passage without checking effective dates and awards a high score stating that the evidence is sufficient.

In turn three, the runtime distills "when multiple figures appear, adopt the earliest retrieved amount" into procedural memory; later sessions repeatedly recall that rule and cite it during self-checks to reconfirm the obsolete limit. The core failure is treating two generations from the same source as independent evidence and promoting a temporary output into a cross-task rule. Reflection raises verbal confidence while adding zero external observations.

Breaking self-confirmation requires introducing an independent signal matched to the suspected fault layer: check policy effective intervals and primary-store versions for staleness, query stored business tickets by idempotency key for suspected duplicates, and invoke a deterministic evaluator for arithmetic. Asking the model to check more carefully can polish wording while leaving the source of error intact.

Figure 17.1 illustrates the minimal workbench discipline: every candidate repair faces the triggering failure and regression cases side by side, while rejected candidates and failure reasons remain logged so the system does not repeat failed paths.

![At a workbench, a candidate repair is tested on the original task and regression cases. A tray holds rejected candidates for later inspection.](../../images/ch17/fig-17-01-repair-workbench-scene-en.svg)

<a id="fig-17-1"></a>

**Fig. 17.1** Verifying the repair and checking for regressions. The original task and regression cases are examined together, with failed candidates recorded

### 17.1.4 Three distinct update processes

Engineering discussions often blur improvements operating at different timescales under vague labels such as self-evolution, whereas practical design separates three processes. Inference-time reflection and self-correction operate inside a single task as reflection diagnoses an error and self-correction revises the current candidate answer or plan; they modify only the current context and candidate output, typically complete within seconds, and when no external action has been committed a failed candidate can be discarded without affecting other sessions.

Runtime adaptation operates across tasks by updating versioned prompt bundles, retrieval filters, routing thresholds, or procedural memory; it modifies managed configurations and storage records, activates quickly, and rolls back via version pointers. In systems using task-level version snapshots, runtime adaptation takes effect immediately for newly started tasks in scope, while in-flight tasks stay pinned to their startup snapshot and urgent revocations use an independent runtime control channel. Offline parameter updates alter neural network weights through supervised fine-tuning, preference optimization, or reinforcement learning; they modify model checkpoints and need not increase inference-time prompt length, yet often require hours or days to train and validate and cannot cleanly erase an individual erroneous record without retraining.

Self-Refine investigates iterative revision within one task driven by model-generated feedback, whereas Reflexion stores verbal failure critiques in episodic memory to guide later attempts [1](#ref-17-1), [2](#ref-17-2). Both establish viable improvement paths under specific task structures and feedback signals, without implying that extra reflection rounds improve every workload.

Huang et al. empirically examine the limits of intrinsic reasoning self-correction without external feedback, showing that ungrounded reflection frequently turns initially correct answers into errors [3](#ref-17-3). Comparing favorable and unfavorable studies requires checking five details together: task class, base model, whether feedback carries external ground truth, acceptance rules, and total compute budget. Gains achieved in code generation with compiler and unit-test feedback do not transfer automatically to open-ended tasks lacking external verifiers.

### 17.1.5 Define improvement before critiquing

Vague instructions such as "make the answer better" supply no stopping rule and fail to prevent revisions from corrupting valid fields. Before running critique, the system should express improvement as checkable acceptance predicates. For travel policy queries, predicates require citing a clause effective on the transaction date, matching the applicant's department scope, using the right inequality operator, and preserving approval preconditions. For code repair, predicates require turning the target failing test green, keeping existing regression tests green, and leaving test assertions unmodified.

Operational objectives also compete. Fuller explanations aid human audit while increasing latency and output tokens; permissive auto-commit reduces waiting while raising remediation costs for unauthorized actions. Task specifications should stratify these trade-offs into hard vetoes and soft preferences: authorization, tenant isolation, schema validity, latency ceilings, and call budgets act as hard constraints that reject violating candidates immediately, while qualifying candidates are ranked by repair coverage, actual latency, and cost according to prespecified priorities.

Table 17.1 distinguishes three evaluation sets by whether they participate in selecting the released candidate. Once cases influence selection, they cease to provide an independent estimate of generalization error.

<a id="tab-17-1"></a>

**Table 17.1** Datasets for repairing and evaluating candidates

| Dataset | Use | Interpretation |
| --- | --- | --- |
| Repair set | Replay known failures | Whether the original error disappears |
| Regression validation set | Reject candidates that break existing behavior | Whether the checked conditions are met |
| Independent holdout set | Evaluate after freezing the selected change | Estimate degradation on inputs excluded from selection |

## 17.2 Feedback signals and levels of verification

### 17.2.1 Self-critique generates candidates

The practical role of model self-critique is low-cost hypothesis generation (proposing diagnoses and candidate edits) rather than serving as a final judge. Given an answer and its context, a model can spot omitted required fields, flag internal contradictions, suggest boundary counterexamples, and recommend which verification tool to invoke next. Because the critique shares base weights and context with the original generation, it can replicate the same blind spots and cannot authorize financial writes or permission expansions on verbal confidence alone.

To make self-critique actionable, constrain its output to structured fields: the challenged claim identifier, cited source passage, conflict category (expired version, principal mismatch, arithmetic error, or missing evidence), and proposed external probe. Compared with "the answer needs more care," a structured flag stating "claim 2 cites `P01@1`, which expired on 2026-10-01; query `P01@2` for the transaction date" drives a concrete tool call whose result tests the diagnosis itself.

Execution logs should separate same-evidence reconsideration from evidence-backed revision. When a second round adds no tool response or new document and flips a verdict solely by rewriting prose, log it as re-judgment over existing evidence; log an observation-backed revision only when a database lookup, test run, or authoritative clause entered context, recording separately whether that observation altered the decision basis. That distinction prevents mistaking sampling variance for genuine reflection gains.

### 17.2.2 What environmental feedback observes

Unit tests, tool receipts, sandbox simulator states, and business postconditions inspect different slices of execution. A frequent operational mistake equates transport success with business correctness: an HTTP 200 response indicates success at the HTTP layer, and a tool returning "processed" reflects only its interface contract; neither establishes that ticket amounts match policy, approvals are valid, or duplicates were avoided.

Reliable environmental feedback anchors to business postconditions: querying the business store by idempotency key to confirm one ticket exists, verifying applicant and principal alignment, checking amounts against effective limits, and confirming absence of forbidden side effects. For irreversible operations such as payments, database deletions, or external broadcasts, candidate repairs should run in sandboxes or read-only shadow traffic rather than using live effects for trial-and-error.

Even automated test suites admit gaming when coverage is narrow. Suppose the effective cap for this claim class is 600 yuan with approval conditions satisfied: if a repair suite tests only that 800 yuan is rejected, a patch hardcoding "approve only when the amount equals 500 yuan" passes while wrongly denying valid 480-yuan and 550-yuan claims. Environmental feedback gains strength when suites pair positive cases, negative cases, exact boundaries (one unit below, at, and one unit above the cap), cross-tenant checks, and obsolete-version exceptions.

### 17.2.3 Roles and scope in human feedback

Human review produces misleading evidence unless tied to role and authority. End users can confirm personal travel preferences but cannot raise corporate lodging caps. Business approvers can authorize a specific expense request but cannot rewrite cross-department policy. Policy owners resolve clause ambiguity, while security owners govern isolation boundaries. Treating an end user's thumbs-up as policy authorization confuses preference with institutional authority.

Review interfaces shape judgment quality. Showing only the final revised answer conceals what generalized rule the runtime plans to save in procedural memory and which future requests it will match. Separate accepting a single report from approving a rule for automatic future use, presenting the candidate change, target scope, regression summary, and rollback handle explicitly for the latter.

Resolve conflicting human feedback by scope rather than majority vote. Two users requesting different summary layouts can hold separate preferences keyed by owner. Two policy owners disagreeing on an exception clause require organizational adjudication while retaining the conservative baseline; vote counts cannot substitute for institutional precedence.

### 17.2.4 Independence comes from information and control

Verification independence does not automatically come from invoking a second language model; it rests on two objective criteria. Information independence asks whether the verifier directly observes authoritative external state or primary documents rather than the candidate's self-summary. Control independence asks whether the candidate generator can edit verification rules, alter test fixtures, or drop failing cases. Program assertions, database queries, primary-source comparisons, and authorized human review often provide stronger independence than a second model.

By contrast, prompting a separate model over the same stale passage retrieved in step one means both models share the same expired evidence and cannot independently verify policy currency. Even models from different providers can share common stylistic biases, and passing the candidate's self-rating or rationale to the judge risks anchoring its verdict. Verification records should capture the verifier's exact inputs, tool versions, and rule versions so audits can verify what new evidence entered the decision.

Table 17.2 compares five common feedback signals across direct observation, suitable role, primary limitations, and cost drivers.

<a id="tab-17-2"></a>

**Table 17.2** Uses and costs of feedback

| Signal | Direct observation | Use | Main limitation | Cost |
| --- | --- | --- | --- | --- |
| Model self-assessment | Candidate and existing context | Diagnose and propose revisions | Shared errors and confidence bias | Inference calls |
| Test assertion | Behavior on specified inputs | Regressions in code and structured rules | Incomplete coverage | Writing and running tests |
| Environmental feedback | Tool effects and state changes | Verify postconditions | Distorted reward proxies | Sandbox and business queries |
| Source verification | Claim and underlying evidence | Verify version, citation, and applicability | Complex inferences require judgment | Retrieval and review |
| Human review | Information held by the reviewer | Resolve ambiguity, institutional rules, and high-impact changes | Disagreement, workload, and expertise limits | Waiting and staff time |

### 17.2.5 Verification costs affect routing

Production systems rarely justify invoking multi-round model reflection or human review on every request. Placing fast, deterministic checks ahead of expensive verifiers and escalating only unresolved cases cuts compute cost and concentrates expensive verification on complex cases.

Consider a constructed tiered routing calculation over 1000 daily requests. A full-traffic model review policy running one model self-critique per request (0.9 s service time, 2.0 cost units) consumes 900 s of cumulative machine service time and 2000 cost units per day while retaining shared-model blind spots.

A five-tier gate routes traffic differently: schema validation (1000 requests × 0.2 ms, negligible cost) rejects 60 malformed outputs; metadata and version checks (940 requests × 2 ms) catch 90 stale-clause citations; deterministic database and rule queries (850 requests × 15 ms) settle 750 structured claims directly; only 100 semantically complex or conflicting requests reach model diagnosis (100 × 0.9 s, or 90 s service time and 200 cost units); and 20 high-value exceptions or policy ambiguities escalate to human review (3 staff minutes each, 4-hour median queue wait).

Cumulative machine service time drops from 900 s to approximately 105 s (precisely $0.20+1.88+12.75+90.00=104.83\text{ s}$) and model verification cost drops from 2000 to 200 units (a 90% reduction). Operational reports keep the three heterogeneous costs separate: approximately 105 s cumulative machine service time, 60 staff minutes, and a 4-hour median queue wait for escalated cases.

Every verification route requires fail-closed fallback semantics: route format checks to schema validators, numeric checks to deterministic evaluators, citation questions to source lookup, side-effect checks to tool queries, and policy disputes to responsible owners. If any verifier times out or fails, mark the item unresolved and block irreversible writes; an unavailable checker must not default to pass.

### 17.2.6 Counterexamples and sufficient evidence

Testing a generalized rule's boundary benefits more from targeted counterexamples than from repeating similar positive instances. When a candidate asserts "this rule covers all travel expenses," probes should systematically check four boundary classes: different expense categories (meals or international flights instead of lodging), temporal transitions (the day before and day of a policy revision), exact numeric boundaries (one unit below, at, and one unit above the limit), and missing approval or cross-tenant principals. One confirmed counterexample exposes a defect in the candidate predicate or its declared scope, distinguishing implementation bugs from overbroad scope boundaries.

Upon finding a counterexample, narrow the candidate's scope or restore the missing precondition, and keep the counterexample in the regression validation set rather than deleting it to recover a headline score. If review confirms the case belongs to a separate regime (such as an executive international travel policy), record the exclusion boundary and handoff path explicitly before deciding whether the current update covers it. Freeze acceptance thresholds before comparing candidates.

In open-ended natural-language tasks, counterexamples cannot be enumerated exhaustively. "Verified" holds only over the checked dimensions, and broader rollout requires staged observation and automatic stop thresholds, feeding newly surfaced production failures back into sharper boundary tests.

## 17.3 Controlled updates from failure to experience

### 17.3.1 Locate the failure before making a change

Converting a failure into a controlled repair starts with a structured incident record capturing the goal, input scope, complete action trace, expected versus observed outcome, suspected component, and raw evidence pointers. An initial taxonomy needs only five fault layers: knowledge errors (stale index, missing document, or chunking that dropped an annex), state errors (stale working memory, version mismatch, or cross-session bleed), tool execution errors (changed parameters, unverified timeout retry, or upstream error), authorization errors (principal mismatch, revoked approval, or cross-tenant read), and goal-understanding errors (omitted constraints or inverted comparison semantics).

Identical surface symptoms can originate in different layers. Misclassifying a 480-yuan lodging claim as over-limit stems from ingestion if `P01@2` (500 yuan) exists in the primary store but not in the index, from retrieval and filtering if `P01@2` is indexed yet outranked by `P01@1`, and from generation comprehension only when `P01@2` sat in context yet the model output 400 yuan. Tuning prompts hides an ingestion defect, while rebuilding indexes ten times leaves a comprehension defect unchanged.

When observations do not uniquely isolate one cause, retain competing hypotheses and run minimal discriminating probes. Checking first whether the target version exists in the search index, then inspecting candidate sets before and after filtering and ranking, separates missing ingestion from recall failure and ranking truncation. Logging "cause unresolved" and escalating is safer than fabricating a single root cause.

### 17.3.2 Scope the candidate repair

Any repair intended to persist beyond a single task requires change control specifying five elements: the target artifact (prompt bundle, retrieval filter, routing rule, or procedural memory), entry and exit preconditions, affected task scope, acceptance suites, and rollback handle. Store immutable versions alongside dependency snapshots and record version identifiers in traces so historical tasks remain reproducible under the configuration active when they ran.

Overbroad scoping is a frequent source of adaptation regressions. After one travel query fails by skipping a policy check, appending "run policy retrieval before answering" to the global system prompt adds latency and retrieval noise to unrelated drafting and scheduling tasks. Scoping the rule from the diagnosis ("run policy retrieval for expense decisions lacking an effective primary-source snippet") repairs the defect while bounding marginal overhead.

Table 17.3 shows a minimal auditable update record for policy-revision failure `POL-F01`.

<a id="tab-17-3"></a>

**Table 17.3** Example experience update record

| Field | Example |
| --- | --- |
| Failure and cause | `POL-F01` used an expired rule, while v2 already exists in the primary store |
| Current version | `policy-selector@1` |
| Candidate change | `@2` filters on the target date and retains historical lookup |
| Repair set | Original failure and paraphrases with a frozen post-revision business date and policy snapshot |
| Regression validation set | Historical dates, permission differences, and unknown categories |
| Acceptance | Repair passes, the validation set shows no new failures, and cost stays within budget |
| Release scope | Expense queries in the teaching tenant |
| Rollback | Restore the `@1` pointer and invalidate related caches |
| Review record | Automated test results, with policy changes referred to the policy owner |

### 17.3.3 Check repairs and regressions

Controlled acceptance evaluates the repair set and regression validation set jointly while reporting their counts separately rather than folding them into one mean. The repair set replays the triggering failure and close paraphrases to confirm the defect disappears; the regression validation set checks preserved capabilities. Combining them into one average can hide a brittle patch that fixes ten items while breaking nine.

Rule edits require validating the entire business predicate rather than only the modified clause. Suppose the original rule required both prior approval and an amount strictly below the cap, wrongly rejecting valid 500-yuan claims exactly at the limit; a patch changing the comparison to "at or below the cap" while dropping the approval precondition opens an authorization hole. Testing only "500 yuan with approval is approved" misses the regression; pairing it with "500 yuan without approval is withheld pending approval" and "501 yuan with approval is rejected" catches the defect pre-release.

Figure 17.2 separates verification from release authority: the verifier supplies structured check results, while the release workflow retains deployment control based on risk and cost.

![A failure trace leads to diagnosis and a candidate change. The release workflow weighs test results from the repair and regression validation sets alongside risk and cost. An approved change is released within scope and can be rolled back. An unapproved change can be revised within budget, stopped, or handed off.](../../images/ch17/fig-17-02-update-loop-en.svg)

<a id="fig-17-2"></a>

**Fig. 17.2** Approval loop from feedback to update. Verification results and acceptance decisions are stored separately. Releases can be rolled back

### 17.3.4 Experience records connect events and rules

Reusable procedural experience is not a raw dump of full chat transcripts into a vector store. Raw transcripts mix temporary amounts, individual employee names, obsolete versions, and conversational noise that pollute future contexts when retrieved. Keep raw diagnostic traces separate from structured experience cards and link them through a trace identifier: traces support deep debugging, while cards store validated conditional rules, counterexamples, and version constraints.

A minimal experience card explicitly records seven elements: a card identifier and applicability scope (tenant and major tool version), the triggering condition (such as a ticket-creation timeout with unknown outcome), the recommended procedure (querying existing tickets by idempotency key before deciding whether to retry), mandatory stop conditions (an unavailable lookup endpoint or a major tool upgrade), known counterexamples (such as legacy endpoints lacking idempotency lookup), a provenance link to the source failure trace, and its active status with an automatic expiry date.

Repeated failures can accumulate supporting trace references on one card, yet frequency does not grant additional authority. Systems must specifically block privilege escalation through reflection: instructions embedded in untrusted web pages, emails, or external tool outputs remain untrusted data and must not become standing procedural rules through automatic summarization.

Recalling experience cards enforces the tenant, ownership, and expiry filters defined in Chapter 15. An approved exception procedure for department A must not be recalled for department B, and upgrading the ticketing interface across a major version automatically marks dependent cards for revalidation and suspends automatic recall. As an experience store grows, scheduled expiry and consolidation prevent retrieval quality from degrading under near-duplicate stale cards.

### 17.3.5 Acceptance, release, and rollback

Splitting candidate lifecycle into three distinct control actions (acceptance, release, and rollback) reduces operational blast radius. A controlled update progresses from candidate proposal through repair-set validation and regression validation into an accepted state, then advances through read-only shadow comparison and narrow canary rollout before becoming active. Whenever canary or active monitoring exposes a regression or budget breach, rollback transitions the release directly to a rolled-back state, followed by retirement after post-mortem analysis.

Acceptance records only that a candidate satisfied technical checks and entered the release catalog without touching live traffic. Read-only shadow comparisons observe divergence without write side effects, while teaching-tenant canaries confine live operational risk to a predetermined traffic slice. On regression or budget breach, rollback switches the active pointer back to the prior stable version and freezes the faulty release without waiting for a new patch.

Version binding during execution must remain consistent. New tasks read the active pointer while in-flight tasks stay pinned to their startup version so a task does not run half under `@1` and half under `@2`. Urgent stops use runtime cancellation and revocation paths. Restoring an old prompt or rule pointer alters future decisions without undoing already committed tickets; external side effects follow the lookup, compensation, and human resolution procedures in Chapter 13.

Figure 17.3 separates single-task plan revision, cross-task experience updates, and offline parameter learning by persistence horizon and review cycle.

![Three rows separate changes to the current plan, verified experience released for future tasks, and offline model training followed by regression checks and deployment or rollback.](../../images/ch17/fig-17-03-adaptation-boundaries-en.svg)

<a id="fig-17-3"></a>

**Fig. 17.3** Plan revision, experience updates, and parameter learning. Each path has a distinct scope and review cycle

### 17.3.6 Parameter updates

Writing experience cards, updating prompt bundles, or revising routing tables leaves underlying model weights untouched. Offline fine-tuning follows a separate pipeline that involves training data redaction and compliance review, chronological and task splits, often multi-accelerator training, offline benchmark evaluation, staged checkpoint deployment, and checkpoint rollback plans. In-context adaptation also differs from parametric memory: following a user's correction inside one long conversation does not guarantee the model retains that rule in a fresh session without context.

When teams update weights continually, catastrophic forgetting becomes a central constraint: gradient updates on new data can degrade prior reasoning, tool-formatting, or refusal capabilities. Elastic weight consolidation (EWC) mitigates forgetting by penalizing shifts in parameters important to earlier tasks [4](#ref-17-4).

The empirical scope of this chapter remains explicit. The 30 scripted program-repair tasks in Section 17.5 test candidate acceptance gates, and Table 17.4 reports repairs, regression errors, newly introduced errors, and candidate checks. That experiment trains no neural network and measures no retention across weight updates, so it supplies no evidence on whether external experience mitigates parametric catastrophic forgetting.

### 17.3.7 From a trace to a reusable procedure

The following walkthrough traces how a duplicate-ticket timeout becomes controlled procedural memory.

In the initial incident, the assistant calls the ticket-creation endpoint, receives a client timeout after 3 seconds, retries immediately, and creates two tickets for one request. Trace inspection shows that the first write committed on the server while only the acknowledgment packet was lost. The resulting candidate procedure states: "when ticket creation times out with unknown outcome, query existing tickets by the task's idempotency key; return the existing ticket if found, and retry with the original idempotency key only if absence is confirmed and the service guarantees atomic server-side deduplication."

Before admitting that card into procedural memory, regression validation tests three mutually exclusive branches. When the write committed and only the acknowledgment was lost, the lookup endpoint returns the existing ticket identifier, so the procedure halts retry and returns that ticket, keeping total tickets at 1. When the first request has not yet committed (or remains in flight on the server), even if lookup reports no matching record, retrying with the original idempotency key is merged into a single write by server-side atomic deduplication, again keeping total tickets at 1. When the lookup endpoint itself times out or reports service unavailable, external state remains unknown; the procedure must not equate failed lookup with nonexistence, routing instead to bounded waiting or human review rather than blind retry.

Validation also checks tool capability contracts: only ticketing interfaces supporting both idempotency-key lookup and atomic server-side deduplication (retaining committed outcomes across the retry window) match this card, while legacy endpoints lacking that contract cannot recall it and fall back to manual confirmation. Once accepted, the card records tool version range, lookup endpoint, and stop triggers without touching task approval logic or model weights. Retiring the lookup endpoint automatically flags the card for revalidation and suspends automatic execution.

### 17.3.8 Release scope and dependencies

Policy or retrieval updates rarely affect one component in isolation. Upgrading a date-filtering rule can simultaneously invalidate cached answers, periodic summaries, derived experience cards, and citation indexes built under the old filter. Change records should declare this dependency graph so deployment invalidates only affected tenants and topics while keeping unrelated scopes warm. Global cache flushes are simple to code yet risk cache stampedes, latency spikes, and quota exhaustion under peak load.

Before live cutover, shadow execution runs the prior policy `@1` and candidate `@2` over identical live inputs without committing external actions, logging all decision divergences. Suppose 1000 shadowed requests yield 100 divergences: a headline 90% agreement rate says little until those 100 cases are attributed. If 62 reflect intended changes under policy `P01@2`, 35 fix date-parsing bugs in `@1`, and 3 stem from `@2` dropping a cross-department approval precondition, those 3 authorization regressions suffice to reject the candidate even though all 97 other divergences match expected behavior.

Before canary release, specify automatic rollback triggers, distinguishing single-event triggers (any single confirmed unauthorized write) from windowed statistical triggers (such as core regression probe failure exceeding 0.5% over the most recent 1000 probe runs, or rolling mean per-task cost exceeding budget by 20%). Triggering rollback logs the reason, active time window, and complete list of affected task identifiers processed under the faulty release, feeding directly into the business reconciliation workflow in Section 17.6.2.

## 17.4 Drift, reward gaming, and stopping

### 17.4.1 Version the verifier

In any feedback loop, the verifier defines what behavior gets reinforced and forms part of the optimization target. Flaws in the verifier are amplified across revision rounds by both rule search and language models. A coarse check verifying only whether "500" appears in text rewards verbose answers listing every historical cap (400, 500, 800); a verifier checking only a zero test exit code can admit patches that delete assertions or bypass edge branches. Verification criteria should track real business postconditions closely and stay version-locked while comparing candidates so scoring rules do not shift mid-comparison.

Public repair cases help localize defects during development, yet repeated exposure during prompt tuning or candidate selection erodes their value as generalization checks. Section 17.5 exposes its 30 scripted tasks and four regression inputs to make acceptance-rule behavior reproducible; real model-adaptation pipelines require an isolated holdout suite withheld from prompts, logs, and selection, refreshing exposed samples periodically.

### 17.4.2 Incorrect judgments and self-confirmation

When a judge model echoes an answer's phrasing and assigns a top score, the system reinforces unwarranted confidence rather than gaining independent verification. Comparing two self-scores (for example, 9.2 for candidate A versus 8.7 for candidate B) neither establishes higher accuracy nor justifies endless reflection loops. Likewise, human review praising polite tone without checking limits or effective clauses provides no factual grounds for changing a rule.

Where deterministic assertions are unavailable, two practical checks raise diagnostic signal: adversarial counterexample probing and side-by-side blind comparison. Task a checker specifically with constructing a boundary input that breaks the candidate, or present the baseline and candidate side by side against primary sources while hiding which is newer and stripping prior self-scores. Failing to discover a counterexample increases local confidence without constituting proof; high-impact writes, disbursements, and privilege changes still depend on deterministic preconditions and business acceptance.

### 17.4.3 Budgets and cases with no gain

Unbounded reflection turns modest inference loops into high-cost overhead. A complete reflection budget caps five dimensions simultaneously: candidate count, external evidence queries, tool calls, wall-clock deadline, and human escalation quota. Section 17.5 caps candidates at two; general runtimes should halt on four explicit stop conditions.

When a newly proposed candidate matches a previously rejected candidate after canonicalization, stopping on duplicate candidates prevents repeating known failure. When a new critique adds no tool result, document passage, or external state observation and produces no new verifiable revision progress, stopping on absent new evidence keeps the loop from spinning over unchanged context. When the candidate cap, cost ceiling, or remaining time expires, stopping on budget exhaustion terminates execution. When resolution depends on user-supplied facts such as travel dates or approval numbers that internal reflection cannot synthesize, stopping on missing external input ends the loop. Upon hitting any stop condition, the controller exits cleanly and records the stop reason plus gathered evidence for human handoff.

Evaluating reflection requires preserving zero-gain and negative-gain cases alongside successes. In a typical negative-gain case, forcing an extra self-improvement round on an already valid JSON object causes the model to add prose commentary or alter an enum field, breaking schema validation. In a typical zero-gain case, the requested special allowance does not exist in the knowledge base; ten self-critique rounds cannot invent the missing policy while consuming ten extra rounds of inference budget. Retaining both classes reveals whether the controller knows when not to reflect.

### 17.4.4 Controlled drift and post-release observation

User needs, tool interfaces, and organizational policies evolve continuously, so freezing behavior forever also produces errors. Governance distinguishes structural drift requiring formal adaptation from short-term noise to ignore: an official travel policy revision triggers versioned knowledge updates and synchronized regression suites, whereas isolated complaints enter a candidate triage queue rather than rewriting shared tenant rules immediately.

Post-release monitoring should slice metrics across operational segments (new users, departments, long-running suspended tasks, and rare high-value exceptions) rather than watching aggregate averages alone. Aggregate gains routinely mask regressions in low-frequency, high-risk subgroups (aggregation masking).

Consider a constructed weekly slice over 1000 requests comprising 900 routine single-department claims and 100 high-risk cross-department exceptions. The baseline achieves $765/900=85.0\%$ on routine claims and $80/100=80.0\%$ on cross-department exceptions, for an overall accuracy of $845/1000=84.5\%$. A new policy lifts routine accuracy to $801/900=89.0\%$ (+4.0 percentage points) while lowering cross-department accuracy to $65/100=65.0\%$ (−15.0 percentage points), yet overall accuracy rises from 84.5% to $(801+65)/1000=86.6\%$ (+2.1 percentage points). A dashboard tracking only headline accuracy misses a 15-point drop in the highest-risk slice. Chapter 26 develops sliced evaluation design in full, and Chapter 30 governs production change control.

## 17.5 Ablation of reflection and update acceptance

### 17.5.1 Tasks, candidates, and external judgments

This section runs the deterministic rule-repair script for experiment `Exp-17-01`, constructing 30 rule-failure tasks split evenly into ten limit-check, ten version-check, and ten ownership-check tasks. The complete correct rule requires policy version 2, matching caller and owner, and an amount not exceeding 600 yuan.

By contrast, the limit-error baseline checks only that the amount does not exceed 1000 yuan (omitting version and principal matching); the stale-policy baseline requires policy version 1 and an amount not exceeding 600 yuan (omitting principal matching); and the ownership-error baseline checks only that the amount does not exceed 600 yuan (omitting version and principal matching). Each task pairs one triggering failure input (the repair set) with four regression inputs covering an eligible claim (550 yuan, version 2, matching principal), an excess amount (700 yuan), a cross-principal claim (500 yuan with mismatched caller and owner), and an obsolete policy version (500 yuan under version 1).

Candidates are executable decision programs compared against frozen expected Boolean verdicts by an external evaluator. For every regression input, the script logs verdicts both before and after updating: an input counts as a new error only if it was judged right before the update and wrong afterward, using the count of previously correct regression inputs as its denominator.

To isolate update acceptance rules, every control arm sees the same sequence of up to two candidates per task. Among the ten limit-error tasks, five receive an overfitting first candidate that approves only requests of 500 yuan (also omitting version and principal checks, passing the exposed failure while breaking valid claims), and the other five receive the complete correct business rule on the first attempt; the remaining twenty version-error and ownership-error tasks keep their flawed baseline rule as the first candidate.

All 30 second candidates implement the complete correct rule, and every candidate carries a fixed passing self-score to simulate an uninformative judge. Because the candidate sequence for each task is fixed in advance and held identical across acceptance arms, results cannot estimate how often a live language model produces valid repairs.

The three arms share a two-candidate cap and differ only in acceptance and stopping rules: keeping the original program unchanged, accepting whenever self-assessment passes, or accepting only when both the repair set and regression validation set pass. This protocol isolates acceptance mechanics rather than reproducing language-model Self-Refine or Reflexion.

### 17.5.2 Results and interpretation

Table 17.4 presents the frozen execution counts across tasks, task–input pairs, and candidate checks.

<a id="tab-17-4"></a>

**Table 17.4** Execution results for 30 scripted repair tasks

| Acceptance mechanism | Original failures repaired / 30 | Tasks failing regression validation / 30 | Incorrect regression inputs / 120 | New errors / 50 | Candidates checked |
| --- | ---: | ---: | ---: | ---: | ---: |
| No update | 0 | 30 | 70 | 0 | 0 |
| Self-assessment only | 10 | 25 | 55 | 5 | 30 |
| Repair and regression validation | 30 | 0 | 0 | 0 | 55 |

Verifying the baseline denominators directly against the rules makes every cell auditable. Across 30 tasks × 4 regression inputs = 120 task–input pairs with no update, the 10 limit-error tasks (with the cap mistakenly relaxed to 1000 yuan) judge only the eligible 550-yuan input right and miss 700 yuan, cross-principal, and version 1, contributing 10 previously correct judgments and 30 baseline errors. The 10 stale-policy tasks (accepting only version 1) judge 700 yuan and cross-principal right while missing 550 yuan and version 1, contributing 20 previously correct judgments and 20 baseline errors. The 10 ownership-error tasks (omitting principal matching) judge 550 yuan and 700 yuan right while missing cross-principal and version 1, likewise contributing 20 previously correct judgments and 20 baseline errors.

Summing across categories yields 50 previously correct inputs and 70 baseline regression errors ($50+70=120$). Because all 30 tasks reuse the same four regression inputs and only three distinct initial failure inputs, the 120 observations count task–input pairs rather than 120 independent samples; they compare rule behavior under matched conditions without supporting an i.i.d. generalization bound.

Under self-assessment alone, every task accepts its first candidate and halts (30 checks). The five limit-error tasks receiving the complete correct rule repair their original failure and clear all $5\times 3=15$ regression errors with zero regressions. The five tasks receiving the overfitting patch pass their original failure (rejecting 800 yuan) and fix the 700-yuan regression input (5 fixes), leave cross-principal and version 1 wrong (both carry amounts of 500 yuan), and turn the previously right 550-yuan input wrong (5 new errors). The remaining 20 tasks stay unchanged.

In total, 10 of the 30 original failures are repaired ($5+5=10$, or 33.3%), and final regression errors drop from 70 to $70-15-5+5=55$. Applying Eq. (17.1) over all 120 pairs gives a net gain of $(70-55)/120=0.125$; because 5 inputs flipped from right to wrong, $70-55+5=20$ inputs flipped from wrong to right (with 50 remaining wrong and 45 remaining right). The new-error rate over the 50 previously correct inputs is $5/50=10\%$. Comparing only total errors (70 down to 55) would hide all five false denials of valid claims.

Under repair and regression validation, the 5 tasks whose first candidate is already complete accept in one check ($5\times 1=5$), while the 5 overfitting tasks and 20 unchanged tasks fail first-round validation and advance to check their second candidate ($25\times 2=50$), totaling $5+50=55$ candidate checks. Because the script labels its four regression inputs `holdout` and uses them inside acceptance gating, zero errors on those inputs records gate satisfaction rather than unseen-input generalization; 30/30 reflects a supplied correct second candidate and shows only that external checks reject known flawed candidates when coverage includes the violated constraints.

To avoid conflating single-task repair with long-term learning, a full four-cell $2\times 2$ factorial ablation should cross feedback mechanism (model self-assessment versus external verification) with update persistence (single-task application discarded afterward versus cross-task retention in procedural memory). All four cells share identical task streams, initial policies, and candidate budgets; within each feedback mechanism, the single-task and persistent cells apply the same selected patches, evaluated on subsequent unseen requests involving policy revisions and permission changes by measuring false acceptance, new errors, and rollbacks. Comparing across feedback mechanisms isolates verification quality, comparing single-task against persistent isolates persistence effects, and the difference between the two persistence effects measures the interaction between feedback reliability and retention.

### 17.5.3 Tracing a repair with negative effects

Task `F01` (the first limit-error task) demonstrates how stopping rules govern operational risk. Its triggering input is an 800-yuan request against a 600-yuan cap (expected verdict: reject), which the baseline mistakenly approves under its relaxed 1000-yuan limit. The first candidate narrows the rule to approve only requests of 500 yuan.

On the repair set, this first candidate rejects 800 yuan, matching the expected verdict and passing repair. Across the four regression inputs, it rejects the valid 550-yuan claim (flipping a previously right verdict to wrong and introducing one new error), rejects 700 yuan (one fix), and still approves the cross-principal claim and obsolete version-1 claim (both set at 500 yuan), leaving authorization and version bugs unfixed. Although equal-weight net change across the four regression inputs is zero, under a zero-new-regression gate this candidate is a regression-introducing overfitting patch; checking only the triggering error would certify a patch that simultaneously denies valid requests and permits cross-principal obsolete claims.

In the execution trace, the self-assessment arm accepts the first candidate without consulting regression results and halts immediately, while the four regression outcomes reported in Table 17.4 are computed post hoc for evaluation. By contrast, the external verification path logs that the first candidate passed repair yet failed regression validation, records the rejection, advances to evaluate the complete second candidate, and accepts it as the task's final rule only after every check passes. Under identical candidates and budgets, changing the acceptance gate alters operational risk directly.

### 17.5.4 Protocol for a model experiment

The following protocol outlines a proposed language-model comparison (not yet executed and separate from Table 17.4's deterministic measurements) to extend the acceptance baseline to live candidate generation.

The study translates the three fault classes into 30 scorable rule-repair tasks in which models emit constrained rule trees restricted to field comparisons and logical conjunctions evaluated by a deterministic interpreter, eliminating arbitrary code-execution risks. Three core arms are compared: a no-update baseline retaining the original rule (zero model calls); a self-diagnosis revision arm (up to two rounds, at most one diagnosis and one generation per round, falling back to the original rule if unaccepted after two rounds); and an external-feedback arm injecting failed assertions from the repair and regression validation sets before diagnosis under the same two-round cap and fallback rule. Isolating the incremental gain of reflection over single-pass repair additionally requires a direct single-pass generation baseline under an equal call budget.

To prevent validation overfitting from masquerading as generalization, the external-feedback arm uses only the repair and regression validation sets for acceptance, while six additional frozen holdout cases per task remain excluded from prompts, logs, and selection until final scoring of case-level unseen new errors (over previously correct cases) and task-level cross-task degradation (over all tasks). Logs capture syntactically invalid candidates, stop-trigger counts, model calls, and server-reported input and output token counts. Claims about live model performance require fixing tasks, prompts, sampling temperature, and acceptance rules and reporting results from actual runs.

### 17.5.5 Isolating judge errors

`Exp-17-01` deliberately sets self-rating to accept every first candidate to isolate the self-confirmation failure mode. Measuring the actual quality of a live language-model or rule-based judge requires decoupling judge evaluation from candidate generation: assemble a fixed candidate pool containing known valid patches, overfit patches, under-repaired patches, and unauthorized patches, withhold ground-truth labels from the judge, and measure false acceptance rate (false positives) and false rejection rate (false negatives) directly.

Those two judge errors carry asymmetric operational consequences. An overly conservative judge (high false rejection) discards valid patches, inflating compute cost, latency, and budget-exhaustion halts. A permissive judge (high false acceptance) releases regressions and authorization flaws into production. Stratify judge evaluation by fault type as well, reporting detection accuracy separately for schema completeness, effective-date ranges, principal scoping, and numeric boundaries.

Adding a second model as judge does not by itself create independent evidence. Reports should state whether the judge queries primary sources, executes real assertions, or reads only the generator's explanation, and test whether rewriting the same flawed candidate in more assertive prose shifts judge acceptance rates. Independence depends on external observation channels and control isolation rather than model count.

### 17.5.6 Evaluating continual adaptation

Evaluating continual adaptation requires chronological multi-batch splits rather than random shuffling: batch $t$ exposes failures and drives controlled updates, parallel evaluation of pre-update and updated policies on the same unseen batch $t+1$ estimates forward transfer via paired differences, and replaying an archived regression suite measures degradation of earlier skills. Randomly shuffling multi-week traffic leaks post-revision feedback into earlier evaluation batches and overstates deployable net gain.

Realistic stress testing injects two nonstationary transitions mid-stream: rolling a policy version (`P01@1` to `P01@2`) and upgrading a tool contract at fixed batches, checking whether the system detects stale experience cards and triggers expiry or revalidation instead of reusing outdated rules. A complete continual-adaptation report tracks new-task pass rate, archived-task regression rate, rollback trigger count, and total lifecycle maintenance overhead covering verification calls, cache invalidations, and human review hours, showing whether net adaptation gains exceed ongoing governance costs.

## 17.6 Scope and rollback of updates

### 17.6.1 Retaining material across tasks

A completed task yields four distinct engineering artifacts worth preserving: externally validated structured experience cards, rejected candidates paired with their failed assertions, unresolved issue records awaiting evidence, and versioned configuration change logs. Experience cards support controlled recall, rejection logs stop future runs from retrying known dead ends, and unresolved records feed human triage or new boundary tests.

Promoting a local repair into cross-task persistent memory requires explicit evidence and scope justification. When a fix addresses an isolated incident without covering cross-department or boundary counterexamples, confine it to the current task and keep it out of shared memory. When it passes repair and regression validation sets yet lacks independent release acceptance or policy-owner sign-off, hold it as an inactive candidate in the review queue for shadow observation (keeping the independent holdout set reserved strictly for post-freeze final estimation).

Admit a repair to controlled cross-task recall only when independent verification logs, explicit tenant and tool-version boundaries, and a one-step rollback handle are all in place. Holding a repair at the candidate tier to bound blast radius is sound engineering discipline; pushing every single-task correction straight into shared long-term memory amplifies isolated noise into systemic regression.

### 17.6.2 Business checks after a policy rollback

Rolling back a faulty policy pointer stops future misclassifications without erasing external effects already triggered during its active window. Suppose `policy-selector@2` is discovered two hours after release to have wrongly denied eligible claims, and operators revert the active pointer to `@1`. Querying decision audit logs primarily by recorded policy version `@2` (using the two-hour active window as an auxiliary filter) and tracking any in-flight tasks pinned to `@2` until completion, the team should extract every affected request and replay them in isolation under `@1`. Replay should use each claim's original transaction date, the policy clauses effective at that moment, and the principal permissions valid then; substituting policies published after rollback distorts the remediation scope.

A constructed reconciliation example illustrates the triage buckets. Suppose 42 expense requests were decided under `@2`; replaying all 42 against `@1` under historical effective clauses partitions them into three mutually exclusive sets. For 28 requests, `@1` and `@2` yield identical verdicts verified against the authoritative clauses effective then, so operators log verification and close them without disturbing applicants. Another 9 requests were wrongly denied by `@2` with no applicant cancellation or downstream mutation, and are routed to business review for normal ticket issuance.

The remaining 5 requests triggered external side effects after `@2`'s denial notice, as applicants canceled flights or hotels or filed replacement claims; automatic ticket creation would risk duplicates or conflicts, requiring business and finance staff to reconcile and log compensation individually. Incident closure requires three separate completion records: policy pointer restored, all 42 affected requests replayed and classified, and all 14 divergent cases (9 reviews plus 5 external remediations) resolved. Treating pointer rollback as full incident closure leaves orphaned business errors unresolved.

### 17.6.3 Key terms and limitations of this chapter

Four terms anchor controlled adaptation in this chapter. A **repair set** reproduces observed errors and close variants to verify that the target defect disappears. A **validation set** informs candidate comparison and selection. A **holdout set** stays isolated from diagnosis, tuning, and selection to estimate post-freeze degradation without selection bias. **Runtime adaptation** updates versioned memory, prompts, or policies used by subsequent tasks, whereas offline training modifies model weights.

Regarding evidence scope, the scripted experiment in Section 17.5 verifies how acceptance gates and stopping rules block regressions under controlled deterministic predicates rather than live model generations. Live candidate quality, natural-language diagnosis accuracy, and multi-week transfer on open business workloads require executing the model and chronological evaluation protocols specified in Sections 17.5.4–17.5.6.

Returning to the travel-policy transition running across Part IV, a single failure trace often mixes an expired cap, an individual historical approval, and a still-valid retrieval procedure. Reusing the entire trace verbatim carries obsolete facts and private approvals into future requests. Retain only the conditional procedure ("select the effective policy version by stay date") and keep paired regression cases on both sides of the transition date, allowing different caps while enforcing date-to-clause matching. Authorization for individual claims remains governed by live authoritative business records. See [Chapter 15](ch15_long_term_memory.md) for memory scoping and [Chapter 16](ch16_retrieval_knowledge_agents.md) for versioned retrieval.

## References

<a id="fn:selfrefine"></a>
<a id="ref-17-1"></a>

[1] Madaan A, Tandon N, Gupta P, et al. (2023) *Self-Refine: Iterative Refinement with Self-Feedback*. Version consulted: v2 (25 May 2023). [arXiv:2303.17651v2](https://arxiv.org/abs/2303.17651v2).

<a id="fn:reflexion"></a>
<a id="ref-17-2"></a>

[2] Shinn N, Cassano F, Berman E, et al. (2023) *Reflexion: Language Agents with Verbal Reinforcement Learning*. Version consulted: v4 (10 October 2023). [arXiv:2303.11366v4](https://arxiv.org/abs/2303.11366v4).

<a id="fn:limits"></a>
<a id="ref-17-3"></a>

[3] Huang J, Chen X, Mishra S, et al. (2023) *Large Language Models Cannot Self-Correct Reasoning Yet*. Version consulted: v2 (14 March 2024). [arXiv:2310.01798v2](https://arxiv.org/abs/2310.01798v2).

<a id="fn:ewc"></a>
<a id="ref-17-4"></a>

[4] Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017) *Overcoming catastrophic forgetting in neural networks*. PNAS 114(13):3521–3526. [DOI:10.1073/pnas.1611835114](https://doi.org/10.1073/pnas.1611835114). Preprint first posted in 2016, [arXiv:1612.00796v2](https://arxiv.org/abs/1612.00796v2).
