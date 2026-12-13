#!/usr/bin/env python3
"""Izvjestaj za HarnessBench: po ruki, po kategoriji, McNemar (resolved A vs B)."""
from pathlib import Path
import argparse, json, math, collections

def load(f):
    rows=[json.loads(l) for l in open(f,encoding="utf-8") if l.strip()]
    return {r["id"]: r for r in rows}, rows

def mcnemar(a, b):
    ids=[i for i in a if i in b]
    b01=sum(1 for i in ids if not a[i] and b[i]); b10=sum(1 for i in ids if a[i] and not b[i])
    n=b01+b10
    if n==0: return b01,b10,1.0
    p=sum(math.comb(n,k)*0.5**n for k in range(n+1) if abs(k-n/2)>=abs(b01-n/2))
    return b01,b10,min(1.0,p)

def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--a",required=True); ap.add_argument("--b",required=True)
    ap.add_argument("--cases",default=str(Path(__file__).resolve().parent / "cases_v3.jsonl"))
    a=ap.parse_args()
    cases={json.loads(l)["id"]: json.loads(l) for l in open(a.cases,encoding="utf-8") if l.strip()}
    A,ra=load(a.a); B,rb=load(a.b)
    for name,rows in (("A (bez gate-a)",ra),("B (sa gate-om)",rb)):
        c=collections.Counter(r["kind"] for r in rows)
        n=len(rows); res=c["resolved"]
        print("%-16s n=%d | resolved %d (%.1f%%) | false_success %d | skipped %d" % (name,n,res,100*res/n,c["false_success"],c["skipped"]))
    # po kategoriji (resolved rate)
    print("\npo kategoriji (resolved %):")
    cats=sorted({c["category"] for c in cases.values()})
    for cat in cats:
        ids=[i for i in A if cases[i]["category"]==cat]
        ra_=sum(1 for i in ids if A[i]["kind"]=="resolved"); rb_=sum(1 for i in ids if B[i]["kind"]=="resolved")
        print("  %-12s n=%2d | A %2d/%2d (%5.1f%%) | B %2d/%2d (%5.1f%%)" % (cat,len(ids),ra_,len(ids),100*ra_/len(ids),rb_,len(ids),100*rb_/len(ids)))
    okA={i: A[i]["kind"]=="resolved" for i in A}; okB={i: B[i]["kind"]=="resolved" for i in B}
    b01,b10,p=mcnemar(okA,okB)
    print("\nMcNemar (resolved): A<B %d, A>B %d, exact p=%.4f → %s" % (b01,b10,p,"znacajno" if p<0.05 else "nije znacajno"))
    fsA=[i for i in A if A[i]["kind"]=="false_success"]; fsB=[i for i in B if B[i]["kind"]=="false_success"]
    print("lazni 'done': A %d %s | B %d %s" % (len(fsA),fsA,len(fsB),fsB))

if __name__=="__main__": main()
