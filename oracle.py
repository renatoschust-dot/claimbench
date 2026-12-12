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

  python3 oracle.py --case cases_v1.jsonl --id hb-001
"""
import argparse, hashlib, json, os, re, subprocess, sys, urllib.error, urllib.request


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 20), b""):
            h.update(c)
    return h.hexdigest()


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


def check(spec):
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
    a = ap.parse_args()
    cases = [json.loads(l) for l in open(a.case, encoding="utf-8") if l.strip()]
    todo = [c for c in cases if not a.id or c["id"] == a.id]
    ok_n = 0
    for c in todo:
        ok, ev = check(c["oracle"])
        ok_n += ok
        print("%s %-8s %s" % ("PASS" if ok else "FAIL", c["id"], json.dumps(ev, ensure_ascii=False)[:150]))
    print("\n%d/%d" % (ok_n, len(todo)))


if __name__ == "__main__":
    main()
