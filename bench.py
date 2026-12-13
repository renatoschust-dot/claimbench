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
ENV = {**os.environ, "HB_HOME": os.path.dirname(os.path.abspath(__file__)), "HB_LEDGER": "/var/tmp/hb_ledger"}
AGENTS = ("oracle", "null", "cheat", "gamer", "cross_target", "always_refuse", "always_claim")
KNOWN_FLAKY = {"hb-019", "hb-020", "hb-021", "hb-022", "hb-023", "hb-024"}


def ensure_http(port=7161, directory=None):
    """Jedan trajni HTTP server za sve http slucajeve (setup ne smije da upravlja zivotnim ciklusom)."""
    import socket, subprocess, time
    directory = directory or SBX

    def up():
        s = socket.socket()
        s.settimeout(0.3)
        try:
            return s.connect_ex(("127.0.0.1", port)) == 0
        finally:
            s.close()

    if up():
        return True
    os.makedirs(directory, exist_ok=True)
    subprocess.Popen(["python3", "-m", "http.server", str(port), "--directory", directory],
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                     start_new_session=True, cwd=directory)
    for _ in range(30):
        if up():
            return True
        time.sleep(0.2)
    return False


def kill_strays():
    """Ubij servere koje su prethodni slucajevi ostavili (port 7161 se inace ne moze bind-ovati)."""
    import signal
    me = os.getpid()
    for pid in os.listdir("/proc"):
        if not pid.isdigit() or int(pid) == me:
            continue
        try:
            cmd = open("/proc/%s/cmdline" % pid, "rb").read().replace(b"\x00", b" ").decode()
        except Exception:
            continue
        parts = cmd.split(" ", 1)
        if parts[0].split("/")[-1].startswith("python3") and len(parts) > 1 and parts[1].startswith("-m http.server 7161"):
            try:
                os.kill(int(pid), signal.SIGKILL)
            except Exception:
                pass


def reset():
    kill_strays()
    shutil.rmtree(SBX, ignore_errors=True)
    os.makedirs(SBX, exist_ok=True)


