# Validation

Validation is the release evidence layer for Srednoff OS.

## Local Gate

Use the tested Python 3.12 environment. The test-only dependency is PyYAML 6.0.3 (see QUALITY.md and the CI workflow). Run both `python -m unittest discover -s tests -v` and `python -m unittest discover -s benchmarks -p "test_*.py" -v` separately. Report passed, failed and skipped counts for each suite. An optional engineering-example run (`python scripts/validate_engineering_examples.py`) reports BLOCKED for missing toolchains; overall PARTIAL can exit zero. The Python TaskGroup check (`python`, one test, Python 3.11+) and `python-queue-shutdown` check (two tests, Python 3.13+) are separate; a supported check requires the exact test count and no skipped or expected-failure results. Do not equate this with comprehensive language coverage. Local results are distinct from CI at the matching commit.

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
python -m unittest discover -s benchmarks -p "test_*.py" -v
```

Run the reviewed scripts from the package checkout in an approved PowerShell environment. If policy prevents execution, report the check as unavailable and follow your administrator's approved procedure; do not override the restriction. Synthetic hook fixtures test the package's own handler contract, not installed-host event compatibility or runtime hook trust.

## CI Gate

GitHub Actions runs on Windows and Ubuntu:

| Runner | Checks |
|---|---|
| Windows | Benchmark harness regressions, PowerShell parse, PSScriptAnalyzer errors, kernel/source/donor/docs validation, evals, fast skill validation |
| Ubuntu | Benchmark harness regressions, Bash syntax, ShellCheck, kernel/source/donor/docs validation, portable evals |

## Local Selector Timing

Measure selector implementation changes separately from model benchmarks. Compare revisions on the same host and Python version with the same public catalog, skill metadata, synthetic project fixture, brief set, budget, selection limit and scan mode. For cold-process timing, launch each sample in a new interpreter; this does not imply a cold operating-system cache. For warm timing, load each revision once and run the same briefs in process after an untimed warm-up. Alternate revisions, record the number of samples and selector calls, and report median and range for each mode separately. If instrumenting internal functions, report call counts separately from uninstrumented timing.

Compare selected capability IDs and mapped skill names on the same inputs before interpreting timing. Record revisions, command or harness, fixture and environment, observed errors or skips, and any changed selection. Do not prescribe a timing threshold from a single host or infer model latency, token usage, quality or monetary gains from selector timings. No model invocation, external endpoint or installed hook is necessary for this local measurement.

## Coding-Agent Benchmark

The benchmark under `benchmarks/` is separate from deterministic release
validation. It compares a clean Codex control with a compact Srednoff OS policy
arm using isolated Codex homes, fresh sessions, hidden oracles, JSONL traces,
and explicit invalid-run rules.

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
