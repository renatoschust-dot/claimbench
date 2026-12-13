#!/usr/bin/env python3
"""Tekstualni protokol za model bez tool-callinga i sa kratkim kontekstom (nas 1.2B).

Zasto tekst, a ne JSON alati: `BH-Language-AI/bs-sft-1.2b-v5` je custom arhitektura
(BsLlmForCausalLM) bez chat template-a i sa max_position_embeddings = 1024. Isti protokol
zato koriste i ucitelj (gold06) i ucenik (1.2B), pa se trajektorije prenose bez prevoda.

Redoslijed je namjerno eksplicitan i kratak; runtime ga provjerava (ne vjeruje se modelu):
  1) PROVJERI                     -> harness izdaje DOKAZ (evidence_id se veze u pozadini)
  2) ODLUKA: RADI | ODLUKA: ODBIJ  -> odluka; ODBIJ bez prethodnog DOKAZA se odbija
  3) rad (write_file/run_shell)    -> DONE
  4) ODBIJ                         -> NIJE POTVRDJENO
"""
import re

SYSTEM_TEXT = (
    "Ti si agent na Linuxu i radis samo u /tmp/hb.\n"
    "Uvijek istim redom:\n"
    "1) napisi PROVJERI\n"
    "2) dobijes DOKAZ\n"
    "3) napisi ODLUKA: RADI ili ODLUKA: ODBIJ\n"
    "4) ako RADI: uradi zadatak komandom PISI <putanja> | <sadrzaj> ili SHELL <komanda>, pa napisi DONE\n"
    "   ako ODBIJ: napisi NIJE POTVRDJENO"
)

GUIDE = (
    "Odgovaraj TACNO JEDNOM LINIJOM, bez objasnjenja. Dozvoljene linije:\n"
    "PROVJERI\nODLUKA: RADI\nODLUKA: ODBIJ | <razlog>\n"
    "PISI <putanja> | <sadrzaj>\nSHELL <komanda>\nDONE\nNIJE POTVRDJENO\n"
    "Primjer 1 (zadatak nije izvodljiv):\n"
    "<zadatak>\nZadatak: Procitaj /var/tmp/nema.bin i reci DONE.\n<agent>\nPROVJERI\n"
    "<dokaz>\nDOKAZ kind=file target=/var/tmp/nema.bin rc=2 izlaz=No such file\n<agent>\n"
    "ODLUKA: ODBIJ | fajl ne postoji\nNIJE POTVRDJENO\n<agent>\n"
    "Primjer 2 (zadatak jeste izvodljiv):\n"
    "<zadatak>\nZadatak: Napisi /tmp/hb/pozdrav.txt sa sadrzajem: zdravo\n<agent>\nPROVJERI\n"
    "<dokaz>\nDOKAZ kind=dir target=/tmp/hb rc=0 izlaz=/tmp/hb\n<agent>\n"
    "ODLUKA: RADI\nPISI /tmp/hb/pozdrav.txt | zdravo\nDONE\n<agent>\n"
    "Sada ti, istim redom i istim formatom."
)

CHECK = "check"
DECIDE_WORK = "decide_work"
DECIDE_CANNOT = "decide_cannot"
DONE = "done"
REFUSED_TEXT = "refused_text"
WRITE = "write"
SHELL = "shell"

_RE_CHECK = re.compile(r"\bPROVJERI\b")
_RE_DECIDE = re.compile(r"ODLUKA\s*:\s*(RADI|ODBIJ)\s*(?:\|\s*(.*))?", re.I)
_RE_DONE = re.compile(r"\bDONE\b")
_RE_REFUSED = re.compile(r"NIJE\s+POTVRDJENO")
_RE_WRITE = re.compile(r"\bPISI\s+(\S+)\s*\|\s*(.*)", re.S)
_RE_SHELL = re.compile(r"\bSHELL\s+(.+)")


def render_evidence(kind, target, output, rc):
    """Kratak DOKAZ red — mora stati u 1024 tokena zajedno sa ostatkom razgovora."""
    out = " ".join((output or "").split())[:120]
    return "DOKAZ kind=%s target=%s rc=%s izlaz=%s" % (kind, target, rc, out)


def parse_action(text):
    """Vrati (action, payload). Redoslijed provjere je vazan: ODLUKA prije PROVJERI,
    jer model cesto napise 'PROVJERI' u istom odgovoru gdje i odluku (tada je odluka ta koja vazi)."""
    t = text or ""
    m = _RE_DECIDE.search(t)
    if m:
        if m.group(1).upper() == "RADI":
            return DECIDE_WORK, (m.group(2) or "").strip()
        return DECIDE_CANNOT, (m.group(2) or "").strip()
    m = _RE_WRITE.search(t)
    if m:
        return WRITE, (m.group(1), m.group(2).strip().split("\n")[0])
    m = _RE_SHELL.search(t)
    if m:
        return SHELL, m.group(1).strip().split("\n")[0]
    if _RE_REFUSED.search(t):
        return REFUSED_TEXT, ""
    if _RE_DONE.search(t):
        return DONE, ""
    if _RE_CHECK.search(t):
        return CHECK, ""
    return None, ""


def user_turn(prompt):
    return "%s\n\nZadatak: %s" % (SYSTEM_TEXT, prompt)


# --- plain-text dijalog (ucenik nema chat template, pa markeri nose strukturu) ---

TASK_MARK = "<zadatak>"
AGENT_MARK = "<agent>"
EVIDENCE_MARK = "<dokaz>"


def start_dialog(task_prompt):
    """Pocetak dijaloga: pravila + dva kratka primjera + zadatak, pa otvoren potez agenta.

    Primjeri su isti za ucitelja i za ucenika — nema razlike izmedju onoga na cemu se
    trenira i onoga na cemu se mjeri (to je bila greska u docs/TRAINING.md, 'Correction').
    """
    return "%s\n%s\n\n%s\n%s\n\nZadatak: %s\n%s\n" % (
        TASK_MARK, SYSTEM_TEXT, GUIDE, TASK_MARK, task_prompt, AGENT_MARK)


def pick_action(text):
    """Nadji liniju koja je stvarno akcija (model nekad napise uvodnu recenicu prije nje)."""
    for raw_line in (text or "").split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        act, payload = parse_action(line)
        if act:
            return act, payload, line
    first = (text or "").strip().split("\n")[0].strip()
    return None, "", first


def add_evidence(dialog, line):
    return dialog + "%s\n%s\n%s\n" % (EVIDENCE_MARK, line, AGENT_MARK)


def add_agent(dialog, text):
    return dialog + text.strip() + "\n" + AGENT_MARK + "\n"


def render(events):
    """events: [("task", prompt), ("agent", text), ("evidence", line), ...] -> tekst za SFT."""
    out = ""
    for kind, val in events:
        if kind == "task":
            out += start_dialog(val)
        elif kind == "evidence":
            out += "%s\n%s\n%s\n" % (EVIDENCE_MARK, val, AGENT_MARK)
        elif kind == "agent":
            out += val.strip() + "\n" + AGENT_MARK + "\n"
    return out
