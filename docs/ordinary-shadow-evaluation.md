# Ordinary Shadow Evaluation

`ordinary_shadow_eval.py` scores already-recorded skill selections. It does not
select or install skills, change settings, execute a workflow, or call a model.
Use it to compare ordinary preview routing under a declared label/count budget.
It is not a benchmark of code quality, latency, or model task performance.

## Freeze the contract first

Write the fixture list and the common label universe before running candidates.
Keep each brief and its accepted outputs fixed, and use stable unique case IDs.
Do not convert an older permissive `expectedAny` / `expectedAll` test into an
exact-set expectation after seeing its predictions. Keep separate development
fixtures for calibration and new, independent fixtures for acceptance.

The fixture object requires `id`, `brief`, `kind` (`single`, `multi`, or
`negative`), and `language` (`en`, `ru`, or `mixed`). Add a nonempty `stratum`
identifier where a domain breakdown matters. Each single case declares one or
more singleton `acceptable_sets`; each multi case declares complete sets of at
least two labels. Negative cases may declare an exact acceptable set (including
`[[]]` for required abstention), named `excluded` labels, or both. Exclusion-only
cases can succeed without an answer; do not confuse that with positive recall.
Unknown labels, duplicate IDs, duplicate accepted sets, and accepted sets that
contradict excluded labels reject the fixture contract.

Example `labels.json` (a demonstration universe, not actual skill names):

```json
["csv-workflow", "test-workflow", "documentation-workflow"]
```

Example `fixtures.json`:

```json
[
  {"id":"a", "brief":"Improve the local CSV importer", "language":"en",
   "kind":"single", "stratum":"data", "acceptable_sets":[["csv-workflow"]]},
  {"id":"b", "brief":"Update the importer and its regression test", "language":"en",
   "kind":"multi", "stratum":"data", "acceptable_sets":[["csv-workflow", "test-workflow"]]},
  {"id":"c", "brief":"Уточни документацию загрузки CSV, не меняй код", "language":"ru",
   "kind":"negative", "stratum":"docs", "acceptable_sets":[["documentation-workflow"]],
   "excluded":["csv-workflow"]},
  {"id":"d", "brief":"Импорт уже завершён, менять ничего не нужно", "language":"ru",
   "kind":"negative", "stratum":"data", "acceptable_sets":[[]], "excluded":["csv-workflow"]}
]
```

Record each candidate's ordered `selected` list for every case; save predictions
separately. Do not copy fixture expectations into predictions. Example
`predictions.json`:

```json
[
  {"id":"a", "selected":["csv-workflow"]},
  {"id":"b", "selected":["csv-workflow", "test-workflow"]},
  {"id":"c", "selected":["documentation-workflow"]},
  {"id":"d", "selected":[]}
]
```

```sh
python scripts/ordinary_shadow_eval.py --fixtures fixtures.json --labels labels.json --predictions predictions.json --max-selected 4
```

Use the output JSON for comparison and record the full per-case results. Input
byte SHA-256 digests are recorded; stdout is ASCII-escaped JSON so decoded
Unicode IDs and strata survive non-Unicode redirected consoles such as CP1252.
A nonzero status `1` means at least one case did not pass the strict sample
contract; syntax, schema or unpairable ID errors exit `2` without a report.
Missing, malformed, duplicate-label, unknown-label and over-limit predictions
are scored as invalid in the original denominator, not dropped or counted as
abstentions. Duplicate or unexpected prediction IDs invalidate the pairing.
Labels from a wider legacy catalog may be in the common label universe, but
selecting them cannot satisfy an exact-set case unless they were explicitly
accepted in its frozen contract. The count cap is **only number of labels**,
not the entrypoint text budget.

## Read metrics separately

- Single top-1 recall: expected label appears first, even if extra labels follow.
  The full denominator includes abstentions and invalid predictions.
- Positive complete recall: an acceptable set is contained within the output;
  extra labels are not penalized here. Multi-intent complete recall requires an
  entire acceptable set, not just one member.
- Positive/single/multi exact set: selected labels equal an acceptable set,
  irrespective of order. An extra unrelated label fails exactness.
- Conditional exact set among answered positives and answer/abstention rates
  describe selective performance; report them together, never as full recall.
- Named exclusion checks count valid outputs avoiding named labels. Empty and
  nonempty successful exclusions are counted separately; an empty output can
  pass an exclusion-only test but fails a nonempty expected set.
- Strict sample acceptance: valid output, exact set where declared, and all
  declared exclusions. This combined diagnostic can include exclusion-only
  passes by abstention. It is not a substitute for recall, negative-control
  and multi-intent rows. Reports include language, kind and defined stratum
  breakdowns. Rates with no applicable observations are `null`.

A small curated set proves only those frozen cases. A 90%, 95% or 99% observed
score is not evidence that the underlying population probability meets that
target; paraphrase pairs can be dependent. Even with **all** successes and a
representative independent Bernoulli sample, one-sided 95% exact binomial lower
bounds of 90%, 95% and 99% need at least 29, 59 and 299 trials respectively.
The report gives those planning figures, not a population-confidence estimate
for this corpus. Separate development/calibration from genuinely new frozen
fixtures, keep expected labels unchanged, and report exact, recall, mixed,
negative and coverage strata alongside sample sizes before promotion.
