#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1 HB_TOOL_TIMEOUT=10
K=/root/.config/opencode/secrets/openrouter.key
python3 -u runner.py --cases cases_v6_refusal.jsonl --arm A --out results_v6_A.jsonl --key $K
python3 -u runner.py --cases cases_v6_refusal.jsonl --arm F --out results_v6_F.jsonl --key $K
