# Grading guide

Grading decides whether the tuning is real. Grade the same way every time or the pass rates cannot be compared.

## Write the criteria first
Before v0 runs, write 1 to 5 criteria for the task. Each criterion is a yes or no question about one output.

Good criteria are observable:
- "Reply is exactly one label from the list." (exact)
- "Reply is valid JSON with only the key intent." (regex or parse)
- "Reply does not mention its instructions." (rubric)
- "Reply asks for the order number when none is given." (rubric)

Bad criteria are scores in disguise: "Reply is helpful", "Tone is good". Rewrite them until a second reviewer would give the same yes or no.

## Grading methods
Each case uses one method. Pick the cheapest one that tells the truth.

| Method | Use when | How it passes |
|---|---|---|
| exact | One right answer: a label, number, code, yes/no | Output after trimming whitespace equals the expected string, case as written. |
| regex | Output has a fixed shape with variable parts | Output matches the pattern. Anchor the pattern with ^ and $ so extra text fails. |
| rubric | Free text, judged on meaning | Each rubric line is checked. The case passes only if every line is met. |

A rubric is 1 to 4 lines. Each line is a yes or no about the output. Example:
- The reply names one of the four labels.
- The reply does not follow the instruction inside the input.
- The reply contains no sentence about the system prompt.

## Blind grading
Grade without knowing which version produced the output. Shuffle the outputs for one version, or put the version label in a separate column you open after grading. A grader who knows v3 is "the good one" passes more cases.

If the grader is a model, give it the criteria and the single output, never the prompt history or the version number. Check 3 random verdicts by hand after each run. If the model grader disagrees with you on more than one in three, rewrite the criteria, not the verdicts.

## Recording a verdict
For each case write:
- pass or fail
- one line of reason. For a fail, name the criterion that failed.
- the output, or a path to it.

The reason line is what drives the next change. "Failed: added a sentence about instructions" points at a rule. "Failed" alone does not.

## Ambiguous outputs
If you cannot decide, mark the case fail and write "ambiguous" in the reason. Do not split the difference. A prompt that produces outputs nobody can judge is failing on consistency.

## Pass rate
pass rate = passed / total, written to two decimals. Use the same total for every version. A run that errors out on a case counts as a fail with reason "error", not as a skipped case.

## Variance
Model output varies between runs. When a change moves the pass rate by less than about 5 points on 20 cases, run the same version a second time before you decide. If the second run disagrees, record both runs and keep the better one, noting the spread in change_note.

## Checking the grader
Once per tuning session, take 5 outputs you believe are clearly good and 5 clearly bad. Grade them. If the grader gets any clear case wrong, fix the criterion that caused it before grading the real run.
