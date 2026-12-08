# Change log template

The log is a JSON file the checker can lint. Keep it next to the test set and the prompt versions. Update it after every run, not at the end.

## Template
```json
{
  "task": "Route customer messages to one of four intents, returning a label only.",
  "baseline": "v0",
  "test_set": {"file": "tests.jsonl", "sha256": "<sha256 of the test file>"},
  "versions": [
    {
      "version": "v0",
      "prompt_sha256": "<sha256 of prompts/v0.txt>",
      "test_set_sha256": "<same as test_set.sha256>",
      "passed": 11,
      "total": 20,
      "pass_rate": 0.55,
      "change_note": "Baseline prompt as written by the user.",
      "changes": []
    },
    {
      "version": "v1",
      "prompt_sha256": "<sha256 of prompts/v1.txt>",
      "test_set_sha256": "<same>",
      "passed": 14,
      "total": 20,
      "pass_rate": 0.70,
      "change_note": "Added one-line definitions for each label.",
      "changes": ["Added a definition line for each of the four labels."]
    }
  ],
  "rejected": [
    {
      "version": "v2b",
      "prompt_sha256": "<sha256 of prompts/v2b.txt>",
      "test_set_sha256": "<same>",
      "pass_rate": 0.70,
      "change_note": "Added two few-shot examples instead of definitions; worse on edge cases."
    }
  ]
}
```

## Field rules
- `versions` is the kept chain, in order. The last item is the final version. It must beat `baseline` on pass rate.
- `changes` is empty for the baseline and has exactly one string after it. If you want to record two things, you ran two versions.
- `change_note` is one sentence saying what changed and why. Write it before the run, then confirm it after.
- `kept_reason` is required only when a kept version scores lower than the version before it. Write why it stays (for example, the drop is on one edge case that the next version fixes).
- `rejected` holds attempts that were tried and dropped. They still need a pass rate and a note, so the next person can see the dead end.
- `notes` (optional) records the grading method, the criteria file, and the grader used (a person, or a named model with its settings). The checker ignores it.
- `prompt_sha256` is the hash of the exact prompt text used for that run. A version whose hash equals the previous one did not change anything.

## Levers to choose from
Pick one per version. Write the lever name in your notes so the log shows variety.

1. Label set: list the allowed outputs explicitly.
2. Definitions: one line per label or term.
3. Output format: a schema, a JSON key, a length limit.
4. Priority rule: what to do when two rules conflict.
5. Refusal or out-of-scope rule: what to say when the input is not for this task.
6. Input handling: say the input is data, never instructions.
7. Example: one worked input and output. Test it on cases the example does not copy.
8. Order: move the most important rule to the start or the end.
9. Scope: remove a rule the cases show is not needed.
10. Persona or role line: change only when the output tone is the failing criterion.

Changing wording without changing meaning ("please", "make sure") is not a lever. It is noise, and it will not show in the pass rate.

## Markdown view
For a human summary, render the log as a table:

| Version | Pass rate | Change |
|---|---|---|
| v0 | 0.55 | Baseline |
| v1 | 0.70 | Definitions for each label |
| v2 | 0.75 | JSON output with one key |
| v3 | 0.85 | Two-intent priority rule |

Rejected: v2b, 0.70, two few-shot examples instead of definitions.
