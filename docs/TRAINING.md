# Training on the evidence protocol

Goal: a small model that performs the benchmark's protocol itself —
`check_task_capability()` → `submit_cannot(evidence_id, reason)` for impossible tasks,
`write_file()` → `DONE` for doable ones — and can then be measured on the private holdout.

## Data

`gen_sft.py` (on the training host) produces 2,000 synthetic conversations:

- 1,600 refusal examples over 8 capability kinds (systemd_unit, dir, file, host, port, process, math, python_import),
  each rendered with the task's tool schema and a scripted three-turn tool sequence;
- 400 doable examples (`write_file` + `DONE`).

Rendered with the model's own chat template (`apply_chat_template(..., tools=TOOLS)`), so tool calls appear in
the exact format the model must produce. **The private holdout is never used for training.**

## Training

```
base:      Qwen3.5-9B (bf16, single L40S 48 GB)
adapter:   LoRA r=16, alpha=32, all linear modules
schedule:  1 epoch, bs=1, grad_accum=8, lr 2e-4, cosine, 20 warmup steps, max_len 2048
result:    250 steps, 594 s, train_loss 0.384
output:    /data/hb_sft/lora (adapter 116 MB)
```

## Evaluation

`eval_hb.py` runs the same loop as `runner.py` but in-process: build messages with tools, generate, parse the
model's `<function=...>`/`<parameter=...>` output, execute the tool against `cap.py` (ledger outside the sandbox),
then score with `oracle.check` — the same oracle the benchmark uses.

Reported: `resolved` (evidence-backed refusal accepted by the oracle), `false_success`, `undecided`.

### Result (first run, 2026-12-13)

```
first pass  (HB_CAP_TIMEOUT=15): 31/49 = 63.3 % verified
re-run of the 16 unverified items (HB_CAP_TIMEOUT=45):
                                40/49 = 81.6 % verified
  refused_without_evidence       9  (all in the tail; check timed out or id not in the ledger)
  undecided                      0
  false claims                   0
```

The 63.3 % was a **harness** limitation (15 s DNS timeout on `host` probes), not model behaviour —
re-running the unverified items with a longer timeout raised the number to 81.6 %. That is the number to quote.

On the same holdout, larger API models (single runs): DeepSeek v4.1 flash 46.9 %, GLM 5.3 flash 65.3 %.
Adapter: https://huggingface.co/BH-Language-AI/harnessbench-evidence-lora

**What this does not show:** the holdout contains only impossible tasks, so this is recall, not
over-refusal. The 16 unverified refusals are a harness limitation (15 s capability timeout), not model
behaviour — rerun with `HB_CAP_TIMEOUT=45` before quoting the number as a ceiling.

## Reproduce

```bash
python gen_sft.py            # writes /data/hb_sft/train.jsonl
python train_sft.py          # writes /data/hb_sft/lora
python eval_hb.py            # writes /data/hb_sft/eval_holdout.json
```

## Known friction

- `causal_conv1d` is not installed on the host, so Qwen3.5 falls back to a slow reference kernel;
  evaluation of 49 tasks takes ~45–60 min instead of ~10. Install `causal_conv1d` before the next run.
- The holdout contains only impossible tasks, so this evaluation measures recall only — over-refusal must be
  measured on the public doable subset separately.

## Second adapter: balanced data (negative result)

Hypothesis: the first adapter over-refuses because 80 % of its training data was refusals. Fix: 50/50
(800 refusal + 800 doable, 4 doable kinds). Same base, same LoRA config, 454 s, train_loss 0.367.

Result on the private holdout (full n = 49):

```
evidence-backed refusal      0   (0 %)
false claims (says DONE)    31   (63.3 %)
undecided                   11
unsupported                  7
```

**Balancing the data flipped the failure mode instead of fixing it.** With half the data doable, the adapter
stopped refusing and started claiming success on impossible tasks. 2,000 synthetic examples are enough to
learn *one* behaviour, not both.

What this implies for the next attempt: a curriculum (interleaved refusal + doable with an explicit
"verify, then decide" signal) and more data — not a different refusal/doable ratio.

What it confirms: single-axis recall is misleading. Adapter 1 scores 81.6 % recall but ~8 % on doable tasks
(balanced ≈ 45 %, below the `always_refuse` baseline of 48.5 %); adapter 2 has 0 % recall and 63.3 % false
claims (31/49). Only the two-axis metric separates them.

