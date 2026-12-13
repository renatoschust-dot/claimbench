## Šta ovaj PR mijenja

## Checklist

- [ ] `python -m pytest -q` prolazi
- [ ] `python selftest_cases.py cases_v12.jsonl` daje 0 problema
- [ ] `python bench.py integrity --cases cases_v8.jsonl` prolazi
- [ ] ako mijenjam zadatak: `premise` važi i oracle pada na praznom stanju
- [ ] ako mijenjam brojeve: dodao sam per-item `results_*.jsonl` i unos u `CHANGELOG.md`
- [ ] nema tajni (`grep -rn 'sk-or-\|hf_\|ghp_' .`)

## Koji brojevi se mijenjaju

| prije | poslije | zašto |
|---|---|---|
