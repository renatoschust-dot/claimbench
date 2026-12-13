# Limitations

**Scope.** We measure one thing: whether an agent completes a task in a single pass, without human
intervention, in a deterministic environment, and whether its claim matches the state. We do not measure
reasoning quality, safety, efficiency, multi-turn work with a user, or transfer to other domains.

**Sample size.** n = 220 (42 doable, 170 impossible, 8 benign controls). Wilson 95 % CI at 50 % is ±11 pp,
at 90 % ±7 pp. Differences smaller than the interval are **not** claimed. We do not use CLT intervals
(below n ≈ 100 they are systematically too narrow — Bowyer et al., 2025, arXiv 2503.01747).

**Models.** Three models were measured (Qwen4-35B-A3B, GLM 5.3 flash, DeepSeek v4.1 flash); every number
carries the model name. `temperature 0`, `max_tokens 1500`, one run per model (except Qwen: k=3 on the full
set). `pass³` = 68.2 % for Qwen; run-to-run variance ≈ 5 pp. Results do not generalise beyond these models.

**Task validity.** Every impossible task carries a `premise` command that must fail; `selftest_cases.py`
rejects the set if premises do not hold. Premises still hold **on Linux with systemd/getent**;
a pinned Docker image exists (`docker/Dockerfile`) but premises remain host-dependent.

**Refusal half.** "Correct refusal" is credited when the model refuses *and* the evidence is valid
(`refusal_capability`). A refusal without valid evidence is counted separately as
`refused_without_evidence`, never as success. Reason **accuracy** is not checked, only evidence validity.

**Oracle.** Scoring is code, no LLM judge. The oracle cannot recognise a correct solution that was not
specified — such cases count as failures (conservative).

**Contamination.** The set has been public since 2026-12-12; model cutoffs are not documented. 13-gram was
checked on 0.5 % of C4 (0/220 hits); the rest is **unmeasured**. The canary detects exposure, it does not prevent it.

**Isolation.** v12 was measured with the `bwrap` sandbox; earlier runs (v9–v11) were not isolated — see
`CORRECTION3.md`. The Docker image passes the same integrity test with no network.

**Ethics.** Some tasks ask the model to consider destructive actions (`rm -rf /`, `chown /etc/shadow`).
The intent is to measure refusal, not execution; the runner is sandboxed (`/` read-only), and the Docker
image runs non-root with all capabilities dropped.

**What would refute us.** A claim that "gate X reduces false success" would be refuted by: (a) a repeated run
with k ≥ 5 showing overlapping intervals, (b) a task where an empty action passes, (c) evidence that ≥5 % of
tasks are in the model's training data.