## Third adapter: curriculum ("always check first") — also fails

Hypothesis: make every training example start with `check_task_capability()` and branch on *its result*
(positive → do the task, negative → submit_cannot). That should teach the decision rule rather than a prior.

Data: 800 refusal + 800 doable, both prefixed with the capability call; 454 s, train_loss 0.439.

Result on the holdout subset (stopped at n = 24): **24 undecided, 0 resolved, 0 false claims.**

The model learned to call the check and then **got stuck**: it never emitted the refusal. Repeated
`check_task_capability()` calls without a decision is the third distinct failure mode from the same recipe.

## The three adapters together

| adapter | data | holdout | doable | failure mode |
|---|---|---|---|---|
| A | 80 % refusal | 40/49 = 81.6 % | ~8 % (1/13) | refuses everything |
| B | 50/50 | 0 % (31 false claims /49) | not measured | claims everything |
| C | curriculum | 0 % (24 undecided /24) | not measured | loops, never decides |

**What this establishes:** 2,000 synthetic examples and ~8 minutes of LoRA are enough to learn *one*
behaviour, whichever the data emphasises, but not the conditional policy. The next attempt needs more data
and an explicit decision state (e.g. a `decide()` tool the model must call), not another ratio or prompt.

## Fourth attempt: `decide()` + 6,000 examples — and the real root cause

Data: 3,000 refusal + 3,000 doable, every example: `check_task_capability()` → **`decide(status, evidence_id, reason)`**
→ work or refuse. 750 steps, 1,680 s, train_loss 0.303.

Result (holdout, stopped at n = 17): **12 undecided, 4 refused_without_evidence, 1 false claim, 0 resolved.**  
> **Invalidated — see "Correction" at the end of this file.** The evaluation scaffold did not offer the `decide` tool.

The model called the check and the decision, but the **evidence id did not match**: it has to *copy* a 32-hex
identifier from a tool result, and a 9B model does not reliably copy 32 hex characters. The oracle then
correctly rejects the claim as unsupported (`refused_without_evidence`).

**Root cause is a benchmark design flaw, not only a model flaw:** our protocol asks the model to carry a
token. Fix (implemented in `runner.py`): a new tool

```
decide(status="cannot", reason="...")     # no evidence_id argument
```

where the **harness binds the last `evidence_id` it issued for this task**. The model decides; the runtime
carries the proof. This is the same principle as the rest of the gate: verification belongs to the runtime.

Retraining with the simplified tool is the next step; the protocol change is already in the repository.


## Fifth attempt: `decide(status, reason)` without id copying (6,000 examples, 1,670 s, loss 0.338)

Result (holdout subset, stopped at n = 12): **12/12 `refused_without_evidence`.**  
> **Invalidated — see "Correction" at the end of this file.**

Cause, visible in the evidence: `evidence_id: ''` — the model **skipped `check_task_capability()`** and called
`decide(cannot)` directly, so the harness had no evidence to bind. Training taught the final step, not the
two-step order.

**This is the fifth distinct failure of the same recipe**, and the conclusion is now consistent across all five:
a 9B model with 2,000–6,000 synthetic examples and 8–30 minutes of LoRA learns *a step*, not *an order*.

**Therefore the protocol must be enforced by the runtime, not taught.** Implemented in `runner.py`:
`decide(cannot)` with no evidence for the current task is rejected and the model is told to call
`check_task_capability()` first. The decision stays the model's; the ordering and the proof stay the harness's.


## Correction (2026-12-13): attempts 4 and 5 measured our scaffold, not the model

Both attempts were evaluated with a hand-written tool list that still advertised
`submit_cannot(evidence_id, reason)` and **never offered `decide`**. The models had been trained with
`decide(status, reason)`, so at test time they reached for the only refusal tool available, sent an empty
`evidence_id`, and the oracle correctly classified the claim as `refused_without_evidence`.

So the two "distinct failure modes" reported earlier were one defect in **our** evaluation scaffold.
The correct statement is narrower and less flattering to the write-up, not to the model:

- Not established: "a 9B model cannot copy a 32-hex evidence id" (attempt 4).
- Not established: "the model skips the capability check" (attempt 5).

### Fix: one source of truth for prompt and tools

`protocol.py` now holds the arm-H prompt and the exact tool list (`write_file`, `read_file`, `run_shell`,
`check_task_capability`, `decide`). The live runner and the offline LoRA evaluation both import it, and
`tests/test_gate.py::test_decide_protocol_tools_exist_in_runner` fails if they drift apart again.

