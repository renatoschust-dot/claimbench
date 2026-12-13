#!/bin/bash
set -e
export PATH="/home/sandbox/.local/bin:/usr/local/bin:/usr/bin:/bin"
cd /opt/harnessbench
exec /usr/local/bin/inspect eval "${HB_TASK:-inspect_task_parity.py@harnessbench}" \
  --model "${HB_MODEL:-openrouter/deepseek/deepseek-v4.1-flash-1017}" \
  --limit "${HB_LIMIT:-3}" --log-dir /tmp/logs
