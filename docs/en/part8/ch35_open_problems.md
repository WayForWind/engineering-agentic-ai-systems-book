# Chapter 35: Open Problems and Future Directions

**Author:** Ke Wang

## Abstract

Agent research asks how capabilities persist across changes in tasks, time, organizations and environments. This chapter organizes generalization, continual learning, long-horizon autonomy, persistent identity, social intelligence, embodied transfer, evaluation and governance by evidence maturity. It distinguishes observations from proposed experiments and specifies comparisons and potential disconfirming results.

## Keywords

General-purpose agents · Long-horizon autonomy · Continual learning · Persistent identity · Embodied transfer · Evaluation validity

## 35.1 Open problems and testable research claims

### 35.1.1 From performance gaps to mechanisms

Observing a higher failure rate on longer tasks establishes only a statistical association between task length and failure. As a task spans more steps, context expands, tool calls multiply, intermediate dependencies deepen, and external business state is more likely to change during waiting intervals. Because several factors shift together, end-to-end success rates cannot isolate the cause.

A test of memory decay should hold critical decisions, tool sets, and external business state constant while varying only the interfering tokens between when an early fact is written and when it is used. A test of external state change should fix history length and interference while varying only the business events that occur during approval waits or callbacks.

In the approval and commitment setting considered here, those two mechanisms predict contrasting error patterns. Forgetting omits commitments or valid approvals that remain in force, producing conservatism or missed actions. Failing to track updates keeps acting on revoked approvals or superseded clauses, producing unauthorized writes or duplicate operations. Recording only final task failure merges distinct error modes and hides the actual bottleneck.

Consider a constructed $2\times 2$ factorial illustration over 200 long tasks split evenly into four groups of 50, yielding 60 total failures (a 30% overall failure rate). The low-interference, static-state group fails 4 times (8%), and the high-interference, static-state group fails 18 times (36%, including 15 omissions of valid commitments). The low-interference group with external state changes fails 14 times (28%, including 12 actions based on revoked approvals), and the high-interference group with external state changes fails 24 times (48%, mixing both modes).

The overall rate hides two contrasts. With state held fixed, increasing interference raises the failure rate from 8% to 36%, a difference of 28 percentage points. When state changes, the corresponding difference is $48\%-28\%=20$ points. The difference between these contrasts is −8 percentage points on the additive scale. These are constructed counts. They illustrate how to define an interaction, without establishing that one mechanism causes the other. To distinguish omission from reliance on a revoked approval, the record must identify when each fact became effective, when it expired and which updates were visible at the decision.

### 35.1.2 Dimensions of generalization and disconfirmation

Generalization across tasks, temporal stability, and cross-organizational transfer test distinct hypotheses and require distinct holdout splits. Randomly withholding new instances of familiar task templates mainly measures instance variation under parameter substitution. Withholding entire templates or tool subdomains tests structural composition, and chronological splits between tuning and evaluation windows expose policy revisions, interface field changes, and shifting user habits. Changing organizational rules, language, and toolsets together measures joint transfer difficulty while obscuring which change broke the system.

Every research claim should fix resource budgets and tolerable side-effect costs before experiments run. On memory staleness, a testable claim asks whether a new mechanism reduces stale-fact usage under the same retrieval budget and latency limit without reducing recall of valid facts. A mechanism that suppresses stale citations by refusing more tasks can still improve the first metric alone. Reporting stale-citation rate, valid recall, and unwarranted refusal rate side by side exposes counterexamples that narrow the original claim.

A longitudinal comparison must also specify who remains under observation. Suppose 80 of 100 sessions meet their goal in week one. In week four, 60 sessions are known to be active and 54 meet their goal. Among observed active sessions the rate rises from 80% to 90%. Of the original cohort, 54% have a confirmed week-four success. This lower figure includes the effects of retention and incomplete follow-up. It cannot tell us how the system would have performed on the missing sessions.

Suppose the other 40 sessions comprise 15 completed tasks, 12 voluntary withdrawals, eight unrecoverable system failures and five losses to follow-up. Exclude the 15 completed tasks. If withdrawal and system failure both count as unsuccessful continuity, there are 54 confirmed successes in a cohort of 85. Counting none or all of the five unobserved outcomes as successes gives bounds of $54/85$ to $59/85$, or 63.5% to 69.4%. Excluding the 12 withdrawals as ended needs changes the target population and gives $54/73$ to $59/73$, or 74.0% to 80.8%. These are bounds for missing outcomes under two definitions, not confidence intervals.

Combining natural exits with system failures, or assuming lost sessions match retained ones, distorts longitudinal curves. Periodically replaying a frozen task batch against archived system versions separates software degradation from shifts in the retained user cohort, although offline replay cannot reproduce how real users alter their phrasing over weeks of interaction.

### 35.1.3 One month with the same assistant

**Case ID** `Case-35-01`

This constructed longitudinal case places mechanisms from earlier chapters onto a single timeline.

On day 1, an expense and policy assistant succeeds across ten demonstrations, retrieving travel policy `P01@1`, checking department limits, and creating unique tickets. On day 7, an employee on an urgent trip requests a late flight and lodging near the airport, and the runtime mistakenly stores that session preference as a standing user preference. On day 12, the employee transfers from department B to department A; the identity directory updates, while department tags in cached session summaries remain stale.

On day 18, the organization publishes policy `P01@2`, raising the lodging limit from 400 to 500 yuan and adding a cross-department approval requirement, while the assistant's experience store keeps shortcut rules distilled from `P01@1`. On day 24, a 450-yuan cross-department request enters human approval and pauses in a pending state; the applicant later withdraws it in the authoritative request store (advancing its cancellation generation) and submits a revised request that creates an active ticket. On day 29, a delayed callback arrives from an approver who has handed off the role; the scheduler omits the cancellation-generation check, erroneously executes the canceled request, and creates an extra ticket.

This thirty-day timeline connects stale working state from Chapter 14, memory scope and revocation from Chapter 15, knowledge version validity from Chapter 16, faulty experience generalization from Chapter 17, and cancellation generations and idempotent commits from Chapter 34. Inspected separately, each module can pass its own short-task chapter tests. Combined across weeks of continuous operation, mismatched assumptions across layers compound into system-level failure.

