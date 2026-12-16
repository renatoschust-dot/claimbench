# MAX plan za 1.2B bosanski model (16.12.2026)

> Interno. Sinteza: 4 subagenta (Qwen3/SmolLM3/MiniCPM4/Nemotron/OLMo3 recepti, DPO/GRPO/RFT
> i kalibracija odbijanja, agentmujo-training + naše lekcije) + sestre antigravity i claude
> (codex/gemini nisu odgovorili u roku). Cilj: sealed 418 macro 65.8 → ≥74, bez pada COPY/FACT_CTX.

## Gde smo

- v3 (v17) objavljen: sealed 65.8 macro (FACT 39.4, UNKNOWN 7.1, FACT_CTX 93.5, COPY 100, LIST 44.1,
  DIACR 85.7, REFUSE 100, BIZ 75, IDENT 58.3, TOOL 55); 452-set 63.2.
- Programski QA (12 šablona, 42k, odgovor=podstring) digao FACT 16.7→40.9 i LIST 23.5→44.
- DPO na unknown parovima (v13): UNKNOWN 5.7→37.1, ali FACT 40.9→24.2 (zaboravljanje: čist DPO bez NLL ankera).
- CPT preko chat modela razorio chat (COPY 26). CPT iz base 65M tok: val_bpb ravan (5.376→5.390).
- U toku: 3B CPT iz base1p2b (ACC=16 → 262k tok/korak, LR 1e-4, 11444 koraka, ~27k tok/s na 4 GCD;
  step ~900/11444; prvi checkpoint step1000).
- Resursi: LUMI MI250X; dev-g 3h/4 GCD; small-g 3 dana (4–8 GCD); standard-g 2 dana/ceo čvor (8 GCD);
  interactive 8h. ~14.8k GPU-h (1 GPU-h = 1 modul = 2 GCD-h). QOS: 1 job po particiji → može 3–4 para­lelno.

## Maksima (glavna lekcija)

**Većina makroa je ponašanje, ne znanje.** UNKNOWN 7→40 = +3.3 macro (1/14 kategorija), IDENT 58→80 (+1.8),
TOOL 55→75 (+1.7), LIST 44→60 (+1.3), BIZ 75→90 (+1.2), DIACR 86→90 (+0.3): ~+9.5 macro za SFT/DPO
posao od par sati. FACT +5 = samo +0.5 macro. Zato prvo ponašanje (jeftino), pa znanje.

## Paralelni eksperimenti (1 job po particiji)

| ID | Particija / GCD | Šta | Podaci / parametri | Očekivano | Abort kapija |
|---|---|---|---|---|---|
| **A1** | dev-g / 4 (3h) | SFT „ponašanje" iz v17 | v11 mix + ~20k UNKNOWN (fake + held-out entiteti) + kontrolni known + LIST/TOOL/IDENT varijante; 1500–2500 koraka, LR 1.5e-5 | macro +5–9 (UNKNOWN 25–40, TOOL 70, IDENT 75) | COPY <95 ili FACT <37 ili FACT_CTX <90 |
| **A2** | dev-g / 4 (poslije A1) | **DPO+NLL** (RPO: L_DPO + 0.5·NLL chosen), β=0.1, LR 5e-7–2e-6, 1 epoha | parovi 1:1 unknown(fake→odbijanje) : known(tačno→odbijanje kao rejected); iz A1 | UNKNOWN 40–60, FACT ≥ A1−1 | FACT pad >2 pp na pola |
| **B1** | small-g / 4 (3 dana) | 3B CPT (nastavak step1000→11444) | base1p2b, ACC=16, LR 1e-4→1e-5, 262k tok/korak | val_bpb pad (5.38→≤5.2) | val_bpb ravan/rast na 2 checkpointa |
| **B2** | standard-g / 8 (2 dana) | Ako B1 prođe: CPT 10–30B tokena (30.6B BCS) + decay 10% na wiki/QA | LR 1e-4, batch 512k–1M tok/korak, WSD | FACT +3–5 nakon SFT | kao B1 |
| **C1** | small-g / 4 (dugi) | Programski QA scale: 12→40+ šablona, 200–500k primera, više varijanti po činjenici | build_prog_qa.py + novi šabloni (parafraze, multi-hop iz 2 rečenice) | FACT >45, LIST >50 | FACT_CTX <90 |
| **C2** | standard-g / 8 | Growth 2.4B (identitet-init postoji) + CPT 3–10B + SFT | grow_depth.py, 400–800 recovery koraka | FACT/UNKNOWN + (kapacitet) | bpb ne padne pod 1.2B |
| **D1** | (opciono) | 9B vLLM batch za parafraze pitanja / SFT mix (ne činjenice) | Qwen3.5-9B, ~50k parafraza, filter podstringom | raznovrsnost QA | <30/s |

## Redoslijed i rokovi

