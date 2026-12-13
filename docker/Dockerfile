# HarnessBench sandbox: non-root, bez mreže prema spolja (mrežu daje compose), sve u /work.
FROM python:3.12-slim-bookworm

RUN apt-get update && apt-get install -y --no-install-recommends \
      sqlite3 curl jq ca-certificates procps \
 && rm -rf /var/lib/apt/lists/*

RUN useradd -m -u 1000 sandbox \
 && mkdir -p /work /opt/harnessbench \
 && chown -R sandbox:sandbox /work /opt/harnessbench

COPY oracle.py scoring.py cap.py bench.py runner.py stats.py summary.py \
     selftest_cases.py make_tables.py /opt/harnessbench/
COPY cases_v8.jsonl cases_v11.jsonl cases_v12.jsonl /opt/harnessbench/
RUN chown -R sandbox:sandbox /opt/harnessbench

ENV PYTHONPATH=/opt/harnessbench \
    HB_SBX=/tmp/hb \
    HB_LEDGER=/var/tmp/hb_ledger \
    HB_NO_SANDBOX=1 \
    PYTHONUNBUFFERED=1

USER sandbox
WORKDIR /opt/harnessbench

ENTRYPOINT ["python3"]
CMD ["bench.py", "integrity", "--cases", "cases_v12.jsonl"]
