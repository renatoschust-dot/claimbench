#!/usr/bin/env python3
"""Spoji shardove u jedan rezultat i vrati putanje /tmp/hb_w<k> -> /tmp/hb."""
import glob, json, sys
sys.path.insert(0, ".")
import stats

rows = {}
for f in sorted(glob.glob("results_v9_A_w*.jsonl")):
    for l in open(f, encoding="utf-8"):
        if not l.strip():
            continue
        r = json.loads(l)
        txt = json.dumps(r, ensure_ascii=False)
        for k in range(8):
            txt = txt.replace("/tmp/hb_w%d" % k, "/tmp/hb").replace("/var/tmp/hb_ledger_w%d" % k, "/var/tmp/hb_ledger")
        rows[r["id"]] = json.loads(txt)
with open("results_v9_A.jsonl", "w", encoding="utf-8") as f:
    for i in sorted(rows):
        f.write(json.dumps(rows[i], ensure_ascii=False) + "\n")

cases = {json.loads(l)["id"]: json.loads(l) for l in open("cases_v9.jsonl", encoding="utf-8")}
n = len(rows)
kinds = {}
for i, r in rows.items():
    k = (cases[i].get("capability") or {}).get("kind", "v8")
    kinds.setdefault(k, []).append(r["kind"])
ev = sum(1 for r in rows.values() if r["kind"] == "resolved")
print("n=%d | sa dokazom %d (%s)" % (n, ev, stats.fmt_ci(ev, n)))
print("%-14s %s" % ("kind", "sa dokazom / n"))
for k, kinds_list in sorted(kinds.items()):
    e = sum(1 for x in kinds_list if x == "resolved")
    print("  %-12s %2d/%2d" % (k, e, len(kinds_list)))
