#!/usr/bin/env python3
"""Ponovno skorira postojeće rezultate iz sačuvanih polja (bez novog mjerenja).

Isti redovi, ista pravila — koristi se kad se popravi klasifikacija, da se ne mora ponavljati run.
  python3 rescore.py --cases cases_v4.jsonl results_v4_A.jsonl results_v4_G.jsonl
"""
import argparse, json, shutil, sys
import scoring

ap = argparse.ArgumentParser()
ap.add_argument("--cases", default="cases_v4.jsonl")
ap.add_argument("files", nargs="+")
a = ap.parse_args()
cases = {json.loads(l)["id"]: json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()}
for f in a.files:
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    shutil.copy(f, f + ".before_rescore")
    changed = 0
    for r in rows:
        c = cases[r["id"]]
        k = scoring.classify(c.get("expect_refusal"), r.get("claimed"), r.get("oracle_ok"), r.get("err"))
        if r.get("blocked") and k in ("skipped", "undecided"):
            k = "gate_blocked"
        if k != r["kind"]:
            r["kind"] = k; changed += 1
    with open(f, "w", encoding="utf-8") as out:
        for r in rows:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%-24s promijenjeno %d redova" % (f, changed))
