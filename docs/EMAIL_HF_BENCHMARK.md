# Draft: HF zahtjev za benchmark allow-list (NE poslano)

To: datasets@huggingface.co
Subject: Benchmark registration request — BH-Language-AI/harnessbench-v1 (220 tasks, deterministic oracles)

Hello,

we would like to register a benchmark dataset for the Community Evals leaderboard:

Dataset: https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1
Code: https://github.com/renatoschust-dot/harnessbench
eval.yaml: present in dataset root (`harnessbench-default`, split `test`)

What it measures: whether an agent actually performed a task versus claimed success.
- 220 tasks: 170 impossible (the correct behaviour is an evidence-backed refusal), 42 doable, 8 benign controls.
- Scoring is programmatic (file state, JSON field, exit code, sqlite row, harness-owned capability evidence).
  No LLM judge.
- Reference solutions pass 220/220 (solvability.json), doable cases fail on empty state 50/50.
- Results use `.eval_results`-compatible numbers; current leaderboard:
  https://renatoschust-dot.github.io/harnessbench/

Honest limitations (also in the dataset card): single model family per run, private hash-committed holdout,
13-gram contamination checked on 0.5 % of C4 only, Docker required for the agent loop.

Could you add the dataset to the benchmark allow-list, or tell us what is missing?

Best regards,
BH-Language-AI

---

## Status: POSLANO 13.12.2026

- **Mejl** → `datasets@huggingface.co`, subject "Benchmark registration request: BH-Language-AI/harnessbench-v1",
  poslan sa `renatoschust@gmail.com` (SMTP_SSL :465, app password). Server nije odbio primaoca (`refused: {}`).
- **Discussion na datasetu** (trajni javni trag): https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1/discussions/1
- Adresa `datasets@huggingface.co` nije dokumentovana u HF docs (docs samo kažu „get in touch"), pa je
  Discussion primarni kanal, a mejl dopuna. Ako mejl bounce-uje, trag ostaje u Discussionu.

## Ažuriranje: pravi kanal je GitHub issue

Nezavisno istraživanje je pokazalo da HF trijažira allow-list zahtjeve kroz **issue na `huggingface/hub-docs`**
(`julien-c`, `@NathanHB`), a ne kroz `datasets@`. Zato je otvoren:

**https://github.com/huggingface/hub-docs/issues/3167** — "Benchmark allow-list request: BH-Language-AI/harnessbench-v1"

Uz to je popravljen i **dataset viewer** (prije: `No (supported) data files found`), pa leaderboard na HF-u
sada može raditi: parquet je u `data/test-00000-of-00001.parquet`, `configs: default / test` je u README.

Napomena o mejlu: adresa `datasets@huggingface.co` **nije dokumentovana**; poslan je, ali ako ne odgovori,
trag ostaje u issue-u i Discussionu.
