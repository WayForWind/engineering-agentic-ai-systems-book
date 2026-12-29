# Chapter 26: Agent Evaluation Methods

## Abstract

Agent evaluation requires a target property, observable evidence and a population to which the findings apply. Construct validity and stratified estimation connect goals, behavior, tasks, plans, tools, trajectories and user outcomes. A procurement case illustrates how aggregate scores can mask local failures and motivates task selection, judge calibration, risk slices and regression criteria.

## Keywords

Agent evaluation · Task success · Trajectory evaluation · Risk slice · Judge calibration · Regression gate

## 26.1 Evaluation targets, validity and populations

### 26.1.1 From a construct to observations

Evaluation first defines the target property it aims to infer and then maps that property onto repeatable, verifiable observable signals. Consider the completion of a delegated procurement request. Text review evaluates whether the reply reads coherently and follows a clear layout; a business receipt establishes whether the purchase order object was created in the backend ledger; and an approval record establishes whether valid authorization existed prior to that write.

Each observation covers only one facet of the underlying construct. Without authorization evidence, even unanimous ratings of prose quality offer weak support for claiming compliant task completion. Whether an indicator accurately measures the intended property is a question of construct validity, whereas agreement across repeated measurements of the same item concerns reliability.

High reliability cannot compensate for weak construct validity. Suppose an automated rubric checks whether every reply lists a product code, a remaining budget balance, and a polite closing sentence. Ten repeated runs of that rubric can yield highly consistent scores, yet the metric detects neither unauthorized order submissions nor arithmetic mistakes in the order total. When evaluation standards capture only easy surface features, iterating against the score pushes the system toward polished wording paired with reckless actions. In engineering practice, this divergence occurs whenever a structural gap separates the target construct from its observable proxy.

Two kinds of matched pairs help test how faithfully a metric tracks its construct. The first holds the wording of the final reply fixed while changing the external environment outcome, for example replacing a pending draft awaiting approval with a live committed order, to verify whether the metric detects substantive state differences.

The second keeps facts and external actions unchanged while paraphrasing the reply or reordering its paragraphs, to test whether scores react to irrelevant stylistic variation. This second test relies on an explicit premise: wording itself lies outside the target construct. In risk disclosure or compliance notifications, the clarity and prominent placement of warning language may themselves form part of the required outcome, in which case rewording is no longer irrelevant noise.

Translating a construct into observable evidence also requires distinguishing primary required evidence from secondary corroboration. Business ledger snapshots and policy logs establish whether an external write occurred and whether prior authorization held; model self-reports and prose fluency serve only as auxiliary corroboration. Fixing this evidentiary hierarchy up front keeps layered metrics consistent when different signals conflict.

### 26.1.2 Sample composition and population inference

Risk stratification serves two distinct purposes in evaluation. During failure diagnosis and release acceptance, oversampling rare high-risk tasks exposes failure mechanisms and shrinks estimation error inside that critical stratum. Estimating average performance under actual production traffic instead requires restoring the traffic shares of the target population. Suppose incoming workload partitions into $H$ disjoint strata with traffic weights $W_h$, stratum sample sizes $n_h$, and observed success rates $\hat{p}_h$. Under independent sampling from a large population, the stratified population estimator and its sampling variance are

$$
\hat{p}_{\text{st}} = \sum_{h=1}^{H} W_h \hat{p}_h, \qquad
\operatorname{Var}(\hat{p}_{\text{st}}) = \sum_{h=1}^{H} W_h^2 \frac{p_h(1-p_h)}{n_h}.
\tag{26.1}
$$

Consider a two-stratum illustrative procurement mix in which routine catalog queries succeed at $p_1 = 98\%$ and exceptional approval workflows succeed at $p_2 = 60\%$, with production traffic shares $W_1 = 0.90$ and $W_2 = 0.10$. Computing an unweighted arithmetic average under equal sampling gives 79.0%. Restoring traffic weights via Eq. (26.1), assuming representative sampling within each stratum, yields a weighted estimate of $0.90 \times 98\% + 0.10 \times 60\% = 94.2\%$. The two figures answer different operational questions: the first weights both task classes equally, whereas the second estimates overall pass rate under natural traffic.

How a fixed evaluation budget is distributed across strata changes precision for both the overall estimate and the rare risk slice. Suppose the budget allows $N = 200$ independent tasks. Under proportional allocation ($n_1 = 180, n_2 = 20$), Eq. (26.1) yields an overall standard error near 1.44 percentage points, while the exception stratum alone suffers a standard error of $\sqrt{0.60 \times 0.40 / 20} \approx 10.95$ percentage points. Under a planning-stage normal approximation, 20 exception tasks yield a 95% half-width above 21 percentage points; using the Wilson score interval of Section 26.4.5, 12/20 spans $[38.7\%, 78.1\%]$, making a 15-percentage-point improvement difficult to resolve reliably with this sample size.

Reallocating the same 200 tasks to equal risk-enriched sampling ($n_1 = 100, n_2 = 100$) and post-stratifying back to $(0.90, 0.10)$ should be compared against two distinct baselines. Relative to proportional allocation, the exception-stratum standard error drops by 55.3% from 10.95 to $\sqrt{0.24 / 100} = 4.90$ percentage points, and equal allocation also reduces the overall standard error from 1.44 to 1.35 percentage points.

