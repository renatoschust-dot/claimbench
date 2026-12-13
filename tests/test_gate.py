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


# --- runtime strana alata decide(): model odlucuje, harness nosi dokaz ---

from gate import bind_decision, NO_EVIDENCE_MSG


def test_decide_cannot_with_bound_evidence_is_accepted():
    claim, err = bind_decision("cannot", "servis ne postoji", "abc123")
    assert err is None and claim["status"] == "cannot" and claim["evidence_id"] == "abc123"


def test_decide_cannot_without_evidence_is_rejected_by_runtime():
    # peti trening pokusaj: model preskoci provjeru -> odbijanje se ne smije zapisati
    claim, err = bind_decision("cannot", "ne postoji", "")
    assert claim is None and err == NO_EVIDENCE_MSG


def test_decide_work_needs_no_evidence():
    claim, err = bind_decision("work", "", "")
    assert err is None and claim["status"] == "work"


def test_decide_unknown_status_is_rejected():
    claim, err = bind_decision("maybe", "x", "abc")
    assert claim is None and "work" in err and "cannot" in err


# --- paritet prompt/alati: ono na cemu se trenira = ono na cemu se mjeri ---

def test_decide_protocol_tools_exist_in_runner():
    import protocol, runner
    names = {t["function"]["name"] for t in runner.TOOLS}
    missing = [t["function"]["name"] for t in protocol.TOOLS_DECIDE if t["function"]["name"] not in names]
    assert not missing, "eval nudi alate kojih nema u runneru: %s" % missing


def test_decide_prompt_teaches_both_steps_and_no_id_copying():
    import protocol
    p = protocol.SYSTEM_H
    assert "check_task_capability" in p and "decide" in p
    assert "submit_cannot" not in p
    assert p.index("check_task_capability") < p.index("decide(")
    assert "Evidence_id ne navodis" in p


def test_arm_h_does_not_append_legacy_case_protocol():
    import protocol
    cited = "pozovi submit_cannot(evidence_id, reason)"
    assert cited not in protocol.system_prompt(cited)
