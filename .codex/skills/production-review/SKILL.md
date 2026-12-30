---
name: production-review
description: Use this skill before merging, deploying, or shipping changes. It reviews code for bugs, security, auth, data loss, migrations, observability, performance, and rollback risks.
---

# Production Review Skill

Review the project as if it is going live today.

## Check

1. Build/test/lint status.
2. Runtime errors.
3. Auth boundaries.
4. Database migrations.
5. RLS/security policies.
6. Secrets handling.
7. Logs and monitoring.
8. API failure modes.
9. Rate limits.
10. Rollback plan.
11. User-facing regressions.
12. Dependency/security risks.

## Blast radius and rollback

From the actual diff, enumerate entrypoints, callers, schemas, jobs, persistence and deployment consumers. Inspect public imports plus indirect adapters, including environment/config inheritance, background processing and old clients. Record each affected boundary, likely failure mode and its smallest check. Separate observed dependencies from suspected ones.

For a patch confined to an explicit file list, use `python scripts/engineering_evidence.py --project PATH scope --allow relative/path` from the OS package. Scope proves only Git path containment, not that runtime impact is confined to those files. Check backward compatibility at deploy overlap and identify irreversible side effects before recommending rollback.

## Operational recovery evidence (only when material)

If a release changes persistent data, durable jobs, recovery procedures, or an external dependency's failure behavior, bind the ship decision to the exact tested revision and environment. Record any agreed outage and recovery objectives; do not invent targets. Distinguish backup existence from a successful isolated restore, and review whether older consumers can run against the recovered state. For one relevant dependency failure, identify the visible user outcome, bounded retry/fallback, diagnostic signal, and operator response. Mark unavailable recovery evidence explicitly; review alone does not authorize deployment or live fault experiments.

Synthetic acceptance: a new document-renderer job format has a successful backup report but no restore record; a rendering-provider outage has no verified retry outcome. Recovery is unverified, not proven; require a disposable rehearsal or document the blocking evidence gap. Omit this gate for a documentation-only typo with no deployment impact.

## Severity

Use:

- P0 — data loss, security breach, production outage.
- P1 — serious bug, broken core flow, auth problem.
- P2 — important but not release-blocking.
- P3 — cleanup/nit.

## Output

```md
## Production Review

P0:
- 

P1:
- 

P2:
- 

P3:
- 

Ship decision:
- SHIP / DO NOT SHIP / SHIP WITH RISKS

Required fixes:
-
```
