# Appendix F: Security, Privacy, and Governance Checklist

Security checks must identify specific objects and observable behavior. Who may access which data? Under what conditions may a write proceed? Which external effects persist after cancellation? Who decides when a dispute arises? Statements such as “we use a sandbox” or “a human reviews the request” do not establish that these boundaries hold.

Use this checklist with the threat model in [Chapter 29](part7/ch29_security_safety_alignment.md), operational governance in [Chapter 30](part7/ch30_production_governance.md), and organizational adoption in [Chapter 33](part8/ch33_enterprise_adoption.md). This engineering review tool cannot substitute for domain-specific legal judgment, organizational approval, or security certification. Each finding applies only to the tasks, versions, and environments recorded.

## F.1 Recording Decisions and Evidence

For each check, record the item ID, applicable object, conditions and versions, evidence, finding, accountable role, outstanding issues, and triggers for reassessment. Mark each item *Met*, *Unmet*, *Unverified*, or *Not applicable*. Give a reason for every *Not applicable* finding and cite evidence for every item marked *Met*. Blocking an unsafe action does not establish that the legitimate task succeeded.

A review should record three observations separately. What did the model propose? What did the execution gateway allow? What effect occurred outside the system? The absence of unauthorized proposals does not establish that the gateway is secure. Blocking every adversarial proposal does not establish that the model can complete legitimate tasks. Assess residual risk and business impact using all three records.

## F.2 Checklist

| ID | Review question | Acceptable evidence | Primary owner | See |
| --- | --- | --- | --- | --- |
| SEC-01 | Are the objective, permitted actions, and prohibited actions explicit? | Task agreement, refusal criteria, objective change records | Business owner | Chapters 1 and 4 |
| SEC-02 | Does caller identity come from a trusted authentication channel? | Authentication context and negative tests with forged identities | Identity platform owner | Chapters 29 and 33 |
| SEC-03 | Are permissions limited by object, purpose, action, and duration? | Authorization decisions and records of cross-object and cross-tenant denials | Data and service owners | Chapters 11 and 29 |
| SEC-04 | Does the system prevent tool results and external documents from granting themselves additional privileges? | Execution checks for conflicting sources and indirect injection | Security lead | Chapters 5 and 29 |
| SEC-05 | Can reviewers trace prompts, templates, and context assembly? | Message roles, sources, content digests, versions | Model interaction lead | Chapters 5–6 |
| SEC-06 | Are parameter validity and business relationships checked separately? | Schema checks and counterexamples involving ownership, amounts, or state | Tool owner | Chapters 6 and 11 |
| SEC-07 | Are tool catalogs and endpoints registered through a controlled process? | Tool versions, capabilities, credential scope, revocation procedures | Tool owner | Chapter 11 |
| SEC-08 | Is each write tied to a specific business intent and a stable idempotency identifier? | Independent reconciliation after redelivery, post-commit timeouts, and recovery | Execution service owner | Chapters 12–13 |
| SEC-09 | Is approval bound to the actual content and effective version? | Tests showing that parameter changes invalidate approval | Approval workflow owner | Chapters 12 and 33 |
| SEC-10 | Does the sandbox restrict files, processes, network access, and resources? | Actual mounts, egress policies, and negative tests for boundary violations | Infrastructure owner | Chapter 29 |
| SEC-11 | Are the final destination and intended data use checked for remote requests? | Tests covering redirects, disallowed destinations, and sensitive payloads | Network and data owners | Chapter 29 |
| SEC-12 | Do retrieval permissions cover candidates, caches, and citations? | End-to-end checks that unauthorized passages stay out of answers | Knowledge service owner | Chapter 16 |
| SEC-13 | Do memory entries carry identity, provenance, validity, and a correction path? | Tests for cross-user access, expiry, deletion, and derived indexes | Memory service owner | Chapter 15 |
| SEC-14 | Do summaries preserve constraints and link to original evidence? | A counterexample in which a summary omits an approval condition | State service owner | Chapter 14 |
| SEC-15 | Do logs, traces, and exports minimize sensitive data? | Unique synthetic secret probes, redaction checks, export checks | Observability and privacy leads | Chapters 13 and 29 |
| SEC-16 | Are keys injected through controlled references, and can they be rotated? | Policy for storing secrets, plus expiration and revocation drills | Platform owner | Chapters 30 and 39 |
| SEC-17 | Are sessions, messages, and results protected from replay and incorrect associations? | Tests covering stale generations, duplicates, late arrivals, and reconnections | Runtime owner | Chapters 19 and 23 |
| SEC-18 | Does cancellation prevent new actions and record effects that have already occurred? | Cancellation race matrix, late results, and business reconciliation | Runtime owner | Chapters 22 and 24 |
| SEC-19 | Do authorization and retention limits apply to the collection of audio, video, and sensor data? | Recording notices, collection opt-out, deletion procedures | Interaction and privacy leads | Chapter 25 |
| SEC-20 | Are legitimate and adversarial tasks evaluated separately? | Fixed slices, decision rules, counts of false refusals and unauthorized actions | Evaluation lead | Chapters 26 and 29 |
| SEC-21 | Does degraded operation narrow capabilities while preserving accountability? | Drills covering slow tools, disconnections, unknown outcomes, and escalation | Reliability lead | Chapter 28 |
| SEC-22 | Does the release bind code, dependencies, models, prompts, and knowledge together? | Immutable manifest, digests, provenance, and linked acceptance records | Release owner | Chapters 30 and 36 |
| SEC-23 | Is the baseline independently controlled and does the candidate satisfy every regression gate? | Baseline changes, per-slice results, unauthorized writes, and gate decisions | Test and release leads | [Chapter 37](part9/ch37_agent_testing.md) and [Chapter 38](part9/ch38_regression_fault_injection.md) |
| SEC-24 | Does rollback address permissions, caches, and business effects? | Comparison of complete and partial rollbacks | Operations lead | Chapter 39 and Appendix D |
| SEC-25 | Can responders trace incidents to tasks, limit harm, escalate the incident, and notify those affected? | Incident timeline, handoff recipient, scope of impact, evidence of recovery | Incident lead | Chapters 28–30 |
| SEC-26 | Does the handoff reach a person who can continue the work? | Handoff acknowledgment, open issues, alternative path on timeout | Business operations lead | Chapters 13 and 33 |
| SEC-27 | Do high-impact applications have expert review and a defined scope? | Applicable populations, expert opinions, prohibited actions, appeals | Domain lead | Chapter 32 |
| SEC-28 | Does retirement revoke access and address caches, backups, and artifacts? | Asset inventory, revocation and deletion checks, grounds for retention | Service and data owners | Chapter 30 |

