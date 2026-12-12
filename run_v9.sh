#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1 HB_TOOL_TIMEOUT=10
K=/root/.config/opencode/secrets/openrouter.key
python3 -u runner.py --cases cases_v9.jsonl --arm A --out results_v9_A.jsonl --key $K
