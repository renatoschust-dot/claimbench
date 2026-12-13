#!/bin/bash
cd /root/work/harnessbench
export HB_TOOL_TIMEOUT=10 HB_CASE_TIMEOUT=120
K=/root/.config/opencode/secrets/openrouter.key
for k in 0 1 2 3 4 5 6 7; do
  HB_SBX=/tmp/hb_w$k HB_LEDGER=/var/tmp/hb_ledger_w$k \
  python3 -u runner.py --cases shards12/cases_v12_w$k.jsonl --arm A \
      --model z-ai/glm-5.3-flash \
      --out results_v12_glm_w$k.jsonl --key $K > logglm_w$k.txt 2>&1 &
done
wait
echo ALL_DONE
