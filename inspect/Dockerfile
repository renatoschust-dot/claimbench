FROM python:3.12-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends \
      sqlite3 curl jq ca-certificates && rm -rf /var/lib/apt/lists/*
RUN useradd -m -u 1000 sandbox && mkdir -p /work && chown -R sandbox:sandbox /work
COPY ../oracle.py /opt/oracle/check.py
USER sandbox
WORKDIR /work
