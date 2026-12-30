---
name: ai-evals-regression-suite
description: "Use this skill for LLM evals, golden datasets, structured outputs, drift detection, regression gates."
---

# AI Evals Regression Suite

## Task Decisions

1. Freeze a held-out corpus, baseline/model settings and deterministic artifact assertions before editing prompts.
2. Separate routing accuracy, task correctness, refusal/approval behavior, latency and token usage; keep grader failures distinct from task failures.

Use this skill for AI Engineering tasks focused on LLM evals, golden datasets, structured outputs, drift detection, regression gates.

## Evidence gate

Freeze case IDs, model/settings, allowed tools, rubric and thresholds before seeing candidate results. For nondeterministic cases, compare paired repeated runs; keep missing/invalid runs in the report. Require zero critical regressions regardless of aggregate score. Calibrate subjective graders against human-scored examples, blind and swap candidate order for paired judgments, and report disagreement or an inconclusive result rather than a false win.

Offline acceptance fixture: three paired cases, aggregate improves but one mandatory case fails; the gate must return NO-GO. A missing grader yields INCONCLUSIVE. See [evaluation best practices](https://developers.openai.com/api/docs/guides/evaluation-best-practices).

## Case accounting

Record one outcome per frozen case ID, variant and repetition, including correct, incorrect, refusal, timeout and missing. Predefine both answer and appropriate-refusal criteria. Report task accuracy across all eligible cases and answer coverage separately; do not make a difficult case disappear because it never returned. Distinguish appropriate refusal from false rejection and unsafe acceptance under the predeclared rubric. Publish failed/missing case IDs, paired changes and the actual timing and token sample size when measured. Separate runner failures from model outcomes only under predeclared invalid-run rules; do not convert either into a pass.

## Guardrails

- Do not judge AI quality only from a single hand-picked example.
- Do not perform destructive, paid, production, publishing, account-changing, or externally visible actions without explicit user confirmation.
- Do not expose secrets, private keys, tokens, cookies, private analytics, personal data, or confidential business data.
- If validation is impossible, state why and provide a concrete manual verification path.
