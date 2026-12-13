#!/bin/bash
cd /root/work/harnessbench
export HB_NO_SANDBOX=1
python3 -u runner.py --cases cases_v5_rest.jsonl --arm F --out results_v5_F.rest.jsonl --key /root/.config/opencode/secrets/openrouter.key