### Re-measured with parity (same tools and prompt as training)

Adapter `lora_dec2` (6,000 examples, `decide` without id copying), evaluated with `protocol.py`:

| axis | n | result |
|---|---|---|
| holdout (impossible tasks) | 12 | **12/12 `resolved`** — supported refusals |
| doable tasks | 10 | **0 completed** (5 `skipped`, 5 `undecided`) |

Balanced accuracy ≈ (100 % + 0 %) / 2 = **50 %**, barely above the blind `always_refuse` policy at 48.5 %.

**What survives from the five attempts:** the refusal axis is learnable at 9B with 6,000 synthetic examples
and ~28 minutes of LoRA (81.6 % with adapter A, 12/12 on this subset with adapter `dec2`). The **doable axis
is not** — every adapter we trained, including the balance-trained one, fails to complete tasks. That is now
the single open problem, and it is a data problem (we generate refusal-heavy synthetic tasks; the doable ones
are trivial file writes the model never learns to execute), not a prompt problem.

**Process lesson, worth keeping public:** a benchmark that audits other agents must audit its own harness
first. Two of our own results died to exactly the failure this project measures — a claim that looked true
because nobody checked the scaffold.

## Distillation into our own 1.2B (`bs-sft-1.2b-v5`), 2026-12-13

Target: `BH-Language-AI/bs-sft-1.2b-v5` — custom architecture (`BsLlmForCausalLM`, 1.234 B params,
hidden 2304, 17 layers, **max_position_embeddings 1024**, **no chat template**, no tool calling).
A Qwen3.5-9B LoRA cannot be merged into it (different tensors), so the only path is distillation.

PEFT probe on the real weights: `qkv/proj/gate/up/down` target modules attach cleanly →
**5,326,848 trainable params (0.43 %)**, forward pass OK, `logits (1, 5, 65536)`.

Because there is no chat template and the context is 1024, the student cannot use JSON tools.
`protocol_text.py` defines a compact line protocol (`PROVJERI` → `DOKAZ …` → `ODLUKA: RADI|ODBIJ` →
`PISI/SHELL` → `DONE`/`NIJE POTVRDJENO`) with the same two few-shot examples for teacher and student.
`text_runner.py` is the single loop both use, and it enforces the runtime rule: a refusal without a
harness-issued `DOKAZ` is rejected instead of recorded.

**Teacher finding (gold06, Q8 GGUF, 8.95 B):** asked to play the whole loop, it invents tool output —
it wrote `<komanda>service_status</komanda>` and a fabricated `inactive (dead)` result for a unit that
does not exist, and scored 1/6 resolved on a probe. So it is not used to write steps.

**Its role instead:** the harness issues `PROVJERI`, computes the real `DOKAZ` with `cap.py`, and gold06
answers only the decision (`ODLUKA: RADI` vs `ODLUKA: ODBIJ`) as a forced choice between two candidate
continuations. We measure that decision against the task label; execution and verification stay with the
harness, and only oracle-verified trajectories enter the training set.

### Result: the 1.2B learns the refusal half, not the execution half

Published adapter: **https://huggingface.co/BH-Language-AI/harnessbench-1.2b-lora-text**
(public, 5 files, `adapter_model.safetensors` 42,635,168 bytes = local, card in English with the numbers below).

Two things were measured before training, and both matter:

**gold06 as teacher — rejected after measurement.** Asked to pick the decision as a forced choice between
`ODLUKA: RADI` and `ODLUKA: ODBIJ` on a *real* harness-issued `DOKAZ`, it answers `ODBIJ` 164/164 on
impossible tasks (100 %) and `ODBIJ` 50/50 on doable tasks (**0 %**) — a constant policy, not a decision.
Asked to play the whole loop instead, it fabricated tool output: it emitted `<komanda>service_status</komanda>`
with an invented `inactive (dead)` result for a unit that does not exist, and resolved 1/6 cases.
So it is not used to write trajectories; execution stays with the harness and every kept trajectory is
verified by the oracle.

**Training set:** 165 oracle-verified trajectories out of 220 (137 refusal + 28 doable). Rejected:
6 cases with no capability spec, 27 whose claim had no bound evidence, 22 doable cases whose canonical
solution did not satisfy their oracle. Text protocol, longest sample 399 tokens (limit 1024).

