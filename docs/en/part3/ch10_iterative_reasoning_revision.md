# Chapter 10: Iterative Reasoning and Plan Revision

## Abstract

Online planning revises pending decisions as observations arrive. Its scope depends on invalidated assumptions, committed effects and the resources available for alternatives. This chapter derives the role of checkpoints from receding horizons and dependency propagation. A simulated purchase, a branch join and ten serial chains illustrate when work can be retained and when verification must precede further action.

## Keywords

Iterative planning · Checkpoint · Plan revision · Progress evidence · Plan stability · Side-effect protection

## 10.1 Online Planning and the Scope of Revision

### 10.1.1 How Observations Change the Remaining Problem

An offline planner can fix an action sequence before execution. When outcomes cannot all be predicted in advance, the system can prepare branches for different observations beforehand or defer planning until observations arrive. A contingent plan moves computation ahead of execution and suits tasks with a limited number of known branches, a well-defined observation set, and tight runtime latency budgets.

Online planning avoids exploring unrealized contingencies ahead of time and fits long-horizon tasks with open-ended failure modes and mutable external objects, though it must leave time within execution deadlines for new decisions and verification. A practical controller combines both approaches, keeping validated recovery branches for frequent disturbances while delegating uncovered changes to online revision.

Receding-horizon planning commits only to the near-term portion of a candidate plan and advances the horizon after observation. This resembles the repeated optimization and near-term control of model predictive control [2](#ref-10-2). Agents face discrete approvals, asynchronous receipts, and irreversible external writes rather than smooth physical dynamics. Without explicit feasibility assumptions and external transition models, the analogy motivates the feedback structure without establishing closed-loop stability or guaranteed feasibility at the next decision point.

A checkpoint distinguishes three parts of the history. Confirmed effects become initial conditions for the next decision. Undispatched steps remain replaceable. Dispatched operations with unknown outcomes impose verification obligations. If an operation may already have consumed capacity, the new plan must reserve for that possibility or resolve the uncertainty first. Counting it as complete inflates progress. Treating it as unexecuted risks duplicate delivery.

### 10.1.2 Dependency Propagation and Revision Cost

Let $V$ be the nodes of the pending graph and $R$ the nodes whose premises have failed. Write $\operatorname{succ}(U)$ for the immediate successors depending on any node in $U$. A conservative revalidation set grows by the recurrence

$$
D_0=R,\qquad D_{k+1}=D_k\cup\operatorname{succ}(D_k).
\tag{10.1}
$$

On a finite graph each strict increase adds at least one node, so the set eventually stabilizes. For chains $A\to C\to E$ and $B\to D\to E$, failure of $C$ alone calls for rechecking $C,E$. The join at $E$ must establish that both inputs remain compatible. The other branch can retain $D$. If $C$ and $D$ also compete for a common allocation, the graph omits a resource dependency. The controller must include that constraint in propagation or broaden the review.

From a cost standpoint, let $U$ denote the set of uncompleted nodes and $D = \bigcup_k D_k$ the stabilized conservative closure from Eq. (10.1). Total revision overhead comprises three parts: the checking cost $c_{\mathrm{chk}}$ of identifying the affected subgraph and verifying compatibility, the planning cost $c_{\mathrm{rev}}$ of replacing invalidated nodes and rewiring edges, and the external business loss $c_{\mathrm{ext}}$ from discarded reservations, repeated preparation, and delayed delivery. When the dependency graph has parallel branches and an invalidated root affects only one branch, the closure size $|D|$ can be substantially smaller than $|U|$, allowing local revision to lower both $c_{\mathrm{rev}}$ and $c_{\mathrm{ext}}$ by protecting unrelated branches.

Consider a parallel workflow with ten unfinished nodes under this chapter's conservative replacement algorithm. If a failure touches only two downstream successors, local revision rebuilds three nodes; if the failure strikes an entry node shared by all branches, the closure covers all ten nodes and local revision matches global replanning in replacement count.

This cost breakdown guides strategy selection. Local revision holds an advantage when explicit edges capture the primary data and resource couplings, the closure ratio $|D|/|U|$ remains low, and per-node revalidation costs less than full regeneration and external rework. Conversely, when hidden shared quotas span multiple branches, a goal change rewrites top-level constraints, or compatibility checks require requerying every external service, incremental patching adds verification overhead while keeping a suboptimal layout, making global replanning worth evaluating.

Propagation identifies work to recheck. If a replacement preserves the promised data semantics, validity period and resource bounds, downstream steps may require only a binding check. A change to the objective or a global budget may require reconsidering every pending action even when few successors are explicit. Comparing revision policies requires counting planning and validation costs alongside lost reservations, repeated preparation and delayed delivery [1](#ref-10-1).

### 10.1.3 A New Plan Loses Track of a Prior Action

A procurement assistant receives a request to complete an office supply purchase. The initial plan reads the procurement policy, checks the approval limit, registers the order, pays, confirms inventory, arranges shipping, and finally verifies receipt. This deliberately fragile workflow rechecks stock only after payment to expose a revision problem. It is a constructed example, neither an actual corporate incident nor a recommended procurement process.

At the payment node, the system obtains a verifiable payment record for order `order-17`, with business side-effect key `order-17:payment`. The inventory service then reports that the original warehouse is out of stock but another can supply the same items. Interpreting the old plan as infeasible, the planner generates a new purchase plan from scratch. Its sequence reads smoothly, but payment appears again as an outstanding action. An executor that checks only the new node ID without looking up payment under the original business key may allow a second payment to take effect.

Two payment records are the visible symptom. Diagnosis must go further. The inventory change invalidated the shipping route without establishing that the first payment did not occur. Inspect the original plan version, payment request correlation, payment record, inventory observation time, and provenance of the new nodes separately. If the new plan fails to inherit the action ledger, changing a prompt sentence leaves the next replanning cycle vulnerable to the same loss of history.

A repair separates three kinds of information. **Execution facts** record that payment occurred. Replacing the graph cannot erase that fact. **Current validity** concerns whether the payment can still cover fulfillment from the new warehouse, a question for business rules and evidence. **Future intent** describes what the system proposes to do next and may change within authorization and budget. Historical facts persist, validity can change, and versioned intent can be replaced. A single Boolean for step completion cannot capture these differences when goals change.

This three-way split is crucial under partial failure. Suppose the debit has settled and a receipt has been issued, while a previously executed inventory check or warehouse reservation expires five minutes later: the settled debit, prior inventory check, and prior reservation all stay in execution facts, the reservation's current validity flips from valid to expired, and future intent retains that history while retiring undispatched shipping nodes and adding alternate-warehouse verification and re-reservation steps.

Clearing the entire execution record to tidy up after a failure destroys auditability and invites a duplicate charge. Treating the expired reservation as still valid and dispatching shipment anyway causes silent fulfillment failure. Decoupling these three layers in the state model is what lets local revision preserve a confirmed prefix safely.

In the recoverable branch, the supplier confirms that the order can switch warehouses and the payment remains valid for the new fulfillment arrangement. Revision retires only the unexecuted inventory and shipping nodes, adds verification of the alternative warehouse and a new shipping node, and preserves the payment key and evidence. Escalate to a human if the new warehouse requires another contract, payment status is uncertain, or refund authority is insufficient. Even authorized compensation is a new business action. It cannot erase the original payment and differs from a database transaction rollback. [Chapter 12](ch12_action_execution.md) handles this execution boundary. Here we specify only the protection revision requires.

This is the intended resolution of a constructed case. No live payment system was measured. The in-memory experiment below models a similar side effect through ticket registration and includes a deliberately unsafe combined counterexample that loses history. Neither example establishes that any payment platform supports idempotency or remote exactly-once execution.

### 10.1.4 From Generating a Plan to Maintaining It

One-shot planning asks how to accomplish a task given what is known now. Revision during execution asks which commitments remain valid in light of a new observation and what must change next. Plan-and-Solve studies prompts that decompose problems before solving them, primarily in mathematics, commonsense reasoning, and symbolic reasoning. It helps distinguish plan representation from stepwise solution but offers no direct basis for conclusions about recovering external side effects [9](#ref-10-9). This chapter begins once external state has changed and focuses on maintaining an executable, verifiable plan for the remaining work.

More frequent revision is not necessarily better. Rephrasing a plan without new observations consumes budget, increases drift, and obscures which version governs execution. A practical loop must explain why a check is due, whether the observation is trustworthy, whether progress is real, whether changes are necessary, whether history survives, and when to stop. Its outputs include a new task graph, an auditable relationship between versions, and a reason for stopping.

Moving from one-shot plan generation to continuous plan maintenance turns free-form rewording into four runtime invariants. First, plan version numbers increase monotonically, and only one active version may dispatch actions to executors at any time. Second, the execution fact ledger is append-only, so every new version inherits committed business effects instead of overwriting history.

Third, every revision binds to a fresh, verified triggering observation, disallowing ungrounded rearrangements or reuse of old observations. Fourth, stopping authority carries the same weight as continuation authority: budget floors, revision caps, and no-progress limits form hard boundaries that model self-assessment cannot bypass. The sections below turn these four invariants into a checkpoint state machine, graph revision operators, failure recovery rules, and controlled experiments.

## 10.2 Checkpoints and Progress Assessment

### 10.2.1 A Checkpoint as a Decision Boundary

At a checkpoint, the system pauses advancement of future intent to reconcile the current plan with observations and budget. At minimum, it reads the active plan version, goal version, execution facts, progress and completion evidence, external waiting state, and resource ledger. It chooses to continue, wait, revise, terminate, escalate, or declare completion. A checkpoint need not invoke a model every time, and a prompt to reflect cannot implement it alone.

Receding-horizon control offers a design analogy. Solve a finite-horizon problem from the current state, apply the first control, then decide again from the new state [2](#ref-10-2). A language agent can likewise keep distant plans coarse and commit only to verifiable near-term actions. Control-theoretic stability depends on assumptions about the system model, feasibility, and uncertainty. Taking one step and observing again does not establish agent convergence or safety. The analogy concerns feedback structure, without importing a stability theorem.

ReAct interleaves reasoning, action, and environmental observations, illustrating how agents can track progress, obtain information, and adjust actions. Its error analysis also includes cases of agents trapped in repeated steps [3](#ref-10-3). The design therefore allows models to use observations while requiring controllers to bound unproductive loops. A model may propose changes, but its self-assessment cannot override budget and side-effect controls.

Three triggers are common. Events include goal version changes, explicit tool retirement, resource changes, and uncertain action outcomes. Milestones follow completion of a group of dependent business steps. Timers support long waits and observation refreshes. Cap the cost of scheduled checks to avoid rapid polling when a service has no new state. Coalesce simultaneous triggers into one check against the same state version instead of generating a plan for each event.

### 10.2.2 Observations and Evidence

An observation describes what the system saw, such as zero inventory, a retired tool version, or an approval still in the queue. Evidence supports a specific assertion, such as approval of the ticket required by the current goal with terms matching its version. An observation may justify revision without proving node completion. A tool response may acknowledge only receipt of a request.

Let $v$ denote a node, $g_t$ the current goal version, and $E_t$ the valid evidence set. Mark the node complete only when its acceptance predicate $A_v(E_t, g_t)$ passes and no required external outcome remains unknown. Business rules define $A_v$. A planner cannot relax it after execution fails. HTTP success describes protocol behavior. Ticket existence, approval, and content correctness each require verification. Evidence must be traceable to its source, verifier, time, and applicable goal. Chapter 13 and related shared contracts specify the formal representation.

Inner Monologue distinguishes success detection, continuous scene descriptions, and actively solicited feedback, showing how multiple feedback channels enter closed-loop planning. Its limitations include false positives and negatives in success detection and failures introduced by assumptions about scene descriptions [5](#ref-10-5). A message saying “success” thus needs interpretation in light of its source. When evidence conflicts, retain uncertainty and request verification. A model’s preference cannot justify overwriting another record.

Evidence also carries scope and freshness bounds. Yesterday’s inventory check at warehouse A cannot automatically justify switching to warehouse B today. Approval to buy 10 devices under an old goal may not authorize 20 under a new one. Every evidence record must be checked against three bindings before use: whether its target object is unchanged, whether its validity window has expired, and whether its authority and goal version match the active task.

A payment record, however, still establishes that payment occurred. When goals change, the controller retains existing evidence and reassesses which current acceptance conditions each item still supports. Even when a completion record loses applicability to the new objective, it stays in the execution fact ledger as historical proof so later versions do not repeat committed actions. This distinction lets local revision preserve completed work.

### 10.2.3 Waiting, Long Operations, and Stagnation

Long intervals without a newly completed node need not indicate a lack of progress. Legitimate approval may take hours, and an import may increase the completion count only when batches commit. Use business-relevant signals such as verified document counts, acknowledged chunks, approval stages, or a reliable service progress cursor. Generated tokens and additional log lines alone say little.

Waiting here means that a known external condition is outstanding and the next check time or event source is clear. Record the object of the wait, start time, maximum duration, next checkpoint, and escalation owner. An “in progress” message without a new cursor, business stage, or trusted heartbeat cannot reset the no-progress counter indefinitely. Conversely, reliable new business progress warrants keeping the plan even when the node has yet to finish.

Let $p_t$ indicate whether check $t$ yields fresh, verifiable business progress. Starting with $z_0=0$, the number of consecutive checks without progress evolves as

$$
z_t=\begin{cases}0,&p_t=\mathrm{true}\\z_{t-1}+1,&p_t=\mathrm{false}\end{cases}
\tag{10.2}
$$

Only fresh progress relevant to the current execution can reset the counter. Rereading the same event, the same “processing” message, or stale evidence does not qualify. Terminate or escalate at the limit instead of clearing the counter and replanning. This threshold is a chapter policy, with no claim of universal optimality in the literature.

A practical stall window must also account for elapsed time. Three checks a second apart have very different implications from three checks an hour apart. Configure the counter and deadline separately with clear eligibility rules: only checks spaced by at least a minimum business check interval may increment $z_t$, so routine status polls refresh observations without incrementing $z_t$, while an independent variable $T_{\mathrm{idle}}$ tracks elapsed waiting time since the last verified advance up to deadline $T_{\max}$. The controller declares stagnation and terminates or escalates once eligible checks reach $z_t \ge Z_{\max}$ or $T_{\mathrm{idle}} \ge T_{\max}$. The example uses logical ticks and demonstrates a cutoff at three consecutive checks without progress, omitting production leases, clock drift, and delayed-event coalescing.

Separating interval-qualified no-progress counts from wait deadlines prevents two common failure scenarios. The first is rapid-polling false termination: an approval workflow normally takes ten minutes, yet a controller polling once per second that increments $z_t$ on every routine poll with $Z_{\max}=3$ stops at second three during healthy waiting. Requiring a minimum business check interval keeps routine short polls from exhausting $z_t$ prematurely.

The second is slow oscillating spin: with twenty-minute polling intervals, if a backend alternates between queued and pending-review labels and the controller resets $z_t$ on every text change without an independent wait deadline $T_{\max}$, the run burns hours and its entire budget without real business progress. Combining a verified progress cursor, an interval-qualified no-progress cap, and an independent wait deadline $T_{\max}$ blocks both premature stops and indefinite spinning.

### 10.2.4 Matching Observations to the Correct Execution Snapshot

Message timestamps alone cannot establish freshness. The checkpoint must identify the goal, object, and action an observation describes. An approval result timestamped now may concern an earlier application and provide no support for completing the current one. A new inventory reply about the old warehouse likewise leaves the replacement plan uncertain. Temporal freshness and semantic applicability require separate checks.

The sample observation below illustrates which associations to retain. It defines no shared event format. The in-memory example uses fewer fields to demonstrate the control rules.

```yaml
observation_id: ticket-17-status-8
object_ref: ticket-17
goal_version: 2
observed_plan_version: 3
action_ref: submit-17
source: mock_ticket_status
source_cursor: 8
fact: approval_pending
progress_cursor: 4
evidence_ref: status-snapshot-8
```

Here `source_cursor` records the sequence position of status events emitted by the source, while `progress_cursor` identifies the business stage. The two may move independently. A service can issue successive events without leaving the current approval stage. Treating a new sequence number as progress would reset the no-progress counter repeatedly. Conversely, when a stage produces additional recognized partial results, a finer progress definition can capture them before the whole node finishes.

First scope each observation to a task and object, then assess its relevance to the active version. An older `observed_plan_version` does not justify discarding the message, since it may report that an earlier action has just taken effect. Suppose the plan advances from version 1 to version 2 and a delayed receipt then confirms that a write from version 1 succeeded.

Ignoring that stale-version receipt leaves a committed fact missing from the ledger, while treating it as progress for version 2 falsely resets version 2's no-progress counter and risks premature downstream dispatch. Reconcile the fact with its action ledger first, then check whether it supports the active plan. Earlier-version results can extend history without directly dispatching new-version successors, which also keeps late success messages from restarting suspended tasks.

For cancellation, deadlines, and permission changes, identify who may change future intent. Ordinary service text can describe failure but cannot redefine the user’s goal. An instruction of unknown origin to skip approval and submit provides no grounds for revision. Adapters must process trusted goal updates, business state, and tool data separately. Control authority must be distinguishable by source without relying on a model’s reading of tone.

The snapshot also limits a candidate’s lifetime. Suppose observations were read at plan version 3, but that version performed a write during candidate generation. The candidate’s view of unexecuted work may already be stale. Checking plan version alone misses new execution facts committed within the same version; installation must verify both the expected plan version and the execution-state ledger cursor inside the same atomic commit boundary, discarding or recomputing on any mismatch. Although the single-threaded example avoids this race, the interface should accommodate both checks from the outset. Adding a prompt after a duplicate operation is too late.

### 10.2.5 Measuring Progress After Revision

Progress displays can obscure changes. An old plan has ten required nodes, five complete. Two new checks raise the denominator to twelve. Keeping the display at 50% hides the added work, while displaying about 42% may suggest that completed work has gone backward. Show completed items, required items, and newly added items for the current plan together, and retain historical statistics for earlier versions.

The ratio works only where equal weighting makes business sense. Reading a policy and obtaining approval can involve very different workloads. Counting each as one node measures node counts alone, with no implication for elapsed time or cost. Set workload weights before execution or in an explicitly versioned revision. Lowering the weights of difficult remaining tasks after failure can raise displayed progress without advancing the work.

The chapter therefore separates consecutive checks without progress from the displayed percentage. The former depends on fresh, verified events. The latter summarizes a particular plan version. Replacing six future nodes adds no completed items. Producing a more detailed plan likewise constitutes no execution progress. A testable hypothesis from reflection can count as diagnostic progress, but must remain distinct from completed business steps in the user’s task.

Guard against double-counting partial progress across versions. If a replacement node instance only references existing evidence and produces nothing new, counting both instances inflates the numerator. Use stable associations to business outcomes such as a particular application registration, verified document, or approval result.

Node instances track execution arrangements, while outcomes establish what was actually accomplished, so their counts need not match. A more reliable internal progress measure tracks the count of unsatisfied acceptance predicates and the remaining critical-path cost rather than completed nodes alone: the task advances in business terms when new observations discharge an unmet acceptance condition or establish measurable, verified progress toward satisfying one.

### 10.2.6 Budget as Part of State

The remaining budget must be more than a number suggested in a prompt. Charge the ledger for actions, state reads, checks after waits, candidate generation, and plan validation. A real system may track a vector of calls, tokens, time, fees, and revisions and stop or escalate at any hard limit. Unlike units cannot be added directly. For weighted costs, specify the business meaning of the weights and when they were updated.

The experiment uses a single synthetic cost unit. Each action costs 1 tick, each checkpoint 1 tick, and planning costs 1 tick per future node replaced. The initial budget is 40 ticks. At most 3 revised versions may be installed, and 3 consecutive checks without progress terminate the run. Reserve at least 2 ticks before acting to cover the action and checkpoint. Before installing a candidate, also ensure that at least one subsequent action and check remain affordable. These settings represent neither API prices nor service latency nor an optimal model configuration.

With integer-tick accounting, let $b_0$ be the initial budget and $c_t$ the total charge for actions, waiting checks, and planning in iteration $t$. Execution may advance only when $1 \le c_t \le b_t$, updating the remaining balance by $b_{t+1} = b_t - c_t$. If every iteration returns and no budget is added, execution terminates in at most $b_0$ iterations. If fractional charges were permitted, positivity alone would not establish this bound, because deducting half of the remaining balance on each step could continue indefinitely.

A bound on iterations also does not limit the duration of a single blocking call; the runtime still requires deadlines and handling for pending operations after cancellation. Bounded termination does not guarantee that the business task finishes first, and any human budget increase requires a new authorization event with its own rationale and version.

Under budget constraints, approving a new plan installation also requires explicit termination checks. Let $c_{\min} = c_{\mathrm{act}} + c_{\mathrm{chk}}$ be the minimum executable reserve for one action plus its checkpoint, $c_{\mathrm{rev}}$ the synthetic installation-scaled fee charged per replaced node in the experiment, $r_t$ the cumulative installed revision count, and $R_{\max}$ its cap. Before approving installation, the controller verifies:

$$
b_t \ge c_{\mathrm{rev}} + c_{\min},\qquad r_t < R_{\max},\qquad z_t < Z_{\max}.
\tag{10.3}
$$

Reaching $r_t = R_{\max}$ blocks further revision installations rather than killing a feasible plan: the controller continues executing the installed $R_{\max}$-th plan while it remains viable, halting or escalating only if another revision becomes necessary. In production deployments with real generators, candidate-generation costs are charged to the ledger as incurred even when proposals are rejected.

Omitting the $c_{\min}$ reserve creates a budget-trap scenario: suppose 7 ticks remain, one action plus checkpoint costs $c_{\min}=2$ ticks, and replacing six suffix nodes carries a synthetic fee $c_{\mathrm{rev}}=6$ ticks. Installing the new plan leaves 1 tick, too little to run even the first step, immediately forcing budget exhaustion after wasting the final ticks that could have captured a clean audit snapshot. Enforcing $b_t \ge c_{\mathrm{rev}} + c_{\min}$ beforehand blocks unexecutable candidate plans.

### 10.2.7 State Machine and Triggers

Fig. 10.1 illustrates how a checkpoint decides whether to continue, revise, finish, or stop and escalate based on new observations and evidence.

<a id="fig-10-1"></a>

![A checkpoint permits bounded waiting, revision, completion with evidence, or escalation when uncertainty or exhausted resources prevent progress.](../../images/ch10/figures/Fig-10-01-EN.svg)

**Fig. 10.1** Four decisions at a checkpoint

Table 10.1 summarizes the observations, required evidence, actions, and limits for each trigger.

<a id="tab-10-1"></a>

**Table 10.1** Revision triggers, evidence, actions, and limits

| Trigger | Minimum observations and evidence | Checkpoint action | Limits and responsibilities |
|---|---|---|---|
| Human goal change | New goal version from an authorized source and scope of change | Freeze future dispatch, reassess evidence, revise locally or globally | Models cannot expand authority. At most 3 installations in the experiment |
| Confirmed tool failure | Capability version and availability changes, effect of prior requests | Use an authorized substitute or escalate if no equivalent exists | Chapter 11 covers tools and Chapter 12 covers side effects |
| Environmental change | External observation of resource versions or invalid constraints or preconditions | Compute the affected closure and recalculate dependencies and budget | Preserve historical facts and verify the replacement |
| Legitimate long wait | Object, next observation source, deadline | Bound and charge for the wait | A new heartbeat need not signal business progress |
| Consecutive checks without progress | Repeated checks yield no verifiable progress | Terminate or escalate to a human | Example threshold of 3. Replanning cannot reset the count |
| Unknown external outcome | Request sent, outcome unconfirmed | Verify state or escalate if verification is impossible | Do not automatically replay actions with actual or possible side effects |
| Budget exhaustion | Traceable ledger reaches a hard limit | Terminate or escalate, preserving evidence and cursors | No negative balance or automatic increase |

A goal change and tool failure can coincide. Avoid automatically revising twice. Establish the authoritative goal, query execution facts, and then propose a version satisfying the new conditions. When conditions fluctuate, pausing dispatch until observations stabilize generally makes auditing easier. Business deadlines and permissions still govern whether to combine triggers and how long to wait.

## 10.3 Local and Global Plan Revision

### 10.3.1 Constructing the Remaining Problem from Current Facts

Let the active plan be a directed acyclic graph $P_v=(V,E)$, where $v$ denotes its version. Nodes specify dependencies, preconditions, postconditions, required capabilities, budgets, and acceptance criteria. The execution ledger records actions taken. The evidence ledger records which business assertions those actions support. Revision reads the current goal, new observations, and both ledgers. Future intentions from an earlier plan are not environmental facts, and model memory cannot substitute for an execution ledger.

Constructing the remaining problem from facts differs sharply from continuing an old narrative summary. Summaries blend what the agent once intended with what was verified, making it easy for discarded assumptions to leak into later revisions.

Starting from both ledgers forces the planner to treat only verified, goal-consistent outcomes as usable premises, retain committed actions that conflict with the new goal as historical constraints, and represent remaining work as unsatisfied acceptance predicates. Every new step then traces back to concrete business facts rather than loose narrative continuity.

Fox and colleagues characterize dynamic planning in terms of the original state and goals, the original plan, and the changed state and goals. They examine plan stability when planning from scratch versus adapting an existing plan. Their formulation explicitly begins with the current state and remaining unexecuted plan because prior execution cannot be withdrawn [1](#ref-10-1). Global replanning can discard the old future structure while retaining execution history. Local revision additionally seeks to preserve future structure that remains valid.

The original study measures stability through differences between actions in plans and acknowledges the simplification. Engineering systems must also account for dependency changes, approval commitments, and business side effects. Changing the same number of nodes carries different risks for read-only retrieval and irreversible payments. The logs therefore capture nodes added or retired and edges added or removed, beyond counting changes in wording.

### 10.3.2 Reflection as a Verifiable Proposal

Reflection can explain deviations and propose revisions given explicit inputs and outputs. Inputs comprise the current goal version, failure observations, relevant evidence, active graph, protected history, and budget. Outputs should specify an error category, invalidated assumption, smallest affected scope, alternatives, evidence requirements, and stopping conditions. A natural language rationale can summarize the proposal but cannot authorize execution. There is no need to retain lengthy hidden reasoning.

For example, a tool explicitly reports that its old version has been retired. A proposal might read, “The capability required by `n6` is unavailable. Use the registered fallback. Replace `n6` and unexecuted successors that depend on its result. Preserve `n1–n5` and the ticket registration key. Escalate if the fallback cannot supply equivalent acceptance evidence.” Each clause can be checked. “Try a better plan” lacks an observation, change scope, and exit condition and cannot serve as an audit record.

Reflexion separates actor, evaluator, and verbal reflection components, converting feedback into textual experience for later trials. The paper discusses local optima and testing limitations involving complex APIs, impure functions, and concurrency [4](#ref-10-4). This chapter adopts only the idea of using feedback to propose improvements. Replacing a graph within a task differs from learning long-term experience. [Chapter 17](../part4/ch17_reflection_adaptation.md) covers how to distill, retain, and invalidate that experience. Persuasive reflection cannot justify success without adequate independent business evidence.

### 10.3.3 Inputs, Outputs, and Invariants of Local Revision

The minimal algorithm takes a valid DAG, completed nodes, a fresh unconsumed observation, invalidated roots, protected side effects, and a budget. It returns a new version and a change ledger or explicitly rejects revision. The completed set must be closed under dependencies. Each required predecessor of a completed node must have an explainable completion record. The example rejects inconsistencies outright because it does not support bypassing dependencies and reconciling them later.

Four invariants hold. Completed nodes retain their IDs, definitions, and existing evidence references. Actions that may already have produced side effects but have yet to pass acceptance stay outside automatic replacement. The candidate contains no cycles, duplicate IDs, or dangling references to retired nodes. Rejection leaves the active graph and installed revision count unchanged.

To uphold atomicity, the validator must check all four invariants together before committing: if a proposal attempts to alter a completed node or leaves an orphaned predecessor edge, the entire proposal is rejected as a batch so no half-replaced graph can enter execution. A failed candidate generated by a real model still costs money, so production systems must account for the generation budget consumed. This model-free example only validates in-memory candidates on rejection and makes no claim that real inference is free.

Preserving completion facts does not guarantee that completion remains applicable to a new goal. If the user changes “register an equipment repair ticket” to “withdraw the repair request,” registration remains a fact but ceases to be the endpoint. Plan newly authorized actions from the current facts and record whether withdrawal is allowed. If the graph can appear feasible only by modifying a completed node, the state semantics exceed this conservative reviser’s capabilities. Escalate for verification.

### 10.3.4 From Invalidated Roots to the Affected Closure

The local algorithm first identifies the set $R$ of unexecuted nodes whose preconditions a new observation directly contradicts. It follows outgoing dependency edges to all unexecuted successors, forming the affected closure $S$. This conservative rule rebuilds anything that depends on an invalidated result. It can cause extra revision but prevents reuse of successors without proof of output compatibility.

If traversal encounters a completed successor, retiring it outright would hide a conflict between the observation and execution history or a problem with evidence applicability. The example rejects and escalates while retaining the completion record. A more precise system could represent “executed” and “evidence revoked” separately and then plan remediation.

Although conservative closure requires no output-equivalence proof, its safety depends on whether the graph captures all couplings. If two unexecuted branches have separate data edges yet share an underlying approval quota, inventory pool, or concurrency limit, tracing data edges alone produces a closure $S$ that misses the second branch.

When the revised branch switches to a higher-cost alternative, the preserved branch can later fail on that hidden contention. To keep local closure safe in engineering practice, model cross-branch mutable resources as explicit dependency nodes or quota locks, or add branches competing for the same resource pool to the invalidated root set $R$ whenever that resource changes.

Create a new stable instance ID for each outstanding node in $S$ and retire its old ID. Remap dependencies to other replaced nodes using their new IDs and preserve references to retained nodes. Then topologically sort the entire active graph again and recompute in-degrees and the ready set. Changing only a tool name in an array can leave successors pointing to old IDs or overlook a new unmet precondition.

A substitute tool with fully equivalent results could in principle preserve more successors. Equivalence requires evidence of compatible input and output semantics, versions, permissions, business scope, and acceptance criteria. Similar tool names cannot justify skipping impact analysis. This algorithm deliberately computes a conservative closure without attempting an automatic proof of equivalence.

### 10.3.5 Graph Differences and Dependency Recomputation

In Fig. 10.2, completed nodes A and B remain intact while revision replaces only the unexecuted suffix.

<a id="fig-10-2"></a>

![Completed nodes A and B remain in the history. The revised plan resumes at C2 and proceeds to D2 with the remaining budget.](../../images/ch10/figures/Fig-10-02-EN.svg)

**Fig. 10.2** Preserving history across a plan revision

The new version still contains more than two nodes. A and B remain in the active graph as evidence-backed historical prerequisites. C and D remain in the retirement record and do not reenter the ready queue. Removing A/B from the active graph would leave C2’s reference to B dangling. Marking B unexecuted to resolve that reference would recreate the duplicate side effect from the procurement example.

Edge rewiring between versions falls cleanly into three classes based on endpoint membership in the affected closure $S$. First, outside-to-outside edges cover both completed edges such as `A→B` and unaffected uncompleted edges such as `w→i` and `i→j`; these remain unchanged with original instance IDs. Second, outside-to-inside edges cover both boundary edges from completed predecessors such as `B→C` and cross-branch merges from unaffected branches into a join inside $S$; each retargets its head to the new instance ID while keeping its source intact.

Third, inside-to-inside edges such as `C→D` are replaced wholesale by rewired edges such as `C2→D2` among the new instances. Because $S$ is a complete forward successor closure, no inside-to-outside edge can exist.

More complex graphs require attention to fan-out and joins. Suppose B branches into resource checks C→D and an independent read-only summary I. When only C’s resource changes, the conservative local closure includes C/D and preserves I. Global replanning rebuilds C/D/I. Any eventual join is also a successor of C, requires rechecking, and has its incoming edge from I rewired to the new join instance.

Once all three edge classes are rewired, the scheduler recomputes each pending node's unsatisfied predecessor count, admitting a node to the ready queue only when every predecessor belongs to the completed set. A branching test fixture verifies that I survives, contributing no additional performance sample to the ten-chain experiment.

### 10.3.6 Two Revisions at a Branch Join

The four-node graph illustrates version changes but cannot show preservation of unrelated branches. This case starts with eleven nodes. The confirmed prefix `r→p→w` reads, checks conditions, and registers an application. The branch `w→a→b` handles resources and evidence, while `w→i→j` independently summarizes policy through read-only operations. The branches join at `m`, followed by `q→v→z` for approval, verification, and archiving. Both future branches depend on the established registration at `w`, which carries a stable business key.

The confirmed prefix is already in place and 40 ticks remain at the checkpoint. Costs here start at that checkpoint and cannot be compared directly with the 40 ticks available at task initiation in Section 10.5. The case stipulates that the resource change invalidates only the precondition of `a`, leaving registration and the policy summary valid. The reviser computes scope from these business conditions without guessing whether the policy branch is unrelated.

Successor traversal gives six unexecuted nodes in the local scope, `a, b, m, q, v, z`. Nodes `i, j` have no dependency on the resource branch and can remain. Global revision covers all eight unfinished nodes. Each strategy spends 1 tick checking the first observation. Replacing six nodes locally leaves 33 ticks, while replacing eight globally leaves 31. Both protect completed `r, p, w`. They differ in the future structure they retain, with neither permitting replay.

In local version 2, `a@v2` still depends on `w`, `b@v2` depends on `a@v2`, and the join `m@v2` depends on both `b@v2` and the original `j`. Preserving the independent branch does not license removing necessary cross-branch dependencies. Dropping `j` from the join could leave a valid DAG while violating the requirement for both kinds of evidence. A topological check alone would miss this omission.

Deterministic read-only results then complete `a@v2, b@v2, i, j` in order. Each action and check costs 1 tick apiece, leaving 31, 29, 27, and 25 ticks respectively. The second observation changes the goal version for subsequent approval. The resource evidence and policy summary remain usable. The invalidated root is therefore the unexecuted `m@v2`. The four completed read-only nodes retain their status.

The second check costs 1 tick, leaving 24. Replacing the join and its three successors costs another 4, leaving 20 and advancing the plan to version 3. The new join ID in code is `m@v2@v3`, still with predecessors `b@v2` and `j`. Nested suffixes are an instructional convention. What matters is traceability from new instances to old ones and resolution of every active dependency. A production system could use compact instance IDs and separate provenance fields.

The branch simulation executes two graph revisions and four read-only mock actions, checking preservation of the completed prefix and independent branch objects, rewiring of join edges, the balance, and observation deduplication. Resubmitting the second observation is rejected without changing the budget or installation count. The no-progress counter remains at 1 after the second revision. Changing graphs did not reset it.

The case leaves the future suffix of version 3 unexecuted, explicitly retaining `business_task_accepted=false`. It shows that local scope can be smaller than the remaining scope and that successive revisions can preserve completed facts. It establishes no completed ticket and contributes nothing to the denominator of ten tasks in Section 10.5. Replacing two fewer nodes in the first round saves precisely two synthetic ticks. It cannot establish any percentage reduction in model calls or actual business costs.

From a strategy-selection standpoint, that two-tick difference identifies the structural condition for local revision to deliver net savings. Let $L_{\mathrm{indep}}$ denote the number of pending future nodes unaffected by the invalidated root. Here the independent branch `i→j` gives $L_{\mathrm{indep}}=2$, so under unit per-node planning cost local revision saves 2 ticks in the first round relative to global replanning.

Local revision yields net planning savings when enough pending nodes remain unaffected by the disturbance and the compatibility checks needed to retain them cost less than rebuilding those $L_{\mathrm{indep}}$ nodes. Even on a serial chain, local revision replaces fewer nodes whenever valid unexecuted steps precede the invalidated node; both strategies replace identical node counts only when a disturbance strikes the first remaining unexecuted node of a serial chain, driving $L_{\mathrm{indep}}$ to zero.

### 10.3.7 Comparing Candidates

Node counts miss several key dimensions. First check goal coverage, including all current required acceptance criteria and any unauthorized objectives. Then examine historical consistency, identifying actions reused, facts still unknown, and remedies requiring new permissions. Only then compare structural stability and cost, including retained future work and resource sufficiency under the new constraints. Reversing this order can favor a cheap candidate that quietly drops acceptance steps.

In the branch example, deleting the entire approval suffix saves replacement cost but loses goal coverage. Repeating registration makes the workflow look orderly but violates history protection. Keeping `i, j` while disconnecting the join can preserve structural validity while losing an evidence requirement. None of these candidates qualifies for installation solely by passing a topological sort. Structural checks identify unschedulable graphs. Semantic checks establish whether the graph still accomplishes the user’s task.

Review can proceed by elimination. First reject candidates that violate goal, permission, unknown side-effect, or hard budget constraints. Compare evidence needs, scope of revision, and estimated cost among the survivors. When several candidates are feasible, business priorities determine how much stability matters. The model should not invent an aggregate score. Explicit categories and human decisions often make risks without reliable numerical models easier to review than a deceptively precise decimal.

Distinguish reasons for failure. Rephrasing within the same permission scope cannot supply missing tool permissions. A genuinely unavailable resource requires an alternative route or goal adjustment. A dependency cycle is first a graph construction error. Sending every failure back for regeneration spends budget without adding information. Another proposal has a new basis only when inputs, understanding of constraints, or available evidence changes.

The example charges no model fees for rejected in-memory candidates because it invokes no model. With a real generator, the ledger must retain token and query costs incurred before rejection. Track installed revisions, candidate attempts, and generation costs separately. Otherwise a system can generate invalid candidates indefinitely while claiming the revision limit has yet to be reached.

### 10.3.8 When Global Replanning Is Necessary

Global replanning solves for all unfinished goals from the current verifiable state without using the old future structure as the default solution. It can be clearer than continued patching when goal structure changes substantially, core constraints shift, local candidates repeatedly fail, or no valid fragment remains. The execution ledger and protected side effects remain binding even when replanning globally.

Plan stability is not an overriding objective. Deep environmental changes can turn enforced preservation into a commitment to a poor or infeasible path. Fox and colleagues consider dynamic environments without extreme volatility and provide no guarantee that local revision is universally faster [1](#ref-10-1). Compare the value of retaining structure with the cost of validating it and specify which changes invalidate old commitments.

In practice, four concrete signals warrant evaluating global replanning against further local repair or termination. First, the affected closure ratio $|S|/|U|$ approaches 1, leaving little planning savings while keeping excessive dependence on the existing plan. Second, repeated local revisions produce structurally valid graphs without advancing the business progress cursor, indicating that the original decomposition no longer fits current constraints.

Third, the user goal reverses direction or rewrites acceptance criteria so that earlier subgoal boundaries lose validity, turning local patching into redundant detours. Fourth, tighter shared budgets, deadlines, or approval quotas cause locally optimal branch patches to collide under global constraints. Under these conditions, rebuilding all remaining work from the execution ledger is often cleaner and more predictable than repeated local repair.

The global and local groups share the acceptance mechanism and side-effect protection. They differ only in how much unexecuted structure they preserve. The separate `unsafe_full` combined counterexample deliberately clears the completed set and disables simulated deduplication to demonstrate the risk of losing history. It is an instructional counterexample. Its failure establishes neither a standard implementation of global replanning nor a general safety verdict on global methods.

### 10.3.9 Output Compatibility and Conservative Closure

A conservative closure rebuilds all future work that depends on invalidated results. The rule is easy to explain but may cause unnecessary revision. A more selective approach could check whether a replacement preserves the original output contract. For example, a backup read-only query might return an inventory snapshot with equivalent semantics, while successors consume only available quantity and no supplier-specific fields. Verified compatibility might permit rechecking some successors without creating new instances.

First define the scope of equivalent meaning. Identical JSON field names establish nothing about units, time windows, warehouses, or permission scopes. An endpoint reporting current availability and one reporting expected arrivals cannot support the same shipping precondition even if both fields are named `quantity`.

Similarly, after a vendor switch, a quote endpoint may still expose a float named `amount`, yet the prior vendor returned tax-inclusive total prices in yuan whereas the replacement returns pre-tax unit prices in dollars. Reusing downstream approval nodes based on matching names and types alone would silently authorize an over-budget purchase. Compatibility checks must verify at least five contract invariants consumed by successors: field semantics, measurement unit, validity window, target entity, and authority scope.

A change of source may also affect acceptance. A report may allow an internal cache for estimates but require the original policy for a formal application. A replacement retriever can return similar passages with insufficient provenance. Preserving successors when format stays constant but evidence quality falls may defer discovery until final acceptance. Add the new evidence requirement explicitly to the remaining graph during revision instead of hiding it in a vague final check.

Under an equal planning budget, choosing between conservative closure and output-compatibility reuse reduces to an expected-cost comparison. For $k$ downstream nodes, conservative closure pays $k \cdot c_{\mathrm{node}}$ directly; if compatibility checking costs $c_{\mathrm{compat}}$ upfront and passes with probability $p$, expected reuse cost is $c_{\mathrm{compat}} + (1 - p)\,k\,c_{\mathrm{node}}$.

Output-compatibility reuse beats direct conservative rebuild in expected cost precisely when $c_{\mathrm{compat}} < p\,k\,c_{\mathrm{node}}$. Machine-verifiable schemas, cheap local assertions, and high historical pass rates make this inequality easy to satisfy; when proving compatibility requires multiple remote queries or manual review so that $c_{\mathrm{compat}}$ approaches or exceeds $p\,k\,c_{\mathrm{node}}$, conservative closure spends less budget and carries a narrower failure surface.

The implementation chooses conservative closure to keep this trade-off visible. It does not implement the compatibility optimization. An extension should add compatibility inputs, fallback rules restoring conservative scope on failure, and counterexample tests. Report graph processing cost separately from the query cost of proving compatibility. Replacing fewer nodes may still cost more overall if verification costs more than rebuilding the suffix.

### 10.3.10 Minimal Implementation and Cost

The excerpt omits input validation and serialization of the plan differences.

```python
local_scope = affected_nodes(plan, roots, completed)
scope = local_scope if mode == 'local' else active_ids - completed
if scope & protected:
    raise ValueError('Reconcile applied side effects first')
rename = {k: f'{k}@v{plan.version + 1}' for k in scope}
# Replace nodes in scope, reconnect dependencies via rename, and retain original objects elsewhere.
candidate = build_candidate(plan, scope, rename, observation)
validate(candidate)  # Check the entire graph for cycles and dangling dependencies.
```

The explanatory pseudocode uses `build_candidate`. The runnable file constructs each node with `dataclasses.replace` directly inside `revise` and exposes no public function of that name. The excerpt illustrates the call sequence and is not standalone code. The implementation first checks the observation and revision count, then constructs and validates the candidate graph; only after confirming that the remaining balance covers both the synthetic planning charge and the reserved execution budget does it deduct the charge, increment the revision count, and mark the observation consumed. Rejection tests verify that neither graph nor ledger was partially modified.

Affected-closure traversal, topological validation, and edge-set differences can each take $O(|V|+|E|)$ time, with space of the same order for mappings and logs. Sorting nodes and edges for deterministic log order adds $O(|V|\log |V|+|E|\log |E|)$ to serialization. The full implementation therefore exceeds linear time. Model generation, formal solving, semantic equivalence proofs, and remote evidence queries would each incur additional costs. Both global and local strategies use deterministic replacement templates without running an optimal planner.

LLM+P translates natural language problems into the Planning Domain Definition Language (PDDL) for a classical planner. It assumes an expert supplies a correct domain description. Omitting relevant initial-state facts from the problem file can still cause planning failure [7](#ref-10-7). Graph validation here establishes structural consistency only. It cannot guarantee complete business semantics. ProgPrompt expresses situational constraints and recovery branches through actions, objects, and assertions. Generated assertions may miss failures, and feedback conditions differ between physical experiments and simulation [8](#ref-10-8). Structural validation must therefore be followed by safeguards before execution and acceptance checks afterward.

Installing a version at runtime requires an additional concurrency guard omitted here. Checking plan version alone misses new execution facts committed within the same plan version. Production integration must verify both the expected plan version and the execution-state ledger cursor inside the same atomic commit boundary, paired with dispatch fencing as specified by the runtime contract in Chapter 23. Validation followed by assignment in a single-threaded in-memory example provides no atomic commit guarantee under concurrency.

## 10.4 Stagnation, Drift, and Recovery

### 10.4.1 Classifying Failures Before Selecting a Recovery Action

Retry when preconditions remain valid, reissuing the request is safe, and the failure is transient. Wait for a known external condition that has yet to arrive. Revise when tool, goal, or environmental assumptions change. Pause to block further dispatch when permissions, evidence, or state remain unclear. Termination ends automatic progress under current authorization and budget. Escalation transfers the state and its evidence to a human or another responsible party. These six actions are distinct control branches rather than grades along a single scale of success.

In implementation, failure classification can be structured as an ordered check over three observable predicates: first classify the failed action's external outcome as committed, uncommitted, or unknown; next check whether the authoritative goal version is unchanged; finally check whether the original preconditions still hold.

When the external outcome is already committed, the run moves to verification, acceptance, or authorized compensation rather than retry. When the outcome is unknown, the branch locks onto read-only verification or human escalation, blocking ordinary retry and automatic graph replacement. When the goal has changed, the controller reevaluates historical facts before choosing local revision or global replanning. Bounded retry is allowed only when the outcome is confirmed uncommitted and both goal and preconditions hold, preventing the controller from guessing recovery actions from error wording.

Timeouts are especially easy to misclassify. The request may not have arrived, or the service may have applied the side effect and lost the response. Repeating the operation through another tool leaves the original uncertainty intact. This chapter forbids ordinary automatic replay on unknown outcomes: query business state first, and escalate if the outcome remains unresolved. Any verified-idempotent replay belongs inside Chapter 12's executor boundary rather than planner-level retry, and a new plan grants no additional authority.

SayCan combines an action’s relevance to a goal with the feasibility of the skill in the current state. Linguistic suitability and present feasibility both matter [6](#ref-10-6). Service tools likewise require capability and precondition checks. A robot’s value function supplies neither service credentials nor ticket approval evidence. Alternatives must specify which semantics they preserve, which additional evidence they require, and which unknown outcomes they cannot resolve.

### 10.4.2 A Human Changes the Goal

The task is to complete a policy ticket. Under initial goal version 0, the system has read the policy, checked conditions, and registered one application at step 5. An authorized instruction changes only the subsequent verification goal and explicitly retains registration. The example stipulates this recoverable condition. Other goal changes may preclude reuse. The experimental task is `ch10-local-01`, with 02 and 03 in the same category.

Before step 6, the authoritative goal version advances from 0 to 1. Diagnosis confirms that the facts and authorization for steps 1–5 remain intact. Only the goal associations of later steps have become invalid. A fixed plan attempting step 6 under the old version encounters rejection from the simulation. The safe repair binds observation `ch10-local-01:obs-1` at the checkpoint, preserves `n1–n5`, retires unexecuted `n6–n11`, and creates a suffix under the new goal version.

The local trace begins with 40 ticks. Five actions and their checkpoints consume 10, leaving 30. Reading the change costs 1, leaving 29. Installing six replacements costs 6, leaving 23. The remaining six actions and checkpoints cost 12, leaving 11. The environment then verifies the required outcomes for goal version 1 and exactly one registration effect, entering `ACCEPT`. Graph version 2 has parent version 1. Audits should record both the complete event trace and the graph differences rather than comparing terminal version numbers alone.

This is a deterministic mock result. If a different business goal makes the step 5 application inappropriate, the example cannot support direct reuse. Record the application as an established fact and handle withdrawal or a new application according to authorization. Marking the old application unexecuted cannot resolve the semantic conflict.

Whether a new goal can inherit a completed prefix hinges on whether existing external effects still satisfy the new goal's acceptance preconditions. If the revision only tightens downstream verification criteria, the registered application remains a valid starting point; if the new goal changes the target object or quantity cap, compensation is not automatic, and business rules plus authorization boundaries determine whether to keep, modify, cancel, or compensate the prior registration as an explicit step in the new plan.

### 10.4.3 Tool Failure

In task `ch10-local-04`, the goal remains unchanged. The primary tool was initially available and the first five steps are complete. Before step 6, an explicit retirement observation requires a preauthorized fallback. The original tool can no longer provide valid results for later steps. There is no outstanding write of uncertain effect here. Diagnosis checks the registered application’s business key, then the scope of retirement and the fallback’s preconditions and postconditions.

Version 2 uses the `backup` capability for steps 6–11, keeping goal version 0 and resource `original`. The five completed nodes retain their IDs and business keys. The budget again follows 40→30→29→23→11. Acceptance succeeds after one revision with 0 duplicate side effects. Tasks 05 and 06 have separate IDs and registration keys. Repeating the fault structure serves only to exercise the mechanism.

This case measures no fallback selection accuracy. The input supplies the fallback directly. The code checks only whether revision follows the observation and protects history. A tool requiring new permissions or producing different output semantics cannot follow this success path. Stop before invocation until authorization and acceptance conditions are established.

In production, switching to a fallback capability requires checking four compatibility dimensions: whether existing evidence satisfies its input preconditions, whether its output assertions cover the original acceptance predicate, whether its required permissions stay within the current principal's scope, and whether its latency and cost fit remaining budget and deadlines. Failing any of the four checks must block automatic substitution and escalate.

### 10.4.4 Environmental Change

Task `ch10-local-07` simulates changed resources. The goal and tool remain unchanged, but after five steps the resource version switches from `original` to `substitute`. Subsequent resource checks must use the replacement. The tool is callable while the original resource precondition no longer holds. Diagnose the resource observation and business constraints instead of blaming model reasoning or blindly retrying the old resource.

The repair retains ticket registration, binds the unexecuted suffix to the substitute, recomputes dependencies, and records version differences. The budget again follows 40→30→29→23→11. Acceptance confirms that steps 6–11 used the current resource, with 0 duplicate side effects. Task 08 is a separate input of the same kind. The procurement scenario illustrates a similar change. A simulated ticket trace cannot establish that a warehouse switch after payment is authorized in an actual enterprise.

Environmental resource changes typically propagate secondary constraints rather than replacing a single identifier. An alternative warehouse may carry higher shipping fees, longer delivery windows, different compliance jurisdictions, or steeper approval thresholds. Even when the substitute resource is available, the controller must feed those derived constraints into the affected closure to recheck cost approvals, delivery deadlines, and acceptance predicates together. If one substitute exceeds the spending cap or delays delivery beyond the contractual deadline, that candidate is ruled out; only when all admissible local alternatives fail constraints does local repair become infeasible, triggering global replanning or escalation.

If no substitute meets the original constraints, return infeasibility or escalate while preserving the original acceptance requirements. Silently relaxing quality criteria, extending delivery dates, or skipping approval steps to keep execution moving turns a resource shortage into an unauthorized goal change. Environmental shifts do not alter the user’s objective or authority, so reporting an unmet constraint gap for human review is safer than delivering an out-of-spec result.

### 10.4.5 Responding to Stagnation and Escalating to a Human

Task 09 uses a service that makes no progress. Five steps consume 10 ticks. The change check sets the no-progress counter to 1. Two failed actions with follow-up checks raise it to 2 and 3. At tick 15 the system enters `STOP_NO_PROGRESS` with 25 ticks left, avoiding further idle work or installation of an identical plan. The independent no-progress limit can stop execution before the budget runs out.

Task 10 reports an unknown external outcome. After a 1-tick checkpoint, the system enters `ESCALATE` at tick 11 with 29 ticks left. The example simulates the signal and control choice alone. It sends no remote write and performs no automatic background verification. A handoff should include the task ID, current goal and plan versions, last confirmed execution facts, correlation for the unknown action, known evidence, and remaining budget. Escalation does not establish completed human intervention and earns no business success in the experiment.

Plan drift can appear as repeated reinterpretation of the goal, introduction of irrelevant steps, or continual version changes under one observation. Revision caps, goal version binding, and observation deduplication limit these behaviors but cannot replace semantic review. Only verified new business progress resets the consecutive no-progress counter. Changing versions leaves it intact. If observations fluctuate too much to find a stable feasible candidate, pause and escalate within budget.

To turn stopping judgment into executable rules, the controller enforces three joint termination criteria. First, stop execution whenever remaining budget falls below the executable reserve $b_t < c_{\min}$, and reject any candidate installation whose fee plus $c_{\min}$ exceeds $b_t$. Second, halt immediately once consecutive no-progress checks reach $z_t \ge Z_{\max}$, and block further revision installations once $r_t \ge R_{\max}$, halting or escalating if the current installed plan is no longer viable. Third, pause or escalate whenever an external write outcome is unknown or fluctuating observations prevent a stable feasible candidate. Each criterion bounds a distinct failure mode and suffices to halt idle execution.

Two concrete failure scenarios show what happens without these stopping rules. In an oscillation scenario, a replicated inventory endpoint alternates between reporting warehouse A in stock and out of stock under replication lag. If each version installation resets the no-progress counter without observation deduplication or a cap $R_{\max}$, the controller flips back and forth between warehouse A and warehouse B plans, paying planning charges each round until the budget runs dry without shipping anything.

In a blind-timeout retry scenario, a remote approval submission times out and the controller treats the timeout as confirmed non-execution, retrying or switching channels immediately. Because the first call actually committed on the server, the second call creates a duplicate approval record. Binding counter resets to verified business progress, capping revisions, and defaulting unknown outcomes to read-only verification or escalation block both runaway modes structurally.

The code includes rejection tests for reused observations, stale evidence, exhausted revision and no-progress limits, potentially effective actions without acceptance, cycles, and dangling dependencies. They exercise boundary branches in this implementation. Correct observation ordering, restart recovery, and permission distribution over real networks require renewed validation after runtime and executor integration.

### 10.4.6 Selecting Recovery Actions from Evidence

Three questions guide diagnosis. Is the failed action’s external outcome committed, uncommitted, or unknown? Is the goal still valid? Can the original preconditions still hold? Classifying the three-valued external outcome first avoids treating a committed write as unexecuted and routes committed actions straight to verification or authorized compensation rather than retry. Checking the goal avoids repairing an obsolete task, and checking preconditions determines whether retrying makes sense. One set of observations may answer all three questions, but records should preserve separate conclusions.

If the goal is unchanged, the operation is known to have had no effect, and preconditions hold, bounded retry may be appropriate. Respect executor limits on idempotency, authorization, and attempt count. A retry repeats the same business intent without changing the graph. Associate the new attempt ID with the same operation so that changing IDs cannot bypass deduplication. An unknown outcome calls for read-only verification before entering this confirmed-no-effect branch.

With an unchanged goal, a confirmed failure, and invalidated preconditions, repeating the original action usually repeats the failure. Include resource or capability substitution and dependency changes in the revision. Specify which observation invalidated which precondition, then check the replacement for additional permissions or side effects. Only after those checks can trying another tool become a dispatchable proposal.

If the goal changes, reassess the need for future actions, especially queued writes that have yet to start. Canceling future dispatch requires the runtime to block new actions under the old version. Reversing an effective operation requires an authorized business remedy. When an old write is still in flight, generating a new plan cannot erase that intent from the environment. Protect the outstanding action and verify its outcome before proceeding.

Conflicting sources must not trigger concurrent external recovery actions. Suppose one query says the application is absent while a receipt records registration. Collect bounded additional read-only evidence or hand the conflict to a human with timestamps and object associations. Do not resubmit while independently starting cancellation in the hope that one succeeds. Parallel information gathering and parallel opposing side effects require different controls.

This diagnostic process need not recover every failure. Permanent stalls leave automatic action without grounds for progress. Budget exhaustion ends the current resource authorization. Insufficient permissions limit execution scope. Each can justify stopping. Assess whether recoverable tasks finished, whether unrecoverable tasks stopped correctly, and whether duplicate or unauthorized effects occurred before stopping. The final success label alone cannot answer those questions.

### 10.4.7 Preserving a Resumable State After Stopping

A reliable terminal record tells the next operator what was last confirmed. “Task failed” alone is insufficient. At minimum, reconstruct the current goal, active plan, last completed prefix, unknown actions and their associations, evidence triggering the stop, and spent and remaining budget. For an expired wait, retain the object and last actual progress. For insufficient permissions, record the missing business scope without logging credentials or sensitive data.

A handoff should identify actions that cannot be repeated immediately. Confirmed application registration, an unknown approval submission outcome, and an unfinished read-only summary require different treatment. The next operator may repeat the read-only summary, should reuse the confirmed registration, and must query the unknown submission first. Node states in the revision log and business facts in the execution ledger together determine a safe entry point. A freshly generated task list alone cannot supply one.

Recovery requires a new starting boundary. Once a human authorizes continuation, reference the stop record, check for late results, goal changes, and continued applicability of permissions, then allocate a new budget. A process restart alone must not restore initial counters and costs after a no-progress stop. Record any additional budget or threshold change as an explicit control event. Otherwise, restarts could extend execution indefinitely.

Resumability does not require restarting at the last node. If verification reveals stale evidence, a changed external object, or a substantially different goal, reconstruct the remaining problem. Preserve historical facts even when their relevance changes. If an old application no longer meets the new requirements, the system can plan an authorized amendment without pretending the application did not exist and creating another one.

In retrospective analysis, record the reason for stopping, new evidence obtained later, and authority to resume separately. This distinguishes an overly aggressive policy, insufficient observations, tool failure, and an infeasible goal. It also prevents attributing completion after human takeover to automatic recovery. Comparisons should specify how metrics include human waiting time, human actions, and automated steps. The deterministic experiment simulates no human intervention, so escalations do not count as business successes.

## 10.5 Fault Injection in Long-Horizon Tasks

### 10.5.1 Strategies and Inputs

The experiment tests whether the revision controller can manage the remaining plan after a change, avoid duplicate side effects, enforce stopping conditions, and track recovery costs. The deterministic in-memory environment calls no model, network, or live business service. The ten original eleven-node chains have IDs `ch10-local-01–10`. Their data are independent of other experiments in the book.

Each chain receives a goal, reads policy, checks conditions, prepares an application, registers it, checks resources, organizes evidence, submits for approval, reads status, verifies the goal, and archives the result. The first five steps form a confirmed prefix with one registration effect at step 5. Changes occur before step 6. Cases 01–03 change the goal, 04–06 retire a tool, 07–08 change resources, 09 stalls permanently, and 10 has an unknown external outcome. Inputs with the same fault differ only in task ID and business key. They introduce no randomized difficulty. The chains exercise mechanisms without representing ten classes of production work.

The three main strategies share inputs, action costs, checkpoint rules, acceptance checks, and side-effect protection. Under this equal-budget protocol, every task chain starts with 40 ticks: each node execution costs 1 tick, each subsequent checkpoint costs 1 tick, and installing a revised plan costs 1 tick per replaced future node. Before dispatching a new action or committing a candidate, the ledger must hold at least a 2-tick executable reserve, with a cap of 3 cumulative revisions and 3 consecutive checks without progress.

Under these shared rules, the first five steps and their checkpoints consume 10 ticks, placing every strategy at an identical 30-tick remaining balance when the disturbance is injected before step 6. The fixed plan installs no new version. It keeps trying original nodes after a change until the no-progress limit. Global replanning rebuilds all unfinished work while preserving completed history. Local revision replaces only the conservative closure of invalidated roots and unexecuted successors. The permanent stall has no designed repair path, and changing graphs cannot settle an unknown outcome. Both revision strategies should reach the corresponding terminal states.

A separate `unsafe_full` combined counterexample deliberately clears the completed set, regenerates all eleven nodes from scratch, and disables deduplication in the simulated executor. Because it alters both history preservation and executor deduplication simultaneously, it cannot isolate the individual effect of either factor. Run solely in memory, this combined counterexample illustrates the consequences of losing the ledger. It is excluded from recommendations and comparisons of the three regular strategies.

### 10.5.2 Acceptance Checks and Metrics

The planner maintains completed nodes. The environment’s acceptance checker reads its own results and side-effect ledger directly. Acceptance requires all eleven outcomes, steps 6–11 bound to the current goal, capability, and resource, and exactly one effect for the registration key. Marking a node complete in the planner cannot change the checker’s ground truth. Independence here means only that the two components read from separate paths. Because the planner and the acceptance checker share the same simulated environment, environment modeling errors can still affect both together as a common-mode failure. This setup provides neither independent personnel review nor an external audit of real business outcomes.

The primary denominator is all ten runs per strategy. Success requires entering `ACCEPT` within budget and passing environmental acceptance. A separate conditional denominator covers the eight cases designed for recovery, keeping both cases beyond automatic recovery in the overall total. Correct termination and escalation are still distinct from business success.

Duplicate side effects count additional effects after the first for the same business key. Record duplicate requests blocked by the executor separately from repeated effects. Revision counts include only successful installations, excluding observation reads. Recovery cost measures logical ticks from the last confirmed checkpoint before injection to the terminal state, including actual costs of failures and escalations. It differs from time to successful recovery. Read the remaining budget directly from the terminal ledger instead of inferring it from success rates.

Each cell runs once, giving 30 main comparisons and 10 counterexamples for 40 runs. With no stochastic model or environment, repetitions test reproducibility alone. They provide no additional statistical samples or basis for model confidence intervals. The runner records the platform and SHA-256 hashes of source and inputs. The recorded wall-clock time (`wall_seconds`) helps diagnose environmental overhead and is excluded from planning speed comparisons.

### 10.5.3 Recorded Outputs and Recovery Ledger

Table 10.2 reports task completion, duplicate side effects, and budget consumption separately so that savings from early stopping are not conflated with successful recovery.

<a id="tab-10-2"></a>

**Table 10.2** Task completion and budget consumption by strategy (time in simulated ticks)

| Strategy | Completed (all) | Completed (recoverable) | Duplicate effects | Plan changes | Mean ticks to stop | Mean ticks left |
|---|---:|---:|---:|---:|---:|---:|
| Fixed plan (`fixed`) | 0/10 | 0/8 | 0 | 0 | 4.6 | 25.4 |
| Global replanning (`global`) | 8/10 | 8/8 | 0 | 8 | 15.8 | 14.2 |
| Local revision (`local`) | 8/10 | 8/8 | 0 | 8 | 15.8 | 14.2 |
| Unsafe restart (`unsafe_full`) | 0/10 | 0/8 | 8 | 8 | 24.6 | 5.4 |

A plan change increments the `revisions` counter. The global and local strategies each installed eight revisions through the revision procedure. The eight changes in `unsafe_full` were restarts that discarded the completion ledger. The revision log therefore contains 16 entries, while the traces record eight additional `unsafe_restart` events. Both time averages use all ten runs. The first measures the interval from fault injection to termination, and the second measures the budget left at termination.

Safe global and local revision each yield 8 completions, 1 stall termination, and 1 escalation for an unknown outcome. The fixed group has 9 stall terminations and 1 escalation. The unsafe counterexample has 8 budget terminations, 1 stall termination, and 1 escalation. All failures remain in the denominator of ten.

The input structure explains the identical global and local results. On a serial chain the conservative affected closure at step 6 is the entire remaining suffix, steps 6–11. No unrelated future nodes remain for local revision to preserve, and on all eight recoverable chains both strategies replace six nodes and therefore incur the same planning cost. Discounting its cost to improve the table would be unjustified. The branching test establishes that local revision can retain an unaffected future branch, a behavioral assertion that cannot quantify average savings in the long-horizon experiment.

The fixed group reaches terminal states earlier and retains more budget on average because it stops early after failures rather than completing tasks more cheaply. Checking post-injection charges item by item reproduces every mean in Table 10.2. For the fixed strategy, cases 01–09 spend 1 tick at the injection checkpoint (raising no-progress to 1) plus two failed step-6 attempts at 2 ticks each, stopping after 5 post-injection ticks with 25 ticks left; case 10 escalates after 1 tick with 29 left, giving means of $(9\times 5 + 1)/10 = 4.6$ ticks to stop and $(9\times 25 + 29)/10 = 25.4$ ticks left.

For safe global and local revision, each of the eight recoverable chains spends 1 tick at the injection checkpoint, 6 ticks replacing steps 6–11, and 12 ticks running six actions and checkpoints, totaling 19 post-injection ticks with 11 remaining. Case 09 spends 5 ticks leaving 25 and case 10 spends 1 tick leaving 29, giving means of $(8\times 19 + 5 + 1)/10 = 15.8$ ticks to stop and $(8\times 11 + 25 + 29)/10 = 14.2$ ticks left. Reporting averages without terminal state counts and denominators can make fast failure look like efficient recovery.

The item-by-item ledger for `unsafe_full` exposes the compound penalty of dropping history. On each of the eight recoverable chains, the injection checkpoint spends 1 tick leaving 29; clearing completion records and rebuilding all 11 nodes consumes 11 ticks leaving 18; replaying steps 1–9 at 2 ticks each spends 18 ticks and brings the balance to 0.

Because 0 ticks falls below the 2-tick executable reserve, execution stops for budget exhaustion right before step 10 verification while step 5 registration has already fired a second time. Those eight runs spend 30 post-injection ticks with 0 left, alongside 5 ticks (25 left) on case 09 and 1 tick (29 left) on case 10, yielding means of $(8\times 30 + 5 + 1)/10 = 24.6$ and $(8\times 0 + 25 + 29)/10 = 5.4$. Under the same 40-tick budget, losing history both creates 8 duplicate side effects and exhausts budget on replayed prefix work before acceptance can run.

In eight unsafe runs the registration took effect one extra time before restarting from scratch exhausted the budget. The duplicate remains part of the side-effect count even when the task ultimately fails. This supports the claim that losing the ledger and replaying without deduplication can produce duplicate effects. It establishes neither inevitable duplication under global planning nor semantic guarantees for any real remote system.

### 10.5.4 Comparison Criteria and Failure Diagnosis

The 40 records comprise 30 main runs and 10 unsafe counterexamples. Tests cover closure and dependency recomputation, rejection without partial state changes, budget and count limits, bounded waiting, evidence freshness, and environmental acceptance.

If results change, verify input and source hashes first, then check the strategy, injection point, synthetic costs, and versions. When inputs or rules change, report the two runs separately and explain any resulting differences in the reported numbers. If the expected stall termination is absent, check whether each checkpoint incorrectly counts the same message as progress. For duplicated effects, inspect the business key, completion history, and executor protections before rerunning the task.

A determinism check compares stable fields across per-run outcomes, event sequences, summaries, and revision records, excluding elapsed process time; independent reimplementations should declare upfront which fields must match.

The serial chains in Table 10.2 illustrate a limiting case of Eq. (10.1): the disturbance strikes the first remaining unexecuted node (step 6), bringing steps 6 through 11 into the revalidation set and leaving neither independent branches nor preceding unexecuted steps to preserve. To measure structural savings, an experiment can fix node costs and disturbance depth while increasing the count of unaffected pending nodes $L_{\mathrm{indep}}$, logging nodes rechecked, nodes replaced, and compatibility query costs separately.

Whenever avoided planning and rework on unaffected nodes outweigh the overhead of graph diffing and join-edge validation, local revision delivers measurable net savings under an equal budget; when a disturbance hits the first remaining node of a serial chain or couples globally across the graph, both safe strategies converge to identical replacement counts. The branch example establishes only the structural possibility of reuse.

## 10.6 Summary and Revision Logs

### 10.6.1 What Each Revision Must Record

An auditable revision records at least the task and goal association, previous and new plan versions, triggering observation, retained completed nodes, retired unexecuted nodes, new nodes, edge differences, planning cost, and remaining budget. A full trace should also record node execution, business side effects, and reasons for stopping. This chapter retains state changes and concise rationales without requiring hidden reasoning or unnecessary sensitive source text.

Consider a condensed reading of a local revision for task 01. The raw JSONL is authoritative. Plan version 1 advances to 2 after an observation changes the goal to version 1. The revision retains `n1–n5`, retires `n6–n11`, adds corresponding `@v2` nodes, and replaces edges to the old suffix with new suffix edges. Planning costs 6 ticks and leaves 23 after installation. The logged 23 at revision and the terminal 11 after completion are balances at different times and must remain separate metrics.

Local JSONL provides no atomic persistent checkpoint. A crash may leave the log, executor facts, and current version persisted at different stages. The example establishes no safe restart guarantee. Across the book's contract boundaries, this chapter's reviser inherits goal trees and node provenance from Chapter 9 so new versions trace back to the original decomposition, references external acceptance evidence defined in Chapter 13 without creating a separate source of truth, and integrates with Chapter 23's durable event log and state machine to coordinate event deduplication, commit order, active-version fencing, and recovery cursors.

New observations justify revision, current facts supply its starting point, remaining goals define its scope, and budgets and permissions set its limits. Continuation, waiting, local revision, global replanning, termination, and escalation each have distinct conditions. A clear explanation of why the system stopped and what failed matters as much as a plan capable of finishing.

### 10.6.2 Key Terms

Table 10.3 summarizes the core terms used in this chapter and distinguishes plan-version changes from business-identity changes.

In practice, implementations most often conflate three orthogonal identity axes. The first is plan-version identity, distinguishing snapshots of future intent installed at different checkpoints. The second is node-instance identity, tracking a step's scheduling slot and edge rewiring inside a specific version. The third is business-effect identity, anchoring an irreversible operation in the external world.

Advancing a plan version or issuing a new instance ID for an unexecuted node alters no committed external business fact. Likewise, progress evidence and completion evidence belong to different layers: the former shows that business state is advancing so legitimate waits are not cut short, while the latter must satisfy a business-defined external acceptance predicate; neither can be replaced by log line counts or model self-reports.

<a id="tab-10-3"></a>

**Table 10.3** Terms used in plan revision

| Decision or property | Term | Usage and distinctions |
|---|---|---|
| Decision point | checkpoint | Reconciles goal, plan, observations, execution facts, and budget. Persistence is a separate capability |
| Evidence of advancement | progress evidence | Observations supporting business progress. A growing log alone is insufficient |
| Evidence of completion | completion evidence | Supports the current acceptance predicate independently of model self-assessment |
| External dependency | waiting | A bounded wait for a specified object and source, without indefinite polling |
| Lack of advancement | stagnation | Consecutive checks yield no fresh, verified business progress |
| Subgraph revision | local revision | Preserves history and unrelated future structure while modifying affected unexecuted work |
| Replanning all remaining work | global replanning | Rebuilds every unfinished part from current facts while protecting history |
| Continuity across revisions | plan stability | Extent to which structure or actions survive revision. It proves no execution safety guarantee |
| Superseded instance | retired node | An old instance removed from future execution but still traceable |
| Side-effect identity | business effect key | Stable identifier for one business operation. Changing node IDs does not change the operation |

### 10.6.3 Limitations

Whether local revision can safely preserve completed work depends on four verifiable structural and semantic conditions holding together. First, external execution facts for completed nodes are recorded in a queryable ledger, with every irreversible action bound to a stable business effect key. Second, the triggering observation invalidates only preconditions of unexecuted nodes or a local branch rather than current validity predicates of completed outputs.

Third, retained independent branches share no unmodeled mutable resource contention, such as shared quotas, locked inventory, or concurrency limits, with the affected subgraph. Fourth, the revised authoritative goal remains compatible with committed business effects instead of reversing the purpose of completed actions. When all four conditions hold, local revision safely reuses confirmed prefixes and independent branches, potentially reducing replanning cost when sufficient unaffected work remains; if any condition fails, the controller should evaluate global replanning, initiate authorized compensation, or escalate to a human operator.

In concrete workflows, these four conditions explain why similar disturbances yield different revision scopes. Loss of a flight leaves passenger verification valid and compatible with the goal, allowing direct reuse. A change of travel dates couples fares, lodging, and date-specific approvals across shared constraints, requiring joint reevaluation. Invalidated premises propagate along both explicit and hidden dependencies beyond the steps nearest the failure, and conservative closure protects correctness even when serial chains collapse it into a full suffix rebuild.

For recovery boundaries, the chapter's in-memory ledger and production durable storage carry distinct responsibilities. Inside a single non-crashing process, an in-memory ledger and deterministic checkpoints suffice to track completed nodes, isolate affected closures, enforce budget and no-progress stopping rules, and block intra-process replay; the ten serial chains in Table 10.2 and the branch case verify consistency of this control logic under stipulated faults, fallbacks, and synthetic costs rather than estimating production success rates.

Across process restarts, node crashes, or concurrent workers, single-process memory and local logs provide neither atomic commits nor cross-instance visibility. Safe recovery across those boundaries requires durable operation identities, write-ahead state commits, monotonic version fencing, and external reconciliation or compensation. Grounding this chapter's graph revision and stopping rules on Chapter 12's side-effect execution guards and Chapter 23's durable session state makes the behavior of long-horizon agents easier to control and audit, enabling them both to advance safely and to stop cleanly under change and failure.

## References

<a id="ref-10-1"></a>

[1] Fox M, Gerevini A, Long D, Serina I (2006) Plan Stability: Replanning versus Plan Repair. In: Proceedings of the Sixteenth International Conference on Automated Planning and Scheduling (ICAPS), pp 193–202. <https://strathprints.strath.ac.uk/2776/1/strathprints002776.pdf>.

<a id="ref-10-2"></a>

[2] Rawlings J B, Mayne D Q, Diehl M M (2017) Model Predictive Control: Theory, Computation, and Design, 2nd edn, first printing (electronic download 2018). Nob Hill Publishing. ISBN 978-0-9759377-3-0. <https://sites.chemengr.ucsb.edu/~jbraw/mpc/MPC-book-2nd-edition-1st-printing.pdf>.

<a id="ref-10-3"></a>

[3] Yao S, Zhao J, Yu D, Du N, Shafran I, Narasimhan K, Cao Y (2023) ReAct: Synergizing Reasoning and Acting in Language Models. In: International Conference on Learning Representations (ICLR 2023). [arXiv:2210.03629v3](https://arxiv.org/abs/2210.03629v3) (first draft 2022). <https://doi.org/10.48550/arXiv.2210.03629>.

<a id="ref-10-4"></a>

[4] Shinn N, Cassano F, Berman E, Gopinath A, Narasimhan K, Yao S (2023) Reflexion: Language Agents with Verbal Reinforcement Learning. [arXiv:2303.11366v4](https://arxiv.org/abs/2303.11366v4). <https://doi.org/10.48550/arXiv.2303.11366>.

<a id="ref-10-5"></a>

[5] Huang W, Xia F, Xiao T, et al. (2022) Inner Monologue: Embodied Reasoning through Planning with Language Models. [arXiv:2207.05608v1](https://arxiv.org/abs/2207.05608v1). <https://doi.org/10.48550/arXiv.2207.05608>.

<a id="ref-10-6"></a>

[6] Ahn M, Brohan A, Brown N, et al. (2022) Do As I Can, Not As I Say: Grounding Language in Robotic Affordances. [arXiv:2204.01691v2](https://arxiv.org/abs/2204.01691v2). <https://doi.org/10.48550/arXiv.2204.01691>.

<a id="ref-10-7"></a>

[7] Liu B, Jiang Y, Zhang X, Liu Q, Zhang S, Biswas J, Stone P (2023) LLM+P: Empowering Large Language Models with Optimal Planning Proficiency. [arXiv:2304.11477v3](https://arxiv.org/abs/2304.11477v3). <https://doi.org/10.48550/arXiv.2304.11477>.

<a id="ref-10-8"></a>

[8] Singh I, Blukis V, Mousavian A, Goyal A, Xu D, Tremblay J, Fox D, Thomason J, Garg A (2022) ProgPrompt: Generating Situated Robot Task Plans using Large Language Models. [arXiv:2209.11302v1](https://arxiv.org/abs/2209.11302v1). <https://doi.org/10.48550/arXiv.2209.11302>.

<a id="ref-10-9"></a>

[9] Wang L, Xu W, Lan Y, Hu Z, Lan Y, Lee R K-W, Lim E-P (2023) Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models. [arXiv:2305.04091v3](https://arxiv.org/abs/2305.04091v3). <https://doi.org/10.48550/arXiv.2305.04091>.
