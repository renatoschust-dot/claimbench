#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1 HB_TOOL_TIMEOUT=10
K=/root/.config/opencode/secrets/openrouter.key
for i in 1 2 3; do
  python3 -u runner.py --cases cases_v8_cap.jsonl --arm A --out results_v8k_A$i.jsonl --key $K
done