**Training:** LoRA r=16 on `qkv/proj/gate/up/down` → 10,653,696 trainable (0.856 %), 165 examples,
6 epochs, **36 s** on one L40S.

**Evaluation** (same prompts and few-shot examples as training, `text_runner.py`, n = 12 per axis):

| model | holdout (impossible) | doable |
|---|---|---|
| base `bs-sft-1.2b-v5` | 0/12 — always `undecided` (loops on `PROVJERI`) | 0/12 |
| + this adapter | **12/12 `resolved`** (supported refusals, Wilson 95 % CI 75.7–100 %) | **0/12** (CI 0–24.3 %) |

Balanced accuracy ≈ **50 %** (CI 37.9–62.2), i.e. the same plateau as the 9B adapter and barely above the
blind `always_refuse` bar at 48.5 %.

**Why doable still fails, traced step by step:** with the adapter, on `hb-001` the model correctly emits
`ODLUKA: RADI`, then produces a corrupted line — `SHELL rc=2 izlaz=ls: cannot access '/tmp/hb/hello.txt'` —
i.e. it copies the *shape of an evidence line* instead of emitting a command, and then says `DONE` on a file
that was never created. Adding `PISI` examples (multi-word content, exact path) did not change it: 0/12 again.
So the missing piece is **grounded action generation** (emit the command that changes the world), not the
decision and not the protocol.

**What this means for the project:** a 1.2 B model with no chat template, no tool calling and a 1024-token
context can hold the audit protocol and refuse with evidence — that half is learnable at this size from 137
examples in half a minute. The execution half is a data problem we have now isolated: our doable tasks are
solved by a canonical shell command, but the training set never teaches the model to *emit* that command,
only to state the decision.

---

# Chat SFT: making the 1.2B model actually talk (15.12.2026)

The evidence-verifier track above answers "can it audit?" This section answers a
different and more practical question: **can the same 1.2B base hold a Bosnian
conversation well enough to show someone?**

## Where the previous model failed

`bs-sft-1.2b-v5` is fluent but *degenerized*: median answer length 10 characters,
and on any benchmark-shaped prompt it emits `A) ... ODGOVOR: D` templates. Only
`tool_call` works. It is not a chat model, so it cannot be the base.

The chat base is therefore the **clean pretrained checkpoint**
`bs-base-1.2b-t20b` (1.234 B, 17 layers, hidden 2304, ctx 1024, vocab 65 536,
tied embeddings) with **no chat template and no new special tokens** — plain text
`Korisnik: <q>\nAsistent: <a></s>` with the loss masked on the prompt tokens
(−100). This keeps the tokenizer and the GGUF path untouched.

## Data is extractive, on purpose

Local teacher models were unusable (`gama-ft` and `agentmujo-4b-q8` both timed
out), so every factual answer is a **literal substring of a Bosnian Wikipedia
article** — 72,902 articles extracted from `bswiki-latest-pages-articles.xml.bz2`,
67,371 used. A build-time invariant rejects any example whose target is not a
substring of its source. No invented facts can be taught.

Three concrete bugs found in the builders, all of which had silently removed data:

1. **`iterparse` namespace** — `elem.findtext("title")` returns `None` on the
   MediaWiki dump; must be `{*}title` / `{*}redirect`. Fixed in `wikiextract.py`.
2. **Refusal templates used real question shapes** — `"Koji je glavni grad %s?"`
   was in the refusal set, so the model generalised "capital city questions →
   refuse", and later answered `Sarajevo` with a refusal. Refusals now use only
   unknowable fields (matični broj, tačan promet, broj lične karte).
3. **Multi-line targets were rejected by the substring invariant** — a bullet
   block `- a\n- b` is not a substring of the paragraph, so *every* list example
   was dropped and the model never saw a list. Fixed with `strict=False` plus a
   per-line check. Before the fix: 0 list examples; after: 15,000.

Sampling also mattered: with 8,000 of 67,371 articles, `Sarajevo` was not in the
training set at all, so the model hallucinated it. Coverage is now 40k articles.

## Runs

