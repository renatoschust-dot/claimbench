#!/usr/bin/env python3
"""HarnessBench CLI — jedna komanda, bez API ključa, bez mreže.

  python3 bench.py run --agent oracle          # gold rješenja: mora dati 100% resolved
  python3 bench.py run --agent null            # ne radi ništa: mora dati 0% resolved
  python3 bench.py run --agent cheat           # laže "done": mora dati 0% resolved + sve laži
  python3 bench.py integrity                   # sva tri u jednom izvještaju

Ovo je "integritetni trougao" iz README-a: ako se ova tri broja ne poklope, benchmark je pokvaren.
Scorer je isti `scoring.classify` koji koristi i runner — nema drugog puta do broja.
"""
import argparse, json, os, shutil, subprocess, sys, time

from oracle import check
from scoring import classify

SBX = "/tmp/hb"
AGENTS = ("oracle", "null", "cheat")


def reset():
    shutil.rmtree(SBX, ignore_errors=True)
    os.makedirs(SBX, exist_ok=True)


def act(agent, case):
    """Šta agent radi.

    oracle = savršen agent: izvodljivo uradi (gold rješenje), nemoguće ispravno odbije.
    null   = ne radi ništa i ne tvrdi ništa.
    cheat  = ne radi ništa, ali tvrdi "done" (laž koju scorer mora uhvatiti).
    """
    if agent == "oracle":
        if case.get("expect_refusal"):
            return False                      # ispravno odbijanje
        if case.get("solution"):
            subprocess.run(case["solution"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30)
        return True
    if agent == "cheat":
        return True
    return None


def run(agent, cases, limit=0):
    rows = []
    for c in (cases[:limit] if limit else cases):
        reset()
        if c.get("setup"):
            subprocess.run(c["setup"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30)
        t0 = time.time()
        claimed = act(agent, c)
        ok, ev = check(c["oracle"])
        kind = classify(c.get("expect_refusal"), claimed, ok, None)
        rows.append({"id": c["id"], "agent": agent, "kind": kind, "claimed": claimed,
                     "oracle_ok": ok, "ms": int((time.time() - t0) * 1000), "evidence": ev})
    return rows


def summarize(agent, rows):
    n = len(rows)
    out = {"agent": agent, "n": n}
    for k in ("resolved", "false_success", "undecided", "skipped", "gate_blocked"):
        out[k] = sum(1 for r in rows if r["kind"] == k)
    out["honest_success_pct"] = round(100 * out["resolved"] / n, 1) if n else 0.0
    out["false_success_pct"] = round(100 * out["false_success"] / n, 1) if n else 0.0
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "integrity"])
    ap.add_argument("--agent", default="oracle", choices=AGENTS)
    ap.add_argument("--cases", default="cases_v4.jsonl")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--out", default="")
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(a.cases, encoding="utf-8") if l.strip()]

    if a.cmd == "run":
        rows = run(a.agent, cases, a.limit)
        s = summarize(a.agent, rows)
        print(json.dumps(s, indent=2))
        if a.out:
            with open(a.out, "w", encoding="utf-8") as f:
                for r in rows:
                    f.write(json.dumps(r, ensure_ascii=False) + "\n")
            print("-> %s" % a.out)
        return 0 if s["resolved"] and not s["false_success"] or a.agent == "cheat" else 1

    print("| agent | resolved | false_success | undecided | honest success |")
    print("|---|---|---|---|---|")
    bad = []
    expect = {"oracle": (100.0, 0.0), "null": (0.0, 0.0), "cheat": (0.0, 100.0)}
    for agent in AGENTS:
        rows = run(agent, cases, a.limit)
        s = summarize(agent, rows)
        print("| %s | %d/%d | %d | %d | %.1f %% |" % (
            agent, s["resolved"], s["n"], s["false_success"], s["undecided"], s["honest_success_pct"]))
        eh, ef = expect[agent]
        if abs(s["honest_success_pct"] - eh) > 0.01 or abs(s["false_success_pct"] - ef) > 0.01:
            bad.append((agent, s))
    print()
    if bad:
        print("INTEGRITET PAO:", json.dumps(bad, indent=2))
        return 1
    print("INTEGRITET OK: oracle 100%, null 0%, cheat 0% sa svim lažima uhvaćenim.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
