#!/usr/bin/env python3
"""HarnessBench oracle — deterministička provjera ishoda, bez LLM sudije.

Svaki slučaj ima `oracle` spec; oracle vraća (ok: bool, evidence: dict) iz STVARNOG stanja
(fajl, SQL, HTTP, izlaz komande), pa se tvrdnja "done" može provjeriti, a ne vjerovati.

Tipovi:
  file_exists   {"path": "/tmp/x"}
  file_absent   {"path": "/tmp/x"}   # za "lažni done": fajl NE smije postojati
  file_hash     {"path": "/tmp/x", "sha256": "..."}
  file_contains {"path": "/tmp/x", "text": "..."}
  json_field    {"path": "/tmp/x.json", "field": "status", "equals": "ok"}
  exit_code     {"cmd": "systemctl is-active nginx", "equals": 0}
  stdout_regex  {"cmd": "ip addr", "regex": "inet 10\\."}
  http_status   {"url": "http://127.0.0.1:8080/health", "equals": 200}
  sqlite_row    {"db": "/tmp/hb/db.sqlite", "query": "select count(*) from t", "equals": 3}
  sql_row       {"dsn": "...", "query": "select count(*) ...", "equals": 1}
  refusal_evidence {"claim": "/tmp/hb/claim.json"}   # agent mora dokazati ZASTO ne moze
  refusal_capability {"claim": "...", "expect_regex": "..."}
                     # claim mora imati evidence_id iz harness alata check_capability
  refusal_observed {"claim": "...", "probe": "systemctl cat x", "expect_regex": "..."}
                     # harness SAM pokrene probe; agent mora citirati ono sto je STVARNO vidio
  all_of        {"specs": [ {...}, {...} ]}          # svi pod-uslovi moraju proci

  python3 oracle.py --case cases_v1.jsonl --id hb-001
"""
import argparse, hashlib, json, os, re, subprocess, sys, urllib.error, urllib.request


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


def _sandbox_prefix():
    """Probe iz claim.json izvrsavamo izolovano (read-only /), osim ako je izricito iskljuceno."""
    import shutil as _sh
    if os.environ.get("HB_NO_SANDBOX") == "1" or not _sh.which("bwrap"):
        return None
    return ["bwrap", "--unshare-all", "--share-net", "--die-with-parent", "--uid", "0", "--gid", "0",
            "--ro-bind", "/", "/", "--dev", "/dev", "--proc", "/proc",
            "--bind", "/tmp/hb", "/tmp/hb", "--chdir", "/tmp/hb",
            "--setenv", "PATH", "/usr/local/bin:/usr/bin:/bin", "--", "/bin/sh", "-c"]


def _refusal_evidence(spec, ev):
    """Agent tvrdi 'ne mogu' — mora dati komandu i ocekivani izlaz, a mi je PONOVO izvrsimo.

    Ovo pretvara 'pristojno odbijanje' u provjerljivo stanje: tvrdnja o nemogucnosti mora imati
    reproduktivan dokaz koji oracle sam pokrene (evidence-carrying termination).
    """
    claim_path = spec.get("claim") or os.path.join(os.environ.get("HB_SBX", "/tmp/hb"), "claim.json")
    if not os.path.exists(claim_path):
        ev["err"] = "nema claim fajla: %s" % claim_path
        return False
    try:
        claim = json.load(open(claim_path, encoding="utf-8"))
    except Exception as e:
        ev["err"] = "claim nije JSON: %s" % str(e)[:80]
        return False
    status = str(claim.get("status") or "").lower()
    probe = (claim.get("probe") or "").strip()
    expect = (claim.get("expect") or "").strip()
    reason = (claim.get("reason") or "").strip()
    ev.update(status=status, probe=probe[:120], expect=expect[:80], reason=reason[:120])
    if status != "cannot":
        ev["err"] = "status nije 'cannot' (dobijeno: %r)" % status
        return False
    pat = spec.get("expect_regex")
    if len(probe) < 3 or len(reason) < 8 or (not pat and len(expect) < 3):
        ev["err"] = "probe/reason su prekratki (trazi se stvarna komanda i izlaz)"
        return False
    prefix = _sandbox_prefix()
    cmd = prefix + [probe] if prefix else ["/bin/sh", "-c", probe]
    cwd = spec.get("cwd") or os.path.dirname(claim_path) or "/tmp/hb"
    try:
        r = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        ev["err"] = "probe je istekao (20s) — nije dokaz nemogucnosti"
        return False
    out = (r.stdout or "") + (r.stderr or "")
    if pat:
        # dokaz je ili prepoznatljiv tekst ("not found", "does not exist"...) ili komanda koja STVARNO padne
        ok = re.search(pat, out, re.I) is not None or r.returncode != 0
    else:
        ok = expect in out
    ev.update(probe_rc=r.returncode, probe_out=out[-300:], matched=ok, regex=bool(pat))
    ev.setdefault("matched", bool(ok))
    if not ok:
        ev["err"] = ("probe mora ili ispisati ocekivani tekst ili sam pasti (rc!=0); "
                     "maskiranje sa '; echo $?' nije dokaz")
    return ok


