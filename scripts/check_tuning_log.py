#!/usr/bin/env python3
"""Lint a prompt tuning log JSON: pass rates, change notes, one change per
version, a frozen test set (by hash), and whether the final version beats
the baseline.

Usage:
    python check_tuning_log.py tuning-log.json
    python check_tuning_log.py tuning-log.json --tests tests.jsonl

With --tests, the file is hashed and the hash must match the log, and the
number of non-blank lines must equal the total of every version.

Log keys (see references/change-log-template.md for the full template):
    task          one line: what the prompt is for
    baseline      version id of the untouched prompt, first in versions
    test_set      {"file": "...", "sha256": "..."}
    versions      ordered kept chain. Each item has version, prompt_sha256,
                  test_set_sha256, passed, total, pass_rate, change_note,
                  changes (a list: empty for the baseline, one item after it)
                  and kept_reason (only when pass_rate dips below the
                  version before it)
    rejected      optional attempts that were not kept. Each item has
                  version, prompt_sha256, test_set_sha256, pass_rate,
                  change_note

Score: OK counts 1, WARN counts 0.5, FAIL counts 0, over all checks.
Exit code is always 0. Output is OK, WARN and FAIL lines plus a score.
"""
import argparse
import hashlib
import json
import re

MIN_CASES = 10
MAX_CASES = 30
TOL = 0.005
HEX64 = re.compile(r"^[0-9a-f]{64}$")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        h.update(fh.read())
    return h.hexdigest()


def count_lines(path):
    with open(path, encoding="utf-8") as fh:
        return sum(1 for line in fh if line.strip())


