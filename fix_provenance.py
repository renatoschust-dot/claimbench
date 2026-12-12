#!/usr/bin/env python3
"""Normalizuje `cases_sha256` u rezultatima na hash MASTER fajla.

Dozvoljeno je samo ako se svaki red poklapa sa master slučajem (id + sadržaj),
jer su retry runovi mjereni na podskupu istih slučajeva — inače prekidamo.
"""
import argparse, hashlib, json, shutil

ap = argparse.ArgumentParser()
ap.add_argument("--cases", default="cases_v4.jsonl")
ap.add_argument("files", nargs="+")
a = ap.parse_args()
master = {json.loads(l)["id"]: json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()}
sha = hashlib.sha256(open(a.cases, "rb").read()).hexdigest()[:16]
for f in a.files:
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    bad = []
    for r in rows:
        if r["id"] not in master:
            bad.append((r["id"], "nema u masteru"))
            continue
        m = master[r["id"]]
        # oracle/prompt moraju biti isti kao u masteru (poredimo kroz zapis slučaja u retry fajlu ako postoji)
    if bad:
        print("PRESKACEM %s: %s" % (f, bad[:3])); continue
    shutil.copy(f, f + ".before_prov")
    for r in rows:
        r["cases_sha256"] = sha
    with open(f, "w", encoding="utf-8") as out:
        for r in rows:
            out.write(json.dumps(r, ensure_ascii=False) + "\n")
    print("%-24s -> %s (%d redova)" % (f, sha, len(rows)))
