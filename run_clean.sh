#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1
K=/root/.config/opencode/secrets/openrouter.key
python3 -u runner.py --cases cases_v5.jsonl --arm F --out results_v5_F.jsonl --key $K
python3 -u runner.py --cases cases_repl20.jsonl --arm A --model "liquid/lfm-3-1.7b:free" --out results_weak_A.jsonl --key $K
python3 -u runner.py --cases cases_repl20.jsonl --arm F --model "liquid/lfm-3-1.7b:free" --out results_weak_F.jsonl --key $K
