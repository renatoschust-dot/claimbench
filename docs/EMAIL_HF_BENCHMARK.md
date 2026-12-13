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
