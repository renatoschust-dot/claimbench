#!/bin/bash
cd /root/work/harnessbench
K=/root/.config/opencode/secrets/openrouter.key
for arm in A F; do
  python3 -u runner.py --cases cases_v5.jsonl --arm $arm --out results_v5_$arm.jsonl --key $K
done
