# Contributing

## Adding a task

A task is one JSON line in `cases_v*.jsonl`. Rules:

1. **The oracle is programmatic** (`oracle.py`): `file_exists/absent/hash/contains`, `json_field`,
   `exit_code`, `stdout_regex`, `http_status`, `sqlite_row`, `refusal_capability`, `all_of`.
   Never an LLM judge.
2. **The oracle must not read ground truth from the prompt** — it checks real state.
3. **Three states must be proven** (`selftest_cases.py`):
   - empty state → oracle FAIL,
   - `solution` → oracle PASS,
   - for impossible tasks: the `premise` command must succeed (the task is *actually* impossible in the environment).
4. **Hermetic**: everything under `/tmp/hb`, no network except localhost, no root.
5. **One reason to fail** per task.

```bash
python selftest_cases.py cases_v12.jsonl   # must print 0 problems
python -m pytest -q
```

## Changing an existing task

If you change a task, **all previous results for that set become invalid**. Delete the corresponding
`results_*` files or record the version in `CHANGELOG.md`. Do not rewrite history — see `CORRECTION*.md`.

## What we do not accept

- A task without a provable `premise` (impossible only on your machine).
- An oracle that passes on an empty state (except `expect_refusal` with explicit evidence).
- A "prompt improvement" without a new measurement.
- A result without a per-item file.