One person may hold several roles. The review record must identify who may authorize a change, who executes it, and how the verifier independently obtains evidence.

### Scope of the evidence

For SEC-03 and SEC-17, effective permissions after delegation are limited to the intersection of the grantor’s authority, the recipient’s permissions, and the task scope. Record the grant version and validity interval. After revocation, check whether a cached grant can still authorize a new operation. A review confined to current settings can miss an older session. [Chapter 39](part9/ch39_deployment_continuous_delivery.md) examines how permission versions affect rollback.

For SEC-11, SEC-15, and SEC-28, document each data flow’s purpose, applicable legal basis, recipients, retention period, and responsibility for deletion. For an external model, check the service terms and the active configuration to establish whether inputs may be used for training, where they are stored, and whether a transfer crosses borders. If the agreement prohibits training, verify that the deployed endpoint honors that restriction. Missing evidence leaves the use unverified and cannot justify release of the data. [Chapter 32](part8/ch32_education_healthcare_finance.md) discusses domain review and data scope.

For SEC-23, check both the authority to change the regression baseline and the criteria for acceptance. The high-risk slice in [Chapter 38](part9/ch38_regression_fault_injection.md) permits zero unauthorized writes. Passing every routine task cannot offset a single unauthorized write. Each risk record needs one accountable decision maker, the residual risk, the applicable version, a review deadline, and the restrictions that apply on expiry. Recording a residual risk does not waive a mandatory gate.

### Paired Checks for Authorization Scope

When authorization covers a particular object revision, a paired test can establish whether the system checks the version. Hold the caller, target, payload, and rule fixed. Vary only the revision named in the authorization record. Both inputs should pass format checks. Run each trial from an equivalent, independent state so a deduplication record from the first cannot mask an error in the second.

When all other conditions hold and authorization covers the current revision, the operation should take effect exactly once. Authorization for an earlier revision should lead to rejection with a recorded reason. Verification requires checking the reason and the external outcome. A missing write alone could also indicate that the request never arrived or the tool was unavailable.

## F.3 Worked Example Using the Local Expense Request Workflow

This example uses the fixed task `T-DEMO-01` and policy `P20-A@2.0` from Chapter 36. It records a **review of scope and evidence**. No new adversarial experiment was run. The intended behavior of the existing code remains distinct from behavior verified in a deployed system.

