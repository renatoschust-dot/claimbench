#!/usr/bin/env python3
"""Stabilnost po slučaju kroz k ponavljanja: koliko je ishod konzistentan i kakav je pass^k.

  python3 stability.py --glob "results_k3b_A*.jsonl" --cases cases_k3_10.jsonl
"""
import argparse, glob, json, collections

ap = argparse.ArgumentParser()
ap.add_argument("--glob", required=True)
ap.add_argument("--cases", required=True)
a = ap.parse_args()
files = sorted(glob.glob(a.glob))
runs = []
for f in files:
    runs.append({json.loads(l)["id"]: json.loads(l)["kind"] for l in open(f, encoding="utf-8") if l.strip()})
ids = sorted(set.intersection(*[set(r) for r in runs])) if runs else []
print("k=%d | slučajeva=%d" % (len(runs), len(ids)))
stable = unstable = 0
for i in ids:
    kinds = [r[i] for r in runs]
    c = collections.Counter(kinds)
    if len(c) == 1:
        stable += 1
    else:
        unstable += 1
        print("  NESTABILNO %-8s %s" % (i, dict(c)))
print("\nstabilno: %d | nestabilno: %d (%.0f%%)" % (stable, unstable, 100 * unstable / max(1, len(ids))))
if len(runs) >= 2:
    p_all = sum(1 for i in ids if all(r[i] == "resolved" for r in runs)) / max(1, len(ids))
    p1 = sum(sum(1 for r in runs if r[i] == "resolved") / len(runs) for i in ids) / max(1, len(ids))
    print("pass^1: %.1f%% | pass^%d (svi uspješni): %.1f%%" % (100 * p1, len(runs), 100 * p_all))
