<p align="center"><img src="assets/logo.png" width="88" alt="prompt-tuner logo"></p>
<h1 align="center">prompt-tuner</h1>
<p align="center">Improves a system prompt by testing it: a fixed case set, one change per version, pass rate logged each time.</p>
<p align="center"><a href="https://github.com/mrigankad/prompt-tuner/releases"><img src="https://img.shields.io/github/v/release/mrigankad/prompt-tuner?color=111111&label=release" alt="release"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-111111" alt="MIT"></a> <img src="https://img.shields.io/badge/python-3.8%2B-111111?logo=python&logoColor=white" alt="python"> <img src="https://img.shields.io/badge/Claude%20Code-skill-111111?logo=anthropic&logoColor=white" alt="Claude Code skill"></p>
<p align="center"><img src="assets/hero.png" alt="prompt-tuner"></p>
## What it does
Improves a system prompt by testing it. Writes 10 to 30 test cases (typical, edge, adversarial), runs them, grades each output against written criteria, changes one thing per version, and re-runs on the same frozen set. Keeps a change log with the pass rate for every version and a checker that proves the final version beats the baseline. Use when a prompt gives uneven results and the fix needs to be measured. Trigger phrases: "tune this prompt", "improve my system prompt", "prompt tuning", "why does the prompt fail", "make the prompt more reliable".

## How it works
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

## Install
```sh
git clone https://github.com/mrigankad/prompt-tuner ~/.claude/skills/prompt-tuner
```
Restart Claude Code, then ask for it by name or run `/prompt-tuner`.

## Check the output
Every run ends with a checker pass. You can also run it yourself, no dependencies:
```sh
python scripts/check_tuning_log.py scripts/examples/prompts
```

## The rules (17)
| # | Rule |
|---|---|
| 1 | Freeze the set before v0 |
| 2 | One change per version |
| 3 | Criteria before the run |
| 4 | Pass or fail, never a score |
| 5 | Pass rate is passed over total |
| 6 | The baseline stays as v0 |
| 7 | Log the rejected attempts |
| 8 | Same model and settings every run |
| 9 | Fix the cause, not the example |
| 10 | Prefer checkable rules to tone words |
| 11 | A worked example is one change, tested on new cases |
| 12 | Re-run when the change is small |
| 13 | Separate the order of rules from their content |
| 14 | Stop on the stop rule |
| 15 | Hold a few cases back |
| 16 | Name the grader and its version |
| 17 | The final version must beat the baseline on the same set |

Full rules with examples are in [SKILL.md](SKILL.md).

## Repo layout
| Path | What |
|---|---|
| `SKILL.md` | the skill Claude loads |
| `references/change-log-template.md` | change log template |
| `references/grading-guide.md` | grading guide |
| `references/test-case-design.md` | test case design |
| `scripts/check_tuning_log.py` | output checker |

## Part of a set
One of a family of Claude Code skills that ship with a checker and a designed README. See also [humanize](https://github.com/mrigankad/humanize).

## Contributing
See [CONTRIBUTING.md](CONTRIBUTING.md).

## License
[MIT](LICENSE)