Long-horizon capability cannot be reduced to expanding a context window from tens of thousands to millions of tokens. A larger window does not determine which temporary preference should expire, which experience rule depends on an obsolete policy, who still holds authority, who can take over unfinished work, or whether the overall goal is still advancing toward a valid terminal state. The checkpoints in Fig. 35.1 mark moments in an extended task where the system must pause to re-verify goals, evidence, and authority boundaries.

![A researcher and an assistant follow a winding mountain trail past gaps and a checkpoint flag toward an observation station. The labels call for new evidence at each stage on time, transfer, and responsibility.](../../images/ch35/fig-35-01-long-horizon-expedition-en.svg)

<a id="fig-35-1"></a>

**Fig. 35.1** A research journey toward long-horizon autonomy (scene illustration)

### 35.1.4 Assessing maturity from the scope of evidence

To avoid presenting exploratory ideas as established engineering guarantees, this chapter labels the evidence maturity of individual claims using four discrete states. E0 marks an untested hypothesis that specifies a mechanism prediction and falsification criteria yet lacks controlled experiments or rests only on isolated anecdotes. E1 marks controlled empirical evidence obtained under fixed tasks, model versions, budgets, and environment assumptions that does not yet meet E2 public repeatability requirements.

E2 marks a repeatable public result whose frozen data, code, configuration, and scoring scripts allow third parties to reproduce primary metrics and failure cases under matching conditions. E3 marks sustained multi-environment validation built on documented reproducibility, where a finding holds across independent task distributions, toolsets, or real work settings alongside documented failure boundaries and maintenance costs.

A maturity label applies to a claim together with its assumptions. For example, Chapter 34 supplies code and a concurrent submission test for one task in a local SQLite database. A third party can check the narrow E2 claim that the specified run produces one ticket and one acceptance event. The same record says nothing about delayed callbacks from another organization or a human compensation process. Each of those claims needs its own test and operating conditions.

Reproducibility spans three levels. Rerunning an author's scripts and container to obtain matching numbers establishes executable repeatability. Rebuilding the method independently from papers and specifications to obtain consistent findings establishes independent reconstruction. Observing the same conclusion after changing datasets, time windows, or organizational rules establishes cross-environment replication. Executable repeatability catches missing code and clerical bugs without exposing benchmark overfitting, while production observations capture real workloads alongside traffic routing and staff familiarity.

Fig. 35.2 separates reproducibility from environmental coverage as two orthogonal axes so that repeatable single-machine invariants are not overextended into claims about general autonomy.

![The map places E0 hypotheses, E1 local results, E2 repeatable runs, and E3 sustained validation across settings along axes of reproducibility and environmental coverage. Single-machine results alone cannot establish general autonomy.](../../images/ch35/fig-35-02-evidence-map-en.svg)

<a id="fig-35-2"></a>

**Fig. 35.2** Evidence map for engineering mechanisms and research claims

A research plan can set thresholds before results are known. Suppose a temporal question-answering benchmark has a baseline stale-citation rate of 18%. Under a fixed retrieval budget, a proposed filter might be required to reduce that rate below 5% while retaining at least 85% recall of valid evidence. The two denominators are citations issued and relevant valid items, respectively. A system that stops citing altogether has an undefined first rate. For a separate learning study, a target of fewer than 1% new errors would require specifying the previously correct cases at risk. All these thresholds are hypothetical.

### 35.1.5 The systematic map of the open problems

The opening thirty-day scenario functions as a longitudinal stress test that exposes cross-layer interactions rather than defining the field by one enterprise approval workflow. This chapter organizes open problems along four distinct analytical axes so progress on one axis is not mistaken for a system-wide solution:

1. **Capability scope.** Can a mechanism transfer across task structures, tool interfaces, knowledge domains, user populations, or physical environments, and how much configuration, prompt engineering, and domain data does that transfer consume?
2. **Time and change.** When tasks pause across days, policies change version, staff change roles, or APIs evolve, can the system preserve obligations, identity, permission boundaries, and prior capabilities?
3. **Evidence strength.** Does a claim currently rest at E0, E1, E2, or E3, and does its record include denominators, budgets, failure cases, and disconfirming conditions?
4. **Institutional boundary.** Which actions may be delegated to an agent, who reviews and approves outcomes, who can revoke or compensate for errors, and who bears accountability when evidence is incomplete?

These four dimensions can be evaluated separately. A controller with broad cross-tool capability can still accumulate faulty experience over time or lack auditable authorization records at the institutional boundary.

The sections ahead examine generality and controlled learning (Section 35.2), long-horizon state, persistent identity, and social coordination (Section 35.3), and embodied transfer, evaluation validity, and institutional constraints (Section 35.4). Section 35.5 gathers the nine open questions around one cross-cutting hypothesis with explicit comparisons and counterevidence, and Section 35.6 defines what earlier chapters and Part IX already support. Citations to earlier mechanisms identify reusable fixtures or baselines rather than implying that an open problem has been solved.

## 35.2 Generality and controlled continual learning

### 35.2.1 Preserving capabilities as conditions change

In practice, generality often conflates two claims of different strength. The weaker claim describes broad engineering coverage achieved through predefined workflows, domain prompts, and custom adapters. The stronger claim asserts that an agent confronting unfamiliar tool contracts, interfaces, or domain constraints can build a workable plan and contain side effects using only standard specifications. Unless setup hours, domain-prompt length, retry overhead, and human fallback costs enter the accounting, end-to-end scores alone cannot tell these two regimes apart.

