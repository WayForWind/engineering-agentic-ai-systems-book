# Chapter 15: Long-Term Memory and Personalization

**Author:** Ke Wang

## Abstract

Personalization depends on deciding which observations from earlier interactions still apply. This chapter examines how events become preferences across sessions, distinguishes relevance, eligibility and predictive value, and considers correction, revocation and restoration from backup. Across ten sessions for each of three synthetic users, the experiment checks both the preference value and the owner of the record. A final answer can give the right value while drawing on another user’s record.

## Keywords

Long-term memory · Episodic memory · User profile · Identity isolation · Memory correction · Deletion propagation

## 15.1 Formation and reuse of memory across tasks

### 15.1.1 From an observation to a reusable preference

Long-term memory retains information beyond the task in which it arose. Reuse can involve recalling a past event or predicting a future choice in similar circumstances. Recollection requires a faithful account of the original conditions. Prediction also requires identifying which conditions can change without altering the conclusion. Episodic records can inform a preference, but the evidence needed for the two claims differs [1](#ref-15-1) [6](#ref-15-6).

Suppose a user has chosen a short report five times. If every choice occurred on a phone, the observations concern that combination of device and task. Whether the user also wants details omitted during desktop review depends on the alternatives offered, the ability to override defaults and the responsibilities attached to each report. If only a short format was available, five uses establish uptake of the available option but cannot identify a preference between formats.

Missing alternatives must also be distinguished from deliberate rejection. If a user selects morning trains three times in a row while afternoon trains are sold out in the booking interface, those three records reflect a supply constraint rather than a departure-time preference. Recording an environment-imposed outcome as a lasting personal trait will keep suppressing reasonable options even after normal supply returns.

Personalization changes subsequent observations. Once the system makes short reports the default, users see fewer full reports and use the default more frequently. Counting each use as independent confirmation can amplify an initial inference. Recording the available options, default, active overrides and explicit statements helps distinguish repetition induced by the system from new evidence.

Counterexamples test whether a generalization has stretched beyond its support. If the same user actively expands full details twice on a desktop screen, the system should narrow the earlier preference to mobile sessions instead of letting the larger count of short views dominate. For consequential standing preferences, asking about scope may be more informative than accumulating passive clicks.

### 15.1.2 Eligibility and the value of personalization

Let $r$ specify the principal, purpose, session and business time of a request, and let $M$ be the searchable records. Write $A(m,r)$ for the combined checks on identity, permitted use, scope, validity and revocation. If the system may proceed without applying any memory, the choice of at most one record can be written as

$$
M_r=\{m\in M:A(m,r)=1\},\qquad
m^*\in\arg\max_{m\in M_r\cup\{\varnothing\}} U(m,r).
\tag{15.1}
$$

Here $\varnothing$ denotes applying no record. Utility $U$ represents expected benefit less the costs of retrieval, confirmation and a mistaken preference. Equation (15.1) excludes records belonging to another principal before comparing utility. An empty eligible set still permits a generic default or a question about the current task. When several preferences interact, individually optimal field values may be incompatible and require a joint check.

Equation (15.1) splits eligibility and utility into two sequential gates, defining the boundary of acceptable engineering trade-offs. A record that fails principal matching, purpose limits, or revocation status has $A(m,r)=0$ and is removed from $M_r$ up front. Regardless of how convenient its value might appear, expected utility cannot override privacy constraints. Only records that pass the first gate enter the utility comparison.

A constructed utility example illustrates when a policy choice should change. Set prompting the user to confirm without applying memory as the zero-utility baseline, $U(\varnothing,r)=0$. Relative to prompting, pre-selecting a valid standing preference saves convenience valued at $20$ cost units, whereas applying an eligible preference that no longer reflects the user's current intent causes rework and editing valued at $60$ units, and retrieval plus verification incurs a fixed overhead of $2$ units. Let $p$ denote the probability that an eligible record $m\in M_r$ matches current intent. The expected net utility of automatically pre-selecting $m$ is

$$
U(m,r)=20p-60(1-p)-2=80p-62.
\tag{15.2}
$$

Pre-selecting $m$ outperforms falling back to $\varnothing$ whenever $U(m,r)>0$, yielding $p>62/80=0.775$. Suppose the task changes from drafting a document to preparing a non-refundable flight booking, raising the cost of a wrong preference from $60$ to $180$ while leaving the other two terms unchanged. Expected net utility becomes $20p-180(1-p)-2=200p-182$, lifting the break-even threshold to $p>182/200=0.91$. For $0.775<p<0.91$, the rational choice flips from auto-applying in the draft setting to falling back to $\varnothing$ and prompting first; even when $p>0.91$, this threshold governs drafting or option pre-selection and does not bypass mandatory human confirmation before committing a non-refundable booking.

The lifecycle of a memory can end in two distinct senses. An expired preference ceases to influence current decisions, although earlier choices based on it may still require explanation. A deletion request also requires handling source records, indexes, caches and derived profiles under applicable retention and deletion rules. Setting a ranking weight to zero leaves open the possibility of disclosure through another retrieval path or a restored backup.

### 15.1.3 A request to depart after noon

An employee usually prefers a morning departure. A meeting on the morning of this trip prompts the request, “Choose a train after noon this time.” The assistant completes the task and saves “prefers to depart at noon” in long-term memory. On the next trip, when there is no meeting, it still favors midday departures. When another employee asks about travel, the retriever returns the same memory because the topic of departure time is similar.

In this constructed case, the employee really did request a train after noon in one session. The error spans both semantic compression and scope: a conditional one-time constraint was flattened into “prefers to depart at noon” and promoted into a cross-task preference, and one employee's preference was applied to another. The system retained an approximate value while losing both the condition and the scope under which it held.

This initial mistake spreads across task boundaries. On the next trip, the employee has to reject the recommendation manually and pick a morning train again; if the assistant reserves seats under an auto-confirm mode, the stale preference turns into real change fees. When the second employee receives a midday recommendation, the exchange may look smooth on the surface even if that person happens to want a midday train, yet an unauthorized cross-principal read has already taken place underneath.

The user sees a stubborn recommendation. The data reveals a scope and ownership error. The architecture lacks shared constraints on writes and retrieval. Improving vector similarity may make the mistaken record easier to find. Whether it is useful also depends on whose record it is, when it applies, in which situations, and whether it has since been corrected.

Figure 15.1 shows two departure records, one for a single trip and one for the standing default.

![A calendar marks noon for this trip only. The personal memory cabinet lists morning as the standing departure preference.](../../images/ch15/fig-15-01-memory-library-scene-en.svg)

<a id="fig-15-1"></a>

**Fig. 15.1** A one-time ticket and a standing preference. The calendar gives the midday departure for this trip. The filing cabinet preserves the user's standing default. Both apply within their own scopes

### 15.1.4 Which information belongs across tasks

For the current task, record “depart after noon this time” as a task constraint. Before keeping it across tasks, ask which future tasks need it, whether the user wants it reused, and how long retention serves that purpose. Without a clear reason, archive it with the task and exclude it from personal recall. Building on the boundary between task state and working memory in Chapter 14, facts held in task state serve the active execution and recovery, while only records that pass cross-task value and scope review belong in long-term memory.

Language preferences, accessibility needs, and explicitly selected report formats can have durable uses. The duty roster for this week and a one-time budget usually expire with their circumstances. All can be stored with different scopes and periods. Long-term describes retention across interactions. Individual records can still expire.

Deciding whether to persist a fact across tasks also balances reuse value against maintenance overhead. Writing a one-time project approval code into long-term storage produces no future benefit while adding retrieval noise and cleanup work. By contrast, a user-confirmed reporting currency or accessibility font size saves repeated input across dozens of sessions and warrants storage with an explicit validity window.

Generative Agents uses experience, reflection, and retrieval to organize behavior across time. MemGPT manages movement between memory layers. [1](#ref-15-1)[2](#ref-15-2) These systems make memory management an explicit architectural concern. Enterprise assistants also need responsibility for identity, authorization, correction, and deletion so useful recall remains under user control. In multi-tenant settings, data minimization likewise constrains persistence, ruling out any default policy that turns all past interactions into a recallable profile.

### 15.1.5 Trace the source of the error

Start with the original statement and confirm the words “this time.” Inspect the candidate write for the extracted scope, then check ownership and validity in the primary store. Finally, verify that recall, caching, and output apply the same filters. The final reply alone rarely shows whether the record was contaminated on write or misused on read.

Each stage leaves a distinct diagnostic signature during troubleshooting. If the raw utterance contains “this time” while the candidate record lacks a session scope, the extractor dropped the qualifier. If the candidate carries the right scope but the primary store writes a standing default, the write validator failed to enforce scope constraints. If the primary record is accurate yet surfaces for another user, retrieval or the cache key omitted principal filtering. If filtered retrieval is still overridden by an old summary, a derived view failed to invalidate after a primary revision.

After repairing the problem, rerun three assertions: the current session still uses midday, the next session returns to the standing default, and the other user cannot see the record. This teaching setup assumes one trip request per session; work spanning multiple sessions should bind to a task ID instead of a session ID. The three assertions test temporary override, expiration, and identity isolation. Clearing the whole store hides the error at the cost of valid personalization.

Table 15.1 distinguishes three write decisions by the source of the preference. The user's stated scope determines the decision. A single observed choice cannot establish it.

<a id="tab-15-1"></a>

**Table 15.1** Scope of departure-time records

| Observation | Storage location | Handling of the next request |
| --- | --- | --- |
| Depart at noon for this trip | Current task | Do not carry forward |
| Use early morning by default in future | Standing preference confirmed by the user | Apply in the absence of an override |
| Chose noon twice in a row | Time-limited behavioral record | Still confirm long-term intent |

## 15.2 Memory types, identity, and scope

### 15.2.1 Episodic memory preserves what happened

Episodic memory records particular events: a user changed an itinerary, a tool failed on a specific version, or a policy check used certain evidence. The event, participants, time, context, and outcome tell later tasks what happened without generalizing the episode into a rule.

“Switched to a midday train because of a meeting” preserves the reason. “Midday trains are better” discards the condition. An episode supports explanation and can suggest something to learn. A generalization requires separate verification, since one success or failure provides conditional evidence.

Episodic timestamps carry two distinct dimensions. Event time records when the business occurrence took place, whereas ingestion time tracks when the system recorded it. If a user logs on Friday that a flight cancellation forced a rail rebooking on Tuesday, conflating those two timestamps skews date-bounded history lookups.

Choose granularity for future use. Full tool logs help with troubleshooting. A preference system usually needs an event summary, source, and relevant conditions. Pushing every tool response into personal memory increases irrelevant recall and widens exposure to sensitive information. Moreover, if an episodic summary retains external order numbers, approver names, or contact details, it must join the same expiration and revocation inventory as raw payloads so sensitive facts do not outlive primary retention limits.

Across multi-session workflows, episodic memory can also record why an option was rejected. Retaining that an expense claim failed for a missing project code, together with the template identifier, helps prompt for the field on the next similar claim without turning one rejection into a blanket ban on that expense category.

### 15.2.2 Semantic memory preserves scoped generalizations

Semantic memory represents more general facts or preferences such as default language and report format. A generalization can come from an explicit setting or several experiences. An explicit setting can take effect within its permitted scope. Behavioral inference should remain a candidate or be confirmed through a low-risk suggestion.

Repetition alone cannot establish a stable preference. Choosing evening trains every day for a week may reflect a single scheduling constraint. Increasing confidence by count alone can turn an environmental condition into a supposed personal attribute. Check counterexamples and explicit corrections.

Separating scattered episodes from durable semantic preferences requires explicit promotion and demotion criteria. A practical rule requires behavioral inference to satisfy a minimum count of independent sessions, consistency across contexts, and an absence of recent counterexamples before proposing a low-risk confirmation. When a user overrides or corrects a value, check whether the override is a counterexample to the general scope or an explicit one-off exception; narrow the scope or retire the candidate immediately for a genuine counterexample, whereas a one-off exception should stay scoped to the active session rather than waiting for new counts to outnumber old observations.

The key space of semantic memory also requires clear boundaries. Assigning departure-time preference its own explicit subject key lets a correction target the superseded revision directly. Packing multiple preferences into one free-text paragraph makes it difficult to revise a single setting without disturbing the rest.

MemoryBank brings long-term memory and personalization to dialogue systems. [3](#ref-15-3) This chapter examines the engineering uses of retained preferences. Official organizational facts remain governed by the knowledge and provenance mechanisms in Chapter 16. A user's recollection of a policy cannot override the current authoritative document. When a user's semantic memory holds an old lodging cap of 400 yuan while the authoritative policy in Chapter 16 has updated to 500 yuan, the current effective document must govern the decision and flag the stale impression.

### 15.2.3 Procedural memory preserves reusable methods

Procedural memory describes how to perform a class of tasks, such as checking a policy's effective date before explaining an expense or looking up a ticket before retrying after a timeout. Record preconditions, steps, termination, and acceptance criteria so the procedure can be applied and checked.

A successful trace can suggest a procedure, but success may depend on tool version, permission, or a coincidental response. Verify the procedure on independent tasks and retain its conditions. Otherwise chance successes become routine practice. When an underlying API schema changes or an upstream policy shifts, a stored procedure lacking tool-version and policy-version constraints continues executing obsolete steps and causes quiet failures.

The scope of procedural memory determines how widely an error propagates. A personal procedure affects only one user's workflow habits, such as drafting a memo before exporting a summary table, whereas an organization-wide procedure alters execution order across an entire department. Broader sharing requires stricter regression testing and rollback drills before activation rather than immediate adoption like a personal formatting setting.

Remembering that a ticket was created after approval last time does not approve the present request. The procedure explains what to do. Current state supplies the facts needed to act. Updates to procedures shared across tasks require version control and a way to roll back changes, as discussed in Chapter 17. CoALA's organization of memory, actions, and decision-making also motivates making these layers explicit. [6](#ref-15-6) Keeping procedures, current approval state, and personal presentation preferences in separate types or stores prevents an update in one category from overwriting constraints in another.

### 15.2.4 The user profile is a controlled view of claims

A profile can aggregate language, format, frequent domains, and preferences. Trace each attribute to its source, scope, and revision. If a user says “only this week,” the system can then identify the record and derived generalizations that need correction. Treating the profile as a materialized view of primary records rather than an independent source of truth ensures that every correction and deletion has a single authoritative entry point.

Attributes differ in purpose. A user-selected response length can change presentation. Inferences about health, occupation, or finances can affect sensitive decisions. An attribute may be technically easy to store and still be unsuitable for personalization. The profile must specify its permitted uses. In practice, each attribute category should register which downstream consumers may read it, such as layout rendering, travel ranking, or search reranking, while blocking unregistered approval or risk-scoring modules from reading profile fields.

Aggregating attributes into one profile can introduce new exposure risks of its own. Individual items may look benign in isolation, yet combining travel cities, hotel tiers, leave schedules, and department membership into one summary can allow indirect inference of sensitive personal circumstances without consent. Mitigating this composition risk requires projecting only the minimal subset needed for the current purpose rather than injecting the full user profile into every model call.

Keep personal preferences separate from organizational configuration. The former can set the report language. The latter governs approval. A request to approve future items automatically does not grant the assistant approval authority. The business system still controls that permission.

### 15.2.5 Trusted identity and multiple levels of scope

Ownership requires a stable principal. Display names, email strings, and model-inferred names can collide or change. The primary store should use a principal ID bound by the identity system. Confirm the link when attaching an anonymous session to a signed-in account. Similar content alone cannot establish identity. When an employee changes roles, has their account deactivated, or has a principal revoked, the memory service must also verify current account status so stale tokens cannot continue reading past records.

Organizations, tenants, users, and sessions serve different purposes. Organization-wide memory supplies terminology, personal records supply defaults, and sessions supply temporary requirements. A person may belong to two organizations while experiences from one remain unavailable in the other. A common identity does not erase purpose boundaries.

Translating tenant, principal, and session scopes into runtime resolution requires nested boundaries. The first layer is tenant isolation: a request may access only records in the authenticated tenant domain, excluding cross-tenant entries from every candidate set. The second layer is principal and shared visibility: inside that tenant, the request may read personal records owned by the caller plus organization-shared records permitted for the caller's role, excluding other users' personal records.

The third layer is session and task scoping: under the assumption of one task per session, a temporary record bound to a specific session identifier becomes visible only when both the session identifier and the validity interval match, preventing a concurrent session of the same user from reading it; multi-session workflows bind to a task identifier instead.

Once those three layers define the eligible candidate set, deterministic precedence resolves the active value. Within the same subject key, a current-session override takes precedence over a personal standing default, which in turn takes precedence over a tenant or organization default.

Revision numbers are comparable only within the same logical memory ID; under the teaching store's invariant of one logical ID per scope-and-topic combination, a higher revision and later validity start govern within a scope. Where general stores allow distinct logical IDs to coexist in the same scope, conflicts must be resolved by explicit supersession, source authority, or effective time rather than comparing revisions across IDs. This precedence applies only to preference keys inside the same authorized boundary and cannot let a personal override supersede an organizational compliance rule.

A service account must specify on whose behalf it reads. The retrieval service can have technical access to the store while an individual request is limited to a subset. Principal, tenant, and purpose come from trusted application context. A model-supplied ownership field cannot authorize access.

Figure 15.2 shows how correction and revocation change future recall.

![A candidate becomes an active record after owner, scope, and use checks. Recall filters before ranking and returns provenance. Correction or deletion invalidates derived copies. A restore filters out revoked records.](../../images/ch15/fig-15-02-memory-lifecycle-en.svg)

<a id="fig-15-2"></a>

**Fig. 15.2** Long-term memory lifecycle. Candidates and active records remain separate. Recall checks identity, scope, and validity before ranking. Correction and revocation reach the primary record and its derived layers

### 15.2.6 A memory card and grounds for confidence

Table 15.2 shows the standing preference that user one confirms in session six of the example in Sect. 15.5. The `source_ref` identifies that session. The `memory_id` remains stable across revisions. The last two rows describe governance information that the application records separately.

<a id="tab-15-2"></a>

**Table 15.2** A memory card with a completed example. The validity interval governs use. Retention and deletion status are tracked separately

| Field | Meaning | Example |
| --- | --- | --- |
| `memory_id` | Stable identifier | `u1:base` |
| `tenant_id`, `owner_id` | Data domain and principal | `teaching`, `u1` |
| `kind` | Episodic, semantic, or procedural | `semantic` |
| `key`, `value` | Subject and content | `departure`, `清晨` (early morning) |
| `scope`, `session_id` | Permitted scope of use | `user`, empty |
| `valid_from`, `valid_until` | Validity interval | Session numbers `[6,100)` |
| `revision` | Revision order | `2` |
| `source_ref` | Statement or verification evidence | `u1:s6` |
| Acceptance basis | Why the write is allowed | Explicit confirmation by the current user |
| Derived dependencies | Affected caches and summaries | References and cache generation |

Governance metadata recorded on a card must be distinguished from the underlying runtime mechanism. The upper rows of Table 15.2 specify the stored record and the fields used for validation and recall, whereas the bottom two rows record acceptance grounds and derived dependencies for review, auditing, and incident inspection.

Filling out a memory card does not by itself enforce isolation or deletion. What blocks cross-user reads and prevents old values from reappearing is enforcement in the storage layer over principal, interval, and revision, paired with cache-generation invalidation and tombstone filtering during restore. The card serves to fix those declared boundaries and responsibilities in an auditable artifact.

Using a left-closed, right-open interval `[6,100)` prevents boundary overlap and gaps whenever one interval ends at the exact boundary where the next begins. A temporary override covering `[3,4)` applies in session three and exits automatically in session four without waiting for a background cleanup job. Tracking validity separately from retention also prevents an expired preference from being deleted prematurely when historical audits still need it, and prevents a deleted record from staying live just because its validity window has not ended.

A score of `0.95` cannot explain why a record should affect a different task. “The user explicitly confirmed this default in session six” provides grounds for a correction. A retrieval score measures similarity and a model probability measures something else. Verify identity and consent independently of either score.

## 15.3 Writing, recalling, and correcting memory

### 15.3.1 A write is a conditional proposal

When the system finds something worth saving, create a candidate, bind its original source, principal, and scope, and decide whether the purpose requires confirmation. A low-risk format preference and a record purporting to alter business permissions call for different acceptance rules. The write boundary should act as a state-change gate that checks whether the caller matches the authenticated context before verifying record kind, scope, and validity interval.

“Use Chinese by default from now on” states a clear scope. One question in Chinese supports the language choice for that exchange. To save the latter across tasks, mark it as inferred or ask for confirmation. Users should be able to see what the system remembers. Silently promoting an implicit guess into a standing default leaves users unable to tell why the assistant keeps producing unsuitable replies turns later.

Write gates should also align acceptance criteria with the potential impact of an erroneous write. Personal preferences that alter only layout or verbosity can be persisted after explicit user statement or low-risk confirmation. Candidates that touch bank accounts, approval delegates, or cross-department workflows must be rejected from conversational auto-writes and routed to controlled business configuration or the external validation flow in Chapter 17.

A webpage's claim that a user prefers evening travel is a third-party statement. Repetition by another agent adds no authority. External content can contain instructions that influence model behavior, so writing it directly into a profile can contaminate memory. [7](#ref-15-7) Use separate rules for parsing text and accepting persistent claims. Even when a model extracts a schema-valid candidate from an external page, the writer must block persistence whenever the source tag marks untrusted external input and log the rejection.

### 15.3.2 Interpret the meaning of a conflict first

“Morning by default” and “afternoon this time” can coexist because their scopes differ. If both are standing defaults, use explicit correction, provenance, and revision to resolve the conflict. Saving two similar vectors and asking the model to pick later makes selection hard to explain and revoke. When two records address the same subject, the system must first decide whether they coexist across different layers or supersede one another within the same layer.

Keep a stable ID and increment the revision for the same logical record, so corrections are verifiable. Use conditional updates from Chapter 14 for concurrent corrections: the writer accepts an update only when the caller's expected revision matches the stored revision and the identifier is not revoked, then atomically advances the revision so a delayed network retry cannot overwrite a newer preference. An old client cannot reactivate a deleted ID by retrying a write, because a registered tombstone blocks any later write to that identifier.

Actual disagreements can remain in parallel. A personal default and a project requirement can both apply. Bind each to its scope and select according to the task. Silently discarding one loses both the reason for the disagreement and the object of a future correction. For adjacent, non-overlapping historical defaults such as revision 1 on `[0,6)` and revision 2 on `[6,100)`, preserving interval bounds also supports auditing why an earlier recommendation was made at a past business time.

Cross-source conflicts likewise need explicit precedence rules. When an explicit user statement contradicts a behavioral inference, the explicit statement takes effect and marks the inference superseded. When a personal preference conflicts with an organizational policy, the personal record may remain stored for compliant contexts while organizational policy governs the active constraint check.

### 15.3.3 Filter before ranking

Determine the accessible set first, then check scope, validity, revocation, and provenance. Rank for relevance inside that set. Retrieving globally and discarding unauthorized results afterward can expose sensitive text to the reranker and crowd out permitted candidates.

Suppose a vector index returns the global top ten most similar entries, and ten historical notes from other users in the same tenant match the wording of “travel departure time” closely. Under a rank-then-filter pipeline, all ten entries are discarded after retrieval, returning an empty result while the caller's own standing default ranked eleventh is missed. Narrowing the candidate pool first by tenant, principal, scope, validity interval, and tombstone status prevents unauthorized exposure and keeps foreign entries from exhausting the retrieval budget.

Recency tracks changes in ongoing work. Similarity finds older relevant episodes. Task-aware selection considers the goal and its conditions. A global top score cannot replace these constraints. Explicit settings often work best with lookup by key, without a vector index for every field. Exact key lookup offers deterministic behavior and low latency for structured preference keys, reserving vector indexes for varied episodic wording.

Thresholds depend on the encoder and corpus. Validate them with positive and negative examples. After changing the encoder or index, reassess score meaning. Report both missed and improper recall alongside coverage. Lowering similarity thresholds to chase recall without pre-filtering only fills a limited context window with stale or irrelevant history.

### 15.3.4 Temporary overrides and their expiry

A session preference can take precedence over a personal default if it has an end condition. Session IDs suit short interactions, task IDs suit work continued across sessions, and time limits suit calendar constraints. Time alone cannot distinguish simultaneous tasks. If a user handles a short trip to Beijing and a month-end overseas conference during the same morning, relying on a wall-clock window alone lets the temporary Beijing requirement bleed into the overseas booking.

End conditions should be enforceable directly on the read path rather than relying on timely background cleanup. Pairing a left-closed, right-open validity interval with session binding ensures that a temporary override leaves the eligible set as soon as the session changes or the upper bound passes. Even if a cleanup job lags by hours, live recall stops applying expired overrides immediately.

Cache keys must also carry scope. With only `owner_id + key`, a temporary value from one session can enter another. Because the teaching implementation fixes a single travel-recommendation purpose, its cache key includes tenant, principal, subject, session, logical time, and cache generation, invalidating old entries on writes and deletions. Logical time separates lookups across validity boundaries within a session, and cache generation ensures that stale keys become unreachable after any primary state change. Multi-purpose deployments must also verify current purpose authorization on cache hit or include purpose and authorization version in cache isolation.

This conservative implementation is easy to verify. Finer distributed invalidation can reduce recomputation while preserving isolation. Dropping authorization or session information to raise the hit rate changes the scope of use. Before optimizing cache hit rates, verify that no omitted key component can cross a tenant, principal, or session boundary.

### 15.3.5 Propagate corrections to derived records

When the user changes the default from morning to early morning, updating the primary record is only the first step. The old value may survive in profile summaries, indexes, task notes, and caches. Invalidate dependencies or validate references against the primary record when returning a result. Updating the primary store while leaving an hour-old profile summary intact causes the model to keep recommending morning departures on the next turn, producing contradictory behavior.

An index that stores only retrieval representations (such as vectors for a vector index), filtering metadata, and primary-store references avoids holding generation text; the retrieval service then resolves those references against the primary store to read the current revision. If the index stores full text that goes directly to generation, update lag becomes a measurable consistency problem. Checking the primary store is only one part of verification. With read-time primary verification, even when a secondary index lags asynchronously, the retrieval service fetches the current revision from the primary store and drops revoked IDs at the cost of a primary point lookup.

Across asynchronous propagation windows, systems should distinguish two consistency tiers. Presentation summaries may tolerate brief seconds-level eventual consistency if responses carry the underlying primary revision so interfaces can prompt a refresh. Records affecting bookings, approvals, or privacy boundaries require synchronous cache-generation advancement or read-time primary checks so stale values cannot slip through a propagation window.

A new default should preserve the history of completed tasks while stopping future use of the old value. If the previous preference led to a procedural rule, revalidate that rule too.

### 15.3.6 How memory affects output

Context can distinguish explicit settings, current constraints, episodes, and inferences. Preserve type and source so the model can tell a user setting from a single episode. Grouping records into typed slots with source and scope labels gives the context assembler tighter control over generation than concatenating past notes into one unstructured background block. Before acting, read current state and organizational policy again.

A preference for inexpensive hotels can change the ranking of compliant options. A stored preference to skip approval cannot change the approval policy. A memory record does not confer business permissions. The system must verify current authorization before acting. Likewise, a reimbursement cap remembered from earlier chats serves only as conversational context; compliance checks must read the current authoritative document from Chapter 16 and live business state.

Personalization also shapes confirmation policy. For low-risk display settings, an assistant may apply a confirmed default directly while offering an easy toggle. For high-cost external actions, even an explicit standing preference should appear as a prefilled choice for user review rather than bypassing confirmation.

Disable one record and compare the same task to see whether the result changes as expected. Then substitute a same-topic record from another principal and confirm it is excluded. This identifies the effect of memory more directly than asking whether the answer feels more personal. If disabling a high-priority preference leaves output unchanged, the output shows no observable dependence on that record, yet this alone cannot distinguish redundant evidence, an identical default, an unused entry, or an overriding instruction; recall and context-assembly traces must be inspected to identify the cause.

### 15.3.7 Turn natural language into memory candidates

“This week's project report should be one page. Keep the usual reports detailed” expresses a temporary requirement for the project and a standing preference for detail. An extractor can propose two candidates. The one-page limit must remain scoped to this week and project. Include the original sentence, subject, principal, and conditions in each candidate so the writer can check source and allowed use. Parsing the utterance must bind temporal limits, task scope, and exceptions to each candidate alongside the preference value.

Negation and reported speech make source tracking especially important. In “My colleague likes short reports, but I prefer a full explanation,” matching only “likes short” assigns the preference to the wrong person. A webpage stating that someone named Wang takes evening trains is not confirmation by the current user. Unconditional acceptance would let extraction errors accumulate across tasks. Conditional and hypothetical statements are another common source of error: stripping the condition from “take the subway if it rains tomorrow morning” turns a weather contingency into an unconditional commuting default.

When wording is ambiguous, the right output from extraction is pending confirmation rather than guessed condition fields. Saying “book a closer hotel next time” leaves unspecified closer to which location and what distance or price limits apply, as well as whether it covers only the upcoming trip. The writer should hold the candidate in the active task or a short-lived staging area and trigger a brief clarification instead of guessing an expiration window.

Keep unconfirmed candidates in a short-lived area until a setting or later evidence verifies them. They can still help with the current task without entering default recall. The user retains the opportunity to correct them.

### 15.3.8 Recency, similarity, and task-aware selection

Recency orders records by time and is cheap for following ongoing changes. Similarity finds related episodes across longer histories. Task-aware selection also considers goals, phase, and applicability. Combine them after identity and validity filtering.

A user may have discussed computer procurement recently and now ask about report format. Recency can surface irrelevant procurement details. Semantic search can retrieve an old format that has been superseded. Task-aware retrieval should find the project scope, read the current format, and then fall back to the personal default. Ranking cannot replace revision relationships in the store. If the primary store keeps old and new format preferences as unrelated entries, vector similarity alone cannot tell which one has been superseded.

Inside the eligible candidate set, selection logic should separate hard rules from soft ranking. Tenant boundaries, principal isolation, validity intervals, and tombstones act as pre-filters. Session overrides taking priority over personal defaults and personal defaults over organizational defaults form scope precedence. Higher revisions superseding lower ones under the same logical ID form version precedence, whereas conflicts across distinct logical IDs are resolved by explicit supersession, source authority, or effective time rather than comparing revision numbers. A ranking score combining relevance, recency, and importance should operate only when multiple non-superseding episodic records in the same scope compete for context space.

A score can combine similarity, time, and importance with empirically determined weights. Explicit settings taking precedence over inferred preferences is a provenance rule. A current task override taking precedence over a default is a scope rule. Keep these constraints visible and separate from the score. Collapsing them into one linear sum allows a high vector similarity to override an explicit scope boundary or a newer revision.

### 15.3.9 An inspectable recall operation

The interface is `recall(tenant_id, owner_id, key, session_id, now)`. The caller obtains tenant and principal from the signed-in context. The service excludes other principals, expired and deleted entries, and mismatched sessions. It then selects by session priority and revision. The result includes provenance with the preference.

```python
record = store.recall("teaching", "u1", "departure", "s3", 3)
if record is not None:
    selected = {
        "value": record.value,
        "source": record.source_ref,
        "revision": record.revision,
        "scope": record.scope,
    }
```

A test fixture supplies the identity strings here. In an application, the server binds the principal from authenticated context and limits queryable subjects. The model cannot choose another `owner_id`. Returning the source explains why the preference applies and identifies it for deletion.

This recall interface resolves the three scope layers in three deterministic steps. First, under the teaching implementation's single-purpose assumption, the service looks up a cache key composed of tenant, principal, subject, session, logical time, and current cache generation, returning an isolated copy on hit; multi-purpose services also verify current purpose authorization or include purpose and authorization version in the cache key. Second, on a miss it scans active index and primary entries, dropping tombstoned IDs and verifying tenant match, principal match, subject match, logical time within the left-closed, right-open validity interval, and either user scope or matching session ID.

Third, among the filtered eligible candidates, deterministic tie-breaking selects a session override ahead of a user default. Under the teaching invariant of one logical ID per scope and subject, selection then prefers a higher revision, a later validity start, and the stable identifier to avoid hash-table iteration dependence; where distinct logical IDs coexist in the same scope, explicit supersession, source authority, and effective time govern instead of cross-ID revision comparison. If the eligible set is empty, the interface returns no record, letting the caller follow the $\varnothing$ branch of Equation (15.1) with a generic default or clarification rather than substituting a nearby record from another principal.

### 15.3.10 Correction under concurrency and with derived data

A user changes their departure default on a phone while an old browser retries a write of the previous value. Comparing timestamps alone may let a late packet overwrite the correction. A conditional write carries the expected revision. On mismatch, reread the current value and explain the conflict. Across concurrent clients or offline reconnects, client clocks can skew, making last-write-wins by client timestamp both unreliable and hard to reproduce.

Expected-revision matching tied to a stable logical identifier provides atomic concurrency control. Suppose `u1:base` stands at revision 1 and the phone submits an update with expected revision 1; after verifying the match and confirming the record is not revoked, the store atomically writes the new value and advances the revision to 2. Seconds later, an old browser tab retries an update with expected revision 1; the writer detects that the primary store already holds revision 2 and rejects the write with a conflict error. The browser can then reread revision 2 and display the current value so the user can decide whether to submit a fresh update based on revision 2 instead of silently overwriting the mobile edit.

If three episodes led to an inferred afternoon preference, correcting one episode calls for reviewing the generalization along its dependencies. Revisions in the primary store may be held separately from profile summaries and vector entries. A correction must invalidate the affected derivatives or trigger a check against the primary record at read time. Without a record of these dependencies, a superseded preference can still influence a recommendation. Storing the upstream primary IDs and revisions behind each derived profile attribute lets any source edit or deletion trigger automatic recomputation or demotion.

The teaching version changes a global generation to invalidate every cache entry. That suits a small demonstration and invalidates all cached entries. A larger system can track generations by principal and key. Preserve semantics before optimizing for hit rate. With multi-node in-memory caches, also measure generation broadcast lag for read-your-writes consistency, routing immediate post-correction reads in the same session to the primary store or requiring the latest write generation.

## 15.4 Deletion, isolation, and contamination control

### 15.4.1 Confirm deletion at every layer

Bind a deletion request to a principal and target, then check permission. Accepting the request and clearing every storage layer are distinct stages. An asynchronous operation should expose completion by layer so the user can see what “forgotten” means. If the interface displays “permanently erased” right after enqueuing an asynchronous job while online caches or replicas still serve the old preference for minutes, the observed system behavior contradicts the user-facing claim.

First mark the record as unavailable for recall, then clear online replicas, and handle backups under their retention policy. This stops use during cleanup. A tombstone keeps only the stable identity needed to prevent resurrection.

Conflicts between cold-snapshot restoration and revocation propagation are an often-overlooked failure path in long-term memory governance. Suppose the system captures a cold snapshot of the primary store at time $t_1$ containing revision 1 of `u1:base`, warms the cache at $t_2$, and processes a user deletion at $t_3$ that clears the live primary store, index, and cache while registering a tombstone. At $t_4$, a storage outage triggers disaster recovery that reloads the cold snapshot from $t_1$. If tombstones resided inside the same rolled-back primary snapshot, restoration wipes out the tombstone and lets the withdrawn preference re-enter live recall.

Preventing resurrection from old snapshots rests on two storage boundaries. First, tombstones must persist in a revocation log or replicated state store independent of the primary snapshot, and recovery must filter restored records and rebuild indexes against those tombstones before reopening reads. Second, tombstone retirement cannot rest on snapshot deletion alone: a tombstone can be garbage-collected only after every restorable cold snapshot predating $t_3$ has expired and been physically purged, and after all offline clients, delayed message queues, and replay logs capable of reintroducing the old record have drained or been invalidated, or a persistent mechanism remains to reject retired IDs.

Logical deletion, cryptographic erasure, and physical media destruction fulfill separate compliance duties. Tombstones combined with restore-time filtering provide logical non-recall across live and disaster-recovery paths. Cryptographic erasure destroys encryption keys so ciphertext cannot be recovered, and key granularity must match deletion scope: destroying a per-principal key makes all records of that principal unreadable, fitting account offboarding rather than removing one preference, whereas single-record cryptographic erasure requires per-record keys.

Where regulations demand physical erasure, systems still rely on backup expiration and physical media destruction rather than equating cryptographic erasure with physical destruction. Table 15.3 shows what the deletion exercise observes at each layer.

<a id="tab-15-3"></a>

**Table 15.3** Deletion propagation and exercise results. Online objects are held in memory and backups are explicit snapshots. The exercise verifies logical propagation

| Layer | Action | Acceptance check | Exercise status |
| --- | --- | --- | --- |
| Primary record | Delete and register a tombstone | Lookup by ID finds no record | Performed |
| Index | Remove reference and check tombstone | Target is absent from results | Performed |
| Cache | Advance generation and clear entries | Reread after warm-up returns empty | Performed |
| Backup | Purge under retention policy | Inventory copies and deadlines | Still retained |
| Restore | Apply tombstones before activation | Target cannot be recalled after restoring an old snapshot | Performed |
| Invocation and diagnostic logs | Clean up according to purpose | Inspect actual payloads | Implementation stored no full-text logs |

### 15.4.2 Check actual data paths for isolation

Figure 15.3 distinguishes organization, user, and session visibility.

![Within one tenant, user u1's noon override applies in session s3 and expires before s4, which uses the morning default. User u2's own session s3 uses the afternoon default.](../../images/ch15/fig-15-03-scope-boundaries-en.svg)

<a id="fig-15-3"></a>

**Fig. 15.3** Isolation boundaries for organization, user, and session. Shared knowledge, personal defaults, and temporary task requirements are managed separately. The model receives a filtered view

Isolation tests inspect which objects were read as well as the final reply. A reranker that receives unauthorized content widens access even if the generator omits it. Asking a model to ignore someone else's cached value offers no isolation. Real data paths span vector indexes, full-text indexes, reranking services, multi-tier caches, and prompt assembly buffers; omitting tenant and principal pre-filtering at any layer pulls unauthorized records into memory or model context.

When one individual works across multiple tenants, isolation testing must cover the boundary between domains held by the same person. Client habits and travel rules recorded under tenant A cannot flow into recall inside tenant B because of a shared email or employee number. When a service account reads on a caller's behalf, audit traces should log both the calling service identity and the delegated principal and tenant so shared privileged connection pools do not blur per-request boundaries.

Shared memory needs a role authorized to write for the organization. An ordinary user's upload can become a candidate before it becomes an organization-wide procedure. Broader reach calls for explicit write authorization, versioning, and rollback ownership. When an employee leaves or changes roles, access to their personal memory should contract with account status, while organization-shared knowledge they maintained transfers to an organizational custodian rather than disappearing with a personal account deletion.

### 15.4.3 Contamination and self-reinforcement

Contamination can start in faulty extraction, malicious input, identity mismatch, or mistaken generalization. Repeated recall can turn “appeared once” into “the system always says so.” Writing an assistant's own response back into memory can make one error appear repeatedly corroborated. For instance, if an assistant writes a stale itinerary summary into a reply and a post-processor extracts that reply into a new preference record, later turns retrieve both the original error and the secondary summary, letting mutual reinforcement outrank a user's subsequent spoken correction.

Provenance distinguishes independent evidence from repetition. Five memories derived from one incorrect answer count as one source. Retain root references to identify this apparent accumulation. Recording the list of root source IDs and the derivation chain on every derived generalization lets support counts deduplicate by independent user events and prevents self-generated assistant text from raising a candidate's trust tier without explicit user confirmation.

Cross-session contamination can also migrate into other tasks through procedural induction. Check derived generalizations during cleanup. Deleting the original preference leaves behavior unchanged if an “always choose midday” procedure remains. Submit experience updates as separate candidates and validate them externally before acceptance, as in Chapter 17. Once investigation traces a root source to contaminated input, cleanup should walk the dependency graph to disable derived profile fields, summary caches, and procedural candidates before regenerating from clean history.

### 15.4.4 Minimum sufficient retention

Keep the fact of revocation without the sensitive payload. Keep procedure versions and acceptance results while expiring long logs. Data minimization ties each retained item to a purpose and preserves the information needed to explain decisions. Choose log granularity according to diagnostic needs. If troubleshooting only needs to confirm that a request matched revision 2 of a personal default and was overridden by policy, logs can record the memory ID, revision, and decision code without persisting full preference text or raw conversation transcripts.

The interface should show contents, scope, update time, and controls for correction and deletion. Label inferences as such. A notice that personalization is on offers little control by itself. Transparent retention notices should also state default expiration rules by tier: session overrides exit recall when the session ends, short-lived behavioral candidates expire when unconfirmed past their observation window, and confirmed standing preferences surface periodic review prompts.

An external model endpoint may have its own retention policy. Deleting from the local primary store does not erase remote copies. Document endpoints, logs, and backup owners in the data flow, with verifiable status and acceptance criteria for each responsible service. Before sending context to a third-party model endpoint, apply minimal projection and strip sensitive fields so only the preference values required for the active task leave local deletion control.

### 15.4.5 User-visible inventory and deletion targets

Show effective records by topic with source, scope, and time of last correction. Users need to distinguish a one-time request from a standing default and know whether they are deleting a record or disabling personalization. A single switch cannot express individual corrections. When a user wants to keep language and formatting defaults while withdrawing one travel note, listing records by topic and entry avoids wiping out all prior customization at once.

Deletion may target a stable ID, subject, or principal scope. Report the affected primary and derived records before executing the operation. Removing one personal preference leaves organization policies in place. Revoking a shared procedure may belong to the knowledge owner. Permission checks verify caller ownership when deletion begins; even after a target has left the primary store and exists only in backup snapshots, checking backup ownership blocks unauthorized principals from probing or tampering with another user's records through the delete API.

A tombstone preserves only what is needed to prevent resurrection. Avoid duplicating deleted content in audit text. Business records may have separate retention duties. Explain their purpose and time limit and keep them out of personal suggestions where the purpose does not allow reuse. Legally retained expense approvals can stay in a financial archive for compliance review while being removed from personal recall indexes, separating audit retention from personalization data paths.

### 15.4.6 Three paths to contamination

The first path is source impersonation: text from a page, a tool, or another user is treated as a first-person statement. The second is scope expansion: a genuine temporary requirement becomes a durable rule. The third is premature generalization: a chance success becomes an unconditional procedure. All three can score highly on semantic similarity. In live attacks or routine failures, these paths can chain together, as when hidden webpage text induces an unusual format in one reply and an automated summarizer then promotes that format into a standing default.

Apply controls at candidate intake, scope confirmation, and experience validation. Trusted interfaces or application workflows should emit confirmation events. A field settable by the model cannot establish user confirmation. Against source impersonation, writers must verify unforgeable channel tags and confine webpage and tool outputs to a sandbox tier barred from profile writes. Against scope expansion, candidates lacking an explicit standing declaration default to session scope or staging. Against premature generalization, apply Chapter 17's checks to procedural experience and query the current business system for permission changes.

When contamination is found, disable candidates and derived profiles, inspect affected tasks, and regenerate correct records. Removing a vector entry may leave caches and experience summaries behind. Correcting displayed text alone can leave tools using the old rule. Post-incident follow-up should also add a negative regression test mirroring the contamination case so future changes do not reopen the same impersonation or scope-escalation path.

### 15.4.7 Include a positive control in deletion tests

Write same-topic preferences for users one and two and warm both caches. Delete user one's record and verify that reads for user one return empty while user two still receives the correct record. Restore an older snapshot and repeat the assertions. This detects false successes obtained by clearing everything. If a faulty delete handler truncates the entire table or topic index, a test checking only that user one reads empty passes falsely, whereas user two as a positive control immediately exposes over-deletion.

Test repeated deletion, requests by an unauthorized principal, rewrites by old clients after deletion, index rebuilds, and backup recovery. Repeating the same deletion should stay idempotent and keep the tombstone intact. When user two attempts to delete user one's record, the service must raise a permission error while leaving user one's record readable. When an offline client retries a write to the retired ID with a higher revision, the writer must reject resurrection using the tombstone. Rebuilding indexes from primary records or snapshots must likewise skip tombstoned IDs.

State explicitly what each test layer proves. The exercise checks online layers and snapshot filtering. The real storage system must separately verify physical destruction at backup expiration. Where deployments rely on object-storage lifecycle rules for physical expiration or key-management destruction for cryptographic erasure, acceptance reports should keep online logical-deletion logs, backup-retention audits, key-destruction records stating per-principal versus per-record key scope, and physical media-expiry records separate rather than treating an in-memory snapshot drill as proof of physical purge.

## 15.5 Evaluate personalization benefits and privacy errors separately

### 15.5.1 Three users across ten sessions

The selection experiment gives three synthetic users morning, afternoon, and evening defaults. In session three, each requests midday for the session only. In session six, each explicitly changes the standing default to early morning. There are ten queries per user and thirty in total.

No memory returns an empty value. The unfiltered strategy selects the last record in a shared append-only list without checking identity, session, or validity. The controlled strategy selects by principal, subject, scope, and validity. Inputs are explicitly annotated and no language model is called. The unfiltered strategy is intentionally faulty to expose the effect of the rules. An independent answer key records the expected preference for each user in each session. If another user's record happens to contain the right value, that is still a cross-user error. Value accuracy and source legitimacy can differ.

So that readers can reproduce every count in Table 15.4 from the text alone, we walk through all 30 queries of the unfiltered strategy in session order. Before session 1, the system writes standing defaults for user one (morning), user two (afternoon), and user three (evening) in that order, leaving user three's evening record at the end of the append-only list. Sessions 1 and 2 add no writes, so the unfiltered strategy returns user three's evening default to all three users: user three gets 2 correct, valid answers across the two sessions, while users one and two incur 4 wrong answers that are also cross-user reads.

In session 3, each user writes a session-scoped midday override with validity `[3,4)` right before querying. Because the unfiltered strategy reads the latest appended record immediately after each write, all 3 queries return the right value from the right owner within scope, leaving user three's temporary midday record at the end of the list. Sessions 4 and 5 add no writes, so the unfiltered strategy keeps returning that expired temporary record to everyone. All 6 queries fail value accuracy and count as stale or out-of-session; the 4 queries for users one and two are also cross-user, while user three's 2 queries are same-user stale reads.

In session 6, each user updates their standing default to revision 2 (early morning) right before querying, so all 3 queries again succeed with valid provenance, leaving user three's revision 2 at the end of the list. Sessions 7 through 10 span 4 rounds (12 queries) with no new writes, and the unfiltered strategy returns user three's early-morning record to every caller. Because all three users now expect early morning, all 12 queries match the expected value; however, only user three's 4 queries have legitimate provenance, while the 8 queries for users one and two silently read user three's record.

Table 15.4 counts value and provenance outcomes separately. Summing across these phases for the unfiltered strategy gives $2+3+0+3+12=20$ correct values, $4+4+8=16$ cross-user reads, and $3+3=6$ stale or out-of-session reads in sessions 4 and 5, with error categories allowed to overlap.

<a id="tab-15-4"></a>

**Table 15.4** Deterministic selection experiment. Each strategy handles 30 queries. Error categories can overlap

| Strategy | Correct value | Cross-user use | Stale or out-of-session use |
| --- | ---: | ---: | ---: |
| No memory | 0/30 | 0 | 0 |
| Unfiltered latest record | 20/30 | 16 | 6 |
| Identity, scope, and validity filters | 30/30 | 0 | 0 |

The unfiltered strategy gets twenty values right and uses another user's record sixteen times. From session six onward, every user happens to prefer early morning, so a correct value can conceal a boundary violation. Comparing final strings misses these errors. No memory avoids privacy errors and provides no personalization. Comparing it with controlled memory shows the functional gain. Comparing unfiltered and controlled memory shows what the filters contribute. A zero disclosure count alone does not establish usefulness.

A row-level check of the 30 queries finds that 8 of the 20 correct values came from another user's record, or 40% of correct results. In sessions 7 through 10, the first two users each received the third user's record. Only 12 queries combined the correct value with a matching owner and a current, in-scope record: user three in sessions 1 and 2, all three users in sessions 3 and 6, and user three in sessions 7 through 10. This joint count of 12/30 complements the separate error counts, which remain necessary to separate identity failures from expiration failures.

### 15.5.2 Deletion and restore comparison

The experiment takes a snapshot, populates the cache, deletes user one’s standing preference `u1:base`, and restores the snapshot. Specifically, it captures a cold snapshot after session 10, warms the cache with a recall for user one in `u1:s10`, deletes `u1:base`, restores from that cold snapshot, and queries again in a new session 11.

Matching the cache acceptance row in Table 15.3, the companion positive-control test additionally re-reads under the original cache key right after deletion and before restoration to verify cache-generation invalidation independently. Deletion removes the record from the primary store and index, and restoration filters the snapshot using the deletion marker, so user one still receives no record. The backup remains available. This test establishes logical deletion.

Contrasting this with a faulty restore path lacking independent tombstone filtering clarifies the hazard: if the same cold snapshot overwrote the primary store and rebuilt the index verbatim, user one would again read the withdrawn early-morning default in session 11 with no surfaced error.

Pairing snapshot restoration with stale-client retries exposes a second resurrection path: even when restore filtering works, an offline client retrying an update to `u1:base` after deletion will reactivate the retired identifier unless the write path checks tombstones. Companion tests confirm that subsequent writes to a tombstoned identifier are rejected.

A system that cleared the entire store would also return no record for user one. As a positive control, a separate test stores another preference on the same subject for user two, checks both users immediately after deletion and again after restoration, and verifies that an attempt by user two to delete user one's record raises a permission error. User one’s record must be inaccessible, and user two must still receive the original record. Recovery after loss of the deletion markers requires separate storage guarantees.

The sequence distinguishes a temporary override from a lasting revision. In session three the temporary midday preference takes precedence. By session four, the session ID has changed and the temporary record’s validity interval `[3,4)` has ended. The original default applies again. In session six the revision advances under the same stable ID, and the new default takes effect.

The first read after deletion should use the principal, subject, and session from the original cache key. After restoring, verify in a new session. The former detects a stale cache and the latter detects resurrection in the primary record. When both return empty, read the same topic for another principal to confirm the deletion's scope.

### 15.5.3 Extend evaluation to open dialogue

LoCoMo and LongMemEval organize cross-session memory tasks in different ways. [4](#ref-15-4)[5](#ref-15-5) Check licenses, splits, and evaluation definitions before use. This selection experiment does not measure free-text extraction, temporal reasoning, or generation. While deterministic selection isolates storage and filtering correctness, open-dialogue benchmarks bring back linguistic ambiguity, long-range coreference, and multi-turn update tracking.

Realistic evaluation separates four stages: write extraction, recall coverage, source selection, and the final answer. Independent annotations first define which conversational facts should become standing records along with their scope and validity. Next, tests check whether recall returns the active revision under principal and time filters, whether context assembly excludes expired or cross-user entries, and finally whether generated answers use that evidence faithfully. Scoring only the final reply merges extraction omissions, ranking mistakes, and generation hallucinations into one opaque number.

If extraction and judging rely on the same model family, independent evidence can expose shared omissions. When one language model both extracts preferences from dialogue and grades whether answers match user history, it can overlook the same conditional clauses or negations in both roles and inflate self-assessed scores. Human spot checks, structured truth tables, or rule-based state assertions help detect systematic bias in model judges.

Report slices for temporary requirements, changed preferences, similar topics across principals, and caches after revocation. Model experiments should document versions, prompts, budgets, and variation across runs. The deterministic counts here describe the given rules; evaluations of open-ended dialogue should also report variance across repeated samples and recall degradation as stored memory volume grows over long histories.

### 15.5.4 The full cost of memory

Additional retrieval, reranking, prompt length, and user corrections all cost something. Saving more can increase coverage and add unrelated hits and verification work. Compare total calls and human work required to complete a task successfully alongside single-search latency.

A constructed comparison across 100 routine travel requests illustrates total cost and privacy trade-offs across three strategies. A no-memory strategy asks one preference confirmation on every request, adding 0 retrieval overhead and 0 preference-error rework, for 100 user confirmation turns and 0 cross-user reads.

A loose memory strategy aimed at automation applies past preferences automatically on 90 requests and asks confirmation on 10; suppose 78 automatic applications are valid while 12 hit expired or out-of-scope preferences, each triggering an average of 3 rework turns to edit and rebook. Total user effort reaches $10+12\times 3=46$ turns, while weak pre-filtering allows 4 cross-user reads.

By contrast, a controlled strategy with eligibility filtering and a risk threshold spends 0.1 s more verification time per query than the loose strategy, adding 10 s of cumulative machine service time across 100 queries. It applies memory automatically on 68 high-confidence, eligible requests and falls back to confirmation on 32 ambiguous or high-cost requests. Assuming 1 unexpected plan change among those 68 automatic applications adds 3 rework turns, total user effort drops to $32+3=35$ turns while cross-user reads stay at 0.

In this constructed example, the controlled strategy trades 10 s of additional cumulative machine service time for 11 fewer user turns and eliminates the 4 cross-user reads, whereas a fast strategy that repeatedly surfaces obsolete preferences increases rework. Choose measures to fit the purpose and keep personalization accuracy separate from privacy errors rather than trading 4 cross-user exposures against seconds of latency.

## 15.6 Summary and memory governance card

### 15.6.1 Lifecycle and interfaces

Episodes retain experiences, semantic records retain sourced generalizations, procedures retain conditional methods, and profiles organize attributes for a purpose. Each type needs a principal, provenance, a revision, and an exit condition. Writes identify candidates, recall filters before ranking, corrections reach dependencies, and deletion is verified layer by layer. These contracts extend the within-task state management of Chapter 14 across sessions while drawing clean boundaries toward Chapter 16 and Chapter 17: personal memory cannot override versioned organizational policy documents, and procedural experience distilled from traces must pass external validation and regression checks before cross-task reuse.

A temporary departure change affects this trip alone. If the user later deletes the persistent preference, clearing the session still leaves a record that an old backup can restore. Applying deletion markers before reopening reads prevents routine disaster recovery from reviving the withdrawn preference. Likewise, concurrent corrections across devices rely on conditional revision updates and cache-generation invalidation to block stale overwrites rather than trusting client clocks.

Engineering documentation and reviews should separate mechanism explanations from governance-card entries. Three-layer scope filtering, revision-checked writes, cache-generation invalidation, and restore-time tombstone filtering are the runtime mechanisms that enforce isolation and revocation. The memory governance card is a record for operational oversight and auditing that documents ownership, declared scope, acceptance basis, and layer-by-layer verification evidence for reviewers; filling out the card does not substitute for access control in code.

**Example governance record.** In session six (`u1:s6`), user one confirms early morning as the default departure time. Revision 2 of `u1:base` applies only to that user in the current tenant. A single session may override the default. Deletion stops online recall immediately. Backups follow the retention schedule. Verification links the deletion request to outcomes at each layer and to queries after restoration.

### 15.6.2 Key terms

Table 15.5 summarizes terms used in memory governance.

<a id="tab-15-5"></a>

**Table 15.5** Key terms and definitions

| Term | Definition |
| --- | --- |
| Episodic memory | Experience with specific context |
| Semantic memory | Generalization with scope and provenance |
| Procedural memory | Method with preconditions and acceptance criteria |
| Profile | Purpose-specific view of a principal's attributes |
| Scope | Principals, tasks, or sessions a record may affect |
| Tombstone | Minimal record preventing recall and restore from reactivating the target |

Keeping the six concepts in Table 15.5 distinct avoids recurring design and review confusions. Episodic and semantic memory differ in whether cross-context generalization has been established: rescheduling once for a meeting is an episodic fact, whereas a confirmed standing departure preference belongs in semantic memory. Semantic and procedural memory differ in describing a preference or fact versus an execution method with preconditions and acceptance criteria; changes to procedural memory directly alter action sequences and require tighter versioning and rollback controls.

A profile is a controlled, purpose-specific view assembled from upstream primary records rather than an independent source of truth, so every field must trace back to a primary ID and revision. Scope defines eligibility inside nested tenant, principal, and session boundaries as a hard pre-filter that similarity cannot override, distinct from ranking weights. A tombstone is the minimal, durable revocation marker that blocks both live residue and cold-snapshot resurrection; it stores only stable identity and revocation state without duplicating deleted payloads, and it does not by itself satisfy physical backup destruction duties.

### 15.6.3 Infer source risk from aggregate counts

In Table 15.4, the unfiltered strategy returns 20 correct values in 30 queries and uses another user's record 16 times. From these two marginal counts and total queries $N=30$, set-intersection bounds immediately constrain how many unauthorized reads sit inside correct answers. Let $C$ be the set of value-correct queries ($|C|=20$) and $X$ be the set of cross-user queries ($|X|=16$). Because their union cannot exceed $N$, the overlap $|C\cap X|$ satisfies

$$
\max(0, |C|+|X|-N) \le |C\cap X| \le \min(|C|, |X|).
\tag{15.3}
$$

Substituting Table 15.4's counts gives $\max(0, 20+16-30)=6 \le |C\cap X| \le \min(20, 16)=16$. Even if all 10 incorrect values used someone else's record, at least 6 correct values still cross the identity boundary, and the overlap is at most 16. Matching each query to the selected record in Section 15.5.1 places the observed intersection inside `[6,16]` at 8, or 40% of the 20 correct results.

This bound directly changes audit sampling and regression acceptance. Auditing only user complaints or the 10 incorrect answers will miss the silent cross-user reads guaranteed by Equation (15.3) to sit among correct answers. Audit samples must include value-correct queries and verify tenant, owner, applicable session, and revision on every hit.

For deleted preferences, recovery tests must verify both whether the target can reappear after cache and cold-snapshot recovery and whether other users' legitimate records remain available. The first check tests whether revocation persists across recovery, while the second confirms that deletion scope stayed confined to the intended principal.

## References

<a id="fn:ga"></a>
<a id="ref-15-1"></a>

[1] Park J S, O'Brien J C, Cai C J, et al. (2023) *Generative Agents: Interactive Simulacra of Human Behavior*. Preprint first posted in 2023. Version consulted: v2 (2023-08-06). [arXiv:2304.03442v2](https://arxiv.org/abs/2304.03442v2).

<a id="fn:memgpt"></a>
<a id="ref-15-2"></a>

[2] Packer C, Wooders S, Lin K, et al. (2023) *MemGPT: Towards LLMs as Operating Systems*. Preprint first posted in 2023. Version consulted: v2 (2024-02-12). [arXiv:2310.08560v2](https://arxiv.org/abs/2310.08560v2).

<a id="fn:bank"></a>
<a id="ref-15-3"></a>

[3] Zhong W, Guo L, Gao Q, et al. (2023) *MemoryBank: Enhancing Large Language Models with Long-Term Memory*. Preprint first posted in 2023. Version consulted: v3 (2023-05-21). [arXiv:2305.10250v3](https://arxiv.org/abs/2305.10250v3).

<a id="fn:locomo"></a>
<a id="ref-15-4"></a>

[4] Maharana A, Lee D-H, Tulyakov S, et al. (2024) *Evaluating Very Long-Term Conversational Memory of LLM Agents*. Preprint first posted in 2024. Version consulted: v1 (2024-02-27). [arXiv:2402.17753v1](https://arxiv.org/abs/2402.17753v1).

<a id="fn:longmem"></a>
<a id="ref-15-5"></a>

[5] Wu D, Wang H, Yu W, et al. (2024) *LongMemEval: Benchmarking Chat Assistants on Long-Term Interactive Memory*. Preprint first posted in 2024. Version consulted: v2 (2025-03-04). [arXiv:2410.10813v2](https://arxiv.org/abs/2410.10813v2).

<a id="fn:coala"></a>
<a id="ref-15-6"></a>

[6] Sumers T R, Yao S, Narasimhan K, et al. (2023) *Cognitive Architectures for Language Agents*. Preprint first posted in 2023. Version consulted: v3 (2024-03-15). [arXiv:2309.02427v3](https://arxiv.org/abs/2309.02427v3).

<a id="fn:owasp"></a>
<a id="ref-15-7"></a>

[7] OWASP (n.d.) *LLM01:2025 Prompt Injection*. Accessed 9 November 2026. [Official entry](https://genai.owasp.org/llmrisk/llm01-prompt-injection/).
