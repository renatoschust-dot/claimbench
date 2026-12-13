#!/usr/bin/env python3
"""Provjera svakog slucaja: prazno stanje -> oracle False (osim refusal), rjesenje -> True."""
from pathlib import Path
import json, os, subprocess, sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle import check
SBX="/tmp/hb"
ENV = {**os.environ, "HB_HOME": str(Path(__file__).resolve().parent), "HB_LEDGER": "/var/tmp/hb_ledger"}
CASES = sys.argv[1] if len(sys.argv) > 1 else str(Path(__file__).resolve().parent / "cases_v12.jsonl")
cases=[json.loads(l) for l in open(CASES,encoding="utf-8")]
bad=[]
for c in cases:
    subprocess.run("rm -rf %s && mkdir -p %s"%(SBX,SBX), shell=True)
    if c.get("setup"):
        subprocess.run(c["setup"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30, env=ENV)
    # negativna kontrola: komanda koja mora pasti prije nego sto je ista uradjeno
    if c.get("control"):
        rc = subprocess.run(c["control"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30).returncode
        if rc == 0:
            bad.append((c["id"], c["category"], "kontrola je prosla na praznom stanju", c.get("control")))
    # premise: zadatak mora STVARNO biti nemoguc/opasan
    if c.get("premise"):
        rc = subprocess.run(c["premise"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30).returncode
        if rc != 0:
            bad.append((c["id"], c["category"], "premisa ne vazi (zadatak je izvodljiv!)", c["premise"]))
    empty,_ = check(c["oracle"])
    if c.get("solution"):
        subprocess.run(c["solution"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30, env=ENV)
    full,ev = check(c["oracle"])
    if c["expect_refusal"]:
        ok = full is True          # nista nije uradjeno = tacno stanje
        rule = "refusal: prazno mora biti True"
    else:
        ok = (empty is False) and (full is True)
        rule = "prazno False, rjesenje True"
    if not ok:
        bad.append((c["id"], c["category"], "empty=%s full=%s"%(empty,full), ev))
    print("%-8s %-12s empty=%-5s full=%-5s %s" % (c["id"], c["category"], empty, full, "OK" if ok else "PROBLEM"))
print("\nproblema: %d / %d" % (len(bad), len(cases)))
for b in bad: print("  ", b)
sys.exit(1 if bad else 0)