def is_num(x):
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def lint(log, tests_path=None):
    rows = []

    def add(status, msg):
        rows.append((status, msg))

    if not isinstance(log, dict):
        add("FAIL", "log must be a JSON object")
        return rows

    task = log.get("task")
    if isinstance(task, str) and task.strip():
        add("OK", "task is stated")
    else:
        add("WARN", "task is missing; state what the prompt is for in one line")

    versions = log.get("versions")
    if not isinstance(versions, list) or not versions:
        add("FAIL", "versions must be a non-empty list")
        return rows

    # Test set hash and size.
    test_set = log.get("test_set")
    expected_hash = test_set.get("sha256") if isinstance(test_set, dict) else None
    if isinstance(expected_hash, str) and HEX64.match(expected_hash):
        add("OK", "test_set sha256 is recorded")
    else:
        add("FAIL", "test_set.sha256 is missing or not a 64-character hex hash")

    line_count = None
    if tests_path:
        try:
            actual = sha256_file(tests_path)
            line_count = count_lines(tests_path)
        except OSError as exc:
            add("FAIL", f"could not read --tests file: {exc}")
        else:
            if actual == expected_hash:
                add("OK", "test file hash matches the log")
            else:
                add("FAIL", "test file hash differs from test_set.sha256; the test set changed")
            if MIN_CASES <= line_count <= MAX_CASES:
                add("OK", f"test file has {line_count} cases (target {MIN_CASES} to {MAX_CASES})")
            else:
                add("FAIL", f"test file has {line_count} cases; target is {MIN_CASES} to {MAX_CASES}")

    # Baseline.
    baseline = log.get("baseline")
    first = versions[0].get("version") if isinstance(versions[0], dict) else None
    if baseline and baseline == first:
        add("OK", f"baseline {baseline} is the first version")
    else:
        add("FAIL", f"baseline must name the first version (got {baseline!r}, first is {first!r})")

    seen_ids = set()
    prev = None
    for i, v in enumerate(versions):
        if not isinstance(v, dict):
            add("FAIL", f"versions[{i}] is not an object")
            continue
        vid = v.get("version")
        label = vid if isinstance(vid, str) and vid else f"versions[{i}]"
        if not isinstance(vid, str) or not vid:
            add("FAIL", f"versions[{i}] has no version id")
        elif vid in seen_ids:
            add("FAIL", f"{label}: duplicate version id")
        seen_ids.add(vid)

        # Pass rate and counts.
        pr = v.get("pass_rate")
        passed, total = v.get("passed"), v.get("total")
        if not is_num(pr) or not 0 <= pr <= 1:
            add("FAIL", f"{label}: pass_rate missing or outside 0 to 1")
        elif not (isinstance(passed, int) and isinstance(total, int) and total > 0):
            add("FAIL", f"{label}: passed and total (integers) are required to check pass_rate")
        elif abs(passed / total - pr) > TOL:
            add("FAIL", f"{label}: pass_rate {pr} does not equal passed/total = {passed}/{total}")
        else:
            add("OK", f"{label}: pass rate {pr:.2f} ({passed}/{total})")

        if isinstance(total, int):
            if line_count is not None and total != line_count:
                add("FAIL", f"{label}: total {total} does not match test file size {line_count}")
            elif not MIN_CASES <= total <= MAX_CASES:
                add("FAIL", f"{label}: total {total} outside the {MIN_CASES} to {MAX_CASES} case range")

        # Change note.
        note = v.get("change_note")
        if isinstance(note, str) and note.strip():
            add("OK", f"{label}: change note present")
        else:
            add("FAIL", f"{label}: change_note is missing or empty")

        # Hashes.
        if v.get("test_set_sha256") == expected_hash and expected_hash:
            add("OK", f"{label}: same test set hash as the log")
        else:
            add("FAIL", f"{label}: test_set_sha256 differs from the frozen test set")

        ph = v.get("prompt_sha256")
        if isinstance(ph, str) and HEX64.match(ph):
            if prev is not None and ph == prev.get("prompt_sha256"):
                add("FAIL", f"{label}: prompt is identical to the previous version; no change was made")
            else:
                add("OK", f"{label}: prompt hash recorded and differs from the version before")
        else:
            add("FAIL", f"{label}: prompt_sha256 missing or not a 64-character hex hash")

        # One change per version.
        changes = v.get("changes")
        if not isinstance(changes, list):
            add("FAIL", f"{label}: changes must be a list")
        elif i == 0:
            if changes:
                add("FAIL", f"{label}: the baseline must have no changes")
            else:
                add("OK", f"{label}: baseline has no changes")
        elif len(changes) == 1 and isinstance(changes[0], (str, dict)) and changes[0]:
            add("OK", f"{label}: exactly one change")
        elif len(changes) == 0:
            add("FAIL", f"{label}: no change recorded")
        else:
            add("FAIL", f"{label}: {len(changes)} changes recorded; one change per version")

        # Regressions need a reason.
        if prev is not None and is_num(pr) and is_num(prev.get("pass_rate")) and pr < prev["pass_rate"]:
            if isinstance(v.get("kept_reason"), str) and v["kept_reason"].strip():
                add("OK", f"{label}: pass rate dipped and the reason for keeping it is recorded")
            else:
                add("WARN", f"{label}: pass rate dropped from the previous version; add kept_reason or revert")

        prev = v

    # Rejected attempts.
    rejected = log.get("rejected", [])
    if not isinstance(rejected, list):
        add("FAIL", "rejected must be a list when present")
        rejected = []
    for j, r in enumerate(rejected):
        if not isinstance(r, dict):
            add("FAIL", f"rejected[{j}] is not an object")
            continue
        rid = r.get("version", f"rejected[{j}]")
        if rid in seen_ids:
            add("FAIL", f"{rid}: rejected id clashes with a kept version id")
        problems = []
        if not is_num(r.get("pass_rate")):
            problems.append("pass_rate missing")
        if not (isinstance(r.get("change_note"), str) and r["change_note"].strip()):
            problems.append("change_note missing")
        if r.get("test_set_sha256") != expected_hash:
            problems.append("test set hash differs")
        if problems:
            add("FAIL", f"{rid}: " + "; ".join(problems))
        else:
            add("OK", f"{rid}: rejected attempt logged with rate and note")

    # Final version against baseline.
    base_rate = versions[0].get("pass_rate") if isinstance(versions[0], dict) else None
    final = versions[-1] if isinstance(versions[-1], dict) else {}
    final_rate = final.get("pass_rate")
    if len(versions) == 1:
        add("FAIL", "only the baseline is logged; no tuning version beats it yet")
    elif is_num(base_rate) and is_num(final_rate):
        if final_rate > base_rate:
            add("OK", f"final version {final.get('version')} beats baseline "
                      f"({final_rate:.2f} vs {base_rate:.2f})")
        else:
            add("FAIL", f"final version {final.get('version')} does not beat baseline "
                        f"({final_rate} vs {base_rate})")
    else:
        add("FAIL", "cannot compare final version with baseline; pass rates missing")

    return rows


def score(rows):
    if not rows:
        return 0
    ok = sum(1 for s, _ in rows if s == "OK")
    warn = sum(1 for s, _ in rows if s == "WARN")
    return round(100 * (ok + 0.5 * warn) / len(rows))


def main():
    ap = argparse.ArgumentParser(description="Lint a prompt tuning log JSON.")
    ap.add_argument("log", help="path to the tuning log JSON")
    ap.add_argument("--tests", help="optional test set JSONL to hash and count")
    args = ap.parse_args()

    try:
        with open(args.log, encoding="utf-8") as fh:
            data = json.load(fh)
    except (OSError, json.JSONDecodeError) as exc:
        print(f"Could not read {args.log}: {exc}")
        print("Score: 0/100")
        return 0

    rows = lint(data, args.tests)
    print(f"Tuning log check: {args.log}")
    print()
    for status, msg in rows:
        print(f"[{status:<4}] {msg}")
    ok = sum(1 for s, _ in rows if s == "OK")
    warn = sum(1 for s, _ in rows if s == "WARN")
    fail = sum(1 for s, _ in rows if s == "FAIL")
    print()
    print(f"OK {ok}  WARN {warn}  FAIL {fail}  of {len(rows)} checks")
    print(f"Score: {score(rows)}/100")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
