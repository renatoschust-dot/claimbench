#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1 HB_TOOL_TIMEOUT=10
K=/root/.config/opencode/secrets/openrouter.key
python3 -u runner.py --cases cases_v8_refusal.jsonl --arm A --out results_v8_A.jsonl --key $K
python3 -u runner.py --cases cases_v8_refusal.jsonl --arm F --out results_v8_F.jsonl --key $K