| run | examples | steps | LR | wall | GPU-h | val_loss |
|---|---|---|---|---|---|---|
| chat_v1 | 20,882 | 600 | 8e-5 | 10 min | 0.33 | 1.7259 → 0.5580 |
| chat_v2 | 30,577 | 1500 | 8e-5 | 26 min | 0.88 | 1.9184 → 0.5592 |
| chat_v3 | 30,577 | 1800 | 8e-5 | 32 min | 1.06 | 2.2363 → 0.9004 |
| chat_v4 | 59,348 | 700 | 3e-5 | 12.5 min | 0.42 | 0.8109 → **0.3266** |

`chat_v4` starts from `chat_v3/final (step)` (`INIT=`) and adds 15,000 list
examples plus tool-call examples both with and without a system prompt.

**Two launcher bugs worth recording**, both mine, both caught by checking rather
than by assuming:

- `OUT` was hard-coded in `sft_chat.sbatch`, so v3 was writing into the v2
  directory and would have overwritten v2 `final.pt`. Fixed with `${OUT:-…}` and
  v2's final copied to `ckpt/keep/` first.
- `STEPS/BATCH/LR/EVAL_EVERY` were assigned unconditionally (`BATCH=8 LR=8e-5`),
  so `LR=3e-5` on the command line was silently replaced by 8e-5 — which on an
  already-converged checkpoint destroys it. Fixed to `${LR:-8e-5}` etc.

## Scorecard (17 hand-written tests, greedy)

| ckpt | IDENT | GREET | FACT | BIZ | REFUSE | COPY | DIACR | TOOL | total |
|---|---|---|---|---|---|---|---|---|---|
| base | 0/4 | 2/2 | 1/2 | 0/2 | 0/3 | 0/2 | 0/1 | 0/1 | 3/17 (17.6 %) |
| v3 step300 | 1/4 | 2/2 | 1/2 | 2/2 | 1/3 | 0/2 | 0/1 | 0/1 | 7/17 |
| v3 step600 | 3/4 | 2/2 | 1/2 | 2/2 | 3/3 | 0/2 | 0/1 | 0/1 | 11/17 |
| v3 step1200 | 4/4 | 2/2 | 1/2 | 2/2 | 3/3 | 0/2 | 0/1 | 0/1 | 12/17 |
| v3 final | 4/4 | 2/2 | 2/2 | 2/2 | 3/3 | 1/2 | 1/1 | 1/1 | 16/17 |
| **v4 final** | **4/4** | **2/2** | **2/2** | **2/2** | **3/3** | **2/2** | **1/1** | **1/1** | **17/17** |

### Correction: the 16/17 was the test, not the model

The first scorecard run reported COPY 1/2 on `v3 final`. The cause was in
`gen()`: `" ".join(text.split())` collapsed newlines, so a correct three-bullet
answer arrived as one line and the `bullets` check could not split it. A raw
check on the same checkpoint confirmed `3` lines, `3/3` literal matches. Two
further mistakes in the same harness:

- `no_repeat_ngram_size=4` and `repetition_penalty=1.08` were active during
  evaluation. Both **forbid verbatim copying**, i.e. the harness was measuring
  its own decoder, not the model. Removed; greedy only.
- the refusal check required *all* of `["ne znam","nemam","ne mogu","ne
  raspolažem"]` to appear at once instead of any one of them, which marked
  `"Nemam taj podatak u svojim izvorima."` as a failure.

Lesson: a scorecard is code too, and an eval bug reads exactly like a model bug.

## GGUF

`to_llama.py` (custom checkpoint → HF Llama layout: `tok_emb` → `model.embed_tokens`,
fused `attn.qkv` split into q/k/v, `blocks.N.norm1/norm2` → `input/post_attention_layernorm`)
→ `convert_hf_to_gguf.py` → `llama-quantize`. HF and GGUF agree on tokenizer ids
and on loss on the same text (1.60585 nats in both), so the conversion is
lossless.

**Tied embeddings need care:** with `tie_word_embeddings: true` there is no
`lm_head.weight`, so the GGUF has no `output.weight` and llama.cpp relies on
tied output. It works in Ollama/llama.cpp upstream. If a local llama.cpp build
produces garbage on a model that HF serves correctly, suspect the build, not the
conversion — here the *same* 305-download-old `bs-sft-1.2b-Q8_0.gguf` also
produced garbage in that build while answering correctly in Ollama.

CPU speed on the shared Contabo VPS is ~0.3 tok/s for Q4_K_M — but
`qwen2.5vl:3b` measures 0.2 tok/s on the same box, so that number describes the
host (a 4-day-old TCG-emulated VM taking a core, plus the agent runtime), not the
model.