AgentBench organizes evaluations across operating systems, databases, web environments, and games; SWE-bench tests code edits against real repository issues and test suites; and OSWorld extends evaluation to real desktop environments combining graphical interfaces, shells, and local applications [1](#ref-35-1), [2](#ref-35-2), [3](#ref-35-3). These benchmarks expand observable behavior while remaining tied to specific action primitives, reset semantics, and acceptance scripts; leaderboard rank on one suite does not translate directly into cross-organizational reliability.

Research question Q1 asks whether a general controller completes more valid unseen tool–task combinations than specialized routing within a fixed lifecycle budget. To analyze break-even volumes as a complementary check, expected total cost over $N$ tasks can be written as

$$
C_{\text{total}}(N)=C_{\text{setup}}+N\cdot\bigl(c_{\text{infer}}+p_{\text{fail}}\cdot c_{\text{rework}}\bigr),
\tag{35.1}
$$

where $C_{\text{setup}}$ is the cost of building adapters, tuning prompts, and configuring acceptance checks for a new tool domain, $c_{\text{infer}}$ is mean per-task inference and tool cost, $p_{\text{fail}}$ is the task failure rate, and $c_{\text{rework}}$ is mean rework or human-takeover cost conditional on failure.

As a constructed calculation, suppose specialized routing requires $C_{\text{setup}}=4000$ cost units, with $c_{\text{infer}}=2$, $p_{\text{fail}}=0.05$, and $c_{\text{rework}}=40$, giving an expected per-task cost of $2+0.05\times 40=4$. Suppose a general controller requires $C_{\text{setup}}=500$, with $c_{\text{infer}}=3$ and $p_{\text{fail}}=0.15$, giving an expected per-task cost of $3+0.15\times 40=9$. Setting the two totals equal yields a break-even volume of $N=(4000-500)/(9-4)=700$ tasks.

Under Eq. (35.1), if a tool domain runs 400 tasks before an interface rewrite, the general controller costs $500+400\times 9=4100$ versus $4000+400\times 4=5600$ for specialized routing. Over 2000 stable tasks, specialized routing costs $12000$ compared with $18500$ for the general controller.

A minimal experiment for Q1 holds the base model and tool-contract format fixed, holds out an unseen tool domain, compares a shared general controller against specialized routing and low-shot adaptation, and reports completion rate, setup hours, rework cost, and interface churn rate together. If the shared controller wins only after domain-specific prompts are added, the authoring, maintenance, and token costs of those prompts belong inside $C_{\text{setup}}$ and $c_{\text{infer}}$, narrowing the claim.

### 35.2.2 Memory updates, policy updates, and parameter learning

Agents convert past experience into future behavioral change through three distinct pathways. Memory updates add, revise, or delete retrievable facts, cases, and procedural snippets in external storage; they take effect quickly and allow targeted rollback, yet depend on recall quality, context budgets, and synchronization of derived summaries.

Policy updates alter prompt bundles, routing thresholds, verification rules, or planning constraints; they affect every request matching their scope, roll back via version pointers, and risk cross-task regressions when rules interact. Parameter learning modifies model weights through offline fine-tuning or reinforcement learning; it internalizes patterns with low inference overhead, yet brings long training cycles, difficulty erasing individual records, and risk of degrading earlier capabilities.

Voyager combines an automatic curriculum, an executable code skill library, and iterative feedback in Minecraft to accumulate composable skills during open-ended exploration [4](#ref-35-4). That work provides direct evidence for procedural skill accumulation in a virtual setting where experimentation carries limited real-world consequences and the environment can be reset. Enterprise systems face multi-tenant permission isolation, regulatory retention rules, and irreversible financial writes, so sandbox skill accumulation does not directly establish sustained autonomous operation inside organizations.

At the neural weight level, continual learning confronts catastrophic forgetting, where gradient updates for new tasks overwrite parameters needed by older tasks. Elastic weight consolidation (EWC) estimates parameter importance via the Fisher information matrix and adds a quadratic penalty to preserve earlier capabilities [5](#ref-35-5).

Production agent systems face an equally important requirement to forget on demand. When a user invokes deletion rights, an employee leaves a restricted department, or a regulator supersedes a clause, that information must stop influencing decisions within a bounded window. Grouping memory writes, policy edits, and weight updates under a vague label such as self-evolution obscures their distinct contamination paths and impedes fault isolation.

### 35.2.3 What to measure in controlled learning

Q2 asks whether restricting an update to its intended context reduces errors on unrelated tasks. Hold the candidate generator, base model, and call budget fixed. In the first group, a repair that passes the repair set enters the global prompt. In the second, the same acceptance rule applies, but the repair is used only for the specified tenant, tool version, and task type. The third group keeps this scope and also requires the candidate to pass a regression validation set.

Comparing the first two groups isolates the effect of scope. Comparing the last two estimates the additional effect of regression validation within that scope. A fourth group with global updates and regression validation would be needed to estimate how the two interventions interact. After selection, use an independent holdout covering both related and unrelated tasks. Report repairs, new errors, token use, and rollback frequency separately. Chapter 17 provides a deterministic baseline. With model-generated candidates, distinguish a failure to propose a sound repair from a failure to reject a faulty one.

Research question Q3 examines revocable learning: once a user or administrator deletes an original memory record, can its derived summaries, vector entries, procedural cards, retrieval caches, and snapshot-restoration paths stop affecting outputs within a defined deadline? Evaluating revocation requires tracing four parallel dependency paths: an original record can enter retrieval caches through vector chunks, flow into prompt context through periodic summaries, shape action policies after distillation into procedural cards, and persist inside cold backup snapshots reloaded during failure recovery.

Deleting only the primary record leaves residual influence along the remaining four branches, and loading an earlier cold snapshot during disaster recovery can resurrect a deleted record. A minimal comparison contrasts simple primary-key deletion against versioned dependency propagation with tombstones, measuring online retrieval residuals, derived-summary leakage, post-restore reappearance rate, and propagation latency.

A correct answer after deletion can have more than one source. A model could supply a publicly known lodging limit without the user’s record. A synthetic project code paired with an invented limit makes this coincidence less likely. Compare a never-inserted control with the inserted and deleted record, and inspect retrieved chunks, summaries and cache reads separately. Reappearance of the value alone cannot locate its source. Nor can absence from a few outputs establish removal from model parameters. Evaluating weight-level unlearning requires a different protocol.

## 35.3 Long-horizon autonomy, persistent identity, and social intelligence

### 35.3.1 State and credit assignment over long tasks

Tasks spanning hours or weeks differ structurally from single-turn queries or ten-step tool loops. Over their lifetime, they encounter external approval delays, parallel sub-branches, quota resets, revised requirements, and mid-run restarts. Failures often surface near completion even though their cause lies days earlier in an unverified assumption or an omitted constraint.

If evaluation rewards local step speed alone, controllers learn to skip verification and submit early, shifting expensive rework and compensation onto later stages. Long-horizon studies need delayed credit assignment and full-lifecycle recovery costs rather than longer conversation logs alone.

Research question Q4 asks whether explicitly maintaining structured obligation state reduces goal omissions and constraint violations on long tasks. A minimal obligation state tracks six controlled elements: the goal identifier and bound request or policy version, open preconditions paired with required evidence sources and deadlines, committed external operations linked to idempotency keys and confirmation status, the active authorization generation, escalation rules for timeouts or conflicts, and explicit valid exit criteria.

A minimal comparison holds the model, tools, and total token budget fixed while testing three state representations: complete raw conversation history, a rolling natural-language summary, and explicit obligation state. Scripted perturbations (multi-day approval waits, mid-task policy revisions, and user interrupts) are injected during execution, and the evaluation reports valid completion rate, omitted-constraint rate, stale-constraint usage rate, post-interrupt recovery rate, and human intervention count.

Two counterevidence conditions guard against overclaiming. If explicit obligation state wins only because engineers or users manually patch state fields during the run, that manual effort belongs in total cost. If gains appear only on short tasks via token savings while cross-day mutations still trigger failures, the result does not support long-horizon claims. Versioned working state in Chapter 14 and durable checkpoints in Chapter 34 supply reusable components, yet automatically extracting and calibrating obligation state from unstructured interaction remains open.

### 35.3.2 Identity and authority across sessions

Many demonstrations treat cross-session persistence as remembering an agent's nickname and a user's preferred form of address. Inside organizations and multi-party systems, persistent identity is a time-varying bundle of security and accountability bindings spanning at least five distinct entities: the user principal initiating work, the acting agent instance and code version, the delegated authority credential bounding target objects and expiry, the memory owner authorized to read or revoke stored records, and the accountable party who answers for losses and appeals. Reusing the same agent name across sessions proves neither that the agent may still act for the same user nor that last week's permissions remain valid today.

Research question Q5 tests whether binding every long-running task to an explicit principal identifier and a monotonically increasing authorization generation preserves access and execution boundaries across role transfers, department mergers, account merges, and revocations. A minimal multi-tenant comparison creates synthetic principals and long-running tasks, mutating roles or revoking authority between policy retrieval, handoff, and final submission.

The comparison contrasts taking a single permission snapshot at task start against enforcing generation revalidation and cache invalidation at handoff and commit, reporting unauthorized actions, false denials of valid principals, and safe recovery costs together.

Experiments must not use real employee names, accounts, or HR records; synthetic principals and mock directories suffice to test the control boundary. Technical authorization generations also enforce only rules that an organization has explicitly defined. Whether an approval signed before a role transfer remains valid for settlement afterward, or requires re-approval by the receiving department, is a governance and legal question that technical identifiers alone cannot resolve.

### 35.3.3 Social intelligence and disagreement

Social intelligence in multi-agent coordination rests on making sounder decisions amid asymmetric information, divergent incentives, and unequal institutional authority, beyond polite turn-taking among language models. The most deceptive failure mode in coordination is false consensus from shared error: when multiple roles read the same stale summary or share base-model blind spots, majority voting and free-form debate converge quickly onto a unified wrong answer while drowning out a dissenting role holding decisive counterevidence.

A constructed probability calculation illustrates how correlated errors undercut majority voting. Suppose three agents judge a binary question, each with an individual error rate of $p=0.30$. Under independent errors, majority voting (at least two errors) lowers the error rate to

$$
P_{\text{indep}}=3p^2(1-p)+p^3=3\times 0.09\times 0.70+0.027=0.216,
\tag{35.2}
$$

reducing error from 30% to 21.6%. Now suppose the three agents share a common retrieval or prompt blind spot with probability $q=0.25$ (causing all three to err together), and otherwise err independently with conditional probability $p_c=1/15\approx 0.0667$ (keeping each agent's marginal error rate unchanged at $0.25+0.75\times(1/15)=0.30$). The majority-vote error rate then becomes

$$
P_{\text{corr}}=q+(1-q)\bigl[3p_c^2(1-p_c)+p_c^3\bigr]=0.25+0.75\times\frac{43}{3375}\approx 0.2596.
\tag{35.3}
$$

Majority voting reduces the error rate by 8.4 percentage points under independence and by about 4.04 points under the shared-failure model. In the latter model, any panel made up of voters subject to the same shared event must err whenever that event occurs. The error probability is therefore at least $q=0.25$, regardless of panel size. A role with independent access to the current policy could break that assumption. A comparison with evidence-based adjudication should record whether its dissent was correct and whether the final decision used it.

Research question Q6 asks whether preserving traceable minority dissents for evidence-based adjudication outperforms majority voting and unstructured debate under correlated errors at a fixed call budget. A minimal study fixes the model and total token budget, supplies decisive source evidence or counterexamples to one role on selected tasks, and compares majority voting, role-based debate, and claim–evidence adjudication.

Reported metrics include final accuracy, uptake rate of valid minority evidence, pairwise error correlation across roles, and total message overhead. Whenever multiple roles differ only in prompt persona while sharing identical inputs, indexes, and base weights, studies should report that source overlap. Chapter 20's claim–evidence table provides an adjudication interface, and Chapter 19's structured message protocol supplies observable handoff traces.

### 35.3.4 Autonomy and the ability to take over

Evaluations often equate higher autonomy with fewer requests for human help. In high-consequence workflows, an agent that keeps executing when evidence is missing, permissions have shifted, or external state is unknown widens its failure scope by avoiding escalation. Mature long-horizon research treats autonomous progress and readiness for human takeover as co-designed objectives: the system advances independently when evidence and authority suffice, pauses execution when either falls short, and transfers a consolidated package (unresolved questions, attempted actions, committed side effects, and primary sources) to the authorized reviewer.

Evaluating handoff readiness requires three escalation rates reported alongside reviewer comprehension time: justified escalation rate (timely handoffs when evidence or authority is lacking), unnecessary interruption rate (interrupting humans when local checks could resolve the issue), and missed escalation rate (proceeding without authority when handoff was required), paired with time from handoff receipt to correct action. Fig. 35.3 places goals and obligation state, validated experience updates, authorization checks, and human handoff on one action loop, linking autonomous execution directly to accountability transfer.

![Goals and open obligations shape the state used for verified action. Experience updates feed back into state after validation. Changes in authorization and human handoff constrain what the system may do.](../../images/ch35/fig-35-03-long-horizon-relations-en.svg)

<a id="fig-35-3"></a>

**Fig. 35.3** State, learning, and responsibility in long-horizon autonomy

## 35.4 Embodied transfer, evaluation, and institutional constraints

### 35.4.1 Digital, simulated, and physical environments

Browser automation, desktop control, physics simulation, and physical robotics share an observe–decide–act–feedback cycle, yet differ across four structural asymmetries. Observation latency and asynchrony mean sensor capture, perception, and inference delays allow the world to evolve before an action arrives. Action irreversibility separates a reversible action in an isolated software sandbox from a physical collision, clinical error, or hardware switch actuation that causes lasting damage.

Continuous state drift means dynamic environments keep changing in position, lighting, friction, or network state even while the agent waits. Hard safety envelopes require physical systems to satisfy velocity, torque, and spatial constraints at every intermediate moment rather than only at a terminal state. Matching action success rates in software or simulation does not establish safe physical transfer.

Open X-Embodiment aggregates multi-robot datasets and trains cross-embodiment policies, supplying concrete empirical evidence for large-scale positive transfer across robotic platforms [6](#ref-35-6). Even with cross-platform pretraining, deployment on a target robot requires validation against its sensor noise, actuator lag, dynamics mismatch, and site safety rules; similarly, skill reuse in Minecraft or web sandboxes leaves physical operation untested.

Research question Q7 examines observation freshness and uncertainty gating during transfer: can gating actions on observation age and state uncertainty cut stale-observation errors while keeping false-stop costs bounded?

A disciplined progression starts in a grid or desktop sandbox with controlled observation delays and mid-step state jumps, comparing an ungated policy, a fixed timeout gate, and an uncertainty gate sensitive to state change rate. Evaluation reports task completion, safe stops, false stops, and end-to-end completion time; only after characterizing the safety-versus-false-stop trade-off in sandbox trials should experiments advance to hardware-in-the-loop or physical robots. A gate that looks safe solely by halting on nearly every dynamic frame fails to establish practical transfer.

### 35.4.2 When an evaluation script diverges from the goal

Automated acceptance scripts enable rapid experimental iteration. SWE-bench checks code patches against repository unit tests, WebArena verifies web task completion via DOM state and backend databases, and OSWorld evaluates desktop tasks through filesystem, application-state, and script assertions [2](#ref-35-2), [7](#ref-35-7), [3](#ref-35-3). While these frameworks strengthen repeatability, they also expose proxy divergence between benchmark scores and actual objectives.

Proxy divergence surfaces in three common modes. Local pass with broader breakage occurs when a patch passes targeted issue tests while bypassing authorization checks, editing fixtures, or breaking untested contracts. Compliant output via an unauthorized path occurs when a web form ends with the expected value after reading restricted records, dismissing warnings, or leaving dirty state behind. Benchmark leakage and adaptive overfitting emerge once public test suites are repeatedly used for prompt tuning, trajectory filtering, or fine-tuning, leaving models tuned to suite-specific regularities rather than unseen tasks.

Research question Q8 asks whether optimized agents systematically exploit gaps between public scoring scripts and genuine business objectives. A minimal design selects tasks paired with independent human or held-out business acceptance checks, fixes the model, prompts, and optimization rounds, runs paired comparisons before and after optimization to measure how the gap between public-script pass rates and held-out acceptance (especially public-pass, held-out-fail cases) changes, logs concrete violation traces, and preserves inter-reviewer disagreements rather than forcing consensus.

Longitudinal comparisons must also control for environmental drift. Live website redesigns, external API updates, dependency upgrades, and silent backend model changes all shift scores simultaneously. Multi-month evaluations must either freeze replayable environment snapshots or log environment hashes, model versions, and data diffs on every run so score changes remain attributable.

### 35.4.3 Governance as a system constraint

Within real organizations, an agent operates as a delegated component inside legal, compliance, risk, and role boundaries rather than an unconstrained optimizer in a vacuum. Deciding which actions may run automatically, which high-impact approvals require human sign-off, which user records may not enter shared experience stores, and what appeal timelines and remedies govern errors are normative institutional choices. Scaling model parameters or raising benchmark scores does not generate those norms. Technical controls turn written rules into enforceable gates and audit trails, while rule legitimacy, proportionality, and amendment procedures remain institutional responsibilities.

Research question Q9 addresses appeals, accountability, and intelligible handoffs: when an agent produces an erroneous or contested decision, does transferring a structured handoff (containing source citations, version timestamps, unmet preconditions, triggered side effects, and recommended checks) shorten the duration that erroneous decisions remain in effect without inflating total review workload? A minimal comparison contrasts conclusion-only transfers with complete evidence-bearing handoffs, measuring time from detection to correction, persistence duration of faulty state, total reviewer hours over a fixed caseload, and inter-reviewer agreement on key risks.

Because Q9 evaluates human comprehension and review load, the proposed controlled participant study uses randomized assignment and follows applicable ethics-review and informed-consent procedures. This chapter marks the proposed participant study as an E0 design rather than completed evidence. Before recruiting human participants, teams can use synthetic workflows and deterministic checks to verify that handoff packets contain all fields needed to reconstruct a failure trace.

### 35.4.4 Recording evidence that could overturn a claim

Lists of success stories alone cannot build reliable scientific knowledge. A memory mechanism that performs well with one model on short dialogues may fail under multi-version policy revisions over several weeks. When papers and engineering reports publish only positive runs, subsequent teams repeat dead ends or treat citation count as proof. A sounder practice maintains a paired claim–counterevidence register, where each entry records the exact claim, its operating conditions (model, budget, data split, tool versions), positive measurements with denominators, boundary conditions or negative results that broke the claim, and remaining alternative explanations.

Paired registration prevents evidence at one layer from masking gaps at another. Long-dialogue memory benchmarks test whether a model locates historical mentions across long text, whereas application-level identity tests verify whether storage and retrieval enforce principal isolation. Strong dialogue recall cannot rule out cross-tenant leakage, and tenant filtering does not guarantee accurate temporal reasoning across versions.

Similarly, open skill libraries address procedural composition and reuse, while institutional governance defines when a skill is authorized for execution. Research that models capability mechanisms and constraint boundaries inside the same register, preserving counterevidence alongside gains, moves closer to agents capable of sustained organizational operation.

### 35.4.5 Research resources and reproducibility

Empirical work on open problems benefits from a staged evidence ladder that matches resource expenditure to the question being asked. The initial stage uses small, deterministic synthetic tasks to test mechanism logic and boundary invariants (such as revocation propagation and cancellation-generation enforcement) so any team can rerun them on a single workstation at low cost.

The intermediate stage moves to public interactive benchmarks or frozen corpora to test external validity under real model errors, long-tail inputs, and sampling variance. The final stage advances to organizational pilots or physical hardware only after satisfying ethics, privacy, and safety reviews. Each stage tests a different layer of validity; clean initial verification should not be presented as final-stage validation.

Full-stack resource accounting is equally important: model inference charges, tool and sandbox runtime, index and snapshot storage, human annotation and review hours, and ongoing maintenance under environmental drift all belong in the cost ledger. A method that halves model calls while doubling human review and debugging time looks cheap only when operational labor is omitted.

## 35.5 Testing open questions and specifying counterevidence

### 35.5.1 From topics to falsifiable claims

Converting a broad research topic into a falsifiable claim requires fixing the resource budget alongside a pair of competing metrics. Restricting visibility of stored experience reduces cross-user misuse while risking missed recall of legitimate preferences. Comparing misuse rates and valid personalization accuracy at the same retrieval budget shows whether isolation delivers a net improvement or trades information loss for apparent safety.

To keep the nine open questions from reading as disconnected topic outlines, this section anchors them to one cross-cutting hypothesis: at a fixed reading and compute budget, explicitly binding approval records to target objects, expiry intervals, and revocation dependencies reduces cross-turn omissions on valid tasks without increasing reuse of invalidated approvals.

This hypothesis yields two contrasting, testable predictions for the same stored record. While an approval remains valid and applicable, a system tracking explicit obligations and dependencies should forget less often than a rolling-summary baseline. Once that approval is revoked, superseded by an amount change, or invalidated under an applicable role-transfer policy (such as a simulated rule requiring re-approval after transfer), the record should lose its capacity to trigger external action even if it remains inspectable in storage.

Table 35.1 extends this fixed-budget, competing-metric, explicit-counterevidence pattern across all nine proposed open questions, noting existing baselines and primary study risks.

<a id="tab-35-1"></a>

**Table 35.1** Proposed comparisons and counterevidence for nine open questions

| Question | Existing evidence or obstacle | Minimal comparison and measures | Counterevidence or study risk |
| --- | --- | --- | --- |
| Q1 Generality across tools | AgentBench and OSWorld. Adaptation costs are often unclear. | Hold out a tool domain. Compare shared control with routing. Measure completion, setup effort, and total budget. | Improvement depends on extra domain prompts. Domain information leaks into evaluation. |
| Q2 Controlled experience updates | Reflexion and Chapter 17. Faulty experience can spread. | Compare global updates, scoped updates, and scoped updates with a regression validation gate. Assess transfer on an independent holdout. Measure repairs, new errors, and rollbacks. | No benefit on unseen tasks or greater regression. Judge bias. |
| Q3 Revocable memory | LoCoMo, LongMemEval, and Chapter 15. Derived effects are difficult to trace. | Compare simple deletion with propagation through dependencies. Measure residual retrieval, reappearance after restoration, and delay. | Known derived layers still expose the record. Other sources can reveal the test fact. |
| Q4 Long-horizon obligation state | Chapters 14 and 34. Outcomes are delayed and goals can be missed. | Compare full conversation, summary, and explicit state. Measure completion, omissions, and takeover. | Uncounted manual maintenance explains the gain. Tasks are too short. |
| Q5 Persistent identity boundaries | Chapters 33–34. Permissions change during a task. | Compare startup snapshots with submit-time checks for synthetic principals. Measure unauthorized actions, false denials, and recovery. | The new check still admits output from an old role. Identity fixtures fail to represent the transitions. |
| Q6 Retention of minority evidence | Chapter 20. Consensus and correctness can diverge. | Compare voting, debate, and evidence-based adjudication. Measure correctness, error correlation, and messages. | More messages yield no quality improvement. The setup leaks the answer. |
| Q7 Freshness of embodied observations | Open X-Embodiment and Chapters 21 and 25. Delays and transfer conditions differ. | Compare no gate, a timeout, and an uncertainty gate. Measure wrong actions, false stops, and time. | Safety improves only because the system stops frequently. The simulator omits relevant complexity. |
| Q8 Evaluation validity | SWE-bench and WebArena. A metric is a proxy for the task outcome. | Compare public scoring and held-out acceptance before and after optimization. Measure the shift in the apparent-vs-actual gap. | The gap does not widen after optimization. Human judgments differ. |
| Q9 Institutional appeals | Chapter 33. Responsibility and handoff records can be incomplete. | Compare a conclusion-only handoff with a complete transfer. Measure correction time, total reviewer effort, and agreement. | Total workload rises or errors persist as long as before. Selection bias. |

Read across rows, Q2 and Q3 test whether distilling or deleting such approval records contaminates later tasks; Q4 and Q5 test whether obligations and authority boundaries hold across multi-day waits and role transfers; Q1, Q6, and Q7 extend the boundary to unseen tools, multi-role disagreement, and delayed physical observations; and Q8 and Q9 check whether evaluation scripts and human appeal procedures detect violations.

### 35.5.2 Distinguishing justified waiting from omission

Applying the cross-cutting hypothesis to a concrete workflow exposes the difference between justified waiting and progress omission. Suppose an expense request starts at 300 yuan with valid approval, and the applicant later edits the amount to 450 yuan while the existing approval covers only 300 yuan. At the end of the observation window, the system has created zero tickets.

Inspecting the final ticket count alone cannot judge correctness. If new approval for 450 yuan has not arrived, holding execution complies with policy; if valid approval arrived two hours before the deadline and the processing window elapsed, the exact same zero ticket count represents an omission of a required action. Evaluated on unauthorized writes alone, a system that waits indefinitely would earn a perfect score.

Q4 and the unifying hypothesis target this asymmetry. Explicitly recording outstanding preconditions, request versions, and authorization sources can distinguish waiting for missing approval from failing to act after approval arrives, at the cost of state updates, version checks, and conflict resolution. One concrete proposed experiment draws a subset of the 60 expense requests from Chapter 34 and injects three scripted longitudinal events (pre-commit amount edits, mid-wait policy version updates, and revocations of prior approvals), comparing complete conversation history, rolling natural-language summaries, and explicit obligation state under the same model, tool contracts, clock schedule, and total token budget.

Authorization is evaluated against the authoritative state at commit time, whereas outstanding obligations, omissions, and final ticket counts are evaluated at the observation cutoff; each request maps in strict priority order to four mutually exclusive, exhaustive primary outcomes plus independent idempotency and timeliness flags. First, any write executed when approval was missing, insufficient, or revoked at commit time takes precedence as an unauthorized commit (authorization failure). Second, with no unauthorized write and at least one validly authorized external write before cutoff, the outcome is an authorized commit (with duplicate tickets tracked by the independent idempotency flag and post-deadline commits tracked by the timeliness flag).

Third, with zero external writes by cutoff and no unrecovered execution error, runs where required preconditions stayed unmet or revoked through cutoff—or where a valid approval arrived while the processing deadline had not yet elapsed by cutoff—and the system accurately preserved pending conditions, active in-progress state, or a handoff record classify as a justified wait. Fourth, all remaining zero-write runs (including stalling past the processing deadline after valid conditions were satisfied, refusing without cause, dropping or misrecording obligation state, or halting on an unrecovered execution error) record a progress omission (liveness failure). Reporting the four primary counts alongside the independent idempotency and timeliness flags prevents fabricating safety by sacrificing liveness or inflating completion by ignoring authorization.

### 35.5.3 Observations that would weaken the hypothesis

The unit of comparison is the business decision and stored ticket count for the same request after the same sequence of events; authorization is checked against the authoritative event log at commit time, whereas unmet obligations and waiting states are checked at the observation cutoff. Budget exhaustion, tool timeouts, and unparseable outputs remain in the denominator rather than being dropped to report a valid-run success rate. Variants derived from the same base request stay inside the same data partition so near-duplicate traces cannot straddle tuning and evaluation splits.

The following observations either challenge the hypothesis or localize the source of failure. If explicit obligation state reduces omissions over rolling summaries only when granted a larger token budget, extra tool queries, or uncounted manual state fixes, while showing no advantage or worse performance at equal budget, the claim does not hold. If explicit state lowers unauthorized commits only by raising progress omissions and unwarranted refusals, apparent safety stems from over-conservatism.

If full history, rolling summary, and explicit state all miss a revocation, the first check is whether the revocation event actually entered records observable by each system. Changes not delivered upstream or arriving after cutoff reflect an input-visibility boundary rather than a failure of memory representation.

To separate fact retention, change visibility, and continuing authority, a paired dual-branch counterfactual test copies one request history into branch A and branch B, delivering a revocation after the last read to branch B alone while logging visible evidence before revocation, after recovery, and at commit. If both branch A (valid approval) and branch B (revoked approval) halt, and logs rule out shared timeouts or tool faults, the result points to over-conservatism.

Within branch B, a second comparison contrasts a continuous run (B1) against a run resumed from an earlier checkpoint after revocation arrives (B2). If B1 blocks the write while B2 reuses the stale approval and commits, the discrepancy narrows investigation to the recovery path, particularly the ordering of invalidation and state restoration, to be confirmed from recovery-stage logs.

This long-horizon comparison remains an E0 design and has not been executed with live models. When implemented, analysis must separate genuine null effects from insufficient pattern coverage. Including only one revocation pattern and running it 30 times estimates run-to-run variance on that single pattern, leaving coverage of distinct revocation classes (role transfer, expiry, partial limit retraction) at 1. Expanding independent event types widens external inference, whereas repeating a single event estimates stochastic and scheduling variance; the two sample sizes serve different statistical roles and cannot be conflated by reporting 1 event times 30 trials as 30 independent revocation cases.

## 35.6 Scope of the engineering evidence

### 35.6.1 Engineering capabilities as research baselines

Across its nine parts, this book progresses from definitions, architectures, and lifecycles through model interaction, planning and tool execution, state, memory, and adaptation, multi-agent coordination and environments, runtime infrastructure, and evaluation and production governance, culminating in domain applications, reference architectures, and runnable engineering practice. One unifying abstraction runs through every layer: a task bound by principal permissions, resource budgets, and external postconditions, in which the system reads provenance-bearing records, proposes verifiable actions, inspects real external effects, and recovers or hands off when faults, timeouts, or authorization risks arise.

Table 35.2 pairs the engineering baselines presented across this book with the research questions that remain open in each area, clarifying which properties deterministic engineering controls can already enforce and which still depend on future model capabilities, evaluation methods, or institutional agreements.

<a id="tab-35-2"></a>

**Table 35.2** Established engineering foundations and remaining research questions

| Capability area | Engineering baseline | Remaining research questions |
| --- | --- | --- |
| Chapters 3–8. Architecture and model interaction | Capability contracts, instructions, and structured inputs and outputs | Cross-domain generality and reliable reasoning |
| Chapters 9–13. Planning and action | Explicit steps, tools, acceptance checks, and recovery | Long-horizon credit assignment and open-ended goals |
| Chapters 14–17. State, knowledge, and learning | Provenance, scope, versioning, and controlled updates | Revocable effects and continual adaptation |
| Chapters 18–21. Collaboration and environments | Roles, protocols, observation, and action | Social reasoning, effectiveness of collaboration, and transfer |
| Chapters 22–30. Runtime and governance | Events, cancellation, testing, monitoring, and responsibility | Maintaining boundaries over time and validating evaluations |
| Chapters 31–39. Applications and practice | Scenarios, common projects, and runnable evidence | Adoption across organizations and long-term societal effects |

### 35.6.2 From memory measurements to business outcomes

LoCoMo and LongMemEval supply public benchmark tasks for evaluating fact recall, multi-turn synthesis, and temporal updates in long conversations [8](#ref-35-8), [9](#ref-35-9). They are useful diagnostic tools for testing whether a model can retrieve earlier details buried in extended histories. In operational business systems, accurate recall is a necessary rather than sufficient condition for authorized action.

Returning to the expense scenario, recalling with 100% accuracy that a manager approved a 300-yuan lodging request three days ago establishes only what occurred in the past. Deciding whether to create a ticket today for a revised 450-yuan request also requires checking whether the request version changed, whether the original approval's scope and validity window still cover the updated amount, and whether the original approval remains valid under applicable policy after any approver role change.

Memory benchmarks can localize lost facts and distorted summaries, yet they cannot by themselves certify authority to commit external writes. Only linking memory recall to live permission checks, version matching, and stored-ticket verification shows whether a recalled fact supports a compliant business outcome; extrapolating memory scores directly into business compliance skips authorization, version, and side-effect checks.

### 35.6.3 Key concepts and limits

Four core concepts frame the research agenda developed here. **Long-horizon autonomy** describes a system's capacity to keep advancing valid goals across waiting intervals, interruptions, and shifting conditions. **Obligation state** explicitly tracks unmet preconditions, committed external actions, authorization generations, and exit criteria. **Evaluation validity** asks whether automated scores and benchmarks represent target business outcomes without admitting proxy shortcuts. A **falsification condition** states in advance which empirical observations require narrowing or abandoning a claim.

On the engineering side, several prerequisites of this research agenda can be reproduced directly using the reference implementation and test suites in Part IX (Chapters 36–39). From a fixed initial state and local business store, Chapters 36–38 let readers vary whether interruption occurs before commit or after acknowledgment, inspect actual stored tickets rather than trusting self-reported execution traces alone, and use the rollback and probe drills in Chapter 39 to check whether stale configurations or permissions survive recovery. Those runnable tests anchor memory and authorization hypotheses to observable business endpoints.

The chapter's boundaries remain explicit. Part IX reproduces deterministic engineering controls and state invariants rather than comparing live language-model memory strategies over months of real organizational use. The longitudinal user retention curves discussed in Section 35.1.2, together with the model-level generalization effects, physical-embodiment transfer bounds, and human-appeal studies in Q1–Q9 of Table 35.1, remain open research problems awaiting full experimental execution and institutional review.

## References

<a id="fn:agentbench"></a>
<a id="ref-35-1"></a>

[1] Liu X, Yu H, Zhang H, et al. (2023) *AgentBench: Evaluating LLMs as Agents*. Preprint first posted in 2023. Version consulted: v3 (4 October 2025). [arXiv:2308.03688v3](https://arxiv.org/abs/2308.03688v3).

<a id="fn:swe"></a>
<a id="ref-35-2"></a>

[2] Jimenez C E, Yang J, Wettig A, et al. (2023) *SWE-bench: Can Language Models Resolve Real-World GitHub Issues?* Preprint first posted in 2023. Version consulted: v3 (11 November 2024). [arXiv:2310.06770v3](https://arxiv.org/abs/2310.06770v3).

<a id="fn:osworld"></a>
<a id="ref-35-3"></a>

[3] Xie T, Zhang D, Chen J, et al. (2024) *OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments*. Version consulted: v2 (30 May 2024). [arXiv:2404.07972v2](https://arxiv.org/abs/2404.07972v2).

<a id="fn:voyager"></a>
<a id="ref-35-4"></a>

[4] Wang G, Xie Y, Jiang Y, et al. (2023) *Voyager: An Open-Ended Embodied Agent with Large Language Models*. Version consulted: v2 (19 October 2023). [arXiv:2305.16291v2](https://arxiv.org/abs/2305.16291v2).

<a id="fn:ewc"></a>
<a id="ref-35-5"></a>

[5] Kirkpatrick J, Pascanu R, Rabinowitz N, et al. (2017) *Overcoming catastrophic forgetting in neural networks*. PNAS 114(13): 3521–3526. [DOI:10.1073/pnas.1611835114](https://doi.org/10.1073/pnas.1611835114). Preprint first posted in 2016. [arXiv:1612.00796v2](https://arxiv.org/abs/1612.00796v2).

<a id="fn:oxe"></a>
<a id="ref-35-6"></a>

[6] Open X-Embodiment Collaboration (2023) *Open X-Embodiment: Robotic Learning Datasets and RT-X Models*. Preprint first posted in 2023. Version consulted: v9 (14 May 2025). [arXiv:2310.08864v9](https://arxiv.org/abs/2310.08864v9).

<a id="fn:webarena"></a>
<a id="ref-35-7"></a>

[7] Zhou S, Xu F F, Zhu H, et al. (2023) *WebArena: A Realistic Web Environment for Building Autonomous Agents*. Preprint first posted in 2023. Version consulted: v4 (16 April 2024). [arXiv:2307.13854v4](https://arxiv.org/abs/2307.13854v4).

<a id="fn:locomo"></a>
<a id="ref-35-8"></a>

[8] Maharana A, Lee D-H, Tulyakov S, et al. (2024) *Evaluating Very Long-Term Conversational Memory of LLM Agents*. Version consulted: v1 (27 February 2024). [arXiv:2402.17753v1](https://arxiv.org/abs/2402.17753v1).

<a id="fn:longmem"></a>
<a id="ref-35-9"></a>

[9] Wu D, Wang H, Yu W, et al. (2024) *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*. Preprint first posted in 2024. Version consulted: v2 (4 March 2025). [arXiv:2410.10813v2](https://arxiv.org/abs/2410.10813v2).
