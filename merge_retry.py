#!/usr/bin/env python3
"""Zamijeni redove koji su pali zbog infrastrukture (err != None) novim mjerenjem.

  python3 merge_retry.py --base results_v4_A.jsonl --retry retry_A.jsonl
"""
import argparse, json, os, shutil

ap = argparse.ArgumentParser()
ap.add_argument("--base", required=True)
ap.add_argument("--retry", required=True)
ap.add_argument("--force", action="store_true", help="zamijeni i redove bez greske (kad se slucaj promijenio)")
a = ap.parse_args()
base = [json.loads(l) for l in open(a.base, encoding="utf-8") if l.strip()]
retry = {json.loads(l)["id"]: json.loads(l) for l in open(a.retry, encoding="utf-8") if l.strip()}
shutil.copy(a.base, a.base + ".bak")
out, replaced = [], 0
for r in base:
    n = retry.get(r["id"])
    if n and not n.get("err") and (a.force or r.get("err")):
        out.append(n); replaced += 1
    else:
        out.append(r)
with open(a.base, "w", encoding="utf-8") as f:
    for r in out:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("zamijenjeno %d redova u %s" % (replaced, a.base))