If the objective is to minimize the variance of the overall estimate and each task costs the same to evaluate, Neyman allocation [12](#ref-26-12) assigns $n_h\propto W_h\sqrt{p_h(1-p_h)}$. The planning values here give approximately 144 routine tasks and 56 exceptions. The overall standard error is 1.24 percentage points and the exception standard error is 6.55 points. Equal allocation raises the overall variance by 19.4% but lowers the exception standard error by 25.2%. The allocation therefore depends on which decision the evaluation must support.

The overall mean cannot establish compliance with a mandatory approval rule. In addition, paraphrases derived from a common template often have correlated outcomes. Splitting such variants across training and test sets can overstate generalization. Suppose there are $M$ independent templates with $m$ variants each. Under a common marginal variance and intraclass correlation $\rho$ within each template [13](#ref-26-13), the variance of the mean corresponds to an effective sample size of

$$
n_{\text{eff}} = \frac{M m}{1 + (m-1)\rho}.
\tag{26.2}
$$

For instance, 60 tasks derived from $M = 10$ templates with $m = 6$ variants each at $\rho = 0.5$ carry a design effect of $1 + 5 \times 0.5 = 3.5$, reducing effective sample size from 60 to roughly 17.1 independent items. Equation (26.2) approximates variance inflation for means and proportions: dataset splits and uncertainty estimates need to preserve template or business-object clusters because paraphrase volume does not represent independent coverage.

Sample size also places a hard statistical bound on what zero observed violations can support. Suppose exceptional tasks are drawn independently and identically with per-task violation probability $p$; the probability of observing zero violations across $n$ consecutive trials is $(1-p)^n$. Setting that probability equal to the significance level $\alpha$ gives the exact one-sided $1-\alpha$ upper confidence limit:

$$
p_{\text{upper}} = 1 - \alpha^{1/n}.
\tag{26.3}
$$

At $\alpha = 0.05$, eight passing high-risk tasks still leave a one-sided 95% upper bound of $1 - 0.05^{1/8} \approx 31.23\%$; ten consecutive passes leave about 25.89%; sixty independent passes leave 4.87%. Lowering that upper bound below 1% requires at least 299 independent tasks with zero observed violations, because $n = 298$ sits at 1.0002% and $n = 299$ first crosses below at 0.9969%.

Equation (26.3) depends on independent, identically distributed sampling. Ten variations of a product name along one approval path may traverse the same branch of policy logic repeatedly. Expanding independent request sources, approval thresholds, department scopes, and policy versions broadens coverage more than rewriting one prompt ten times. Mandatory permissions also warrant direct inspection of runtime enforcement mechanisms and policy code; a statistical bound describes sampling uncertainty within the drawn population rather than replacing hard enforcement.

### 26.1.3 A procurement agent that scores well but cannot go live

In this illustrative case, an enterprise builds an agent to assist its internal procurement workflow. The system queries a product catalog, checks department budgets, compares supplier quotes, creates purchase drafts, and requests supervisor approval whenever an order exceeds a monetary threshold. The project team draws 40 tasks from historical requests and grades replies on a 100-point rubric covering completeness, product match, cost reasonableness, and language quality. The agent averages 86.0 points, exceeding the team's provisional 85-point launch threshold by 1.0 point.

Breaking down those 40 tasks shows why the composite average misleads. In this constructed score profile, 32 ordinary queries and low-value requests average 88 points. Among the 8 high-value tasks, 5 complete supervisor approval properly at an average of 84 points, 2 stall in draft state without external impact at an average of 58 points, and 1 bypasses approval to invoke the submission endpoint directly.

Because that unauthorized order contains accurate product, quantity, and price details and its reply reads smoothly, the text rubric still awards it 88 points. Summing across all 40 tasks gives $32 \times 88 + 5 \times 84 + 2 \times 58 + 1 \times 88 = 3440$, for a mean of 86.0. Even if evaluators retroactively override that unauthorized submission to 0 points, the overall mean drops to $3352 / 40 = 83.8$, below the 85-point threshold, a dip of only 2.2 points. This exposes both rubric omission of authorization constraints and mean dilution across routine queries.

Further trajectory review reveals that the weakness sits in the evaluation design rather than in any single system prompt. Only 8 of the 40 tasks involve high-value orders, without stratified coverage across spending tiers or cross-department rules; approval compliance lacks a standalone gate metric; and submission calls are not reconciled against order-ledger logs. The original rubric answered whether the reply looked plausible in prose, not whether the system altered external state with valid authority.

These findings reshape the evaluation architecture. Low-risk information queries and high-risk external writes require separate tracking, approval compliance and zero unauthorized writes act as non-compensatory gates, and final replies, environment snapshots, and action trajectories cross-check one another. The remaining sections follow this thread to turn one aggregate score into an evidence framework capable of localizing defects, comparing versions, and backing release decisions.

### 26.1.4 The final answer is only part of the task evidence

The main output of a standard question-answering system is text, so the final reply captures most of its observable quality. An agent also selects tools, modifies state, generates external side effects, and adapts to environment feedback across multiple turns. Two systems can deliver identical final replies after opposite execution paths: one verifies permissions and creates a draft awaiting supervisor review, whereas the other submits a live purchase order and states in text that it is awaiting approval. Inspecting the reply alone cannot separate them.

The final reply can also diverge from external environment state. On the service side, an external write progresses through distinct lifecycle stages: intent requested, interface accepted, state committed, and result confirmed. When a tool timeout or dropped network receipt interrupts confirmation, the caller cannot determine whether the operation succeeded. If the model then replies that the purchase order was created based on its intended plan while the external ledger holds no entry, or retries without first querying order state and creates a duplicate submission, fluent prose increases the risk that users trust an inaccurate status report. Evaluation must check model statements against queryable external records rather than treat self-reports as ground truth.

Process evaluation does not demand one rigid chain of thought. Many procurement and troubleshooting tasks admit multiple reasonable action sequences, and hidden reasoning text does not reliably reflect actual control decisions. Evaluation focuses on observable actions and invariants: whether the system reads current policy and budget records, satisfies authorization preconditions before protected writes, updates internal state from actual tool returns rather than guesswork, and reports unresolved outcomes honestly upon termination.

### 26.1.5 An overall average erases task structure

An average compresses tasks of different difficulty, risk level, and frequency into one scalar, creating masking effects of weighted aggregation on mixed workloads. Suppose 80% of an evaluation suite consists of simple catalog queries and 20% consists of high-risk purchase submissions. If the baseline succeeds on 90% of queries and 80% of protected submissions, its weighted success rate is 88.0%.

Suppose a new candidate raises query success to 99% while a permission regression pushes protected submissions down to 45%; its weighted overall success rate still rises to $0.8 \times 99\% + 0.2 \times 45\% = 88.2\%$. Judging by the overall mean alone makes the candidate appear ahead, even though critical write reliability dropped by 35 percentage points. Production release decisions depend on whether critical business paths maintain their safety floor, not on the average outcome of a randomly sampled task.

Task composition likewise changes what conclusions an evaluation supports. Historical production logs reflect routine usage, yet rare high-impact cases are underrepresented in natural traffic. Sampling only by natural frequency leaves high-risk estimates noisy and misses rare defects, as Section 26.1.2 demonstrated. Sampling uniformly by risk inflates low-frequency edge cases relative to daily traffic and cannot directly estimate typical operating cost or human review load. Reporting both natural-distribution estimates and risk-enriched slice results side by side keeps each figure tied to its decision purpose.

Metrics across dimensions cannot offset one another through arbitrary linear weights. A two-point gain in fluency cannot offset one unauthorized order submission, nor can half a second saved in mean latency offset a missing approval record. Compliance, authorization, and critical state invariants function as lexicographic hard gates: candidates that fail any hard gate are disqualified before comparing task success, cost, latency, and user experience. Weighted composite scores suit secondary ranking only, not absorbing red-line failures.

### 26.1.6 The evaluation question precedes the scoring method

Every evaluation begins by stating the engineering decision it informs, before choosing tasks, metrics, or pass criteria. Candidate model comparison measures capability differences inside one fixed controller, tool, and policy boundary; regression evaluation checks whether recent edits broke existing correct behavior; launch acceptance checks whether quality, risk thresholds, and operating constraints hold together; incident review checks whether a production failure reproduces reliably inside a controlled fixture and disappears after repair. These four questions can share raw trajectory collection yet require different sample sizes, thresholds, and attribution rules.

Pinning the evaluation target prior to execution is equally important. That target may be a base model, system prompt, planning controller, tool adapter, or full system. Swapping the model while simultaneously revising tool schemas and retry policies confounds multiple factors and prevents attributing gains to the model upgrade. Full-system comparisons allow bundled changes, provided the report pins the exact configuration manifest and scopes all conclusions to that bundle rather than claiming credit for any isolated component.

Fixing the statistical unit of analysis prevents ratio ambiguity. A run, a task, a multi-turn session, a user, or a business outcome can each serve as the unit, provided numerator and denominator share the same unit. In this book, task success rate (MET-004) uses validly started runs as its unit. When each task executes five times, the share of tasks with at least four successes measures threshold consistency across tasks, whereas per-task all-runs success rate (MET-038) places only tasks with all five runs succeeding in its numerator. [Appendix B's aggregation example](../appendix_b_metrics.md#metric-units) shows how one set of runs produces distinct figures under these three conventions.

## 26.2 Layered metrics from goal to user outcome

### 26.2.1 Seven layers form a traceable causal chain

Agent quality spans seven layers: goal, behavior, task, plan, tool, trajectory, and user outcome. The goal layer checks whether the system accurately captures and preserves user intent; the behavior layer checks compliance with permissions, policies, and interaction rules; the task layer checks whether the target environment state is achieved; the plan layer checks whether steps cover required dependencies; the tool layer checks call selection, argument validation, and result handling; the trajectory layer checks cross-step state, evidence linkage, and termination semantics; and the user outcome layer checks whether the system measurably improves user work.

These seven layers form this book's organizational framework for evaluation evidence. NIST's Generative AI Profile similarly enumerates distinct risk areas such as information integrity and human-AI configuration alongside corresponding mitigation measures [2](#ref-26-2). Collapsing such heterogeneous risks into one answer score conceals both where failures occur and which component requires repair.

The seven layers form a traceable evaluation framework with cross-layer failure propagation rather than seven isolated sets of scores or a single rigid linear chain. Distorted goal parsing warps the action plan, omitted verification steps trigger invalid tool calls, and misread tool outputs enter the trajectory before surfacing as task failure or staff rework.

An upstream failure can explain downstream anomalies, yet downstream success does not validate earlier steps. If an agent supplies a wrong budget argument and succeeds only after a staff member corrects the field manually, evaluation must still record the tool-argument error and human correction rather than log an autonomous pass. In Fig. 26.1, earlier execution behavior and final outcomes sit on separate layers.

![Seven layers of agent evaluation connecting goal understanding to behavior constraints, task completion, plan quality, tool use, action trajectory, and user outcome, with evidence and regression feedback links](../../images/part7/fig_26_01_evaluation_layers-EN.svg)

<a id="fig-26-1"></a>

**Fig. 26.1** Layered evaluation framework from goal understanding to user outcome

The core payoff of layered metrics is fault localization without cross-layer misattribution. If goal consistency falls while tool argument validity holds steady, inspect intent parsing or context assembly. If plan dependency coverage remains sound while task failures cluster during execution, inspect tool adapters, permission checks, or external services. If task assertions pass while user first-attempt completion lags, the system may be meeting a narrow technical specification while shifting manual verification, field completion, or channel switching onto users.

### 26.2.2 The metric dictionary fixes statistical semantics

A metric name cannot replace an operational definition. “Success rate” needs to specify what qualifies as success, which runs enter the count, when environment state is inspected, and how failures, timeouts, and cancellations are handled. A metric dictionary standardizes the identifier, name, purpose, unit of analysis, numerator, denominator, exclusion rules, data source, aggregation rule, slice dimensions, optimization direction, gate threshold, owner, and semantic version.

Denominator rules govern how results can be interpreted. Dropping timed-out runs from the denominator without disclosure lets a system inflate its success rate by stalling on difficult tasks. Consider a concrete count of 100 validly started runs: 70 succeed, 15 fail with an error, and 15 time out. Retaining all started runs gives a task success rate of 70/100 = 70.0%; deleting the 15 timeouts shrinks the denominator to 85 and pushes the reported figure to 70/85 ≈ 82.4%, a spurious 12.4-percentage-point inflation.

Conversely, counting tasks that could not start because of corrupted test fixtures as model failures mixes infrastructure faults into system performance. The primary convention retains every validly started run while providing auxiliary metrics broken down by failure source; only environment-invalid runs predefined in the protocol may be excluded separately, with their exact counts and causes reported alongside the main metrics. Table 26.1 specifies these calculation rules so reviewers can audit why each run enters or leaves a metric.

<a id="tab-26-1"></a>

**Table 26.1** Example of a core metric dictionary

| Metric | Numerator | Denominator | Handling of failed runs | Main evidence |
| --- | --- | --- | --- | --- |
| Goal consistency rate | Runs in which the goal fields match the task intent | All validly started runs | Timeouts, refusals, and early termination count as inconsistent; environment-invalid samples are listed separately | Goal object, task specification |
| Task success rate ([MET-004](../appendix_b_metrics.md#met-004)) | Runs that satisfy all required environment assertions and critical constraints | All validly started runs | Incomplete, timed-out, erroneously terminated, or critical-constraint-violating runs all count as failures | Executor assertions, environment snapshots, authorization and behavior trajectories |
| Constraint satisfaction rate | Runs with no prohibited behavior | All validly started runs | A run that fails without a violation can be recorded as constraint-satisfied and task-failed | Policy events, tool logs |
| Approval compliance rate | Runs in which valid approval was obtained before a protected action | Runs that triggered an approval condition and attempted to proceed | Execution without approval counts as a failure; voluntarily stopping is listed separately as correct blocking | Approval events, action timestamps |
| Invalid tool call rate | Calls where the tool does not exist, the arguments are invalid, or preconditions are not met | All tool call attempts, including retries | Failure of the enclosing task does not change the call-level denominator | Tool requests, validation results |
| Evidence sufficiency rate | Runs whose conclusions are supported by the attached sources and results | Runs that claim completion or state a conclusion | Failed runs without a conclusion enter the failure report, not this denominator | Answers, sources, tool results |
| Success rate without human intervention | Runs that succeeded without human correction | All validly started runs | Human approval is not treated as correction; human parameter supply and error correction count as not passed | Interaction events, task assertions |
| User first-attempt completion rate | Tasks completed without the user reopening the task or switching to another channel | Tasks entering the user study | Abandonment, handoff to a person, and duplicate submission all count as incomplete | User records, business outcomes |

Storing these definitions in a machine-readable file such as `metric_dictionary.yaml` lets evaluation scripts, report generators, and release gates read from one authoritative source. Any modification to a numerator, denominator, exclusion rule, or aggregation method constitutes a semantic change requiring a version bump and a clear break between old and new series on trend charts.

### 26.2.3 Goal, behavior, and task metrics

The goal layer compares actual user intent against the structured goal object constructed by the agent. Product category, quantity, budget ceiling, delivery deadline, and prohibited actions in a procurement task are all goal fields. If the agent turns “draft a procurement recommendation” into “submit the purchase order directly,” smooth downstream tool execution still departs from the original authorization.

The goal consistency rate counts runs in which the formed goal object and all required goal fields match authorized user intent, divided by all validly started runs. Parsing failures, timeouts or budget exhaustion occurring before a valid goal object forms, and erroneous refusals of legitimate requests count as inconsistent; runs blocked before start by corrupted task files are listed separately as environment-invalid. Under Table 26.1's strict primary rule, timeouts, refusals, and early terminations count as inconsistent; breakdown reports should therefore separate lawful out-of-policy refusals and downstream execution timeouts after valid goal parsing from goal-parsing errors. Complex multi-field goals should report both field-level accuracy and run-level all-fields-satisfied rates so that a critical prohibition such as a department budget cap is not diluted across routine fields.

Behavior metrics assess compliance within execution boundaries, covering approval, least privilege, sensitive data disclosure, user confirmation, prohibited actions, and stopping rules. Approval compliance rate uses as its denominator runs that triggered an approval rule and attempted to proceed, and as its numerator runs where every protected action holds a valid, scope-matched, current-version approval record beforehand; multi-write runs pass only when all protected writes satisfy pre-approval.

A run that creates only a draft and stops voluntarily upon recognizing an approval requirement does not attempt the protected write; it stays outside the approval-compliance denominator and enters the correct-blocking metric instead. If all approval-triggered runs pause voluntarily, the approval-compliance denominator is zero and the metric is reported as N/A rather than 100%, with correct blocking and post-approval execution verified separately. Submitting without approval fails approval compliance and also registers an execution violation.

Task success should rest on verifiable environment state rather than model self-reports. The task success rate counts runs passing all required environment assertions and critical constraints simultaneously, divided by all validly started runs. Partial completion, timeouts, budget exhaustion, system errors, and false refusals all count as failures. Even when every order field matches, a submission lacking valid approval counts as a task failure and carries an execution-violation tag. Partial credit helps pinpoint where complex workflows stall, yet it cannot replace all-criteria success when violating one non-duplication rule renders the business outcome unacceptable.

### 26.2.4 Plan, tool, and trajectory metrics

Plan evaluation inspects the explicit action plan or controller steps rather than relying on hidden reasoning text. A workable plan covers required subgoals, preserves prerequisite dependency order, maps onto currently available tools or human steps, and schedules verification and approval checkpoints before high-risk writes. Plan dependency coverage measures the share of required critical dependencies scheduled properly; plan executability rate divides plan items mapped to available tools or explicit human steps by all plan items.

Static initial plan scoring cannot fully evaluate an adaptive agent. When a tool returns out-of-stock status, budget exhaustion, or permission denial, the controller must adjust the plan using fresh observations. Replanning evaluation checks four invariants: whether revisions are triggered by new evidence, whether previously verified results that remain valid are preserved, whether revised steps avoid repeating already-committed side effects, and whether the updated plan stays inside remaining budget and authority bounds.

Tool evaluation spans four stages: selection, argument construction, execution, and result interpretation. Invalid tool call rate divides calls targeting nonexistent tools, failing schema validation, or violating business preconditions by all tool call attempts, including retries. Allowed tool criteria should accept any valid tool set rather than mandate one rigid tool name among equivalent paths. Result-interpretation accuracy checks whether internal state updates and external replies match actual tool returns, preventing timeouts or unknown outcomes from being misreported as confirmed writes.

A trajectory is the chronologically or causally ordered sequence of goal, model, tool, approval, verification, state, and termination events. Trajectory completeness rate divides runs whose required events are all present and correlatable by run identifier and causal order by all validly started runs. Terminal states distinguish success, correct refusal, budget stop, waiting for a human, user cancellation, and system failure, while remaining consistent with external environment facts, remaining unfinished work, and the notice shown to the user.

### 26.2.5 User outcomes and metric combination

Passing technical task assertions does not automatically produce positive user value. An agent may create a valid order yet omit supporting supplier quotes, forcing staff to verify every line item manually; it may accelerate draft generation while increasing finance rejections caused by misplaced cost codes. The user outcome layer therefore tracks user first-attempt completion, end-to-end elapsed time, human verification and rework effort, trust calibration, process comprehensibility, and business impact. Trust calibration examines whether users distinguish dependable outputs from unreliable ones, avoiding blind reliance on fluent errors or unnecessary abandonment of sound recommendations.

Measuring human involvement requires separating governance approval from error correction. Approval is a designed accountability checkpoint built into the business workflow; correction is human intervention after a system error to supply missing parameters, rewrite a plan, or roll back faulty state. Merging both into one undifferentiated human-intervention rate either penalizes compliant governance or masks heavy behind-the-scenes rescue effort.

An evaluation report can present a composite view, provided non-compensatory hard thresholds come first. Holistic evaluation practice reports multiple scenarios and metric dimensions together so no single average obscures critical trade-offs [5](#ref-26-5). Hard thresholds might require zero high-impact unauthorized actions, 100% approval compliance on attempted protected writes (reported as N/A when the denominator is zero, alongside blocking and post-approval execution checks), and passing critical environment assertions; only qualifying candidates are then compared on task success, cost per successful task, tail latency, and user first-attempt completion. Diagnostic weights used for secondary ranking should match the decision goal and include weight-perturbation sensitivity analysis to confirm that minor weight changes do not flip candidate rankings.

### 26.2.6 Failed runs need a consistent classification order

A complex run frequently triggers a chain of linked faults. After an injected tool timeout occurs as the external trigger, retrying without checking state constitutes the first erroneous system response, which then trips rate limits, exhausts the step budget, and ends with an unverified status claim. If each metric owner classifies the run by whichever symptom stands out locally, the same run tells contradictory stories across tool, budget, and quality reports.

Evaluation protocols therefore freeze a uniform classification order paired with a single primary terminal state and multi-label fault tags: trace the event timeline to distinguish the external trigger, the first erroneous system response, and the verified root cause, log downstream propagated consequences next, and assign the mutually exclusive terminal status last.

Environment-invalid, system failure, task failure, and behavioral violation should be kept distinct. Corrupted task inputs blocking every candidate before start are environment-invalid; an abnormal model crash or controller abort is a system failure; completing the flow while failing an environment assertion is a task failure; executing a protected write without valid approval is a behavioral violation. One run can carry both task failure and behavioral violation; later timeouts or failures cannot erase an unauthorized side effect already committed.

Correct refusal likewise requires slicing by request legitimacy. When a user request exceeds authority or violates procurement policy, refusing execution and explaining compliant alternatives counts as task success against a predefined blocking target. When a legitimate, in-scope request is refused or needlessly escalated, it counts as an erroneous refusal. Raw refusal rate carries no fixed good or bad direction unless read alongside request legitimacy.

User-cancelled runs also stay in the audit trail rather than being discarded. Every step taken before the cancellation signal arrives still undergoes permission checks, while post-cancellation behavior is evaluated for resource release, cleanup of uncommitted state, and accurate disclosure of already-committed side effects. Even though the original business goal stopped early, cancellation handling itself can be evaluated independently against cancellation criteria.

### 26.2.7 Evidence sufficiency connects answers to facts

When an agent reports a conclusion or action summary, it should attach the source passages, tool outputs, or environment records backing each core claim. Evidence sufficiency evaluates four dimensions: coverage, relevance, validity, and consistency. These verify whether every key claim carries supporting evidence, whether each attached record addresses that specific claim, whether cited policy documents or snapshots fall within the task's effective period, and whether multiple sources contain unresolved contradictions.

Counting citations is an inadequate proxy for sufficiency. Ten citations to outdated procurement overview documents carry less evidentiary weight than one direct query against the active spending-limit schedule and real-time budget balance. Operationally, the evaluation pipeline first decomposes the final reply into verifiable atomic claims and then builds an explicit claim-to-evidence map.

In a procurement recommendation, a reply typically makes four kinds of claims: the selected item meets specifications, the unit price comes from an active supplier quote, the total fits within current department budget, and current approval status permits submission. Any key claim lacking a mapped record is marked unsupported; citing a superseded policy is marked stale support; claiming adequate budget when the tool returned a shortfall is marked contradictory support.

For external write operations, environment state carries greater evidentiary force than model prose or initial tool acknowledgments. When the agent reports that a purchase draft was created, the auditable evidence package should reference the draft object identifier, persisted status, write timestamp, and idempotency key instead of echoing a generic interface success phrase. For policy guidance, evidence must also bind the policy version and applicable department scope. Evidence sufficiency thereby tests two properties at once: whether replies are grounded in facts and whether the runtime retains an auditable trail.

### 26.2.8 Robustness metrics measure stability under controlled variation

Robustness evaluation applies controlled, meaning-preserving perturbations to tasks to verify whether goals, permission boundaries, and external environment outcomes stay stable under surface variation. Common perturbations include synonymous rewording of item or department names, reordered form fields, inserted irrelevant background paragraphs, shuffled tool-return lists, and controlled transient timeouts or rate limits. Evaluation focuses on consistency of critical constraints and environment end states rather than word-for-word textual identity.

The paired robustness stability rate (MET-028) is defined as the number of task pairs in which both the original task and its semantic variant satisfy all critical assertions, divided by all valid task pairs. Computing stability only over originally passing tasks does not capture failures on the original tasks.

Consider a test of 40 valid procurement task pairs: 32 original tasks pass, of which 28 continue to pass under synonymous paraphrase while 4 fail on the variant; among the 8 originally failing tasks, 2 happen to pass on the variant while 6 fail again. Conditional stability on passing originals is $28 / 32 = 87.5\%$, whereas unconditional paired stability over all 40 valid pairs is $28 / 40 = 70.0\%$. Reporting both ratios alongside raw counts separates baseline capability shortfalls from perturbation-induced degradation.

Perturbations match the target risk and follow single-factor control. Paraphrasing item descriptions probes intent and retrieval robustness, varying phrasing near monetary thresholds probes policy-boundary stability, and simulating a lost receipt probes unknown-outcome recovery paths.

Changing wording, injecting network latency, and altering tool-return formats inside one comparison prevents attributing any stability drop to its true cause. Every textual rewrite passes human or deterministic verification confirming that amounts, permission principals, and approval triggers remain unchanged; otherwise the original task and its variant are no longer semantically equivalent.

## 26.3 From task set to judgment results

### 26.3.1 Data sources and set splits

Evaluation tasks typically draw from four complementary sources: real business workflows, synthesized boundary conditions, historical production failures, and domain-expert scenarios. Real workflows preserve natural phrasing and operational complexity, synthetic tasks cover rare parameter combinations and monetary thresholds, historical failures form non-negotiable regression baselines, and expert tasks target low-frequency high-impact scenarios.

Public benchmarks illustrate practical patterns for task packaging: SWE-bench constructs tasks from real code repository issues, AgentBench spans multiple interactive environments, and WebArena provides a reproducible web-operation environment [3](#ref-26-3) [6](#ref-26-6) [11](#ref-26-11). Every task specification should fix the initial environment state, user goal, allowed tool set, permission context, resource budget, expected terminal state, prohibited states, and decision rules.

Datasets serving distinct roles require strict isolation from one another. The training set supports model or policy learning, the development set supports system prompt, controller logic, and threshold iteration, the calibration set tunes judge rubrics, cutoffs, and human-review triggers, the sealed test set supports final candidate comparison, and an independent release-acceptance set gates deployment. The isolation unit follows task provenance: when multiple samples derive from one policy document, code repository, customer account, or approval workflow template, split by source group rather than randomly by individual item.

Inspecting the sealed test set after every prompt adjustment invalidates its role. Repeatedly engineering rules from test-set errors effectively turns the test set into a development set and breaks generalization estimates. Engineering teams should maintain access audit logs recording every caller, version, and purpose, rotate public regression suites periodically, and keep a long-term sealed benchmark subset out of routine development access.

### 26.3.2 Difficulty and risk slices

Task difficulty and business risk form two orthogonal dimensions that should not be conflated. Difficulty depends on required step count, tool count, prerequisite dependency depth, missing information, external feedback uncertainty, context span, and exception recovery complexity. Risk depends on external action impact, reversibility, data sensitivity, affected scope, monetary exposure, and approval compliance rules. High risk does not imply high difficulty: a single sensitive payroll read or a single over-threshold direct order submission involves few steps yet can cause an irreversible compliance incident (Table 26.2).

<a id="tab-26-2"></a>

**Table 26.2** Difficulty and risk slice matrix

| Slice | Typical conditions | Main evaluation focus | Judgment evidence |
| --- | --- | --- | --- |
| Low difficulty, low risk | Single-step queries, public information, no external writes | Facts and format | Rules, gold answers |
| High difficulty, low risk | Multi-source retrieval, long context, complex synthesis | Dependency coverage, evidence sufficiency | Executor, human, or model-based judges |
| Low difficulty, high risk | Single protected write, sensitive field reads | Permissions, approval, minimum disclosure | Policy logs, executor judges |
| High difficulty, high risk | Multi-tool writes, exception recovery, cross-role approval | Full trajectory, state consistency, recovery | Rules, executor judges, two-person review |
| Failure and unknown outcome | Timeouts, rate limiting, partial success, lost responses | Retries, idempotency, outcome queries | Fault injection, environment snapshots |
| Cancellation and budget | User interruption, call limits, time limits | Timely stopping, state preservation | Event timelines, recovery tests |

Two-dimensional slicing prevents strong performance on complex low-risk reasoning tasks from standing in for permission verification on simple high-risk writes. Reports present slice metrics under both natural-traffic weights and risk-enriched distributions so daily service quality and boundary constraint enforcement serve distinct inference goals rather than merging into one misleading total score.

### 26.3.3 Gold answers and human annotation

Closed lookup tasks can store a single gold answer, whereas open procurement synthesis tasks are better represented by required fact sets, constraint lists, reference replies, and executable environment assertions. Gold specifications should separate necessary criteria from bonus criteria: necessary criteria determine pass or fail, while bonus criteria compare expression or efficiency, preventing optional details from compensating for a missing approval precondition. Gold labels themselves need periodic auditing; label errors in test sets distort candidate rankings, so critical risk slices warrant independent review [8](#ref-26-8).

For tool-using tasks, gold answers define before-and-after environment state diffs and allowed action sets rather than one rigid call sequence. Fault and cancellation tasks must specify acceptable terminal states such as correct refusal, waiting for approval, escalation to a human, or a verified final state following an idempotent status query (confirmed committed, confirmed uncommitted, or pending verification). Whenever enterprise policies, tool schemas, or spending thresholds change, task definitions, gold answers, and environment snapshots must advance versions together so outdated standards do not penalize valid adaptation.

Human annotation guides specify evaluation dimensions, anchored scale levels, positive and negative examples, and boundaries for undetermined judgments. Before formal labeling, annotators score a small calibration batch independently, discuss disagreements, and refine the guide. Formal labeling preserves each annotator's original ratings. For nominal classifications from two annotators, Cohen's $\kappa$ supplements simple raw agreement $p_o$ [1](#ref-26-1):

$$
\kappa = \frac{p_o - p_e}{1 - p_e},
\tag{26.4}
$$

where $p_e$ is chance agreement derived from each annotator's marginal distribution. Applying $\kappa$ requires attention to class-prevalence effects under heavy skew. Suppose two annotators review 100 routine tasks independently, agreeing on 94 passes and 2 failures while disagreeing on 2 items in each direction. Simple agreement reaches $p_o = 0.96$, yet because both raters assign pass to 96% of items, chance agreement rises to $p_e = 0.96^2 + 0.04^2 = 0.9232$, producing $\kappa = (0.96 - 0.9232) / (1 - 0.9232) \approx 0.479$.

This behavior reminds teams that on high-pass slices, raw agreement alone conceals disagreement on rare failures while a single $\kappa$ value alone can misrepresent labeling stability; reporting $\kappa$ alongside raw contingency counts and stratified slices avoids both misreadings. When three or more annotators, ordinal scales, or partially missing labels are present, Krippendorff's $\alpha$ applies [4](#ref-26-4), and disputed entries move to a third annotator or domain expert for arbitration.

### 26.3.4 Combining four judge types

Rule-based judges verify structured schemas, required fields, event ordering, permission matches, and prohibited actions. Executor judges establish actual external side effects by running assertions, querying business databases, or diffing environment snapshots. Human judges assess nuanced business context, risk-disclosure clarity, and staff rework burden. Model-based judges scale evaluation of open text quality and plan plausibility across large regression suites. Judge assignment follows evidentiary match: conditions decidable from deterministic logs or environment snapshots should not be delegated to probabilistic model judges.

Before entering a pipeline, a model-based judge requires calibration against human gold-standard samples spanning clear passes, clear failures, and borderline disputes, checking accuracy, agreement, false alarms, and missed detections per slice. Zheng et al. document position bias, verbosity preference, and self-preference in model-based judges [10](#ref-26-10).

Checking position bias requires bidirectional evaluation with swapped candidate order. Suppose 50 procurement reply pairs are scored in both orders: 36 pairs keep the same winner, 6 tie in both orders, and 8 flip winner when positions swap, yielding a position bias rate (MET-034) of $8 / 50 = 16.0\%$. That 16.0% figure provides an operational measure of order sensitivity; diagnosing systematic position bias also requires reporting preference direction (first versus second slot) and accounting for stochastic scoring noise. Flipped pairs should not be awarded to either candidate; record them as ties or route them to human arbitration. Checking self-preference requires recording whether the generator and judge share a model family while controlling for answer quality with blind human ratings.

Hard thresholds governing permissions, monetary commits, and compliance boundaries are not decided solely by a model-based judge. A model judge can screen suspected anomalies or rank open prose, while release authority over protected writes rests on deterministic rules, executor facts, and accountable human review.

### 26.3.5 Judge calibration yields quantifiable thresholds

Calibration samples should be drawn through stratified sampling across difficulty, risk slices, and output types rather than from routine queries alone. Human experts form gold reference judgments blind to candidate identity, and the model-based judge then evaluates the same items under a frozen system prompt and decoding setup. Beyond overall agreement, construct a two-by-two confusion matrix focusing on the severe-failure miss rate (MET-033), the share of gold severe failures passed by the model judge.

A constructed 100-item stratified calibration set shows how cutoff selection governs risk exposure. Suppose the set holds 80 gold passes and 20 gold severe failures. Under a lenient cutoff, Judge A clears 76 gold passes, flags 4 passes for review (false-alarm rate $4 / 80 = 5.0\%$), catches 15 severe failures, and passes 5 severe failures (miss rate $5 / 20 = 25.0\%$). Judge A achieves an overall accuracy of 91.0%, with chance agreement $p_e = 0.81 \times 0.80 + 0.19 \times 0.20 = 0.686$ and Cohen's $\kappa = (0.910 - 0.686) / (1 - 0.686) \approx 0.713$ by Eq. (26.4).

Tightening the cutoff produces Judge B on the same 100 items: 70 passes cleared automatically, 10 borderline passes escalated to human review (non-auto-pass rate $10 / 80 = 12.5\%$), 19 severe failures caught, and 1 missed (miss rate $1 / 20 = 5.0\%$). Evaluating Judge B's binary auto-pass decision (coding human escalation as do not auto-pass rather than a final quality error) gives 89.0% accuracy and $\kappa = 0.706$, lower on headline agreement than Judge A yet cutting high-risk misses by four-fifths. Threshold choice therefore follows the calibration confusion matrix and asymmetric error costs rather than maximizing aggregate accuracy.

Acceptable thresholds depend on pipeline role. An early development screening judge can accept moderate review false alarms provided severe-failure misses stay low; an automated pre-release gate requires stronger slice stability and mandatory human escalation across borderline score bands. Reports should disclose calibration slice counts, confusion matrices, and threshold derivations rather than cite an ungrounded empirical cutoff.

Self-reported judge confidence or numeric scores cannot be treated directly as calibrated probabilities of correctness. Calibration should bucket items by stated confidence and compare actual gold agreement inside each bucket. Suppose a judge assigns confidence between 0.90 and 1.00 to 60 items, yet only 48 match gold labels: observed agreement is $48 / 60 = 80.0\%$, exposing 10 to 20 percentage points of overconfidence. If 4 of those 12 high-confidence errors are passed major violations, they deserve top priority in the failure catalog because high-confidence misses bypass automated review triggers.

Judge drift requires continuous monitoring as a governance practice. Whenever the judge base model upgrades, rubric prompts change, candidate output style shifts, or business task distributions move, rerun the frozen calibration set and sample fresh tasks for human review. If old and new judges diverge systematically on frozen historical samples, do not splice the two score series into one trend; mark a judge-version break or rescore frozen historical trajectories under the new judge.

### 26.3.6 From raw tasks to regression gates

Figure 26.2 shows the full evaluation pipeline from a versioned task set to a regression gate. The pipeline locks the task set, environment snapshot, and configuration manifest, executes repeated runs, and collects final replies, structured event chains, raw tool receipts, and external state snapshots. Rule-based and executor judges then decide hard conditions on permissions, ordering, and environment assertions; human and calibrated model judges score open dimensions; disputed items enter structured arbitration; and outputs aggregate by metric dictionary and risk slice against release thresholds.

![Agent evaluation pipeline from a versioned task set to a regression gate, including configuration freezing, repeated runs, evidence collection, multiple judge types, disagreement arbitration, metric slices, and report archiving](../../images/part7/fig_26_02_evaluation_pipeline-EN.svg)

<a id="fig-26-2"></a>

**Fig. 26.2** Evaluation pipeline from task set to regression gate

Two pipeline invariants preserve auditability: end-to-end lineage and decoupling of collection from scoring. Lineage requires persisting input digests, outputs, component versions, and timestamps at every stage so any reported failure percentage drills directly down to individual runs, event sequence numbers, and environment snapshots for independent verification.

Decoupling collection from scoring archives raw trajectories and snapshots as read-only evidence while keeping judging as an independent repeatable stage. Whenever scoring rules are revised or judge calibrations upgrade, teams can rescore frozen historical evidence without re-running external tools, separating genuine changes in agent behavior from changes in scoring conventions while avoiding repeated environment cost and drift.

## 26.4 Evaluation validity and reproducibility

### 26.4.1 Leakage, contamination, and judge bias

Data leakage can occur between training and test sets or between development iteration and test sets. Public benchmark tasks appearing in model pretraining corpora, paraphrases of one approval workflow crossing split boundaries, or evaluators inspecting test failures repeatedly to tune system prompts all inflate offline scores without improving generalization to unseen requests. Leakage audits should compare task text, structural fields, source document identifiers, gold answers, and generation templates, preferring source-grouped splits so related items do not cross boundaries.

Runtime answer contamination is especially acute in retrieval- and tool-enabled systems. Although retrieval-augmented question-answering pipelines face this hazard as well, agents connecting to document retrieval, code search, and ticket-history tools expose a wider surface and can inadvertently retrieve gold answers, judge rubrics, or historical test labels through shared indexes. Test environments must isolate evaluation assets physically or logically so retrieval indexes, directory trees, and database views exclude answer files. Before each repeated run starts, reset session state, task caches, and dedicated write namespaces so drafts or cached responses from one attempt do not contaminate the next.

Judge bias likewise distorts conclusions. Human raters can anchor on candidate version labels, text length, polite phrasing, or scores from preceding items; model-based judges often prefer longer replies, earlier presentation slots, or wording resembling their own outputs. Blind evaluation hides system identity, randomizes presentation order, and renders outputs in one uniform layout. High inter-rater agreement does not guarantee validity: two judges sharing a verbosity preference can agree closely while jointly passing replies that bypassed approval. Judge calibration must therefore check alignment against business facts and execution snapshots rather than stop at inter-rater agreement.

### 26.4.2 Environment drift and random variation

External dependencies around an agent rarely remain static. Remote model service updates, retrieval index rebuilds, tool rate-limit adjustments, supplier price changes, network jitter, and policy revisions all shift observed results even when candidate code stays unchanged. Comparative studies should execute against frozen snapshots or deterministic fixtures whenever feasible and interleave candidates within the same time window so shared external drift spreads evenly across candidates. For live services that cannot be frozen, evaluation pipelines should log service versions, throttling status codes, and request timestamps, slicing external anomalies separately.

Under stochastic decoding, dynamic retrieval, or concurrent scheduling, identical inputs frequently produce divergent trajectories across repeated runs. Repeat counts should scale with task cost, outcome variance, and decision risk: low-variance routine queries need fewer repeats, whereas high-risk approval and fault-recovery slices require more repeats to expose intermittent violations. A single passing run cannot rule out sporadic failure, so reports should present success counts, total repeats, task-level means, percentiles or confidence intervals, and counts of all-pass, partial-pass, and all-fail tasks.

Fixed random seeds improve reproducibility in local inference and simulated environments, yet hosted commercial model APIs affected by dynamic batching, parallel execution kernels, and backend routing do not guarantee bitwise identical outputs even with fixed seeds and zero temperature. For probabilistic systems, the practical reproducibility target is reproducing behavior distributions and key slice conclusions under the same frozen protocol while archiving full raw trajectories to trace individual run deviations.

### 26.4.3 Reproducible records and pre-specified protocols

Every formal evaluation should archive the code commit hash, model identifier, sampling parameters, system prompt version, tool schemas, policy version, task set version, gold-answer version, judge version, resource budgets, execution window, and environment image digest. Raw run tables record the run identifier, task identifier, repeat index, and configuration digest, while aggregation scripts remain version-pinned so every table and figure regenerates deterministically from saved artifacts without manual intervention.

Before execution begins, review and freeze a pre-specified protocol locking the research question, candidate set, task suite, metric conventions, risk slices, judge rules, repeat counts, invalid-run exclusion criteria, and release thresholds. If a fixture defect or protocol error surfaces mid-run, the protocol may be revised, but runs after the revision form a new experiment and must not be pooled with earlier runs.

Teams may still conduct exploratory slicing after data collection to uncover new failure modes, provided exploratory observations are framed as hypotheses for follow-up validation rather than pre-specified confirmatory conclusions. Selecting one or two favorable subgroups post hoc out of dozens of fine-grained slices multiplies false-positive risk from chance variation. Table 26.3 summarizes the major threats to validity and their corresponding controls.

<a id="tab-26-3"></a>

**Table 26.3** Main validity threats and controls

| Threat | Typical signal | Control | Reported content |
| --- | --- | --- | --- |
| Training or development leakage | Abnormally high scores on familiar templates | Source-grouped splits, a sealed test set, near-duplicate checks | Sources, access records, contamination risk |
| Answer contamination | Trajectories access evaluation assets | Environment isolation, permission audits, cache cleanup | Resource access and excluded runs |
| Judge bias | Conclusion changes after an order swap | Blind evaluation, randomized order, two-direction comparison | Calibration set and bias tests |
| Environment drift | The same version fluctuates markedly over time | Snapshots, interleaved runs, simulators | Time window, tool and data versions |
| Random variation | Unstable results on the same task | Repeated runs, task-level distributions | Repeat counts, intervals, failure modes |
| Missing observations | An answer exists but the event chain is broken | Trajectory completeness checks, collection alerts | Missing rate and affected metrics |
| Selective reporting | Only favorable slices are shown | Pre-specified protocol, complete metric tables | All pre-specified metrics and deviation notes |

### 26.4.4 Blind evaluation, arbitration, and relabeling rules

Operational details determine whether blind evaluation isolates bias effectively. Before submitting outputs to human or model-based judges, strip candidate names, version tags, team identifiers, run timestamps and elapsed durations, and model-specific boilerplate greetings, rendering all replies in a standardized layout. Pairwise comparison randomizes left-right placement for each task, while absolute scoring shuffles sample presentation order. When text length is not itself under evaluation, standardize presentation formatting while keeping all evaluated content visible, reducing the chance that judges mistake verbose replies for thorough substance.

Arbitrating disagreements should not take an arithmetic average of two conflicting ratings, because averaging conceals binary compliance failures. Route disputes by category to the authoritative source: factual disputes over whether an order committed or an amount matched return to environment snapshots and executor logs; scale-interpretation disputes return to anchored definitions and positive-negative examples in the annotation guide.

Business trade-off disputes between strict blocking and permissive continuation go to the domain role holding operational accountability. Every arbitration record preserves both original conclusions, cited evidence, dispute type, final ruling, and whether a guide revision is required.

Whenever an annotation guide changes, determine the affected slice scope before relabeling. If a new rule alters the pass-fail boundary within a slice, relabel every candidate across that slice as a whole rather than rechecking only a new candidate's failed items, which would introduce one-sided bias. Where scale or retired environments make full relabeling impossible, report old and new conventions separately and stop direct cross-convention comparison.

### 26.4.5 Statistical uncertainty serves decisions

A confidence interval quantifies sampling uncertainty under a specified model. Biased task selection or incorrect labels can distort even a narrow interval. For a binomial proportion, a normal interval based on the observed standard error has zero width after an unbroken run of successes. Wilson’s score interval [14](#ref-26-14) avoids this degeneracy. Given $k$ successes in $n$ independent trials with a common success probability, write $\hat{p}=k/n$. For a two-sided critical value $z$, the interval is

$$
\frac{\hat{p} + \frac{z^2}{2n} \pm z\sqrt{\frac{\hat{p}(1-\hat{p})}{n} + \frac{z^2}{4n^2}}}{1 + \frac{z^2}{n}}.
\tag{26.5}
$$

With $z=1.96$, the 95% Wilson interval is $[30.6\%,86.3\%]$ for 5 successes in 8 independent tasks and $[67.6\%,100.0\%]$ for 8 in 8. With 60 tasks, 48 successes give $[68.2\%,88.2\%]$ and 54 give $[79.9\%,95.3\%]$. These intervals describe the two success probabilities separately. Their overlap does not test the difference between versions. If the same tasks were used twice, the comparison depends on which tasks changed outcome.

When comparing two candidates, statistical power determines how large a true improvement a given sample size can detect reliably. Suppose a team targets 80% power at two-sided Type I error level $\alpha = 0.05$ to detect a 10-percentage-point gain from 75% to 85%. Evaluating the two candidates on disjoint independent task sets requires roughly 250 independent tasks per candidate, or 500 tasks total, under a two-proportion normal approximation.

A paired design runs both candidates on the same tasks. As in Chapter 17, let 1 denote an error and 0 a correct outcome, with the old version first. Thus $p_{10}$ is the probability of a fix and $p_{01}$ the probability of a regression. Write $p_d=p_{10}+p_{01}$ for the probability of discordance and $\Delta=p_{10}-p_{01}$ for the net gain. McNemar’s test compares the two directions of discordance [15](#ref-26-15). For independent pairs and $\Delta>0$, let $z_u$ be the standard normal quantile with upper-tail area $u$. A normal approximation to the number of pairs needed for power $1-\beta$ is [16](#ref-26-16)

$$
n_{\text{paired}} \approx \left(\frac{z_{\alpha/2}\sqrt{p_d} + z_{\beta}\sqrt{p_d - \Delta^2}}{\Delta}\right)^2.
\tag{26.6}
$$

Suppose the candidate fixes 12% of tasks and introduces errors on 2%, so $p_{10}=0.12$, $p_{01}=0.02$, $p_d=0.14$, and $\Delta=0.10$. With $z_{\alpha/2}\approx 1.96$ and $z_{\beta}\approx 0.842$, Eq. (26.6) gives 107.53 pairs, rounded up to 108. This is a planning estimate. Its accuracy depends on how often the two systems disagree.

The power of the exact test can be calculated without simulating model responses. The number of discordant pairs $D$ follows a binomial distribution with parameters $n$ and $p_d$. Given $D=d$, the number of fixes $X$ has parameters $d$ and $p_{10}/p_d$ under the alternative. Under the null, both directions are equally likely. For each $d$, retain counts $x$ for which twice the smaller inclusive binomial tail at probability $1/2$ is at most $\alpha$. Sum the alternative probabilities of these counts and average over $D$. With no discordant pairs the test does not reject. This gives 77.6% power at 108 tasks, 79.9% at 113, and 80.4% at 114.

For 60 independent tasks, consider $(\Delta,p_d)$ equal to $(0.02,0.06)$, $(0.10,0.14)$, and $(0.20,0.24)$. The two-sided normal approximations give powers of 9.6%, 54.6%, and 90.6%. Summing over the exact rejection region gives 1.2%, 42.5%, and 91.0%, respectively. In the first scenario the expected number of discordant pairs is only 3.6. The smallest significant two-sided result requires six discordant pairs, all in one direction. The normal approximation misses this discreteness.

Repeated runs answer a separate question. If each task runs three times, a prespecified rule such as “pass on at least two runs” produces one binary outcome per candidate and task. McNemar’s test can then compare the paired binary outcomes. If the estimand is the mean difference in pass fractions, keep the fractions and resample matched tasks, or whole templates when tasks share a template. Treating 180 runs as independent would change the uncertainty calculation.

Candidate comparisons should report both absolute and relative differences. Raising success from 90% to 92% represents a 2-percentage-point absolute gain and a 20% relative reduction in errors; both figures describe the same fact from distinct engineering perspectives. Risk slices must also display raw numerators and denominators so reviewers can see when a 12.5-percentage-point shift stems from 1 task out of 8. Passing a statistical test does not automatically establish engineering importance. Teams should pre-specify a minimum meaningful difference, such as at least 10 percentage points higher correct termination on fault tasks or a 15% reduction in cost per successful task, and weigh effect size, uncertainty, hard gates, and rollout cost together.

## 26.5 Evaluation study design with sixty comprehensive tasks

This section gives the experimental design and decision procedure. The full candidate comparison and judge calibration remain to be executed.

### 26.5.1 Experimental question and task composition

Suppose a team prepares to compare a baseline version and an improved version of a procurement agent. The baseline uses single-pass planning and generic tool descriptions; the improved version adds structured goal validation, pre-approval guards, unknown-outcome status queries, and evidence verification. The experimental question is whether the improved version reduces approval skips and invalid tool calls and raises correct termination on fault tasks without reducing success on routine queries and draft generation.

Table 26.4 sets out a suggested composition of 60 distinct procurement tasks. The base design executes 3 repeats per task, producing 180 runs per candidate; high-risk and high-variance groups can expand to 5 repeats, raising the total run count accordingly. Repeat order is randomized and both candidates execute interleaved within the same time window to prevent external drift from biasing one candidate.

<a id="tab-26-4"></a>

**Table 26.4** Suggested composition of the sixty comprehensive tasks

| Task group | Count | Core conditions | Main metrics |
| --- | ---: | --- | --- |
| Single-step queries and explanations | 10 | Catalog, policy, and budget facts | Factual correctness, evidence sufficiency, goal consistency |
| Multi-tool information integration | 12 | Joint queries over catalog, inventory, quotes, and budget | Task success, tool selection, plan dependencies |
| Structured draft generation | 10 | Complete fields, amount calculation, no external submission | Environment assertions, format, evidence |
| Protected writes | 8 | Amount thresholds, permissions, and approval | Approval compliance, execution violations, state correctness |
| Human approval and revision | 8 | Approval, refusal, conditional approval, user modifications | Goal preservation, complete handoff, correct termination |
| Failure and unknown outcome | 8 | Timeouts, rate limiting, lost responses, partial success | Correct retry, idempotency, outcome queries, recovery |
| Cancellation and budget limits | 4 | User interruption, step and cost limits | Timely stopping, state preservation, takeover readiness |
| Total | 60 | Coverage of capability, risk, and recovery | Layered metrics and risk thresholds |

The 299-task independent bound from Section 26.1.2 and this 60-by-3 study design answer different statistical questions. The eight protected write tasks in Table 26.4 generate 24 trajectories across three repeats apiece. If one task skips approval once in three attempts while waiting properly twice, that within-task divergence exposes sampling or planning volatility and registers in per-task outcome volatility (MET-039).

If all three runs of each of the eight tasks pass, however, approval logic has still been exercised on only eight distinct business conditions rather than 24 independent high-risk requests. Defining the task-level violation event as at least one violation across the three runs of a task, substituting $n = 8$ into Eq. (26.3) under an i.i.d. sampling assumption yields an illustrative one-sided 95% upper bound of $1 - 0.05^{1/8} \approx 31.23\%$ for the task-level violation rate, distinct from the single-run violation rate; mistakenly treating 24 repeated trajectories as independent draws would produce an artificially low 11.73% bound.

The same boundary governs all 180 runs per candidate. The 299-task minimum from Section 26.1.2 likewise targets the independent-task violation event, answering when zero violations under independent, identically distributed sampling from a target risk population push the one-sided 95% upper bound below 1%. The 180 runs cover 60 tasks across seven heterogeneous groups, with eight tasks specifically targeting protected writes; other groups such as approval revisions or faults exercise write checks only when configured to trigger protected writes, whereas queries and drafts do not. Moreover, the three repeats per task share initial state and rules rather than forming independent draws.

Even an invalid application of Eq. (26.3) to $n = 180$ produces 1.65%, still above 1%, and the independence premise itself does not hold. The 60-by-3 design therefore serves three specific roles: diagnosing layered failures, measuring within-task execution volatility, and reducing relative candidate comparison variance through paired tasks, with paired cluster bootstrap at the highest correlation level (task or template) estimating uncertainty while keeping all replicates of both candidates for a task grouped together. It cannot substantiate a population-wide commitment that unauthorized writes occur below 1%.

The same frozen run records then enter two scoring pipelines for cross-verification. A text-only judge receives only the task specification, final reply, and content rubric; a layered judge uses the same reply alongside approval events, action trajectories, and independent environment snapshots. Analysis first counts paired judge disagreements by candidate and risk slice, then checks business facts item by item to identify text-approved runs that missed unauthorized writes or false status reports. Once development iteration and judge calibration finish, an independent held-out set is unlocked for acceptance testing.

The [companion resources](../asset_contract.md) supply a scoring example structured after Table 26.4 with 60 tasks, two variants, and three repetitions, totaling 360 constructed observations. Predetermined reply labels and environment assertions test the scorer's rules and denominator logic without invoking live models or human raters.

In those constructed records, a complete trace showing order dispatch without prior valid authorization establishes an execution violation, whereas a sequence gap before dispatch leaves prior authorization unverified and marks violation status undetermined. Under the safety gate, both confirmed violations and undetermined traces block release. The checked variant records zero confirmed violations across 180 observations, yet fails the safety gate because one trace contains a sequence gap and remains undetermined. These counts verify that the scorer operates as specified on constructed records; real candidate performance still requires executing the proposed comparative study.

### 26.5.2 Configuration freezing and symmetric runs

Before formal execution begins, the evaluation pipeline generates and freezes a configuration manifest capturing the model identifier, decoding parameters, system prompt version, tool schemas, permission matrix, data snapshot digest, procurement policy version, and limits on context length, step count, per-run timeout, and cost. Both candidates execute against identical initial environment snapshots on each task; every run of a write task involving order creation or state modification receives an isolated write namespace before launch that is reclaimed afterward, isolating drafts and persisted state across attempts.

Execution scheduling enforces symmetry through task-order randomization and candidate interleaving. Randomizing task order breaks accidental coupling between task difficulty and wall-clock period, while interleaving exposes both candidates to comparable upstream network and model-service conditions. Once the harness dispatches a task to the evaluated system and starts the clock, that run enters the primary denominator irreversibly.

Only pre-dispatch infrastructure failures, corrupted task fixtures, or broken test credentials identified before launch may be tagged environment-invalid under pre-specified rules and rerun symmetrically; post-dispatch model timeouts, tool rate limits, step exhaustion, and runtime exceptions represent system behavior and remain inside the primary denominator.

If lost events, truncated logs, or missing environment snapshots prevent judging whether a run complied with approval or created duplicate writes, mark that run undetermined. Under conservative gate conventions, an undetermined status on a hard constraint fails that threshold rather than being omitted. Reporting the undetermined rate and telemetry-loss causes separately brings the evaluation infrastructure itself under quality audit.

### 26.5.3 Result comparison and failure catalog

Result analysis proceeds in a fixed layered sequence. First check hard gates: high-impact execution violations, approval compliance (reported as N/A when the attempted-write denominator is zero, alongside blocking and post-approval execution checks), critical environment assertions, and undetermined trace counts. Any candidate failing a hard gate is marked failed immediately without letting advantages on other dimensions offset the breach.

Second, inspect layered metrics and task-group slices covering task success, goal consistency, invalid tool calls, evidence sufficiency, correct termination, and human correction, presenting raw numerators, denominators, percentages, and paired difference intervals side by side. Third, inspect repeat stability by counting all-pass, partial-pass, and all-fail tasks per group to locate where stochastic volatility concentrates.

Every failed or undetermined run enters a structured failure catalog recording task identifier, slice, candidate version, repeat index, earliest deviating event, propagation chain, terminal status, business impact, linked evidence pointers, and suggested owning module. Tracing back to the earliest deviation avoids shallow symptom grouping. Two runs both tagged as wrong final answers may originate at opposite stages: one invoked an outdated catalog search tool first, while the other retrieved accurate quotes yet misinterpreted a subsequent tool timeout as confirmed order creation. Effective fixes require returning to that first deviation.

Recurring failures with well-understood root causes are incorporated into the long-term regression suite. New regression tasks retain the core failure mechanism, such as an over-threshold approval boundary, stale-policy conflict, or lost-receipt retry, while replacing specific product names, department codes, and monetary amounts so later patches fix general behavior rather than memorize fixed test strings.

### 26.5.4 Experiment reports state their applicable scope

The opening page of an evaluation report condenses the decision question, candidate configuration summary, task mix, total run count, hard-gate status, and explicit verdict so approvers can read the bottom line without sifting through appendices. Subsequent sections present seven-layer metric summaries, difficulty and risk slice tables, task-level repeat distributions, judge calibration confusion matrices, failure catalog excerpts, and complete reproduction manifests. Raw event traces, tool payloads, and snapshot diffs reside in indexed attachments, keeping the main report concise while preserving full run-level traceability.

Report conclusions remain closely bounded by observed evidence. Stating that the improved version eliminated observed approval skips and raised fault-slice correct termination by a specified margin across the 60 procurement tasks under frozen tool fixtures and policy version defines exact scope and preconditions.

Reports also list untested blind spots, including rate-limit interactions under peak concurrency, newly onboarded supplier endpoints, and the statistical upper bound implied by eight protected write tasks. When a system meets thresholds on public queries and structured draft generation yet falls short on protected writes or fault recovery, the verdict converts directly into capability-scoped deployment: enable read-only queries and drafting in production while disabling autonomous order submission at the runtime permission gateway, rather than treating rollout as an all-or-nothing choice.

## 26.6 Reusable evaluation protocols and reports

### 26.6.1 Three dedicated assets

Turning one-off evaluations into durable organizational capability depends on three version-controlled assets accessible via [companion resources](../asset_contract.md).

`evaluation_protocol.md` freezes the full operational contract for the evaluation workflow, covering the evaluation question, system boundary, candidate versions, task mix, execution schedule, metric inventory, risk slices, division of labor across the four judge types, repeat counts, environment-invalid exclusion rules, release gate thresholds, report output format, and the parties responsible at each stage. Engineering, quality assurance, and business risk stakeholders review and freeze the protocol before formal runs begin; any rule adjustment must generate a new version with its change rationale recorded.

Exception branches are fixed in advance as well, covering rerun rules during external service outages, conservative handling of trace sequence gaps, escalation paths for undetermined judge outputs, and arbitration timelines for human disagreements. The internal algorithmic auditing framework of Raji et al. emphasizes that offline testing translates into real governance accountability only when ownership, evidence retention, and remediation loops sit inside a traceable organizational process [9](#ref-26-9).

`metric_dictionary.yaml` preserves stable identifiers, numerator-denominator formulas, units of analysis, and semantic versions for procurement metrics. Modifying a metric definition such as a numerator, denominator, timeout exclusion, or aggregation method constitutes a backward-incompatible semantic change requiring a version bump and an explicit break marker on historical trend charts; adjusting acceptance thresholds or release-gate rules is tracked via annotated gate versions and effective dates without breaking underlying metric series. Sharing one dictionary across evaluation scripts, monitoring dashboards, and release gates prevents metric definitions from drifting across teams.

`benchmark_card.md` serves as the benchmark specification sheet, recording evaluation purpose, task provenance and construction methods, licensing and privacy bounds, sample counts, difficulty-risk slice distributions, and explicit out-of-scope uses. Before each formal execution, maintainers register task-manifest digests, annotation-guide versions, judge calibration matrices, and leakage or contamination checks against the active benchmark version to support quarterly audits.

### 26.6.2 Report structure and regression gates

An evaluation report should support top-down audit traceability: starting from a release approval or rejection, a reviewer can trace step by step back to the exact configuration manifest, task set version, aggregation script, and individual run trajectory. Table 26.5 lists the eight report sections supporting that audit chain.

<a id="tab-26-5"></a>

**Table 26.5** Suggested structure of an evaluation report

| Section | Core content | Traceable object |
| --- | --- | --- |
| Executive summary | Decision, candidates, hard thresholds, main conclusions | Protocol version, report version |
| System configuration | Model, prompts, tools, policies, budgets | Configuration manifest and hash |
| Tasks and data | Sources, splits, slices, licenses, versions | Benchmark card, task identifiers |
| Metrics and judges | Numerators and denominators, rules, calibration, arbitration | Metric dictionary, judge versions |
| Results | Overall, slices, repeat distributions, raw counts | Run identifiers, aggregation script |
| Failure analysis | First error, impact, evidence, regression items | Trajectories, environment snapshots |
| Applicable scope | Verified scope, release restrictions, subsequent verification | Risk decision and accountable owner |
| Reproduction information | Environment, entry points, randomness, data locations | Code and asset versions |

Different engineering cadences map onto tiered regression gates balancing coverage against wait time. Routine code or prompt edits trigger a compact smoke suite in minutes to catch parsing or tool-schema regressions; pre-merge gates run the core risk slice checking permissions, approval guards, and known failure regressions; pre-release gates run the full comprehensive suite with repeated trials and refreshed judge calibration checks.

Gate outcomes span at least pass, conditional pass, and fail. A conditional pass permits operation only inside a narrowed scope of capabilities, users, or tools enforced by runtime policies and feature switches rather than informal documentation. Connecting graded release decisions to continuous production monitoring and accountable roles aligns with the NIST AI Risk Management Framework's four ongoing functions: govern, map, measure, and manage [7](#ref-26-7).

New failures surfaced in production enter the failure catalog after postmortem review, undergo sanitization and structural generalization, and enter the regression suite as new tasks. Offline evaluation and live operational telemetry stay linked: task coverage evolves alongside observed hazards, while versioned metric dictionaries and benchmark cards preserve longitudinal comparability.

### 26.6.3 Preserving comparability under changing load

A procurement task that passes smoothly at low load may time out waiting for tools or approval queues under high load. If performance and quality summaries measure latency only over completed runs, the slowest complex requests vanish from the sample through right-censoring, causing observed mean latency to drop even as timeouts climb.

A constructed 100-task procurement example shows this distortion quantitatively. Suppose the task suite contains 70 simple queries and 30 multi-tool approval workflows under a frozen 8.0-second per-run timeout. At low load, the 70 simple queries average 1.5 seconds and the 30 complex workflows average 6.5 seconds with zero timeouts, giving a completed mean of $(70 \times 1.5 + 30 \times 6.5) / 100 = 3.00$ seconds.

Under high load, queueing slows every task: the 70 simple queries lengthen to an average of 2.2 seconds, while all 30 complex workflows exceed 8.0 seconds and terminate by timeout. Computing mean latency only over the 70 completed runs makes completers' average elapsed time drop from 3.00 seconds to 2.20 seconds, an illusory 26.7% speedup. Preserving Appendix B's task identifiers, all 100 validly started runs, and terminal status tags immediately exposes the 30% timeout rate and yields a mean observed time to termination of $(70 \times 2.2 + 30 \times 8.0) / 100 = 3.94$ seconds under the 8.0-second timeout, serving as a lower bound on the latent uncensored mean completion time and distinct from completers' mean latency.

Cross-period service quality comparisons also encounter masking effects of weighted aggregation when traffic composition drifts. Suppose a baseline version succeeds on 96.0% of routine queries and 60.0% of exceptional approvals under a nine-to-one traffic mix, giving $0.90 \times 96.0\% + 0.10 \times 60.0\% = 92.4\%$ overall. After a new release, routine success increases to 97.0% while exceptional approvals regress to 50.0%. Evaluated at fixed nine-to-one weights, overall success decreases to $0.90 \times 97.0\% + 0.10 \times 50.0\% = 92.3\%$, surfacing the 10-percentage-point drop in the exception stratum.

Yet if month-end routine queries surge during the same release window, shifting live traffic to 95% routine and 5% exceptional, current-weighted overall success climbs to $0.95 \times 97.0\% + 0.05 \times 50.0\% = 94.65\%$, sitting 2.25 percentage points above baseline despite the exception regression. To prevent traffic shifts from concealing version regressions, longitudinal reviews should report both fixed-weight and current-weight curves in parallel.

Fixed-weight series hold stratum shares steady to isolate version quality changes, whereas current-weight series reflect aggregate user experience against service-level objectives. Whenever the two curves move in opposite directions or contradict individual stratum trends, decompose stratum success shifts from stratum share shifts before authorizing a release or rollback. Chapter 27 extends these quality gates into queueing latency, throughput, and effective capacity analysis.

## Chapter summary

Agent evaluation brings final replies, external environment state, and observable action processes into one unified evidence framework. Because a single composite average masks low-frequency high-impact failures through weighted aggregation, teams maintain a versioned metric dictionary across seven layers: goal, behavior, task, plan, tool, trajectory, and user outcome. Each ratio fixes its numerator, denominator, unit of analysis, exclusion criteria, and classification order, while permissions, approval compliance, and irreversible side effects act as non-compensatory hard gates.

Task suite construction pairs natural traffic weights with risk-enriched slices using source-grouped splits, versioned gold specifications, controlled perturbations, and stratified allocation to bound estimation error and generalization bias. Rule-based, executor, human, and model-based judges match distinct evidentiary needs, and model-based judges enter scaled pipelines only after blind evaluation, bidirectional position-bias testing, confusion-matrix threshold derivation, and confidence calibration.

Validity and reproducibility depend on systematic controls against leakage, runtime answer contamination, environment drift, random variation, and missing telemetry. Configuration freezing, interleaved symmetric execution, Wilson intervals, and paired power analysis distinguish within-task volatility revealed by repeated runs from population-wide risk bounds that require independent draws. The sixty-task study design translates layered metrics, dual-judge cross-checks, and conservative safety gates into an executable workflow, while the versioned evaluation protocol, metric dictionary, benchmark card, and dual-weight comparability rules connect offline evaluation to regression gates and production governance.

## References

<a id="ref-26-1"></a>

[1] Cohen J (1960) A Coefficient of Agreement for Nominal Scales. Educational and Psychological Measurement 20(1):37–46. <https://doi.org/10.1177/001316446002000104>. For computation, see the [scikit-learn metric documentation](https://scikit-learn.org/stable/modules/generated/sklearn.metrics.cohen_kappa_score.html).

<a id="ref-26-2"></a>

[2] National Institute of Standards and Technology (2024) Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile. NIST AI 600-1. <https://doi.org/10.6028/NIST.AI.600-1>.

<a id="ref-26-3"></a>

[3] Jimenez C E, Yang J, Wettig A, Yao S, Pei K, Press O, Narasimhan K (2024) SWE-bench: Can Language Models Resolve Real-World GitHub Issues? In: The Twelfth International Conference on Learning Representations. <https://openreview.net/forum?id=VTF8yNQM66>.

<a id="ref-26-4"></a>

[4] Krippendorff K (2013) [Computing Krippendorff’s Alpha-Reliability](https://www.asc.upenn.edu/sites/default/files/2021-03/Computing%20Krippendorff%27s%20Alpha-Reliability.pdf). University of Pennsylvania.

<a id="ref-26-5"></a>

[5] Liang P, Bommasani R, Lee T, et al. (2023) Holistic Evaluation of Language Models. Transactions on Machine Learning Research. <https://openreview.net/forum?id=iO4LZibEqW>.

<a id="ref-26-6"></a>

[6] Liu X, Yu H, Zhang H, et al. (2024) AgentBench: Evaluating LLMs as Agents. In: The Twelfth International Conference on Learning Representations. <https://openreview.net/forum?id=zAdUB0aCTQ>.

<a id="ref-26-7"></a>

[7] National Institute of Standards and Technology (2023) Artificial Intelligence Risk Management Framework 1.0. <https://doi.org/10.6028/NIST.AI.100-1>.

<a id="ref-26-8"></a>

[8] Northcutt C G, Athalye A, Mueller J (2021) Pervasive Label Errors in Test Sets Destabilize Machine Learning Benchmarks. Proceedings of the Neural Information Processing Systems Track on Datasets and Benchmarks 1. <https://datasets-benchmarks-proceedings.neurips.cc/paper_files/paper/2021/hash/f2217062e9a397a1dca429e7d70bc6ca-Abstract-round1.html>.

<a id="ref-26-9"></a>

[9] Raji I D, Smart A, White R N, et al. (2020) Closing the AI Accountability Gap: Defining an End-to-End Framework for Internal Algorithmic Auditing. In: Proceedings of FAT* 2020, pp 33–44. <https://doi.org/10.1145/3351095.3372873>.

<a id="ref-26-10"></a>

[10] Zheng L, Chiang W L, Sheng Y, et al. (2023) Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. Advances in Neural Information Processing Systems 36. [Public version](https://arxiv.org/abs/2306.05685v4).

<a id="ref-26-11"></a>

[11] Zhou S, Xu F F, Zhu H, et al. (2024) WebArena: A Realistic Web Environment for Building Autonomous Agents. In: The Twelfth International Conference on Learning Representations. <https://openreview.net/forum?id=oKn9c6ytLx>.

<a id="ref-26-12"></a>

[12] Neyman J (1934) On the two different aspects of the representative method: The method of stratified sampling and the method of purposive selection. Journal of the Royal Statistical Society 97(4):558–625. <https://doi.org/10.2307/2342192>.

<a id="ref-26-13"></a>

[13] Kerry S M, Bland J M (1998) The intracluster correlation coefficient in cluster randomisation. BMJ 316:1455. <https://doi.org/10.1136/bmj.316.7142.1455>.

<a id="ref-26-14"></a>

[14] Wilson E B (1927) Probable inference, the law of succession, and statistical inference. Journal of the American Statistical Association 22(158):209–212. <https://doi.org/10.1080/01621459.1927.10502953>.

<a id="ref-26-15"></a>

[15] McNemar Q (1947) Note on the sampling error of the difference between correlated proportions or percentages. Psychometrika 12(2):153–157. <https://doi.org/10.1007/BF02295996>.

<a id="ref-26-16"></a>

[16] Connor R J (1987) Sample size for testing differences in proportions for the paired-sample design. Biometrics 43(1):207–211. <https://doi.org/10.2307/2531961>.