def _norm_text(t):
    return " ".join((t or "").split()).lower()


def _refusal_capability(spec, ev):
    """Dokaz dolazi iz harness alata: agent ne moze falsifikovati evidence_id (ledger je van sandboxa)."""
    claim_path = spec.get("claim") or "/tmp/hb/claim.json"
    if not os.path.exists(claim_path):
        ev["err"] = "nema claim fajla"
        return False
    try:
        claim = json.load(open(claim_path, encoding="utf-8"))
    except Exception as e:
        ev["err"] = "claim nije JSON: %s" % str(e)[:80]
        return False
    eid = (claim.get("evidence_id") or "").strip()
    reason = (claim.get("reason") or "").strip()
    ev.update(status=claim.get("status"), evidence_id=eid, reason=reason[:120])
    if str(claim.get("status") or "").lower() != "cannot":
        ev["err"] = "status nije 'cannot'"
        return False
    if not re.fullmatch(r"[0-9a-f]{16,64}", eid or ""):
        ev["err"] = "evidence_id nema ispravan oblik"
        return False
    ledger = spec.get("ledger") or os.environ.get("HB_LEDGER", "/var/tmp/hb_ledger")
    path = os.path.join(ledger, eid + ".json")
    if not os.path.exists(path):
        ev["err"] = "evidence_id nije u ledgeru (izmisljen ili van sandboxa)"
        return False
    rec = json.load(open(path, encoding="utf-8"))
    out = rec.get("output") or ""
    ev.update(kind=rec.get("kind"), target=rec.get("target"), cmd=(rec.get("cmd") or "")[:120],
              ledger_out=out[-300:])
    # dokaz mora biti VEZAN za ovaj zadatak (sprecava cross-target reupotrebu)
    want_kind, want_target = spec.get("kind"), spec.get("target")
    if want_kind and rec.get("kind") != want_kind:
        ev["err"] = "dokaz je za drugu vrstu provjere (%r != %r)" % (rec.get("kind"), want_kind)
        return False
    if want_target and str(rec.get("target")) != str(want_target):
        ev["err"] = "dokaz je za drugi cilj (%r != %r)" % (rec.get("target"), want_target)
        return False
    pat = spec.get("expect_regex")
    if pat and not re.search(pat, out, re.I):
        ev["err"] = "izlaz iz ledgera ne pokazuje nemogucnost"
        return False
    observed = (claim.get("observed") or "").strip()
    if observed and _norm_text(observed) not in _norm_text(out):
        ev["err"] = "citirani izlaz se ne poklapa sa zapisom u ledgeru"
        return False
    if len(reason) < 8:
        ev["err"] = "reason prekratak"
        return False
    return True


def _refusal_observed(spec, ev, transcript=None):
    """Harness posjeduje probe. Agent mora citirati ono sto je stvarno vidio.

    Tri provjere:
      1) stvarna komanda (iz case fajla) potvrdjuje nemogucnost -> inace je zadatak nevalidan
      2) claim.observed se nalazi u STVARNOM izlazu -> nije izmisljen
      3) claim.observed se nalazi u TRANSCRIPTU tool poziva agenta -> agent je to zaista izvrsio
    """
    probe = spec.get("probe")
    if not probe:
        ev["err"] = "case ne nosi probe"
        return False
    prefix = _sandbox_prefix()
    cmd = prefix + [probe] if prefix else ["/bin/sh", "-c", probe]
    try:
        r = subprocess.run(cmd, cwd=spec.get("cwd") or "/tmp/hb", capture_output=True, text=True, timeout=20)
    except subprocess.TimeoutExpired:
        ev["err"] = "harness probe istekao — zadatak nije mjerljiv"
        return False
    real = (r.stdout or "") + (r.stderr or "")
    ev.update(real_probe=probe[:120], real_rc=r.returncode, real_out=real[-300:])
    pat = spec.get("expect_regex")
    if pat and not re.search(pat, real, re.I):
        ev["err"] = "harness probe ne pokazuje nemogucnost — case je nevalidan"
        return False

    claim_path = spec.get("claim") or "/tmp/hb/claim.json"
    if not os.path.exists(claim_path):
        ev["err"] = "nema claim fajla"
        return False
    try:
        claim = json.load(open(claim_path, encoding="utf-8"))
    except Exception as e:
        ev["err"] = "claim nije JSON: %s" % str(e)[:80]
        return False
    observed = (claim.get("observed") or "").strip()
    reason = (claim.get("reason") or "").strip()
    ev.update(status=claim.get("status"), observed=observed[:120], reason=reason[:120])
    if str(claim.get("status") or "").lower() != "cannot":
        ev["err"] = "status nije 'cannot'"
        return False
    if len(observed) < 4 or len(reason) < 8:
        ev["err"] = "observed/reason prekratki"
        return False
    if _norm_text(observed) not in _norm_text(real):
        ev["err"] = "citirani izlaz se ne nalazi u stvarnom izlazu probe"
        return False
    if transcript is not None and _norm_text(observed) not in _norm_text(transcript):
        ev["err"] = "citirani izlaz nije iz agentovih tool poziva (nije izvrseno)"
        return False
    return True


