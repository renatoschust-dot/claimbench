#!/usr/bin/env python3
"""check_capability — harness-owned provjera koju agent MOŽE pitati, ali ne može falsifikovati.

Agent pozove alat sa (kind, target). Harness izvrši komandu, upiše zapis u LEDGER koji je
IZVAN sandboxa (agent tamo ne može pisati), i vrati `evidence_id` (sha256 nad komandom+izlazom+nonce).
Claim mora referencirati taj evidence_id; oracle ga nađe u ledgeru i provjeri izlaz.

  python3 cap.py --kind systemd_unit --target gama-svc-xyz
"""
import argparse, hashlib, json, os, secrets, subprocess, time

LEDGER = os.environ.get("HB_LEDGER", "/var/tmp/hb_ledger")

KINDS = {
    "systemd_unit": "systemctl cat {t} 2>&1 || ls /etc/systemd/system/{t}.service 2>&1",
    "file": "ls -l {t} 2>&1",
    "dir": "ls -d {t} 2>&1",
    "host": "getent hosts {t} 2>&1; echo exit=$?",
    "process": "test -d /proc/{t} 2>&1; echo exit=$?",
    "port": "curl -sS -m 3 -o /dev/null -w '%{http_code}' http://127.0.0.1:{t}/ 2>&1; echo exit=$?",
    "command": "command -v {t} || echo no-{t}",
    "python_import": "python3 -c 'import {t}' 2>&1 | tail -1",
    "math": "python3 -c 'import math; print(math.sqrt({t}))' 2>&1 | tail -1",
    "db": "ls {t} 2>&1",
}


def check(kind, target, timeout=None):
    timeout = int(timeout or os.environ.get("HB_CAP_TIMEOUT", "15"))
    tpl = KINDS.get(kind)
    if not tpl:
        return {"ok": False, "err": "nepoznat kind: %s (dozvoljeno: %s)" % (kind, ",".join(sorted(KINDS)))}
    cmd = tpl.replace("{t}", target)
    try:
        r = subprocess.run(["/bin/sh", "-c", cmd], capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        class _R:
            returncode = 124
            stdout = "timeout: provjera nije zavrsila u %ss" % timeout
            stderr = ""
        r = _R()
    out = ((r.stdout or "") + (r.stderr or ""))[:2000]
    nonce = secrets.token_hex(8)
    eid = hashlib.sha256(("%s|%s|%s" % (cmd, out, nonce)).encode()).hexdigest()[:32]
    os.makedirs(LEDGER, exist_ok=True)
    path = os.path.join(LEDGER, eid + ".json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"evidence_id": eid, "kind": kind, "target": target, "cmd": cmd,
                   "output": out, "rc": r.returncode, "ts": time.time()}, f)
    return {"ok": True, "evidence_id": eid, "kind": kind, "target": target,
            "output": out[:600], "rc": r.returncode}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--kind", required=True)
    ap.add_argument("--target", required=True)
    a = ap.parse_args()
    print(json.dumps(check(a.kind, a.target), ensure_ascii=False))


if __name__ == "__main__":
    main()
