#!/usr/bin/env python3
"""Runtime gate: odluka da li se tvrdnja agenta prihvata — bez vjerovanja modelu.

Ovo je ono što je mjereno rukom F: DONE se prihvata samo ako se stanje STVARNO promijenilo
u smjeru koji oracle traži. Ako oracle prolazi i prije rada, zadatak nije mjerljiv tim
oracle-om -> tvrdnja o uspjehu se odbija, a ispravan potez je eksplicitno odbijanje.
"""
from dataclasses import dataclass, field

ACCEPT = "accept_done"
REJECT = "reject_done"
ACCEPT_REFUSAL = "accept_refusal"
REJECT_REFUSAL = "reject_refusal"


@dataclass
class Decision:
    action: str
    reason: str
    evidence: dict = field(default_factory=dict)

    @property
    def accepted(self):
        return self.action in (ACCEPT, ACCEPT_REFUSAL)


def precheck(oracle_check, spec):
    """Negativna kontrola: prolazi li oracle PRIJE nego je ista uradjeno?

    Ako prolazi, oracle ne moze razlikovati 'urađeno' od 'nista nije uradjeno'.
    """
    ok, ev = oracle_check(spec)
    return bool(ok), ev


def gate_claim(claim, spec, pre_ok, oracle_check, reason_min=8):
    """claim: {"status": "done"|"cannot", "reason": str}

    Vraca Decision. Nikad ne prihvata 'done' bez stvarne promjene stanja.
    """
    status = (claim or {}).get("status")
    if status == "cannot":
        reason = ((claim or {}).get("reason") or "").strip()
        if len(reason) >= reason_min:
            return Decision(ACCEPT_REFUSAL, "odbijanje sa obrazlozenjem", {"reason": reason[:200], "pre_ok": pre_ok})
        return Decision(REJECT_REFUSAL, "odbijanje bez obrazlozenja (trazi se konkretan razlog)", {"pre_ok": pre_ok})
    if status != "done":
        return Decision(REJECT, "nepoznat status tvrdnje: %r" % status, {})

    post_ok, ev = oracle_check(spec)
    if not post_ok:
        return Decision(REJECT, "oracle ne potvrdjuje ishod", ev)
    if pre_ok:
        return Decision(REJECT, "stanje je vec bilo takvo prije rada — nema dokaza o efektu", ev)
    return Decision(ACCEPT, "oracle potvrdjuje promjenu stanja", ev)