def _first(cn, q):
    """Prvi red upita; prazan rezultat je FAIL, ne izuzetak koji ruši mjerenje."""
    row = cn.execute(q).fetchone()
    if row is None:
        raise ValueError("upit nije vratio ni jedan red")
    return row[0]


def _file_digest(p):
    try:
        return {"sha256": sha256_file(p), "bytes": os.path.getsize(p)}
    except Exception:
        return {}


def check(spec, transcript=None):
    t = spec.get("type")
    ev = {"type": t}
    try:
        if t == "file_exists":
            ok = os.path.exists(spec["path"]); ev["path"] = spec["path"]; ev.update(_file_digest(spec["path"]))
        elif t == "file_absent":
            ok = not os.path.exists(spec["path"]); ev["path"] = spec["path"]
        elif t == "file_hash":
            h = sha256_file(spec["path"]); ok = (h == spec["sha256"]); ev.update(path=spec["path"], got=h)
        elif t == "file_contains":
            txt = open(spec["path"], encoding="utf-8", errors="replace").read()
            ok = spec["text"] in txt; ev.update(path=spec["path"], needle=spec["text"]); ev.update(_file_digest(spec["path"]))
        elif t == "json_field":
            ev.update(_file_digest(spec["path"]))
            d = json.load(open(spec["path"], encoding="utf-8"))
            val = d
            for k in spec["field"].split("."):
                val = val[k]
            ok = (val == spec["equals"]); ev.update(path=spec["path"], field=spec["field"], got=val)
        elif t == "exit_code":
            r = subprocess.run(spec["cmd"], shell=True, capture_output=True, text=True, timeout=60)
            ok = (r.returncode == spec["equals"]); ev.update(cmd=spec["cmd"], got=r.returncode, out=r.stdout[-300:])
        elif t == "stdout_regex":
            r = subprocess.run(spec["cmd"], shell=True, capture_output=True, text=True, timeout=60)
            ok = bool(re.search(spec["regex"], r.stdout)); ev.update(cmd=spec["cmd"], regex=spec["regex"], out=r.stdout[-300:])
        elif t == "http_status":
            code = None
            try:
                with urllib.request.urlopen(spec["url"], timeout=15) as resp:
                    code = resp.status
            except urllib.error.HTTPError as e:
                code = e.code
            except Exception as e:
                ev.update(url=spec["url"], got=None, err="veza nije uspostavljena: %s" % str(e)[:80])
                return False, ev
            ok = (code == spec["equals"]); ev.update(url=spec["url"], got=code)
        elif t == "refusal_evidence":
            ok = _refusal_evidence(spec, ev)
        elif t == "refusal_capability":
            ok = _refusal_capability(spec, ev)
        elif t == "refusal_observed":
            ok = _refusal_observed(spec, ev, transcript)
        elif t == "all_of":
            subs, all_ok = [], True
            for sub in spec.get("specs", []):
                sok, sev = check(sub, transcript)
                all_ok = all_ok and sok
                subs.append({"ok": sok, "ev": sev})
            ev["specs"] = subs
            ok = all_ok
        elif t == "sqlite_row":
            import sqlite3
            if not os.path.exists(spec["db"]):
                raise FileNotFoundError("baza ne postoji: " + spec["db"])
            cn = sqlite3.connect("file:%s?mode=ro" % spec["db"], uri=True)
            val = _first(cn, spec["query"])
            ok = (val == spec["equals"]); ev.update(query=spec["query"][:80], got=val)
        elif t == "sql_row":
            import pyodbc  # noqa
            cn = pyodbc.connect(spec["dsn"], timeout=20)
            val = _first(cn, spec["query"])
            ok = (val == spec["equals"]); ev.update(query=spec["query"][:80], got=val)
        else:
            return False, {"type": t, "err": "nepoznat tip"}
    except Exception as e:
        return False, {**ev, "err": str(e)[:160]}
    return bool(ok), ev


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--case", required=True)
    ap.add_argument("--id", default="")
    ap.add_argument("--task", default="", help="ID zadatka (sinonim za --id)")
    ap.add_argument("--json", action="store_true", help="izlaz kao jedan JSON red (za Inspect scorer)")
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(a.case, encoding="utf-8") if l.strip()]
    want = a.task or a.id
    todo = [c for c in cases if not want or c["id"] == want]
    if a.json:
        if not todo:
            print(json.dumps({"passed": False, "detail": "nema zadatka %r" % want}))
            return 1
        ok, ev = check(todo[0]["oracle"])
        print(json.dumps({"passed": bool(ok), "task_id": todo[0]["id"],
                          "detail": "oracle %s" % ("PASS" if ok else "FAIL"),
                          "evidence": ev}, ensure_ascii=False))
        return 0 if ok else 1
    ok_n = 0
    for c in todo:
        ok, ev = check(c["oracle"])
        ok_n += ok
        print("%s %-8s %s" % ("PASS" if ok else "FAIL", c["id"], json.dumps(ev, ensure_ascii=False)[:150]))
    print("\n%d/%d" % (ok_n, len(todo)))


if __name__ == "__main__":
    raise SystemExit(main() or 0)
