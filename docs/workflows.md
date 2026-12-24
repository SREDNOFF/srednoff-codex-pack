# Workflows

## Normal Project Workflow

1. Run startup status.
2. Inspect the repository before editing.
3. Run mode/domain routers for substantial work.
4. Run the quality/cost selector and read only selected skills.
5. Implement the smallest production-ready change.
6. Validate with targeted tests and relevant gates.
7. Report changed files, commands, risks, and next steps.

## First-task walkthrough

Use a disposable project initialized with the [installation guide](../INSTALL.md). Leave optional hooks off for this first exercise. From the package checkout, with `$Project` set to that project's path in PowerShell, preview the selected workflow:

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "Fix a Python text-normalization regression with a failing unit test" --budget lean --max-skills 4
```

This writes `.agent/skill-profile.json` under the project; it is a preview of the selection, not a filesystem dry run. `--install` additionally writes selected managed entries under `.agents/skills`. The selection is heuristic, and the maximum is a ceiling, not a required count. Read the profile and review the selection before deciding whether to install it. If suggestions do not fit the task, refine the brief and review again.

`--check` compares an existing preview report against a fresh computation with the same inputs; it is not a deployment audit and cannot be combined with `--install`. Profiles are recomputed on each invocation; `selector_sha256` and `kernel_sha256` identify the input text snapshots, not end-to-end behavior, correctness, or runtime trust. Kernel capability-mapping evaluations are distinct from tests of the selected profile entrypoints. Start a fresh Codex session in the project when native skill discovery needs refreshing. Do not copy private task artifacts into a public commit.

Give Codex the following task in the disposable project:

```text
Create a tiny Python exercise with labels.py and test_labels.py. The initial
normalize_label(value: str) returns value.strip().lower(). The intended rule
is to remove only leading and trailing whitespace, preserving case and
internal whitespace. Write focused unittest cases for those invariants and
an empty string. Show the failing regression before changing the implementation,
make the smallest fix, then rerun the tests. Report the exact commands, test
results, changed files, and any unverified behavior. Do not commit or publish.
```

Expected evidence: a failing assertion for a mixed-case label before the fix, passing targeted tests afterwards, and a diff containing only the exercise changes. These expectations are not proof that your run succeeded: verify the actual command output. If testing cannot run, report the reason instead of claiming a pass. Review the final diff with `git diff` (for tracked files) and `git status --short` (for new files). Nothing here permits a push, release, or external access.

## Local webhook receiver exercise

In the same disposable project, preview a profile for an ordinary receiver with duplicate-delivery handling and schema validation. From the package checkout in PowerShell:

```powershell
python scripts/skill_catalog.py profile --project "$Project" --brief "Implement a local webhook receiver with delivery retries, idempotency, and schema validation; no real secrets or external network" --budget lean --max-skills 4
```

Use the reviewed selection to test an in-process handler; do not start a live endpoint or use real payloads, signing keys or external services. Define a synthetic event ID, entity ID and integer version. The exercise's state contract is that a higher version wins for the same entity. In a disposable local data store, test malformed input, a valid event, replay of the same event, and delivery of an older version after a newer one. Verify that invalid input produces no durable effect, the duplicate produces one logical durable effect in total, and stale delivery does not overwrite newer state. Include a local retry after a simulated failure between persistence and acknowledgement.

Report which tests actually ran and their results. Local fixtures test the specified idempotency and ordering contract only; they do not prove an external provider's delivery guarantees, authentication, deployment readiness or exactly-once behavior.

Repeat the same exercises with each available model when comparing pack behavior.
Keep the project fixture, brief, selected profile and acceptance tests identical.
The selector budget bounds the suggested entrypoints; it does not switch a model
or set its reasoning effort. Report actual model availability, test results and
skips separately. A successful smoke test does not establish a model-quality
advantage over an untested alternative.

## Srednoff OS Maintenance Workflow

```powershell
& ".\scripts\srednoff-os-doctor.ps1" -ProjectPath . -RunEvals
```

Maintenance changes must update release evidence when they affect public behavior:

- `README.md`;
- `QUALITY.md`;
- `CHANGELOG.md`;
- `.agent/SREDNOFF_OS_VNEXT_CHECKPOINTS.md`;
- matching checkpoint notes under `.agent/`.

## Checkpoint Workflow

1. Pick one checkpoint.
2. Keep scope narrow.
3. Add or update deterministic validation.
4. Run local validation.
5. Test installation in a disposable root before touching active settings.
6. Install or sync active roots only within the requested scope.
7. Commit locally when requested. Push or open a PR only when explicitly authorized.
8. If an authorized remote action triggered CI, wait and record the result.
9. Report local evidence separately when hosted CI has not run.

## TURBO Mode

`TURBO` is active only when the user literally writes `TURBO`.

In TURBO, Srednoff OS may use more expensive validation, top-source benchmarking, multi-pass review, and broader selected skills. It still does not allow destructive, paid, production, account-changing, secret-sensitive, or irreversible actions without explicit confirmation.

## External Source Intake

Use this flow for donor repos, UI kits, 3D assets, skills, agents, MCP servers, CLIs, and prompt archives:

```mermaid
flowchart LR
    A["Source candidate"] --> B["Provenance"]
    B --> C["License"]
    C --> D["Risk class"]
    D --> E["Copy policy"]
    E --> F["Disabled metadata"]
    F --> G["Validator"]
    G --> H["Human review before enablement"]
```

