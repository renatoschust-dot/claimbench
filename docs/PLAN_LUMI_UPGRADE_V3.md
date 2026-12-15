# Kako podići 1.2B — sinteza istraživanja (15.12.2026)

> **INTERNO / NIJE ZA OBJAVU.** Izvor: 5 agenata (web: kineski recepti, arXiv, sinteza podataka,
> evaluacija; memorija) + 2 sestre (claude, codex; gemini — kvota 429) + vlastite pretrage.

## Stanje (mjerljivo)

| | |
|---|---|
| model | bs-chat-1.2b-v2 (v9) = base1p2b (od nule, 20B tok, val_bpb 0.9323) + SFT 6,5 GPU-h |
| arhitektura | 1.234 B, 17 slojeva, d2304, 18 glava, ctx 1024, 65k BPE, tied emb |
| held-out eval 452 | macro **59.8**, micro 57.5: FACT 25.7, UNKNOWN 8.6, COPY 98, LIST 24, DIACR 75, REFUSE 100, BIZ 65, IDENT 58, TOOL 50, FACT_CTX 92.9 |
| LUMI 465003886 | 14.980/15.000 GPU-h slobodno; cert do 06:52 16.12. |
| probano | CPT 196M tok: −0.31 bpb, 163× više = −0.06 (saturiralo); growth 17→34 na 375M: 24→48 slojeva bpb 0.7269→0.7021; distilacija planirana, ne rađena |

## Šta kaže istraživanje (sažeto)

- **Qwen3 (arXiv 2505.09388)**: mali modeli 0.6–14B ne idu kroz RL — idu kroz
  **strong-to-weak distilaciju**: off-policy (teacher izlazi) + on-policy KL na logitima
  iz Qwen3-32B/235B. Na 8B: OPD 1.800 GPU-h vs RL 17.920 GPU-h (10× efikasnije).
  → kod nas nije moguć logit-KD (65k vs 151k vokabular); **sequence-level je jedina opcija**.
- **DeepSeek-R1-Distill (2501.12948)**: 800k R1-verifikovanih sekvenci → SFT na Qwen2.5-1.5B:
  AIME'24 28.9, MATH-500 83.9. Distinct: distilacija iz velikog pobeđuje RL na malom.
- **Gemma 2 (2408.00118)**: 2B (d2304, **ista širina kao naš!**) i 9B trenirani **distilacijom iz 27B**.
  Ablacija: 2B/500B tok: 60.3 → 67.7. Dubina > širina (52.0 vs 50.8 za isti broj parametara).
- **SOLAR (2312.15166)**: DUS = dupliranje slojeva + CPT (Mistral 7B 32→48). **LLaMA Pro (2401.02415)**:
  block expansion (kloniran blok, originali zamrznuti) — bolji od naivnog dupliranja.
- **MiniCPM (2404.06395)**: 1.2B/2.4B, WSD scheduler (warmup-stable-decay), "model wind tunnel",
  preko Chinchille (1.1T tok). MiniCPM4: 7T+1.3T anneal.
- **Phi-1.5 (2309.05463)**: 1.3B, 30B tokena, **sintetički "udžbenik"** pobeđuje 5× veće na commonsense.
- **SmolLM2 1.7B**: 11T tok; SmolLM3: 11.2T, 3 stage, WSD, dual-mode think/no_think. **Overtraining je poluga.**
- **Qwen2.5-1.5B**: 18T tok; MiniCPM: data-model odnos daleko iznad Chinchille (20 tok/param =
  24B za 1.2B → **naših 20B je ispod Chinchille, nije "saturiralo" — nema više kvalitetnih tokena**).
- **Kineski forumi (Zhihu/CSDN)**: mini_qwen (0.5B→1B): random-init proširenje → 16B tokena, LR 1e-4,
  ponavljanje u pretreningu; DPO (LR 5e-7) šteti kvalitetu; **warmup novih redova pa unfreeze**.
- **Data (agent 3)**: Magpie (prazan chat template → generiše upite; 4M parova), Evol-Instruct (M=4),
  Cosmopedia, Phi-4 (40% sintetika), RFT (N=8–32 uzoraka, filter verifikatorom, 2–3 iteracije),
  context distillation (Anthropic: 350M tok, LR 0.05×), teacher self-verification.
  **Različiti vokabulari**: ULD/GOLD/DSKD postoje ali skuplji; sequence-level je realno.
- **Eval (agent 5)**: na n=452 MDE ±5.2 pp (unpaired); na 2.704 → ±2.1 pp. **452 je previše gledan**
  → treba svježi sealed test (≥300, ≥150 FACT) + McNemar upareni + Holm; `reading` u overall-u je
  neuporediv i ne treba ga uključivati.

## Sestre

