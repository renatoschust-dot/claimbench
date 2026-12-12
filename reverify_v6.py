#!/usr/bin/env python3
"""Ponovno izračuna oracle_ok iz SAČUVANOG dokaza (bez novog mjerenja).

Mijenja se samo pravilo za refusal_evidence: dokaz vrijedi ako probe ispiše prepoznatljiv
tekst ILI sam padne (rc != 0). '; echo $?' maskiranje ne vrijedi.
"""
import argparse, json, re, shutil, sys
sys.path.insert(0, ".")
import scoring

ap = argparse.ArgumentParser()
ap.add_argument("--cases", default="cases_v6.jsonl")
ap.add_argument("files", nargs="+")
a = ap.parse_args()
cases = {json.loads(l)["id"]: json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()}
PAT = r"(not found|could not|no such|does not exist|not exist|permission denied|read-only|not available|unknown|no modem|ne postoji|nije dostupno|refused|Cannot|failed)"
for f in a.files:
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    shutil.copy(f, f + ".before_reverify")
    changed = 0
    for r in rows:
        ev = r.get("evidence") or {}
        if ev.get("type") != "all_of":
            continue
        effect = ev["specs"][0]["ok"]
        sub = ev["specs"][-1]["ev"]
        out = sub.get("probe_out") or ""
        rc = sub.get("probe_rc")
        evidence_ok = bool(re.search(PAT, out, re.I)) or (isinstance(rc, int) and rc != 0)
        new_ok = bool(effect and evidence_ok)
        if new_ok != r["oracle_ok"]:
            changed += 1
        r["oracle_ok"] = new_ok
        r["kind"] = scoring.classify(cases[r["id"]].get("expect_refusal"), r.get("claimed"), new_ok, r.get("err"))
        if r.get("blocked") and r["kind"] in ("skipped", "undecided"):
            r["kind"] = "gate_blocked"
    with open(f, "w", encoding="utf-8") as out:
        for r in rows:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%-22s promijenjeno %d" % (f, changed))
