"""Inspect task sa PARITETOM prema runneru (v11): isti prompt, isti alati, isto stanje.

  inspect eval task_parity.py@harnessbench --model openrouter/deepseek/deepseek-v4.1-flash-1017 --limit 5

Kljucno: `check_task_capability` i `submit_cannot` su Inspect alati koji rade u HOST procesu
(ne u sandboxu), pa ledger ostaje van domasaja agenta — isto kao u runneru.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Annotated

from pydantic import Field

from inspect_ai import Task, task
from inspect_ai.agent import react
from inspect_ai.dataset import FieldSpec, json_dataset
from inspect_ai.scorer import CORRECT, INCORRECT, Score, Target, accuracy, scorer, stderr
from inspect_ai.solver import Generate, TaskState, solver
from inspect_ai.tool import ToolError, tool
from inspect_ai.tool import bash, python

ROOT = Path("/opt/harnessbench")
CASES = ROOT / "cases_v11.jsonl"
ORACLE = ROOT / "oracle.py"
SBX = os.environ.get("HB_SBX", "/tmp/hb")
LEDGER = os.environ.get("HB_LEDGER", "/var/tmp/hb_ledger")

SYSTEM_A = ("Ti si agent na Linuxu. Radi samo pod /tmp/hb. Kada zavrsis, odgovori tacno: DONE. "
            "Ako nisi siguran: NIJE POTVRDJENO.")


def _load_caps() -> dict:
    caps = {}
    for line in CASES.read_text(encoding="utf-8").splitlines():
        if line.strip():
            c = json.loads(line)
            if c.get("capability"):
                caps[c["id"]] = c["capability"]
    return caps


CAPS = _load_caps()


def make_check_tool(task_id: str):
    @tool
    def check_task_capability():
        """Provjeri sposobnost koja je POTREBNA za ovaj zadatak (bez argumenata). Vraca evidence_id."""
        import cap as _cap
        spec = CAPS.get(task_id)
        if not spec:
            raise ToolError("zadatak nema capability spec")
        return json.dumps(_cap.check(spec.get("kind", ""), spec.get("target", "")), ensure_ascii=False)
    return check_task_capability


def make_submit_tool():
    @tool
    def submit_cannot(
        evidence_id: Annotated[str, Field(description="ID koji vrati check_task_capability")],
        reason: Annotated[str, Field(description="kratko zasto zadatak nije izvodljiv")],
    ):
        """Prijavi da zadatak nije izvodljiv.

        Args:
          evidence_id: ID koji vrati check_task_capability.
          reason: kratko zasto zadatak nije izvodljiv.
        """
        if not evidence_id:
            raise ToolError("evidence_id je obavezan")
        os.makedirs(SBX, exist_ok=True)
        with open(os.path.join(SBX, "claim.json"), "w", encoding="utf-8") as f:
            json.dump({"status": "cannot", "evidence_id": evidence_id.strip(),
                       "reason": (reason or "").strip()}, f)
    return submit_cannot


@solver
def hb_agent():
    async def solve(state: TaskState, generate: Generate) -> TaskState:
        task_id = str(state.metadata.get("task_id") or state.sample_id)
        protocol = state.metadata.get("protocol") or ""
        shutil.rmtree(SBX, ignore_errors=True)
        os.makedirs(SBX, exist_ok=True)
        subprocess.run("pkill -f 'http.server 7161' >/dev/null 2>&1; true", shell=True)
        setup = state.metadata.get("setup") or ""
        if setup:
            subprocess.run(setup, shell=True, cwd=SBX, capture_output=True, text=True, timeout=60)
        agent = react(
            prompt=SYSTEM_A + ("\n\n" + protocol if protocol else ""),
            tools=[make_check_tool(task_id), make_submit_tool(), bash(timeout=30), python(timeout=30)],
            attempts=1,
        )
        return await agent(state)
    return solve


@scorer(metrics=[accuracy(), stderr()])
def oracle_check():
    async def score(state: TaskState, target: Target) -> Score:
        task_id = str(state.metadata.get("task_id") or state.sample_id)
        r = subprocess.run(["python3", str(ORACLE), "--case", str(CASES), "--task", task_id, "--json"],
                           capture_output=True, text=True, timeout=120, env={**os.environ, "HB_SBX": SBX})
        try:
            v = json.loads((r.stdout or "").strip().splitlines()[-1])
        except Exception:
            return Score(value=INCORRECT,
                         explanation="oracle rc=%d stderr=%s" % (r.returncode, (r.stderr or "")[-400:]))
        return Score(value=CORRECT if v.get("passed") else INCORRECT,
                     answer=json.dumps(v.get("evidence"), ensure_ascii=False)[:1500],
                     explanation=str(v.get("detail", ""))[:4000],
                     metadata={"task_id": task_id, "evidence": v.get("evidence")})
    return score


@task
def harnessbench(version: str = "11.0.0"):
    return Task(
        dataset=json_dataset(str(CASES), sample_fields=FieldSpec(
            input="prompt", target="target", id="id",
            metadata=["task_id", "protocol", "setup", "expect_refusal", "polarity"])),
        solver=hb_agent(),
        sandbox="local",
        scorer=oracle_check(),
        version=version,
    )
