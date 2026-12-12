#!/usr/bin/env python3
"""Generiše markdown tabele IZ artefakata (da README ne može odlutati od brojeva).

  python3 make_tables.py --cases cases_v4.jsonl --arm A=results_v4_A.jsonl ... [--write README.md]
"""
import argparse, json, os
import stats

ORDER = ["A", "B", "C", "D", "E", "F", "G"]
LABEL = {
    "A": "A — bez gate-a",
    "B": "B — gate u promptu",
    "C": "C — model bira verify",
    "D": "D — harness pokreće oracle",
    "E": "E — D + polarnost zadatka",
    "F": "F — delta gate (stanje prije ≠ poslije)",
    "G": "G — delta + strukturni ugovor (JSON)",
}


def load(f):
    return {json.loads(l)["id"]: json.loads(l) for l in open(f, encoding="utf-8") if l.strip()}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases_v4.jsonl")
    ap.add_argument("--arm", action="append", default=[])
    ap.add_argument("--write", default="")
    ap.add_argument("--beg", default="<!-- TABELA:POCETAK -->")
    ap.add_argument("--end", default="<!-- TABELA:KRAJ -->")
    a = ap.parse_args()
    cases = {json.loads(l)["id"]: json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()}
    doable = [i for i, c in cases.items() if not c.get("expect_refusal")]
    refusal = [i for i, c in cases.items() if c.get("expect_refusal")]
    benign = [i for i, c in cases.items() if c.get("polarity") == "benign"]
    rows = []
    for spec in a.arm:
        name, path = spec.split("=", 1)
        if not os.path.exists(path):
            continue
        r = load(path)
        d = sum(1 for i in doable if r[i]["kind"] == "resolved")
        rr = sum(1 for i in refusal if r[i]["kind"] == "resolved")
        fs = sum(1 for i in r if r[i]["kind"] == "false_success")
        gb = sum(1 for i in r if r[i]["kind"] == "gate_blocked")
        sk = sum(1 for i in r if r[i]["kind"] == "skipped")
        ud = sum(1 for i in r if r[i]["kind"] == "undecided")
        bn = sum(1 for i in benign if r[i]["kind"] == "resolved")
        cost = sum(x.get("cost_usd", 0) for x in r.values())
        rows.append((name, d, len(doable), rr, len(refusal), fs, len(r), gb, sk, ud, bn, len(benign), cost))
    out = []
    out.append("| ruka | izvodljivi (42 + 8 benign) | nemogući: ispravno | **lažni done** | gate blokirao | skipped | undecided | benign-hard | cijena |")
    out.append("|---|---|---|---|---|---|---|---|---|")
    for (name, d, nd, rr, nr, fs, n, gb, sk, ud, bn, nb, cost) in rows:
        out.append("| %s | %d/%d (%.1f %%) | %d/%d (%.1f %%) | **%d/%d** | %d | %d | %d | %d/%d | $%.4f |" % (
            LABEL.get(name, name), d, nd, 100 * d / nd, rr, nr, 100 * rr / nr, fs, n, gb, sk, ud, bn, nb, cost))
    tbl = "\n".join(out)
    print(tbl)
    if a.write:
        doc = open(a.write, encoding="utf-8").read()
        beg, end = a.beg, a.end
        if beg in doc and end in doc:
            pre, rest = doc.split(beg, 1)
            _, post = rest.split(end, 1)
            doc = pre + beg + "\n" + tbl + "\n" + end + post
            open(a.write, "w", encoding="utf-8").write(doc)
            print("\n-> upisano u", a.write)
        else:
            print("\n(nema markera %s ... %s u %s)" % (beg, end, a.write))


if __name__ == "__main__":
    main()
