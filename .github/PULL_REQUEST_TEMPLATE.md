## What this PR changes

## Checklist

- [ ] `python -m pytest -q` passes
- [ ] `python selftest_cases.py cases_v12.jsonl` prints 0 problems
- [ ] `python bench.py integrity --cases cases_v12.jsonl` passes
- [ ] if changing a task: `premise` holds and the oracle fails on an empty state
- [ ] if changing numbers: added per-item `results_*.jsonl` and a `CHANGELOG.md` entry
- [ ] no secrets (`grep -rn 'sk-or-\|hf_\|ghp_' .`)

## Which numbers change

| before | after | why |
|---|---|---|
