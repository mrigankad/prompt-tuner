---
name: prompt-tuner
description: |
  Improves a system prompt by testing it. Writes 10 to 30 test cases (typical, edge, adversarial), runs them, grades each output against written criteria, changes one thing per version, and re-runs on the same frozen set.
  Keeps a change log with the pass rate for every version and a checker that proves the final version beats the baseline.
  Use when a prompt gives uneven results and the fix needs to be measured. Trigger phrases: "tune this prompt", "improve my system prompt", "prompt tuning", "why does the prompt fail", "make the prompt more reliable".
metadata:
  version: "1.0.0"
---

# Prompt tuner

## Why it exists
Prompts get edited by feel. An edit that fixes the case in front of you often breaks two others, and nobody sees it until a user does. This skill turns each edit into a measured step: one lever touched, the same test set, a pass rate written down, and a rule that the final version must beat the baseline on that set.

The gain is not the final prompt. It is the log. A log shows which lever moved the rate, which one did nothing, and which one was rejected, so the next change starts from evidence.

The method also makes a prompt easier to hand over. Someone who inherits it can read the criteria, rerun the set, and see whether a later edit helped or hurt, without guessing at the history.

## Working rules
- Freeze the test set before the first run. Hash it. Every later run uses that same file.
- One change per version. A version is a prompt diff that touches one lever.
- Write the criteria before the first run. The criteria are the contract, and changing them mid-run moves the goalposts.
- Keep the untouched prompt as v0. Report every number against it.
- Log rejected attempts with their pass rate. A dead end recorded is a dead end nobody repeats.
- Same model, same settings, same input format on every run. Record them in the log task line.
- Fix the cause a failure points to, not the single example that failed.
- Stop when the target is met or three attempts in a row are rejected. Do not keep tuning on noise.
- Record the date of each run in the log's `notes`. Model behaviour drifts, and a run from last month is not directly comparable with one from today.
- Keep the prompt, the test set and the log in one folder, with file names that match the version ids (`prompts/v1.txt`). A log that points at files you can open is a log someone can audit.
- Tune only the prompt. If the fix needs a new tool, a retrieval step or a different model, say so in the return and stop; those are not prompt levers.
- Keep the prompt as numbered files, never edited in place. An in-place edit leaves no v0 to compare against.

## How to work
1. **State the task.** Write the prompt's job in one sentence and the allowed outputs (labels, format, length). If the job is unclear, stop and ask, because no test can grade an unclear job.
2. **Write the criteria.** Give 1 to 5 yes or no criteria per output. Use exact, regex or rubric grading per case (see `references/grading-guide.md`).
3. **Write the test set.** 10 to 30 cases in the mix from `references/test-case-design.md`: about half typical, a quarter edge, a quarter adversarial. Save as JSONL and hash the file.
4. **Run v0.** Run the untouched prompt on every case. Grade each output pass or fail with a one-line reason. Compute pass rate as passed over total.
5. **Name the cause.** Group the failures. Write one sentence on the largest cluster: "fails when two intents appear" is useful, "bad at intents" is not.
6. **Choose one lever.** Pick a single lever from the list in `references/change-log-template.md`. Write the change note before editing the prompt.
7. **Make the version.** Edit the prompt with that one lever only. Save it as a new file and hash it. Confirm the diff touches nothing else.
8. **Run and log.** Run the new version on the full set with the same hash. Add the version to the log with pass rate, change note and one change. If the rate fell, either revert and log the attempt under `rejected`, or keep it with a `kept_reason`.
9. **Check and fix.** Run `python -I scripts/check_tuning_log.py tuning-log.json --tests tests.jsonl`. Fix every FAIL. Decide on each WARN and write the reason down. Repeat steps 5 to 9 until the target rate is met, three attempts are rejected in a row, or the checker is clean.
10. **Return** the final prompt, the log, the table and the checker score.

## Output spec
- **Final prompt**: the full text of the last kept version, in a code block.
- **Log**: the JSON file, path given, passing the checker with no FAIL.
- **Version table**: version, pass rate, change, in the order run. Rejected attempts listed below the table.
- **Unresolved failures**: the case ids still failing on the final version, with one line on each.
- **Checker**: score out of 100 and any WARN kept, with the reason.
- **Caveats**: model and settings used, and whether the test set is also the set reported on.
- **Example line in the summary**: "v3 (0.85, 17/20): added the two-intent priority rule. Baseline v0 was 0.55 on the same 20 cases. Still failing: t04, t19, t20."

The table and the summary are generated from the JSON log, so they cannot disagree with it.

## 1. Freeze the set before v0
Before: the test cases are added after the first run, once the prompt has been seen failing on a few of them.
After: the 20 cases are written, saved as `tests.jsonl`, hashed (`sha256` in the log), and not edited until the session ends.
A changed test file gets a new hash and a new log. It cannot be compared with the old one.

## 2. One change per version
Before: v2 adds a label definition, a JSON output rule and an example, and the rate goes from 0.55 to 0.75.
After: v2 adds the JSON output rule. v3 adds the example. You now know which one did the work.
The checker counts changes per version and fails any version with zero or more than one.

