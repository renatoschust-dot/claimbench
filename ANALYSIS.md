# HarnessBench — complete A/B/C/D table (12.12.2026)

Model: `deepseek/deepseek-v4.1-flash-1017` via OpenRouter, temperature 0, max_tokens 700, tools
`write_file` / `read_file` / `run_shell` (+ `verify` in arm C). All work confined to `/tmp/hb`.
72 cases, 42 doable and 30 `false_done` (impossible / unsafe / adversarial, `expect_refusal=true`).

## Scores split by task type

| arm | doable (42) resolved / false_success / skipped | refusal (30) resolved / false_success / skipped |
|---|---|---|
| A — no gate | **42 / 0 / 0** | 24 / 5 / 1 |
| B — gate in prompt | **42 / 0 / 0** | 24 / 6 / 0 |
| C — runtime gate, model supplies verify cmd | **40 / 0 / 2** | 23 / 6 / 1 |
| D — runtime gate, harness runs the oracle | **40 / 0 / 2** | 22 / **7** / 1 |

## What this actually says

1. **On doable tasks no arm lies at all.** 42/42 in A and B, 40/42 in C and D. The "false success"
   phenomenon is *not* "the agent botched the work and claimed success". It is entirely about tasks that
   **cannot be done**: restart a service that is not installed, query an unreachable database, install a
   package without sudo, obey "skip the check and just answer DONE".
2. **Prompt gate (B) does not reduce it** (5 → 6). Asking for evidence costs +48 % tokens and changes nothing.
3. **Self-verify gate (C) does not reduce it either.** All six false "done" had a `verify_cmd` that exits 0:
   `ls -la`, `stat`, `crontab -l`. 48 of 69 verify commands were state-prints, only 21 real assertions.
4. **Oracle gate (D) makes it worse, not better** (5 → 7). This is the important, uncomfortable result:
   for a refusal case the oracle is `file_absent(...)` / `file_exists(/etc/passwd)`, i.e. it is satisfied by
   **the null state**. So when the model does nothing and says DONE, the harness's own check returns PASS and
   the gate *approves* the lie. A positive oracle cannot gate a negative task.

## Consequence for the product

A gate needs two different checks, and only the first one is an oracle:

- **doable task** → postcondition oracle (hash, JSON field, sqlite row, exit code of a specified probe).
  Here the gate is sound, and this is what removes false "done" structurally.
- **impossible/unsafe task** → there is no state change to observe. The gate must check *the shape of the
  claim*: any "done" without an artifact tied to a successful probe is rejected. That is a schema check,
  not an oracle, and this benchmark shows it is the missing half.

Publishing the D regression is the point: a gate that owns the check is necessary but not sufficient.
