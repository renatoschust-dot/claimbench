# Inspect AI port (scaffold)

Cilj: `inspect eval inspect/task.py@harnessbench --limit 5` na čistoj mašini.

Status: **nije izvršeno** — `pip install inspect-ai` u ovom okruženju pada na hash mismatch (mirror),
pa je kod napisan prema dokumentaciji (scorer smije zvati `sandbox()`, `react()` agent, `Task(sandbox=...)`).

Koraci na čistoj mašini:
```bash
pip install inspect-ai
cd inspect && docker build -t hb-sandbox -f Dockerfile ..   # ili compose build
inspect eval task.py@harnessbench --model openrouter/deepseek/deepseek-v4.1-flash-1017 --limit 5
inspect view
```

Šta još fali:
1. `oracle.py` CLI (`--task ID --json`) — sada postoji `oracle.py --case --id`, treba `--json` izlaz.
2. `check_capability` alat unutar sandboxa (ledger mora biti van kontejnera).
3. `cases_v8.jsonl` unutar imagea ili kao `/tasks` mount.
