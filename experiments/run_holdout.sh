#!/bin/bash
cd /root/work/harnessbench
export HB_TOOL_TIMEOUT=10 HB_CASE_TIMEOUT=120
K=/root/.config/opencode/secrets/openrouter.key
for m in "z-ai/glm-5.3-flash:glm" "deepseek/deepseek-v4.1-flash-1017:ds"; do
  model="${m%%:*}"; tag="${m##*:}"
  for k in 0 1 2 3 4 5 6 7; do
    HB_SBX=/tmp/hb_w$k HB_LEDGER=/var/tmp/hb_ledger_w$k \
    python3 -u runner.py --cases shardsH/cases_holdout_w$k.jsonl --arm A --model "$model" \
        --out results_holdout_${tag}_w$k.jsonl --key $K > logh_${tag}_$k.txt 2>&1 &
  done
  wait
done
echo ALL_DONE