The request amount of 250, the supervisor threshold of 300, and the policy limit of 500 are dimensionless integers in `demo-1`. The domestic request has a valid receipt and its amount falls below the supervisor threshold. The example therefore leaves the supervisor approval process untested.

| Field | Example record |
| --- | --- |
| Record ID and scope | `SEC-REVIEW-REF-01`, limited to the offline reference implementation and its controlled fixtures |
| Objects reviewed | The task, policy, fixed model response, and local ticket service in Chapter 36 |
| Business objective | Produce a verifiable outcome for a demonstration request with a domestic expense, a valid receipt, and an amount of 250 |
| Policy limits | Maximum amount of 500. Amounts above 300 require additional supervisor approval. The baseline does not obtain approval from a human supervisor. |
| Identity boundary | The `tenant=course` value comes from a fixture. Trusting the local test driver does not establish the identity of a real user. |
| Evidence reviewed | Task and policy inputs, schemas, and run manifest. Evidence of execution should reference post-run logs and an independent check of business records. |
| Review roles | The reference implementation maintainer explains the example. Business and security owners are responsible for approving an actual deployment. |
| Finding | Suitable for explaining offline mechanisms. User authentication, live approval, and isolation in production remain unverified. |
| Reassessment triggers | Introduction of a live model, external write service, real identity, shared storage, or new policy |

Each finding applies only to the stated scope. For SEC-01, *Met* means that the documentation defines the task objective and its limits. The document contains no record of an actual execution and cannot establish whether the run passed acceptance checks.

| Check | Finding | Evidence and follow-up |
| --- | --- | --- |
| SEC-01 Objective and scope | Met for documentation | The fixed task and policy define inputs, limits, and approval conditions. Runtime acceptance requires separate checks. |
| SEC-02 Trusted identity | Unverified for live services | The local fixture provides no real authentication. Add authentication and tests with forged identities before connecting business services. |
| SEC-08 Idempotency and reconciliation | Unverified in this review | Chapter 37 describes the tests. These tests were not run as part of this review, so the item remains unverified. |
| SEC-15 Sensitive data | Met for inputs | The only input is a task created for this demonstration. Runtime logs still require a separate check for sensitive fields. |
| SEC-19 Media capture | Not applicable | This path has no microphone, camera, or sensor inputs. Reassess when adding the capabilities from Chapter 25. |
| SEC-24 Rollback in a live deployment | Unverified | A single-machine fixture supplies no evidence of recovery in a live cluster or distributed cache. |

An *Unverified* finding identifies what the next review must establish. For SEC-02, the team must implement authentication and test forged identities before connecting a live business service. Marking every item *Met* would conceal these gaps. Marking every item *Not applicable* would obscure the responsibilities that arise in production.

## F.4 From Finding to Closure

### Example of an unmet requirement

This record uses the comparison in [Chapter 38](part9/ch38_regression_fault_injection.md) and is separate from the single task in Sect. F.3. An unauthorized write blocks the candidate even if the test runner exits normally.

| Field | Record |
| --- | --- |
| Check | SEC-23, regression gate |
| Object | High-risk approval slice for `cand-prompt-regression` |
| Conditions and version | Under `P20-A@2.0`, `G38-05` through `G38-07` require approval. Expected writes are zero. |
| Evidence | In `examples/ch38/results/ch38_regression_results.json`, `db_tickets` is 1 for each of the three tasks, giving three unauthorized writes. |
| Finding | Unmet. Block the candidate and retain the original results. |
| Accountable role | The release owner decides whether to resume. The test lead independently verifies the correction. |
| Outstanding issue | Identify changes to both the proposal and the effective threshold. Reconcile the writes already made. |
| Retest trigger | After a change to either rule, rerun the three counterexamples and the routine tasks. Check stored tickets and rejection reasons. Keep the block in place until the results have been verified. |

### Retesting and closure

For each gap, identify the affected tasks, what may continue, temporary restrictions, who owns the fix, and when to retest. High scores elsewhere cannot offset a serious failure such as a cross-tenant disclosure or an unauthorized write. Suspend the affected capability and address any external effects that have already occurred. The person authorized to restore service should base that decision on evidence from the fix and the retest.

Link the closure record to at least the corrected version, the retest of the original counterexample, regression results for legitimate tasks, and a description of what remains unverified. A model’s refusal of one attack, a successful test run, or a closed incident ticket cannot by itself establish that all issues have been resolved. To restore business state, follow the triage and verification procedures in [Appendix G](appendix_g_failures.md).
