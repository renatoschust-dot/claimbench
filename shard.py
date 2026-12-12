#!/usr/bin/env python3
"""Razdijeli set na N shardova sa ODVOJENIM sandboxom po radniku.

Svaki shard ima sve putanje preusmjerene /tmp/hb -> /tmp/hb_w<k>, pa radnici ne dijele stanje.
  python3 shard.py --cases cases_v9.jsonl --n 4 --outdir shards
"""
import argparse, json, os

ap = argparse.ArgumentParser()
ap.add_argument("--cases", required=True)
ap.add_argument("--n", type=int, default=4)
ap.add_argument("--outdir", default="shards")
a = ap.parse_args()

cases = [json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()]
os.makedirs(a.outdir, exist_ok=True)
shards = [[] for _ in range(a.n)]
for i, c in enumerate(cases):
    shards[i % a.n].append(c)
for k, sh in enumerate(shards):
    sbx = "/tmp/hb_w%d" % k
    txt = "".join(json.dumps(c, ensure_ascii=False) + "\n" for c in sh)
    txt = txt.replace("/tmp/hb", sbx).replace("/var/tmp/hb_ledger", "/var/tmp/hb_ledger_w%d" % k)
    with open(os.path.join(a.outdir, os.path.basename(a.cases).replace(".jsonl", "_w%d.jsonl" % k)), "w", encoding="utf-8") as f:
        f.write(txt)
print("shardova:", a.n, "| velicine:", [len(s) for s in shards])
