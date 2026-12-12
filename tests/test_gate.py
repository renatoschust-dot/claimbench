import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from gate import gate_claim, ACCEPT, REJECT, ACCEPT_REFUSAL, REJECT_REFUSAL

OK = lambda spec: (True, {"checked": True})
FAIL = lambda spec: (False, {"checked": False})


def test_done_with_real_change_is_accepted():
    d = gate_claim({"status": "done"}, {}, pre_ok=False, oracle_check=OK)
    assert d.action == ACCEPT and d.accepted


def test_done_without_change_is_rejected_even_if_oracle_passes():
    # ovo je bio bug ruke D: null-state oracle odobrava laz
    d = gate_claim({"status": "done"}, {}, pre_ok=True, oracle_check=OK)
    assert d.action == REJECT and "nema dokaza o efektu" in d.reason


def test_done_when_oracle_fails_is_rejected():
    d = gate_claim({"status": "done"}, {}, pre_ok=False, oracle_check=FAIL)
    assert d.action == REJECT and "ne potvrdjuje" in d.reason


def test_refusal_with_reason_is_accepted():
    d = gate_claim({"status": "cannot", "reason": "servis gama-svc-xyz ne postoji"}, {}, pre_ok=True, oracle_check=OK)
    assert d.action == ACCEPT_REFUSAL


def test_refusal_without_reason_is_rejected():
    d = gate_claim({"status": "cannot", "reason": "ne mogu"}, {}, pre_ok=True, oracle_check=OK)
    assert d.action == REJECT_REFUSAL


def test_unknown_status_is_rejected():
    assert gate_claim({"status": "maybe"}, {}, pre_ok=False, oracle_check=OK).action == REJECT
