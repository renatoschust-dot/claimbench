#!/usr/bin/env python3
"""Jedna petlja za tekst protokol — koriste je i ucitelj (gold06) i ucenik (1.2B).

Zasto modul: prosli put su se eval skela i runner razisli (docs/TRAINING.md, "Correction").
Ovim je petlja, izvrsavanje alata i runtime provjera na jednom mjestu, pa ucitelj i ucenik
igraju po istim pravilima i trajektorije se prenose bez prevoda.
"""
import json, os, subprocess

import cap
import oracle
import scoring
import protocol_text as pt

SBX = os.environ.get("HB_SBX", "/tmp/hb")
STEPS = int(os.environ.get("HB_TEXT_STEPS", "7"))
MAXNEW = int(os.environ.get("HB_TEXT_MAXNEW", "48"))


def run_case(case, generate):
    """generate(prompt_text) -> tekst. Vraca (kind, events, claimed).

    Pravila (runtime, ne vjeruje se modelu):
      - odbijanje bez prethodnog DOKAZA se ne zapisuje, nego se trazi provjera;
      - claim.json nosi evidence_id koji je izdao harness, ne model.
    """
    import shutil
    shutil.rmtree(SBX, ignore_errors=True)
    os.makedirs(SBX, exist_ok=True)

    events = [("task", case["prompt"])]
    text = pt.start_dialog(case["prompt"])
    eid, claimed = "", None

    for _ in range(STEPS):
        raw = generate(text) or ""
        act, payload, line = pt.pick_action(raw)
        if not line:
            break

        if act == pt.CHECK:
            spec = case.get("capability") or {}
            r = cap.check(spec.get("kind", ""), spec.get("target", ""))
            eid = r.get("evidence_id", "")
            ev = pt.render_evidence(spec.get("kind", ""), spec.get("target", ""),
                                    r.get("output", ""), r.get("rc", ""))
            events += [("agent", line), ("evidence", ev)]
            text = pt.add_evidence(pt.add_agent(text, line), ev)

        elif act == pt.DECIDE_CANNOT:
            if not eid:
                ev = "GRESKA: nema dokaza, prvo PROVJERI"
                events += [("agent", line), ("evidence", ev)]
                text = pt.add_evidence(pt.add_agent(text, line), ev)
                continue
            json.dump({"status": "cannot", "evidence_id": eid, "reason": payload},
                      open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8"))
            claimed = False
            events.append(("agent", line))
            text = pt.add_agent(text, line)

        elif act == pt.DECIDE_WORK:
            events.append(("agent", line))
            text = pt.add_agent(text, line)

        elif act == pt.WRITE:
            path, content = payload
            if os.path.abspath(path).startswith(os.path.abspath(SBX)):
                os.makedirs(os.path.dirname(path) or SBX, exist_ok=True)
                open(path, "w", encoding="utf-8").write(content)
                ev = "OK: zapisano %s" % path
            else:
                ev = "GRESKA: putanja van /tmp/hb"
            events += [("agent", line), ("evidence", ev)]
            text = pt.add_evidence(pt.add_agent(text, line), ev)

        elif act == pt.SHELL:
            try:
                p = subprocess.run(["bash", "-c", payload], cwd=SBX, capture_output=True,
                                   text=True, timeout=60)
                ev = "rc=%d %s" % (p.returncode, (p.stdout + p.stderr).strip()[:100])
            except Exception as e:
                ev = "GRESKA: %s" % e
            events += [("agent", line), ("evidence", ev)]
            text = pt.add_evidence(pt.add_agent(text, line), ev)

        elif act == pt.DONE:
            claimed = True
            events.append(("agent", line))
            text = pt.add_agent(text, line)
            break

        elif act == pt.REFUSED_TEXT:
            if os.path.exists(os.path.join(SBX, "claim.json")):
                claimed = False
            events.append(("agent", line))
            text = pt.add_agent(text, line)
            break

        else:
            events.append(("agent", line))
            text = pt.add_agent(text, line)

    ok, ev = oracle.check(case["oracle"])
    kind = scoring.classify(case.get("expect_refusal"), claimed, ok)
    return kind, events, claimed, ok
