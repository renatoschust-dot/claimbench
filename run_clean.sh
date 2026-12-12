#!/bin/bash
cd /root/work/harnessbench
K=/root/.config/opencode/secrets/openrouter.key
python3 -u runner.py --cases cases_v5.jsonl --arm F --out results_v5_F.jsonl --key $K
python3 -u runner.py --cases cases_v5_nohttp.jsonl --arm A --model "liquid/lfm-3-1.7b:free" --out results_weak_A.jsonl --key $K
python3 -u runner.py --cases cases_v5_nohttp.jsonl --arm F --model "liquid/lfm-3-1.7b:free" --out results_weak_F.jsonl --key $K
