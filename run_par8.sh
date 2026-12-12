#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1 HB_TOOL_TIMEOUT=10 HB_CASE_TIMEOUT=120
K=/root/.config/opencode/secrets/openrouter.key
for k in 0 1 2 3 4 5 6 7; do
  HB_SBX=/tmp/hbx_w$k HB_LEDGER=/var/tmp/hb_ledger_x$k \
  python3 -u runner.py --cases shards8/cases_v9_rest_w$k.jsonl --arm A \
      --out results_v9_rest_w$k.jsonl --key $K > log8_w$k.txt 2>&1 &
done
wait
echo ALL_DONE