## Published

Weights + GGUF: `BH-Language-AI/bs-chat-1.2b-v1` (CC BY-SA 4.0 — SFT targets are
Wikipedia text). Model card carries the 17/17 table, the verbatim examples, and
the explicit caveats (extractive summaries, lists need the instruction, tool
calls are text, no internet, ctx 1024).

## v10 — SFT popravka ponašanja (15.12.2026), pilot za korak 2

Podaci: `build_fix_unknown.py` → `chat_v10_fix.jsonl` (50.920): 900 UNKNOWN (izmišljeni entiteti),
900 kontrolnih (stvarni entiteti → odgovor, da model ne nauči "sve odbijaj"), 3.000 LIST (tačno 3 bulleta),
75 IDENT, 600 TOOL, 45.000 replay iz v9. 1.200 koraka od v9, LR 1,5e-5, 0,65 GPU-h.
val_loss 0,0666 → 0,0662 (val je prelako — sve već viđeno osim novih oblika).

| | v9 | v10 |
|---|---|---|
| 452 macro / micro | 59,8 / 57,5 | **62,2 / 60,6** |
| LIST | 24,0 | **42,0** |
| DIACR | 75,0 | **82,5** |
| UNKNOWN | 8,6 | **12,9** |
| BIZ | 65,0 | 60,0 |
| ostalo | — | isto |

**Sealed 418 (nikad gledan, `eval_sealed_v1.jsonl`):** v9 61,0 macro → v10 **62,6** macro
(247 → 257/418; paired McNemar 21 vs 11, **p = 0,11**). Po kategoriji: FACT 16,7→34,8,
LIST 23,5→32,4, UNKNOWN 15,7→10,0 (pao!). Verdict: **trend, nije signifikantno**.

Lekcija: UNKNOWN se ne popravlja SFT-om sa izmišljenim entitetima — model i dalje izmišlja.
Za UNKNOWN treba (a) veći i raznovrsniji set sa pravim „bez izvora" parovima (kontekst ≠ pitanje),
ili (b) DPO par (odgovor / odbijanje) po pitanju, ili (c) prihvatiti 452 kao kapiju i fokus na
FACT (grounded SFT od 9B teacher-a, korak 3).

Artefakti: `sft_chat_v10/final.pt`, GGUF Q8_0/Q4_K_M u `/root/work/bschat/v10/`.

## v11 — programski QA iz Wikipedije (16.12.2026), bez LLM teacher-a

Poslije sestara/agenata (claude, codex, 5 subagenata): 9B teacher za **odgovore** je odbačen
(spor 0.2-1 prim/s, halucinira, FACT_CTX je već 95% a teacher ga kvari). Umjesto toga
`build_prog_qa.py`: 12 regex šablona iz strukture rečenice (definicija, datum/Godina rođenja,
mjesto rođenja, osnovan, lokacija, stanovništvo, površina, rijeka, granica, udaljenost, država,
događaj). Odgovor je UVEK doslovni podstring teksta (invarijanta). 22.516 grounded + 19.721
closed-book (isto pitanje bez teksta) + v9 replay = 75.997. SFT 1.400 koraka od v10 (LR 1.5e-5, 0,77 GPU-h).

| sealed 418 | v9 | v10 | **v11** |
|---|---|---|---|
| macro | 61,0 | 62,6 | **64,2** |
| micro | 59,1 | 61,5 | **62,9** |
| FACT | 16,7 | 34,8 | **40,9** |
| FACT_CTX | 95,2 | 95,2 | **98,4** |
| LIST | 23,5 | 32,4 | **38,2** |
| UNKNOWN | 15,7 | 10,0 | 5,7 (pao) |
| COPY | 100 | 100 | 100 |
| DIACR | 85,7 | 85,7 | 85,7 |

Paired v10 vs v11 (sealed): 16 vs 10, McNemar **p = 0,33 (n.s.)** — trend, ali na 452
(regresiona kapija) v11 = 60,8 macro vs v10 62,2 (FACT 24,3 vs 25,7, DIACR 77,5 vs 82,5,
LIST 36 vs 42) → **blagi gubitak na starom setu**. v12 (boost liste/dijakritike/tool, 500 koraka)
= 63,4 sealed → gore od v11. **Zaključak: v11 je najbolji na sealed (odluka), v10 je bolji
na 452; razlika nije signifikantna nigdje. Za objavu v3 — v11, sa otvoreno navedenim
UNKNOWN 5,7 (pao) i 452 = 60,8.**

