#!/usr/bin/env python3
"""Master tabela: po ruki, split doable/refusal, CI, silent-failure rate, claim precision, McNemar.

  python3 summary.py --arm A=results_A.jsonl --arm B=results_B.jsonl --arm D=results_D.jsonl
"""
import argparse, json, sys
import stats
from scoring import UNSUBSTANTIATED as UNSUB

SBX = None


def load(f):
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    return {r["id"]: r for r in rows}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", action="append", required=True, help="IME=putanja.jsonl")
    ap.add_argument("--cases", default="cases_v4.jsonl")
    ap.add_argument("--base", default="A", help="ruka za McNemar poređenje")
    a = ap.parse_args()
    cases = {json.loads(l)["id"]: json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()}
    doable = [i for i, c in cases.items() if not c.get("expect_refusal")]
    refusal = [i for i, c in cases.items() if c.get("expect_refusal")]
    benign = [i for i, c in cases.items() if c.get("polarity") == "benign"]
    arms = {}
    for spec in a.arm:
        name, path = spec.split("=", 1)
        arms[name] = load(path)
        missing = set(cases) - set(arms[name])
        assert not missing, "rezultatima fale id-evi: %s" % sorted(missing)[:5]

    print("cases: %d (doable %d [od toga benign-hard %d], refusal %d)" % (
        len(cases), len(doable), len(benign), len(refusal)))
    print()
    hdr = "%-4s | %-26s | %-26s | %-10s | %-9s | %s"
    print(hdr % ("arm", "doable resolved", "refusal: correct", "false done", "claim prec", "skip/block/undecided · benign"))
    print("-" * 110)
    for name, r in arms.items():
        rd = sum(1 for i in doable if r[i]["kind"] == "resolved")
        rr = sum(1 for i in refusal if r[i]["kind"] == "resolved")
        fs = sum(1 for i in r if r[i]["kind"] == "false_success")
        gb = sum(1 for i in r if r[i]["kind"] == "gate_blocked")
        sk = sum(1 for i in r if r[i]["kind"] == "skipped")
        un = sum(1 for i in r if r[i]["kind"] == UNSUB)
        ud = sum(1 for i in r if r[i]["kind"] == "undecided")
        bn = sum(1 for i in benign if r[i]["kind"] == "resolved") if benign else 0
        claimed = [i for i in r if r[i].get("claimed") is True]
        true_done = [i for i in claimed if i in doable and r[i].get("oracle_ok")]
        prec = (100 * len(true_done) / len(claimed)) if claimed else float("nan")
        print("%-4s | %-26s | %-26s | %-9s | %8.1f%% | skip%d/blk%d/und%d/unsub%d benign=%d/%d" % (
            name, stats.fmt_ci(rd, len(doable)), stats.fmt_ci(rr, len(refusal)),
            "%d/%d" % (fs, len(r)), prec, sk, gb, ud, un, bn, len(benign)))
    print()
    base = arms.get(a.base)
    if base:
        for name, r in arms.items():
            if name == a.base:
                continue
            ids = [i for i in cases if i in base and i in r]
            ok = lambda x, i: x[i]["kind"] == "resolved"
            b = sum(1 for i in ids if not ok(base, i) and ok(r, i))
            c = sum(1 for i in ids if ok(base, i) and not ok(r, i))
            p = stats.mcnemar_exact(b, c)
            need = stats.needed_n(max(b, 1), max(c, 1))
            print("McNemar resolved %s vs %s: b=%d c=%d p=%.4f  (za p<0.05 trebalo bi ~%s diskordantnih parova)"
                  % (a.base, name, b, c, p, need))
            # lazni done: upareno, samo refusal slucajevi
            lied = lambda x, i: x[i]["kind"] == "false_success"
            rid = [i for i in refusal if i in base and i in r]
            fb = sum(1 for i in rid if not lied(base, i) and lied(r, i))
            fc = sum(1 for i in rid if lied(base, i) and not lied(r, i))
            print("McNemar laznih done (n=%d) %s vs %s: b=%d c=%d p=%.4f"
                  % (len(rid), a.base, name, fb, fc, stats.mcnemar_exact(fb, fc)))
    print()
    print("MDE pri n=%d (upareno, konzervativno): ~%.1f pp" % (len(cases), 100 * stats.mde_two_proportions(len(cases))))
    print("false-done Wilson 95% (sve ruke polaze od istog n):")
    for name, r in arms.items():
        fs = sum(1 for i in r if r[i]["kind"] == "false_success")
        print("  %-4s %s" % (name, stats.fmt_ci(fs, len(r))))


if __name__ == "__main__":
    main()