**Claude** (redoslijed): 1) UNKNOWN 8.6 i LIST 24 prvo — ponašanje, ne znanje (≈50 GPU-h, DPO/SFT
parovi „pitanje bez konteksta → Nemam taj podatak" + kontrolni parovi); 2) dva paralelna pilota od
~20B svježih tokena (A: nastavak 1.2B, B: growth na 2.4B), isti podaci, pobjednik uzima 8–10k GPU-h;
3) distilacija zadnja i uska (TOOL, BIZ, IDENT, LIST, format — ne closed-book FACT).
Kritika 4B→1.2B: bez logit-KD „postepenost" nije bolja od običnog SFT-a; 9B nije dovoljno veći da
se premošćuje; Qwen slabo zna bosanske činjenice → student uči sigurne greške.
Budžet: 250 GPU-h × $1.79 ≈ $450 > $167 kredita → ili 300M tok ili generisati na LUMI.

**Codex** (redoslijed): 1) SFT-mix na 1.2B (50k × 2 ep, ~1.2 GPU-h); 2) **growth 2.4B PRIJE
distilacije** (~1.5–2 GPU-h recovery, 400 koraka, LR 3e-5); 3) KD na 2.4B sa lumi-9b (~180–260 GPU-h
za 1B tok); 4) CPT tek na kraju, kao ablacija; 5) ne od nule 2.4B.
Rizici: tokenizer mismatch (9B `<tool_call>` tokeni), teacher-hallucination echo (FACT_CTX pad),
mrtvi novi slojevi (bpb ne padne poslije 300 koraka → fusion pukao).
Mjeriti: macro 452 (Wilson ±4.6), paired McNemar p<0.05 u ≥3 od 4 glavna bucketa; UNKNOWN ≥20;
FACT_CTX ne smije pasti. 4B teacher koristiti samo kao format/tool generator, ne izvor činjenica.

**Gemini**: nije dao odgovor (429 quota exceeded).

## Sinteza — moj predlog (redoslijed)

| # | korak | šta | GPU-h | kapija (abort ako) |
|---|---|---|---|---|
| 1 | **podaci + eval** | svježi sealed eval (300+, 150 FACT) iz 5.371 held-out članka (nikad ne korišten za odluke); dedup protiv chat_v9 + 452 | 0 (CPU) | — |
| 2 | **SFT popravka ponašanja** | UNKNOWN (8.6) i IDENT/LIST/TOOL: 3–5k parova „bez konteksta → ne znam" + kontrolni parovi (isti oblik sa kontekstom → odgovori), DPO/od-para; 5.000 koraka od v9 | 5–10 | ila lažno odbijanje skoči > 10 pp |
| 3 | **pilot: novo znanje kroz grounded SFT** | 9B teacher (lumi-9b, na LUMI) generiše 50–100k QA parova iz bswiki (pitanje → odgovor **doslovno iz članka**; invarijanta substring). Ovo je „jedini čist način": ne izmišlja činjenice. SFT 1.2B | 20–40 | FACT_CTX < 85 |
| 4 | **growth 2.4B (17→34, identitet-init)** | recovery 400–800 koraka na istom SFT miksi; identitet provjera (loss na koraku 0 == 1.2B) | 2–4 | bpb ne padne pod 1.2B baseline |
| 5 | **KD na 2.4B** | lumi-9b teacher (sequence-level, 300M–1B tok), ili WSD CPT sa 25B BCS tokena (ako se odluči za veći skok) | 60–260 | val_bpb uz FACT_CTX pad = prekid |
| 6 | **evaluacija odluke** | 452 + sealed 300; paired McNemar + Holm + bootstrap CI; per-kategorija | 5 | — |

**Alternativa koja konkuruje (za dijalog):** „smol/chinchilla put": 1.2B (ili 2.4B) od nule ili
continued pretraining sa **WSD** i 30–50B boljih tokena — ali kvalitetnih BCS tokena nema dovoljno
(30,6B tokenizovano, od kojih 23B bs; a 196M je već zasićeno na istom korpusu). Zato je
**znanje kroz podatke (grounded SFT od 9B teacher-a) + growth** realniji od više CPT-a.

## Šta NE raditi

- Ne trošiti GPU-h na closed-book FACT (25.7 je kapacitet, ne cilj); fokus je FACT_CTX, UNKNOWN, TOOL, LIST.
- Ne logit-KD (65k vs 151k vokabular) — samo sequence-level.
- Ne „4B postepeno uči 1.2B": to je SFT sa sintetičkim podacima, ne distilacija; bez logit-KD
  „postepenost" ništa ne dodaje. 4B = format generator, 9B = izvor (i to kroz grounded članke).
- Ne odlučivati na 452 više puta — potrošen je; koristiti ga kao regresionu kapiju, a sealed za odluke.
- Ne od nule 2.4B (20B tok nema šanse protiv growth+KD puta).

## Artefakti

- Plan: ovaj fajl; eval protokol: `docs/EVAL_HELDOUT.md`; trenutni model: `docs/TRAINING.md`.
- Sledeći konkretni potez: korak 1 (sealed eval, CPU) + korak 2 (UNKNOWN/LIST/IDENT SFT), pa 3.
