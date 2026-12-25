# Validation

Validation is the release evidence layer for Srednoff OS.

## Local Gate

Use the tested Python 3.12 environment. The test-only dependency is PyYAML 6.0.3 (see QUALITY.md and the CI workflow). Run the application and benchmark-harness test suites separately (these commands work in Bash and PowerShell):

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s benchmarks -p "test_*.py" -v
```

Report passed, failed and skipped counts for each suite. An optional engineering-example run (`python scripts/validate_engineering_examples.py`) reports BLOCKED for missing toolchains; overall PARTIAL can exit zero. The Python TaskGroup check (`python`, one test, Python 3.11+) and `python-queue-shutdown` check (two tests, Python 3.13+) are separate; a supported check requires the exact test count and no skipped or expected-failure results. The Go checks use structured `go test -json -count=1` evidence: the named lifecycle test, or the named CRLF fuzz entrypoint and its five seed subtests, must each run and complete (one and six named results respectively); the package must also report success. Missing, duplicate or inconsistent events fail, while a fully reported skip remains BLOCKED. This is a fixed seed check, not an active fuzzing campaign. The Rust example requires its named ownership test and a consistent one-test libtest summary; an ignored test is BLOCKED. The C++ ownership fixture uses unconditional runtime checks even with `NDEBUG` and requires its completion marker. Do not equate this with comprehensive language coverage. Local results are distinct from CI at the matching commit.

The following is the extended PowerShell validation on Windows. The portable Ubuntu CI subset is listed in the [CI gate](#ci-gate); do not infer Windows-specific checks passed from a Linux-only run.

```powershell
& ".\scripts\test-srednoff-os-selector.ps1"
& ".\scripts\test-srednoff-os-v211.ps1"
& ".\scripts\test-srednoff-os-v212.ps1"
& ".\scripts\test-srednoff-os-security-fixtures.ps1"
& ".\scripts\test-srednoff-os-profiles.ps1"
& ".\scripts\test-srednoff-os-quality-modes.ps1"
& ".\scripts\test-srednoff-os-policies.ps1"
& ".\scripts\test-srednoff-os-bundles.ps1"
& ".\scripts\test-srednoff-os-agents.ps1"
& ".\scripts\test-srednoff-os-ru-cli.ps1"
& ".\scripts\test-srednoff-os-neuraldeep-registry.ps1"
& ".\scripts\test-srednoff-os-neuraldeep-importer.ps1"
& ".\scripts\validate-quality-cost-kernel.ps1"
& ".\scripts\validate-source-registry.ps1"
& ".\scripts\validate-donor-research.ps1"
& ".\scripts\validate-docs.ps1"
& ".\scripts\quick-validate-all-skills.ps1" -Mode fast
& ".\scripts\srednoff-os-doctor.ps1" -ProjectPath . -RunEvals
```

Run the reviewed scripts from the package checkout in an approved PowerShell environment. If policy prevents execution, report the check as unavailable and follow your administrator's approved procedure; do not override the restriction. Synthetic hook fixtures test the package's own handler contract, not installed-host event compatibility or runtime hook trust.

## CI Gate

GitHub Actions runs on Windows and Ubuntu. Consult the [workflow](../.github/workflows/ci.yml) at the candidate revision for the exact commands and runner images.

| Scope | Checks |
|---|---|
| Both runners | Application and benchmark-harness unittest suites; skill index, quality report and maintenance inventory freshness; engineering memory and upstream lock validation; optional engineering examples; kernel/source/donor/docs validation |
| Windows | PowerShell parsing and PSScriptAnalyzer errors; selector, v2.1.1/v2.1.2, security, profiles, quality modes, policies, bundles, agents, RU CLI and NeuralDeep registry/importer evals; fast skill validation |
| Ubuntu | Bash syntax and ShellCheck; portable selector, v2.1.2, security, profiles, quality modes, policies, bundles, agents, RU CLI and NeuralDeep registry/importer evals |

A successful optional engineering-example step may still report `PARTIAL` or `BLOCKED` individual checks, and either unittest suite can legitimately skip checks for missing tooling or platform prerequisites. Check logs before claiming that a specific example or runtime passed. None of these steps invokes a coding model benchmark.

## Machine-readable Catalog Evidence

With no `--output`, `python scripts/skill_catalog.py index`, `audit` (including
`--summary`), and the `skill_maintenance.py` actions emit one JSON document on
stdout when they compute a result. Redirect that stream or parse it directly.
JSON stdout uses ASCII escapes so Unicode data round-trips through legacy
console code pages; file artifacts remain UTF-8. Operational failures may print
a diagnostic instead of JSON. A structural audit with findings classified
as errors still emits its JSON report and exits nonzero; an empty catalog is
not a clean audit. Discovery of an explicitly missing or non-directory root reports an error and exits nonzero while preserving results from valid roots. A valid empty directory remains a successful zero-candidate scan. Nonzero exit status must not be discarded by automation.

For freshness checks, pass `--check --output <existing-artifact>` to catalog
index/audit and maintenance commands; this does not rewrite the artifact.
The profile command retains its default `.agent/skill-profile.json` output,
and file-output/check modes still report a human-readable success line.

## Local Selector Timing

Measure selector implementation changes separately from model benchmarks. Compare revisions on the same host and Python version with the same public catalog, skill metadata, synthetic project fixture, brief set, budget, selection limit and scan mode. For cold-process timing, launch each sample in a new interpreter; this does not imply a cold operating-system cache. For warm timing, load each revision once and run the same briefs in process after an untimed warm-up. Alternate revisions, record the number of samples and selector calls, and report median and range for each mode separately. If instrumenting internal functions, report call counts separately from uninstrumented timing.

Compare selected capability IDs and mapped skill names on the same inputs before interpreting timing. Record revisions, command or harness, fixture and environment, observed errors or skips, and any changed selection. Do not prescribe a timing threshold from a single host or infer model latency, token usage, quality or monetary gains from selector timings. No model invocation, external endpoint or installed hook is necessary for this local measurement.

## Actual Profile Holdout

`selector_eval.py` normally scores kernel selections and mapped skill labels. Fixture JSON rejects duplicate object keys and nonstandard JSON constants before evaluation; UTF-8 BOM remains supported. For a separate, stricter view of the **final bounded preview profile**, run the frozen synthetic ordinary-programming fixture set:

```sh
python scripts/selector_eval.py --fixtures evals/ordinary-profile-holdout.json --actual-profile --project-scan off --max 4 --max-entrypoint-chars 8000
```

Kernel evaluation uses the same scan bounds as the kernel selector: `auto` 260 files, `full` 700, `off` no project signals. Actual-profile evaluation is separate and always uses a fresh empty project, not the kernel scan settings.

This mode evaluates direct ordinary preview selection only (not GOD MODE, EKT or `--route` workflows), accepts distributed skill names only and gives each case a fresh empty temporary project. It does not install skills or call any model. The JSON reports selected names, explicit missing/excluded conditions, and entrypoint body characters; a nonzero exit indicates failed fixture assertions. The legacy fixture contract is membership-based: `expectedAny` must intersect selected names when nonempty, `expectedAll` must be a subset, and `excludedSkills` must not intersect. Extra unspecified skills are allowed; order is not scored. A pass is target-presence/coverage, not exact-set accuracy or precision. The set was frozen before baseline measurement and is a diagnostic, not a release threshold. At `6c3295ad` the primary profile was present in 1/18 cases (balanced, max 4, 8000 characters); the next targeted fixes also reached 1/18. Some alternatives were broadly relevant, but natural phrasing still exposes gaps in specific workflow selection. A subsequent independent concept-group matcher reached 5/18 on the same set. A second frozen set (`evals/ordinary-profile-holdout-2.json`, same arguments) had 4/16 positive and 4/4 exclusion assertions before that change, then 5/16 positive and 4/4 exclusions after it. Exclusions test only named unwanted skills; they do not prove that every remaining choice is relevant. No previously passing case regressed on these sets. Documentation-only and unrelated test-report regressions discovered by separate review received dedicated controls. A third independently frozen set (`evals/ordinary-profile-holdout-3.json`) exposes remaining multi-intent and exclusion gaps: 6/15 positive, 2/5 negative, including 0/2 multi-intent requiring both skills. An exploratory metadata-only candidate produced no new passing examples, so it was not promoted. In this historical run across all three sets, target-presence assertions pass in 16/49 positive cases and named exclusion controls in 6/9 cases. These are finite synthetic samples, not production accuracy estimates. Keep the fixtures stable for comparisons, report positive and negative strata separately, and create new blinded samples before claiming generalized improvement. For exact-set acceptance, freeze complete accepted label sets independently and use the [ordinary shadow evaluator](ordinary-shadow-evaluation.md#read-metrics-separately) on recorded predictions; never reinterpret an older membership fixture as exact-set gold after observing its output.

## Coding-Agent Benchmark

The benchmark under `benchmarks/` is separate from deterministic release
validation. The current runner is a static-prompt coding-agent pilot, not an
installed-pack A/B. It uses separate Codex homes and fresh sessions, keeps
oracle expectations in the parent and grades candidate code in a local
container, but does not prove that the agent itself cannot access the oracle
or peer workspace. Follow the [real-OS comparison protocol](../benchmarks/README.md#real-os-comparison-procedure-not-executed)
before claiming a blinded comparison or model-quality improvement.

Benchmark evidence must record model, Codex CLI version, OS, sandbox mode,
replicate count, tasks, timeout behavior, and missing telemetry. A one-task
local pilot is not release proof and must not be generalized to all projects.

## Evidence Files

| File | Evidence |
|---|---|
| `QUALITY.md` | Historical release evidence and known residual risks |
| `CHANGELOG.md` | Public changes grouped by date |
| `.agent/SREDNOFF_OS_VNEXT_CHECKPOINTS.md` | Checkpoint status |
| `.agent/SREDNOFF_OS_CHECKPOINT_*.md` | Checkpoint-specific research and implementation notes |
| `.github/workflows/ci.yml` | Cross-platform validation path |
| `benchmarks/README.md` | Reproducible coding-agent benchmark protocol |
| `benchmarks/results/` | Sanitized local summaries; raw traces remain outside the repository |