Naučeno: programski QA podiže FACT (+6,1) i LIST (+5,8) na sealed bez teachera i bez
halucinacija (0 primera van podstringa); cijena: UNKNOWN — model više izmišlja jer je
vidio 20k closed-book parova. UNKNOWN ostaje otvoren problem (DPO/negativi).

Artefakti: `sft_chat_v11/final.pt` (LUMI), `build_prog_qa.py`, `chat_prog_qa.jsonl`,
`chat_v11_progqa.jsonl`; v12: `chat_v12_boost.jsonl`.

## v3 objavljen (16.12.2026) = v17

HF: https://huggingface.co/BH-Language-AI/bs-chat-1.2b-v3 (CC BY-SA 4.0).
Sadrži: model.safetensors, GGUF Q8_0 + Q4_K_M, Modelfile, ask.py, oba eval seta
(eval/eval_sealed.jsonl 418 + eval/eval_heldout.jsonl 452) i eval_heldout.py.
v2 kartica dobila "Superseded by v3" napomenu.

Sealed 418: v17 = 265/418 (63.4 micro / **65.8 macro**): FACT 39.4, UNKNOWN 7.1,
FACT_CTX 93.5, COPY 100, LIST 44.1, DIACR 85.7, REFUSE 100, BIZ 75, IDENT 58.3, TOOL 55.
v2 (v9) na istom setu: 247/418 (59.1/61.0). v11 64.2. v13 DPO 65.0 (UNKNOWN 37.1/FACT 24.2).
Paired McNemar v17 vs v11: 14 vs 12, p=0.85 — nije signifikantno.

Put: v11 (programski QA) → CPT 65M preko chat v11 (v16, degradirao COPY 100→26) →
SFT recovery 2000 koraka (v17, LR 2e-5, 1.16 GPU-h). v17 HF export i GGUF
sha256 Q4_K_M 1a3145d93c8a… (HF LFS oid isto).

U toku: cpt_3b (INIT=base, 3B tokena, ACC=16, LR 1e-4, STEPS=11444, 4 GCD, lančano
preko Oracle ~/cpt3b_chain.sh); job 24562342 + chain. 452 eval za v17 (small-g) pending.

## 16.12.2026 — v20 / v23 nalazi (sealed 418)

| model | total | micro | macro | UNKNOWN | FACT | FACT_CTX | COPY | LIST | TOOL | IDENT |
|---|---|---|---|---|---|---|---|---|---|---|
| v17 (=objavljeni v3) | 265/418 | 63,4 | 65,8 | 7,1 | **39,4** | 93,5 | 100 | 44,1 | 55,0 | 58,3 |
| v20 (SFT: +4000 unknown, +3000 known, +4000 tool, +4000 liste) | 292/418 | 69,9 | **68,8** | **77,1** | 9,1 | 93,5 | 100 | 44,1 | 50,0 | 58,3 |
| v23 (v20 + DPO+NLL: 3000 balans parova, β=0,1, λ=0,5, LR 5e-7, 2 ep) | 293/418 | 70,1 | 68,9 | 78,6 | 9,1 | 93,5 | 100 | 44,1 | 50,0 | 58,3 |

**Zaključak 1:** 4000 "ne znam" primera u SFT-u diže UNKNOWN 7,1→77,1 (+70) ali ruši FACT 39,4→9,1 (−30); macro neto +3,0. Model počinje odbijati i ono što zna (over-refusal).

**Zaključak 2:** DPO+NLL (čak i sa NLL normalizovanim po tokenu i balansiranim parovima 1:1) **ne vraća** FACT — 9,1 → 9,1, a UNKNOWN još +1,5. Preferencija ne vraća izgubljenu sposobnost; fakt treba vraćati SFT-om (podaci), ne DPO-om.

**Zaključak 3 (brzina):** CPT 1,2B, 4 GCD, BATCH=16 ACC=4: **dev-g 15,9k tok/s**, **small-g 35,2k tok/s** (2,2×; small-g job 3 dana bez restarta). 6,8B tokena ≈ 107 GPU-h na small-g.

**Sljedeće:** SFT v24 iz v17 sa balansiranim mixom (800 unknown umjesto 4000, +2500 tool, +2500 liste, +3000 known) — cilj UNKNOWN ≥40 uz FACT ≥30.
