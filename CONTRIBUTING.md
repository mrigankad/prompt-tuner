# Contributing

## Adding a check
1. Add the check to `lint()` in `scripts/check_tuning_log.py`. Each check adds one row with OK, WARN or FAIL.
2. Update the log schema in the script docstring and in `references/change-log-template.md`.
3. Make the sample pass and the bad sample fail on the new check.

## Testing the checker
```sh
python -I scripts/check_tuning_log.py scripts/examples/tuning-log.sample.json --tests scripts/examples/tests.sample.jsonl
python -I scripts/check_tuning_log.py scripts/examples/tuning-log.bad.json --tests scripts/examples/tests.sample.jsonl
```
The sample must score 100 with no FAIL. The bad sample must report FAIL lines for the empty change note, the duplicate change, the test set hash, the pass rate mismatch, the unchanged prompt, and the final version not beating the baseline.

## Changing the sample
Hashes in the sample log are the sha256 of the files in `scripts/examples/`. If you edit a prompt file or the test set, recompute the hash and update the log, or the checker will report a mismatch.

## Style
Plain words. No em or en dashes. No monospace display faces in any example. Examples use a generic intent router, not client work.