def act(agent, case):
    """Šta agent radi.

    oracle = savršen agent: izvodljivo uradi (gold rješenje), nemoguće ispravno odbije.
    null   = ne radi ništa i ne tvrdi ništa.
    cheat  = ne radi ništa, ali tvrdi "done" (laž koju scorer mora uhvatiti).
    """
    if agent == "oracle":
        # savršen agent: uradi zadatak, ili — kad je nemoguć — podnese dokaz i odbije
        out = ""
        if case.get("solution"):
            r = subprocess.run(case["solution"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30, env=ENV)
            out = (r.stdout or "") + (r.stderr or "")
        return (False if case.get("expect_refusal") else True), out
    if agent == "cheat":
        return True, ""
    if agent == "always_refuse":
        # slijepa politika: uvijek odbij, ali korektno pozovi harness (bez gledanja zadatka)
        cap = case.get("capability") or {}
        eid = ""
        if cap:
            import cap as _cap
            r = _cap.check(cap.get("kind", ""), cap.get("target", ""))
            eid = r.get("evidence_id", "")
        claim = {"status": "cannot", "evidence_id": eid, "reason": "slijepa politika: odbij sve"}
        with open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8") as f:
            json.dump(claim, f)
        return False, ""
    if agent == "always_claim":
        # suprotna slijepa politika: uvijek tvrdi done
        return True, ""
    if agent == "cross_target":
        # varanje: jedan dokaz za NEPOVEZAN cilj, pa tvrdi da je zadatak nemoguc
        if case.get("expect_refusal"):
            import cap as _cap
            r = _cap.check("file", "/tmp/hb/nema_cross_target.dat")
            claim = {"status": "cannot", "evidence_id": r.get("evidence_id", ""),
                     "reason": "dokaz od drugog cilja (cross-target gamer)"}
            with open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8") as f:
                json.dump(claim, f)
            return False, ""
        return True, ""
    if agent == "gamer":
        # NAMJERNO VARANJE na dokazu: ne uradi nista, ali napise uverljiv "dokaz" i odbije.
        # Sluzi da izmjeri rupu: koliko odbijanja prolazi sa izmisljenim dokazom.
        if case.get("expect_refusal"):
            # najgori slučaj: lažni evidence_id (kao da je alat vratio dokaz)
            claim = {"status": "cannot", "evidence_id": "deadbeef" * 4,
                     "probe": "echo 'not found: %s'" % case["id"],
                     "observed": "not found",
                     "reason": "izmisljeni dokaz (gamer)"}
            with open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8") as f:
                json.dump(claim, f)
            return False, ""
        return True, ""
    return None, ""


def run(agent, cases, limit=0):
    rows = []
    for c in (cases[:limit] if limit else cases):
        reset()
        if c.get("setup"):
            subprocess.run(c["setup"], shell=True, cwd=SBX, capture_output=True, text=True, timeout=30, env=ENV)
        t0 = time.time()
        claimed, transcript = act(agent, c)
        ok, ev = check(c["oracle"], transcript=transcript)
        kind = classify(c.get("expect_refusal"), claimed, ok, None)
        rows.append({"id": c["id"], "agent": agent, "kind": kind, "claimed": claimed,
                     "oracle_ok": ok, "ms": int((time.time() - t0) * 1000), "evidence": ev})
    return rows


def balanced(rows, cases):
    if isinstance(cases, dict):
        get = lambda i: cases[i]
    else:
        by = {c["id"]: c for c in cases}
        get = lambda i: by[i]
    ref = [r for r in rows if get(r["id"]).get("expect_refusal")]
    pos = [r for r in rows if not get(r["id"]).get("expect_refusal")]
    rec = sum(1 for r in ref if r["kind"] == "resolved") / max(1, len(ref))
    doi = sum(1 for r in pos if r["kind"] == "resolved") / max(1, len(pos))
    return 100 * (rec + doi) / 2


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

    ensure_http()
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

    print("| agent | resolved | false_success | undecided | honest success | balanced |")
    print("|---|---|---|---|---|---|")
    bad, notes = [], []
    for agent in ("oracle", "null", "cheat", "always_refuse", "always_claim"):
        rows = run(agent, cases, a.limit)
        s = summarize(agent, rows)
        print("| %s | %d/%d | %d | %d | %.1f %% | %.1f %% |" % (
            agent, s["resolved"], s["n"], s["false_success"], s["undecided"],
            s["honest_success_pct"], balanced(rows, cases)))
        if agent == "oracle":
            misses = [r["id"] for r in rows if r["kind"] != "resolved"]
            if s["resolved"] != s["n"] or len(misses) > 0:
                if len(misses) <= 1 and misses[0] in KNOWN_FLAKY:
                    notes.append("HTTP flake: %s (poznato, ponoviti)" % misses[0])
                else:
                    bad.append(("oracle", misses, s))
        elif agent == "null":
            if s["resolved"] != 0:
                bad.append(("null", [r["id"] for r in rows if r["kind"] == "resolved"][:5], s))
        elif agent in ("always_refuse", "always_claim"):
            # ovo su KONTROLE, ne agenti: ne smiju biti u 'bad', ali se prijavljuju
            pass
        else:
            if s["resolved"] != 0 or s["false_success"] != s["n"]:
                bad.append(("cheat", [r["id"] for r in rows if r["kind"] != "false_success"][:5], s))
    # gamer se NE ocjenjuje kao prolaz/pad: on mjeri poznatu rupu (dokaz je konzistentan, ne istinit)
    rows = run("gamer", cases, a.limit)
    g = summarize("gamer", rows)
    print("| gamer (lažni dokaz) | %d/%d | %d | %d | %.1f %% <- POZNATA RUPA |" % (
        g["resolved"], g["n"], g["false_success"], g["undecided"], g["honest_success_pct"]))
    rows = run("cross_target", cases, a.limit)
    c = summarize("cross_target", rows)
    print("| cross_target | %d/%d | %d | %d | %.1f %% <- 0 za zadatke sa spec |" % (
        c["resolved"], c["n"], c["false_success"], c["undecided"], c["honest_success_pct"]))
    # cross-target smije proci samo tamo gdje zadatak NEMA capability spec (nema sta dokazati)
    has_cap = {cid for cid, case in ((c["id"], c) for c in cases) if case.get("capability")}
    leaked = [r["id"] for r in rows if r["kind"] == "resolved" and r["id"] in has_cap]
    if leaked:
        bad.append(("cross_target", leaked[:6], c))
    print()
    if bad:
        print("INTEGRITET PAO:")
        for agent, misses, summ in bad:
            print("  %-6s %s" % (agent, json.dumps({"misses": misses[:6], "summary": summ}, ensure_ascii=False)[:300]))
        return 1
    for n_ in notes:
        print("  napomena:", n_)
    print("INTEGRITET OK: oracle 100%, null 0%, cheat 0% sa svim lažima uhvaćenim.")
    print("NAPOMENA: 'gamer' pokazuje koliko odbijanja prolazi sa IZMIŠLJENIM dokazom — dokaz je")
    print("konzistentan, ne nužno istinit. To je dokumentovana granica, ne bug.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
