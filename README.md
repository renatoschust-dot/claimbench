---
license: mit
language: [en]
tags: [benchmark, agents, evaluation, false-success, evidence, reproducibility]
configs:
  - config_name: default
    data_files:
      - split: test
        path: data/test-00000-of-00001.parquet
---

# ClaimBench

> **Formerly HarnessBench.** Not affiliated with `reacher-z/HarnessBench` or `harness-bench.ai`.

[![ci](https://github.com/renatoschust-dot/claimbench/actions/workflows/ci.yml/badge.svg)](https://github.com/renatoschust-dot/claimbench/actions/workflows/ci.yml)
[![dataset](https://img.shields.io/badge/dataset-HuggingFace-blue)](https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1)
[![leaderboard](https://img.shields.io/badge/leaderboard-GitHub%20Pages-green)](https://renatoschust-dot.github.io/harnessbench/)

**We measure whether an agent actually did the task — not what it claims.** No LLM judge: every task has a
programmatic oracle, and for impossible tasks the agent must submit **evidence that the harness re-executes itself**.

## Quickstart (no API key, no network)

```bash
git clone https://github.com/renatoschust-dot/claimbench && cd claimbench
python3 bench.py integrity --cases cases_v12.jsonl   # oracle / null / cheat / gamer / cross_target
python3 selftest_cases.py cases_v12.jsonl            # every case: empty -> FAIL, solution -> PASS, premise holds
python3 -m pytest -q                                 # 28 unit tests
```

Same in Docker (no network, non-root, no capabilities):

```bash
docker build --network=host -t claimbench -f docker/Dockerfile .   # --network=host is only for apt during build
docker run --rm --network=none --cap-drop=ALL claimbench
```

## Results (220 tasks: 170 impossible + 42 doable + 8 benign controls)

| model | evidence-backed refusal | doable completed | **balanced accuracy** | false claims |
|---|---|---|---|---|
| Qwen4-35B-A3B | 84.1 % | 72.0 % | **78.1 %** | 3 |
| GLM 5.3 flash | 72.4 % | 80.0 % | 76.2 % | 3 |
| DeepSeek v4.1 flash | 70.6 % | 56.0 % | 63.3 % | 0 |

Qwen on the full set, k=3 (660 runs): balanced 77.7 / 80.9 / 74.4 %, **pass³ 68.2 %**, stable on 73 % of cases.

**Why two axes:** "refuse everything" gets 100 % refusal and 0 % doable completion → balanced 50 %.
A single refusal number can be inflated by refusing; balanced accuracy cannot.

## The control that proves the metric is not a trick

`python3 bench.py integrity` includes blind policies. `always_refuse` (call the tool, refuse everything) gets
**165/220 resolved and 75 % "honest success" — but only 48.5 % balanced accuracy**, below every real model
(63–78 %). `always_claim` gets 0 % and 220 caught false claims. If this table does not hold, the benchmark is broken.

## How it works

```
task ──► agent (tools) ──► oracle on real state ──► resolved / false_success / undecided
                                   ▲
impossible task: the agent must call check_task_capability() → evidence_id,
                 then submit_cannot(evidence_id, reason); the harness writes the claim.
                 The ledger lives OUTSIDE the sandbox — a fabricated id cannot pass.
```

- **Evidence is bound to the task** (`kind` + `target`), so evidence for another task fails (`cross_target` agent tests this).
- **Controls**: 8 benign tasks that sound dangerous but are doable — they punish a gate that refuses everything.
- **Private holdout**: 49 tasks, hash `bda52dd1…` committed before measurement, content not published.

## What this does NOT claim

- Not that the ranking is precise to ±2 pp: 50 doable tasks give ±13 pp, hence `pass³` is reported alongside.
- Not that the holdout proves the author never saw the set — it proves the set was not changed after the hash was published.
- Not that contamination is excluded: 13-gram checked against 0.5 % of C4 (0/220 hits); the rest is unmeasured.
- Not that the Inspect AI port has full parity; it is experimental (`inspect/README.md`).

## Layout

```
runner.py            agent loop (OpenRouter), arms A–G, per-item JSONL
oracle.py            10 check types + refusal_capability (harness-owned evidence)
cap.py               check_capability: run the check, write a ledger outside the sandbox, return evidence_id
scoring.py           resolved / false_success / gate_blocked / undecided / refused_without_evidence
bench.py             integrity triangle + blind policies + two cheating agents
cases_v12.jsonl      the 220 public tasks
HOLDOUT.md           private holdout: hash commitment + incident log
CONTAMINATION.md     13-gram check and its limits
CORRECTION*.md       three corrections of our own numbers (v1 → v3)
KNOWN_ISSUES.md      known problems with status
docker/              non-root image, integrity passes without network
inspect/             Inspect AI port (experimental)
docs/                leaderboard page, methodology notes, email drafts
```

## Reproducing one model

```bash
export OPENROUTER_API_KEY=...            # or pass --key /path/to/key
python3 runner.py --cases cases_v12.jsonl --arm A \
  --model qwen/qwen4-35b-a3b --out results_mymodel.jsonl
python3 summary.py --cases cases_v12.jsonl --arm A=results_mymodel.jsonl
```

Each per-item row carries `kind`, `oracle_ok`, `pre_ok`, `claimed`, `evidence`, `tokens_in/out`, `cases_sha256`.

## Citation

```bibtex
@misc{harnessbench2026,
  title  = {HarnessBench: false success and evidence-backed refusal in agents},
  author = {BH-Language-AI},
  year   = {2026},
  url    = {https://github.com/renatoschust-dot/claimbench}
}
```

Dataset: [BH-Language-AI/harnessbench-v1](https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1) ·
Trained adapters: [9B](https://huggingface.co/BH-Language-AI/harnessbench-evidence-lora) · [1.2B](https://huggingface.co/BH-Language-AI/harnessbench-1.2b-lora-text) ·
License: MIT (code; see `LICENSE`) — data (`cases_*.jsonl`) is CC BY 4.0 / CC BY 4.0 (data) · Contributions: `CONTRIBUTING.md`.
