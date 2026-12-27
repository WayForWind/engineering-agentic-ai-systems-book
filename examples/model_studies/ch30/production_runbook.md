# Production drill runbook

This is a sandbox drill. Capture the active release and tenant scope. On quality failure, inspect evidence provenance and knowledge version; on latency failure, inspect queue time and dependency spans; on cost failure, inspect retries, escalation and billing snapshot.

Contain new traffic, pin in-flight versions, identify the complete rollback manifest, reconcile cache/index versions, then verify new and resumed tasks. Preserve unknown side effects for state queries. Record actual versions, failed recovery assertions and the next owner. Do not replay expired approvals.

## Release and recovery evidence

The [synthetic release manifest](release_manifest.json) pins `data_schema` separately from tool and policy versions. Match `approved_by` and `approved_at` against the approval record identified by `approval_ref`. The change ID alone does not identify the approver.

The [archived simulation](../studies/cpu_2026-12-02/summary.json) uses only five version fields and query-ID cache keys. Restoring K11 while keeping K12 answers gives 0/60 correct. Clearing the cache gives 60/60 preset answers. The in-flight task `old-inflight` is separate from the cache entry `Q7`. Its check records only whether the knowledge version is K11. In an operational drill, check that prior evidence was invalidated and that fresh evidence and the resumed task both pass validation.
