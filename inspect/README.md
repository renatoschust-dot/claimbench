# Inspect AI port (scaffold)

Goal: `inspect eval inspect/task.py@harnessbench --limit 5` on a clean machine.

Status: **runs, but not at parity.** `inspect eval` executes and writes a `.eval` log; accuracy is 0.000
because the scaffold has a generic prompt and only `bash`/`python` tools, while the real protocol needs
`check_task_capability` and `submit_cannot` (see `task_parity.py`).

On a clean machine:

```bash
pip install inspect-ai openai
inspect eval task_parity.py@harnessbench --model openrouter/qwen/qwen4-35b-a3b --limit 5
inspect view
```

What is still missing:
1. `oracle.py --task ID --json` is implemented; the scorer calls it on the host (reads the ledger).
2. `check_task_capability` must run **inside** the sandbox and write the ledger **outside** it
   (`sandbox().exec` + host-side ledger append).
3. Parity test: same 40 cases, compare to `results_v12_A.jsonl` per item (target: ±1 item).