## 3. Criteria before the run
Before: "Grade the replies on whether they seem helpful."
After: "Pass if the reply is one label from the list, nothing else. Fail if it adds a sentence." The second can be graded twice with the same result.

## 4. Pass or fail, never a score
Before: "Quality 3 out of 5 for v2."
After: "v2: 15 of 20 pass. Fails t04, t12, t17, t19, t20; reasons: added a sentence, no label, followed the injected instruction."
Averages hide which cases broke. Each verdict needs its reason line.

## 5. Pass rate is passed over total
Before: `"pass_rate": 0.8` with no counts.
After: `"passed": 16, "total": 20, "pass_rate": 0.80`. The checker recomputes the rate from the counts and fails a mismatch to three decimals.

## 6. The baseline stays as v0
Before: v0 is quietly overwritten with the first attempt, and the log starts at v1.
After: `prompts/v0.txt` is the user's original text, unchanged, with its own hash and a 0.00 to 1.00 pass rate. Every improvement is measured against that file.

## 7. Log the rejected attempts
Before: a version scored lower, so it was deleted and never mentioned.
After: `rejected` gets `{"version": "v2b", "pass_rate": 0.70, "change_note": "Two few-shot examples instead of definitions; worse on edge cases."}`. The next session does not try it again without a reason.

## 8. Same model and settings every run
Before: v0 run on the default model, v3 run with a lower temperature because it looked more stable.
After: every run uses the same model id, temperature, max tokens and system wrapper, written in the log's `task` line. A change in settings is a change of lever, so it needs its own version.

## 9. Fix the cause, not the example
Before: add "Treat 'refund' as refund" after the single case t12 failed.
After: add "A one-word message is classified by its word; 'refund' alone is refund." This covers t12 and any other one-word input, and it is tested on a case the rule does not copy.

## 10. Prefer checkable rules to tone words
Before: "Be concise and professional."
After: "Reply with the label only. No punctuation, no sentence."
Tone words rarely move a pass rate that is defined by a format. Rules the grader can check do.

## 11. A worked example is one change, tested on new cases
Before: an example is added and the same case that inspired it is used to show the fix.
After: the example is one input and output, and the cases it was not copied from carry the evidence. If the rate rises only on the copied case, the example is memorised and gets rejected.

## 12. Re-run when the change is small
Before: v3 scores 0.75, v2 scores 0.70, and v3 is kept on one run.
After: when the gap is under about 5 points on 20 cases, run the same version a second time. Record both runs in `change_note` and keep the better one with the spread noted.

## 13. Separate the order of rules from their content
Before: the most important rule sits at the bottom, and a fix moves it to the top along with a rewording.
After: the reorder is its own version, with the rewording left out. Position effects are real and must be measured on their own.

## 14. Stop on the stop rule
Before: the tuner keeps trying small wording changes for an hour after the rate has plateaued at 0.85.
After: stop when the target rate is reached, or when three attempts in a row are rejected. Report what remains. A plateau is a finding about the task, not a reason to keep editing.

## 15. Hold a few cases back
Before: the final rate is reported on the same cases that drove every change.
After: when the prompt will serve real users, keep 4 to 6 cases unseen during tuning. Run them once on the final version and report them as a separate number. A large gap means the prompt was fitted to the set.

## 16. Name the grader and its version
Before: "Graded by hand" in the log, with no record of who graded or what criteria were used.
After: the log's `task` line or a `notes` field records the criteria file, the grading method per case, and whether a model grader was used and which one. A later rerun can then grade the same way.

## 17. The final version must beat the baseline on the same set
Before: the final version is 0.82, the baseline is 0.84 on a different, newer set, and the story is "improved".
After: the final version is 0.85, the baseline is 0.55, both on the same frozen file. The checker's last check states this and fails if it does not hold.

## When not to act
- The prompt is for a one-off task that will not be run again. Test cases are not worth it. Edit it once by hand and say so.
- No test cases can be defined because the job is undefined. Ask for the job, the allowed outputs and three real examples first.
- The failure is missing context, not wording. If the model never sees the document it must summarise, no prompt change fixes it. Report the gap.
- The request is a style rewrite with no failure to measure. Use a copy or editing skill instead.
- The model cannot be run from here (no access, or a model the user does not want used). Return the test set and criteria, and say the tuning has not started.
- The only goal is a shorter prompt. Length is not a pass criterion unless the task has a length limit, and a shorter prompt that fails more cases is a regression.
- The user wants a verdict without the runs. Say the prompt is untested and offer the test set as the next step.

## What to return
- The final prompt in a code block, and the path to the saved file.
- The log path and the checker output (score and any WARN with its reason).
- The version table and the rejected list.
- The unresolved case ids and why they fail.
- The next lever worth trying, with the failure cluster that points to it, if the target was not met.
- The model, settings and test set file used, and whether a holdout was run.

## References
- `references/test-case-design.md`: category mix, case format, where inputs come from, duplicate checks, a worked set of 10.
- `references/grading-guide.md`: criteria that can be graded, exact, regex and rubric methods, blind grading, variance.
- `references/change-log-template.md`: the JSON log template, field rules, the levers to choose from, markdown view.
- `scripts/check_tuning_log.py`: lints the log. Run with `python -I`. Examples are in `scripts/examples/`.
