#!/usr/bin/env python3
"""13-gram overlap provjera: koliko se promptova javnog seta pojavljuje u korpusu.

  python3 contam.py --cases cases_v12.jsonl --corpus allenai/c4 --config en --max-docs 200000

Metod: GPT-3/lm-eval konvencija — 13 riječi, lowercase, bez interpunkcije; 1 pogodak = kontaminiran.
Izlaz: JSON + CSV (task_id, hit, longest_word_match).
"""
import argparse, json, re, time

import datasets

WORD = re.compile(r"[a-z0-9]+")


def ngrams(text, n=13):
    w = WORD.findall(text.lower())
    return {" ".join(w[i:i + n]) for i in range(max(0, len(w) - n + 1))}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default="cases_v12.jsonl")
    ap.add_argument("--corpus", default="allenai/c4")
    ap.add_argument("--config", default="en")
    ap.add_argument("--split", default="train")
    ap.add_argument("--max-docs", type=int, default=200000)
    ap.add_argument("--minutes", type=float, default=10)
    ap.add_argument("--out", default="contam_report.csv")
    a = ap.parse_args()

    cases = [json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()]
    per_case = {c["id"]: ngrams(c["prompt"]) for c in cases}
    index = {}
    for cid, grams in per_case.items():
        for g in grams:
            index.setdefault(g, set()).add(cid)
    print("zadataka: %d | unikatnih 13-gramova: %d" % (len(cases), len(index)), flush=True)

    ds = datasets.load_dataset(a.corpus, a.config, split=a.split, streaming=True)
    hits = {c["id"]: 0 for c in cases}
    docs = 0
    t0 = time.time()
    for row in ds:
        text = row.get("text") or ""
        for g in ngrams(text):
            cids = index.get(g)
            if cids:
                for cid in cids:
                    hits[cid] += 1
        docs += 1
        if docs % 5000 == 0:
            print("docs=%d elapsed=%.0fs hits=%d" % (docs, time.time() - t0, sum(1 for v in hits.values() if v)), flush=True)
        if docs >= a.max_docs or (time.time() - t0) > a.minutes * 60:
            break

    with open(a.out, "w", encoding="utf-8") as f:
        f.write("task_id,hits,contaminated\n")
        for cid in sorted(hits):
            f.write("%s,%d,%d\n" % (cid, hits[cid], 1 if hits[cid] else 0))
    n_hit = sum(1 for v in hits.values() if v)
    summary = {"corpus": a.corpus, "config": a.config, "docs_scanned": docs,
               "tasks": len(cases), "tasks_with_hit": n_hit,
               "elapsed_s": round(time.time() - t0, 1),
               "n_gram": 13, "out": a.out}
    print(json.dumps(summary, indent=2))
    open("contam_summary.json", "w", encoding="utf-8").write(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