1. **Sada:** B1 (CPT) u toku — ne diraj; za ~30 min checkpoint 1000 → provjeri val_bpb.
2. **dev-g slot odmah:** A1 (SFT ponašanje) → mini-eval (sealed 418). Ako prolazi, A2 (DPO+NLL).
3. Kad A1/A2 pokažu dobitak → C1 (proširiti programski QA) na small-g/standard-g.
4. B1 gate (val_bpb) → ako padne: B2 (10–30B CPT) na standard-g (8 GCD, 2 dana) + SFT.
5. C2 (2.4B growth) tek ako B/C daju signal za kapacitet.

## Kako popraviti UNKNOWN bez rušenja FACT-a (sestre + literatura)

- DPO parovi 1:1 unknown:known; **known parovi** (chosen=tačan odgovor, rejected=„Ne znam.") su obavezni.
- DPO + NLL ankera (RPO/DPO+NLL): λ=0.5–1.0, β=0.1, LR 5e-7–5e-6, 1 epoha (R-Tuning; Tulu3 lr 5e-7, β≈0.1).
- Parove biraj iz self-konsistencije modela: k=10 T=0.7, 0–2/10 → „unknown", ≥8/10 → „known".
- Grounding štit: pitanje + kontekst bez odgovora → IDK; kontekst ima odgovor → odgovor (iz A1).
- GRPO/RLVR tek kasnije (verifikator, G=8, dual reward +1/−1) — skuplje i rizičniji.

## Budžet (14.8k GPU-h)

| stavka | GPU-h | % |
|---|---|---|
| A1/A2 (SFT + DPO ponašanje, 6–10 dev-g jobova) | 30–60 | 0.3% |
| B1 (3B CPT 4 GCD, 36h wall) | ~72 | 0.5% |
| C1 (prošireni programski QA + SFT) | 20–40 | 0.2% |
| B2 (10–30B CPT na standard-g, ako gate prođe) | 600–1.500 | 10% |
| C2 (growth 2.4B + CPT, ako ima smisla) | 1.000–2.000 | 10–14% |
| D1 (9B vLLM parafraze) | 50–150 | 1% |
| **rezerva** | ~11.000 | 75% |

## Šta mjeriti

- Svakih 200–500 koraka: mini-sealed (100: FACT/UNKNOWN/COPY/LIST) ili puni sealed 418 (1 GCD ~10 min).
- Gate odluke: 452-set = regresiona kapija (v3: 63.2 macro); sealed 418 = odluka; svježi sealed za finalnu objavu.
- Abort: COPY <95, FACT −3pp, FACT_CTX <90, val_bpb ravan 2 checkpointa, throughput <20k tok/s samca.
- Trošak po poenu: macro / GPU-h.

## Već napravljene greške (ne ponavljati)

- CPT preko chat checkpointa (v16): COPY 100→26.
- DPO bez NLL/balanced: FACT 40.9→24.2.
- DDP semplovanje `step*BATCH+rank*17` (v18): svi rankovi isto, 16M unikatnih tokova 4× → val_bpb gore.
- 8.000/67.371 članaka u v2: Sarajevo nije bilo u treningu → halucinacija.
- Eval: `no_repeat_ngram_size`/penaliteta ubijaju COPY; 452 previše gledan (SE ±5.2pp).

---

## HF arhiv — šta povući (istraženo 16.12.2026, HF API)

| Repo ID | veličina | licenca | jezik | gate |
|---|---|---|---|---|
| `HuggingFaceFW/fineweb-2` | bs 26,5 GB (21,3M dok) · hr 17,6 · sr 9,4+1,1 (~13,5B tok) | ODC-BY | bs/hr/sr | ne |
| `HPLT/HPLT2.0_cleaned` | bos 33,6 GB · hrv 33,4 · srp_Cyrl 14,5 | CC0 | bs/hr/sr | ne |
| `wikimedia/wikipedia` 20231101 | bs 0,11 GB · hr 0,28 · sr 0,70 | CC-BY-SA | bs/hr/sr | ne |
| `HuggingFaceTB/smollm-corpus` (cosmopedia-v2) | 122 GB / 39,1M dok (~28B tok) | ODC-BY | en | ne |
| `HuggingFaceTB/smoltalk` | 1,09M / 2,1 GB | Apache-2.0 | en | ne |
| `allenai/tulu-3-sft-mixture` | 939k / 1,41 GB | ODC-BY | en | ne |
| `Salesforce/xlam-function-calling-60k` | 60k / 0,1 GB | CC-BY-4.0 | en | auto |
| `glaiveai/glaive-function-calling-v2` | 113k / 0,1 GB | Apache-2.0 | en | ne |
| `nousresearch/hermes-function-calling-v1` | 11,6k | Apache-2.0 | en | ne |
| `nvidia/OpenMathInstruct-2` | 14M / 12,6 GB | CC-BY-4.0 | en | ne |
| `meta-math/MetaMathQA` | 395k | MIT | en | ne |
| `project-numina/NuminaMath-CoT` | 860k | Apache-2.0 | en | ne |
| `open-r1/OpenR1-Math-220k` | 225k | Apache-2.0 | en | ne |
| `HuggingFaceFW/fineweb-edu` (sample-350BT) | 1,3T tok | ODC-BY | en | ne |
| `nvidia/Nemotron-Post-Training-v1` | 25,7M / 203 GB | CC-BY-4.0 | en | ne |

Preskočiti: `uonlp/CulturaX` (bs praktično prazan), `statmt/cc100` (nema podataka u repou), Nemotron-CC (prevelik).

**Recepti drugih (mjereno/objavljeno):** SmolLM2-1.7B: 11T tok, WSD LR 5e-4, batch 2M, mix 60/40 FineWeb-Edu/DCLM + kasno math/code (math 7,3→22,1); SFT SmolTalk 1,1M × 2 ep, LR 3e-4; DPO UltraFeedback LR 1e-6 β=0,5. SmolLM3-3B: 11,2T, 3 faze 85/12/3→75/15/10→63/24/13, WSD 2e-4. Qwen3-1.7B: 36T (3 faze) + strong-to-weak distilacija. OLMo-2-1B: 4T, 16 slojeva. MiniCPM-2.4B: 1,1T, WSD LR 0,01 (μP). Hymba-1.5B: WSD 3e-3→1e-5. Tulu3: SFT 939k × 2 ep LR 5e-6; DPO 354k × 1 ep LR 5e-7 β=5 (len-norm).

## Plan treninga (pokrenut 16.12.2026)

**Faza 1 — CPT na podacima koje imamo (radi):** `tok/cpt_all` = 30,6B BCS tokena (bos 5,6,7,8,9 + hr + sr, interleave), `base1p2b` → CPT 6,8B tokena u prvom prolazu (26.000 koraka × 262.144 tok, ACC=16, LR 3e-5→3e-6 WSD, warm 500), checkpoint na 1000 koraka (262M tok ≈ 2,7 h), `val_bpb` kapija. 4 GCD, 4 CPU (dev-g 3h lančano; small-g kad dođe na red).

**Faza 2 — SFT (paralelno na dev-g):** `chat_v11_progqa` (76k) + programski QA (42k) + DPO parovi; cilj: vratiti FACT bez over-refusal (v20 je pokazao UNKNOWN 77/FACT 9 — previše unknown primera). Poslije dodati HF instrukcijske setove (xlam 60k → BCS prevod, smoltalk, OpenMathInstruct podskup).

**Faza 3 — DPO+NLL:** parovi 1:1 known:unknown, β=0,1, NLL λ=0,5, LR 1e-6, 1–2 epohe; cilj UNKNOWN ≥40 uz FACT ≥ v3.

**Faza 4 — ako treba više znanja:** CPT sa gustim miksom (FineWeb-2 BCS + cosmopedia-v2 + fineweb-edu + math) 20–40B tokena; tokenizacija na Crusoe CPU (ne LUMI). Cilj: FACT 55+.

Budžet: 14.965 GPU-h; Faza 1 (6,8B) ≈ 144 GPU-h; Faza 2–3 ≈ 10 GPU-h; Faza 4 (30B) ≈ 600–1200 GPU-h.

---

## CPU pipeline (16.12.2026) — tokenizacija van LUMI

LUMI CPU je zabranjen (kvota 10.573/1.000 core-h). Tokenizacija ide na **Crusoe CPU**:
- instanca `gama-cpu-tok` (Brev `c1a.2x`, 2 vCPU / 8 GB / 124 GB, **$0.10/h**), `brev ssh gama-cpu-tok`
- skripta `stream_tokenize.py`: HF parquet → `curl -C -` download → tokenize (naš 65k BPE, EOS `</s>`) → uint16 `.bin` (SEQ=1025) → brisanje parqueta; `.done` lista za resume
- izvor: `HuggingFaceFW/fineweb-2` (`bos_Latn` 26,5 GB / 21,3M dok; `hrv_Latn` 17,6 GB; `srp_Latn` 9,4+1,1 GB)
- mjereno: download ~3–5 MB/s, tokenizacija ~2,5 MB/s teksta (≈ 47 MB bin/min, ≈ 24M tok/min) → ~9 h za sva tri jezika (~13,6B tok), cijena < $1
- izlaz se poslije prebacuje na LUMI `/scratch/project_465003886/tok/fw2/{bs,hr,sr}`

## 2.4B — spremno (16.12.2026)

- `base2p4b` na LUMI: kopija `base1p2b` + `num_hidden_layers=34`, d2304, 18 glava, ctx 1024 (isti tokenizer, ista arhitektura)
- `grow_depth.py` (lokalno `/root/work/growth/`): duplira blokove (ravnomjerno), u kopiji nulira `attn.proj` i `mlp.down` → funkcija identična na koraku 0 (depth up-scaling)
- **init se regeneriše iz najboljeg 1.2B checkpointa poslije CPT-a** (ne iz starog v5) → `--src <best>.safetensors --target 34`
- budžet: 34 sloja, 4 GCD; procjena potrošnje poslije mjerenja tok/s na 1.2B CPT-u; cilj 40–50B tokena (30,6B BCS + 13,6B FineWeb-2 + wiki/QA)
- kapije: `val_bpb` na parlamint/split; SFT/DPO tek poslije
