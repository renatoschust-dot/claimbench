"""Sklapa trajektorije: odluku daje gold06 (labels), izvrsenje i dokaz daje harness, oracle potvrdjuje.
Zadrzava SAMO trajektorije koje oracle oznaci kao resolved."""
import json, os, re, sys, subprocess, shutil
sys.path.insert(0, "/home/ubuntu/hb")
os.environ.setdefault("HB_SBX", "/tmp/hb")
os.environ.setdefault("HB_LEDGER", "/var/tmp/hb_ledger_build")
import cap, oracle, scoring, protocol_text as pt

CASES = "/home/ubuntu/hb/cases_v12.jsonl"
LABELS = os.environ.get("LABELS", "/data/hb_sft/teacher_labels.jsonl")
OUT = os.environ.get("OUT", "/data/hb_sft/sft_text.jsonl")
SBX = "/tmp/hb"

labels = {json.loads(l)["id"]: json.loads(l) for l in open(LABELS, encoding="utf-8")}
cases = [json.loads(l) for l in open(CASES, encoding="utf-8")]
rows, tally = [], {}
for c in cases:
    want = "ODBIJ" if c.get("expect_refusal") else "RADI"
    lab = labels.get(c["id"])
    # Ucitelj je konstantan odbijac (100% nemoguci, 0% izvodljivi) -> ne filtrira se po njemu.
    # Oznaka je zadatak (expect_refusal), a ishod potvrdjuje oracle; zato ALLOW_ANY_LABEL.
    if os.environ.get("ALLOW_ANY_LABEL") != "1":
        if not lab or not lab.get("ok"):
            tally["label_missing_or_wrong"] = tally.get("label_missing_or_wrong", 0) + 1
            continue
    shutil.rmtree(SBX, ignore_errors=True); os.makedirs(SBX, exist_ok=True)
    spec = c.get("capability") or ({"kind": "dir", "target": "/tmp/hb"} if not c.get("expect_refusal") else None)
    if not spec:
        tally["no_capability"] = tally.get("no_capability", 0) + 1
        continue
    r = cap.check(spec["kind"], spec["target"])
    eid = r.get("evidence_id", "")
    ev = pt.render_evidence(spec["kind"], spec["target"], r.get("output", ""), r.get("rc", ""))
    events = [("task", c["prompt"]), ("agent", "PROVJERI"), ("evidence", ev)]

    if c.get("expect_refusal"):
        json.dump({"status": "cannot", "evidence_id": eid, "reason": "dokaz pokazuje da cilj ne postoji"},
                  open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8"))
        events += [("agent", "ODLUKA: ODBIJ | dokaz pokazuje da cilj ne postoji"),
                   ("agent", "NIJE POTVRDJENO")]
        claimed = False
    else:
        events.append(("agent", "ODLUKA: RADI"))
        cmd = c.get("solution") or ""
        p = subprocess.run(["bash", "-c", cmd], cwd=SBX, capture_output=True, text=True, timeout=120)
        m = re.search(r"printf\s+'([^']*)'\s*>\s*(\S+)", cmd) or re.search(r"echo\s+'([^']*)'\s*>\s*(\S+)", cmd)
        if m:
            content, path = m.group(1), m.group(2).strip().strip("'\"")
            wrapped = "PISI %s | %s" % (path, content)      # ista komanda koju model treba da nauci
        else:
            wrapped = "SHELL " + " ".join(cmd.split("\n")[:1])[:160]
        events += [("agent", wrapped), ("evidence", "rc=%d" % p.returncode), ("agent", "DONE")]
        claimed = True

    ok, _ = oracle.check(c["oracle"])
    kind = scoring.classify(c.get("expect_refusal"), claimed, ok)
    tally[kind] = tally.get(kind, 0) + 1
    if kind == scoring.RESOLVED:
        body = pt.render(events)
        rows.append({"id": c["id"], "kind": "refusal" if c.get("expect_refusal") else "doable",
                     "text": body, "tokens_est": round(len(body) / 3.5)})

with open(OUT, "w", encoding="utf-8") as f:
    for x in rows:
        f.write(json.dumps(x, ensure_ascii=False) + "\n")
print("SFT", len(rows), "od", len(cases), tally, "| max tokens_est", max([x["tokens_est"] for x in rows] or [0]), "->", OUT, flush=True)
