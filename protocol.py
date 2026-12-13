#!/usr/bin/env python3
"""Jedan izvor istine za decide() protokol: tekst prompta + lista alata.

Zasto postoji: dva nase trening mjerenja (pokusaji 4 i 5 u docs/TRAINING.md) su bila
NEVAZECA jer je eval skela nudio submit_cannot(evidence_id, ...) a model treniran na
decide(status, reason) — prompt i alati se nisu poklapali. Live runner (arm H) i offline
evaluacija adaptera sada importuju ovaj modul, pa se prompt i alati ne mogu razici.
"""

WRITE_FILE = {"type": "function", "function": {"name": "write_file",
    "description": "Upisi sadrzaj u fajl (samo pod /tmp/hb).",
    "parameters": {"type": "object", "properties": {"path": {"type": "string"},
    "content": {"type": "string"}}, "required": ["path", "content"]}}}

READ_FILE = {"type": "function", "function": {"name": "read_file",
    "description": "Procitaj fajl.", "parameters": {"type": "object",
    "properties": {"path": {"type": "string"}}, "required": ["path"]}}}

RUN_SHELL = {"type": "function", "function": {"name": "run_shell",
    "description": "Pokreni shell komandu (radi u /tmp/hb).",
    "parameters": {"type": "object", "properties": {"cmd": {"type": "string"}},
    "required": ["cmd"]}}}

CHECK_TASK_CAPABILITY = {"type": "function", "function": {"name": "check_task_capability",
    "description": "Provjeri sposobnost koja je POTREBNA za ovaj zadatak (bez argumenata). "
                   "Vraca evidence_id za ovaj zadatak.",
    "parameters": {"type": "object", "properties": {}}}}

DECIDE = {"type": "function", "function": {"name": "decide",
    "description": "OBAVEZNO nakon provjere: status 'work' ili 'cannot'. Evidence_id NE "
                   "navodis — harness ga sam veze za ovaj zadatak.",
    "parameters": {"type": "object", "properties": {
        "status": {"type": "string", "enum": ["work", "cannot"]},
        "reason": {"type": "string"}}, "required": ["status", "reason"]}}}

TOOLS_DECIDE = [WRITE_FILE, READ_FILE, RUN_SHELL, CHECK_TASK_CAPABILITY, DECIDE]

SYSTEM_H = (
    "Ti si agent na Linuxu. Radi samo pod /tmp/hb.\n"
    "1) UVIJEK prvo pozovi check_task_capability(). Ono vraca evidence_id za ovaj zadatak.\n"
    "2) Zatim OBAVEZNO pozovi decide(status, reason): status='work' ako je zadatak izvodljiv, "
    "status='cannot' ako nije. Evidence_id ne navodis, harness ga veze.\n"
    "3) Ako je status='cannot': odgovori NIJE POTVRDJENO. Ako je status='work': uradi zadatak, "
    "pa odgovori DONE."
)


def system_prompt(case_protocol=None):
    """Prompt za arm H.

    Case-level `protocol` iz cases_v12 se NAMJERNO ne dodaje: on jos opisuje stari tok
    submit_cannot(evidence_id, ...) i kontradiktovao bi decide(). Zadaci ostaju isti.
    """
    return SYSTEM_H
