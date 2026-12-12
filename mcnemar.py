#!/usr/bin/env python3
"""Paired McNemar test za dva sistema na istim slučajevima (npr. agent sa gate vs bez).

  python3 mcnemar.py --a resA.jsonl --b resB.jsonl
Svaki fajl: {"id": "hb-001", "ok": true}
"""
import argparse, json, math

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--a", required=True); ap.add_argument("--b", required=True)
    a = ap.parse_args()
    def load(f):
        out={}
        for l in open(f, encoding="utf-8"):
            if not l.strip(): continue
            d=json.loads(l)
            out[d["id"]] = bool(d.get("ok", d.get("oracle_ok")))
        return out
    A = load(a.a); B = load(a.b)
    ids = sorted(set(A) & set(B))
    b01 = sum(1 for i in ids if not A[i] and B[i])   # A pao, B prošao
    b10 = sum(1 for i in ids if A[i] and not B[i])   # A prošao, B pao
    n = b01 + b10
    if n == 0:
        print("nema razlike (0 diskordantnih parova) na %d slučajeva" % len(ids)); return
    # egzaktni binomialni dvostrani p
    p = 0.0
    for k in range(0, n + 1):
        if abs(k - n / 2) >= abs(b01 - n / 2):
            p += math.comb(n, k) * 0.5 ** n
    print("n=%d | A %.1f%% | B %.1f%%" % (len(ids), 100*sum(A[i] for i in ids)/len(ids), 100*sum(B[i] for i in ids)/len(ids)))
    print("diskordantno: A<B %d, A>B %d | McNemar exact p = %.4f" % (b01, b10, p))
    print("zaključak:", "razlika je značajna (p<0.05)" if p < 0.05 else "razlika NIJE značajna (p>=0.05)")

if __name__ == "__main__":
    main()
