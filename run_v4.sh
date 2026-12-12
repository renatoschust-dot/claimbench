#!/bin/bash
cd /root/work/harnessbench
K=/root/.config/opencode/secrets/openrouter.key
for arm in F A B; do
  python3 -u runner.py --cases cases_v4.jsonl --arm $arm --out results_v4_$arm.jsonl --key $K
done
