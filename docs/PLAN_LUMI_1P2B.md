> **INTERNO / NIJE ZA OBJAVU.** Bosanski radni dokument.

# LUMI: minimalni recept za 1.2B (13.12.2026)

## Jedinice (prvo, jer mijenja sve)

```
1 GPU-h = 1 MI250X modul = 2 GCD-sata
5.000 GPU-h = 10.000 GCD-h = 1.250 node-sati
8 nodova × 48 h = 1.536 GPU-h ≈ 49 B tokena
```

Propusnost (planirano, 24 % MFU, seq 1024, DDP, SDPA): **~5.000 tok/s po GCD** → 8 nodova ≈ 1,0 B tokena/h.
Kapija prije svega: **≥3.000 tok/s po GCD izmjereno u `dev-g`**, inače se plan prepolovljava.

## Podaci (CC0, bez gate-a, izmjereno 13.12.2026)

| izvor | bs | hr | sr | licenca |
|---|---|---|---|---|
| HPLT 3.0 | 32,0 B tok (48,3 GB) | 35,2 B (50,8 GB) | 10–16,5 B (15–24 GB, ćirilica) | CC0 (pakovanje) |
| CLASSLA-web 2.0 | 7,7 B riječi ukupno bs+hr+sr (20,2 GB gz) | | | CC0 + žanr/tema |
| FineWeb2 | ~12 B (49 GB) | ~9 B (36 GB) | **nema sr** | ODC-By |
| Wikipedia (bs, hr, **sh**) | 70 M | 150 M | 360 M (sh, latinica) | CC BY-SA |

Dedup (−30–40 %) → 56–65 B → filter WDS ≥8 → **20 B tokena, mix bs 40 / hr 35 / sr 25**.
`srp_Cyrl` se transliterira u latinicu (deterministički). LID: `bs/hr/sr` se **ne smiju** odbacivati jedan
zbog drugog — FineWeb2 ima 21,2 M `bos` dokumenata vs 6,2 M `hrv`, što dokazuje da LID miješa BCS.

**Provjeriti prije downloada:** `/appl/local/openeurollm/training/catalogue/{fineweb/2.1.0,hplt/2.0}` na
LUMI-ju (OpenEuroLLM katalog tvrdi da je montirano read-only) — to bi zamijenilo ~70 GB transfera sa `cp`.

## Recept (4 faze, ~900 GPU-h = 18 %, 80 % rezerve)

| faza | rad | GPU-h | kapija |
|---|---|---|---|
| 0 | zamrznuti eval: BCS val (≥50 M tok, dedup), BosnianBench, HarnessBench kao **test** | 0 | split po šablonu, ne po instanci |
| 1 | bring-up: `dev-g`, 100 koraka, SDPA efficient backend assert, ckpt/restart | 30 | ≥3.000 tok/s/GCD |
| 2 | CPT pilot: 0,5–1 B tokena | 25–55 | Δbpb ≥0,02 na neviđenom tekstu |
| 3 | **CPT 20 B** (bs/hr/sr), eval svakih 5 B | ~555 | abort ako Δbpb > −0,01 na 20 B |
| 4 | uski verifikator: destilacija odbijanja sa oracle labelama (20–50 k primjera) | 100–200 | MCC ≥0,7 pri false-reject ≤5 % |

Metrika uspjeha: **bpb 0,9323 → ≤0,90** na zamrznutom dedup BCS setu; guardrail opšti bpb ≤ +3 %;
BosnianBench cloze +1–3 poena; verifikator iznad pravila i BERTića, uz **obaveznu stopu prihvatanja
izvodljivih** (anti-konstantni-odbijač).

Kill kriteriji (napisati prije W1): <3.000 tok/s/GCD · <8 B unikatnih dedup tokena · verifikator ne
pobjeđuje pravila/BERTić.

## Šta uzeti od drugih (da priča bude kompletna)

- **Podaci:** HPLT 3.0 (CC0) + CLASSLA-web 2.0 (žanr) + FineWeb2 (drugi crawl, ODC-By) + `shwiki`.
- **SFT/paralelno:** MaCoCu `*-en` (CC0), SETIMES v2 (CC BY-SA), datatab srpski SFT (MIT).
- **Eval apstinencije:** CoCoNot, AbstentionBench, SelfAware — da „dokazno odbijanje" ne mjeri samo naš bench.
- **Baseline:** Gemma-3-1B, Llama-3.2-1B, Qwen3-1.7B, SmolLM na BosnianBench-u; **BERTić** kao klasifikator.
- **Ne uzimati:** Alpaca/EuroAlpaca (NC), Riznica, ENGRI (NC/ND), OSCAR (suspendovan), klix/BHNC (bez licenci).

## Dvije odluke koje moraju pasti prije W1

1. **Komercijalno izdanje modela?** Ako da — otpada sav NC sadržaj (Alpaca linija, Riznica, ENGRI, 24sata).
2. **CC0-only (HPLT + CLASSLA) ili + FineWeb2 (ODC-By uz attribution)?** CC0-only je pravno jednostavniji.

## Šta nije izvodljivo (da se ne obeća)

200 B+ tokena · logit-KD od Qwen (65.536 vs ~151 k vocab) · 9B od nule (≈5.200 GPU-h = cijeli grant) ·
paritet sa 9B · 32k kontekst · `flash-attn`/`causal_conv1d` na gfx90a.


## Alokacije (izmjereno 14.12.2026, `lumi-allocations`)

| projekt | GPU (used/alloc) | CPU | storage | stanje |
|---|---|---|---|---|
| `project_465003647` | **4.741 / 5.000 (94,8 %)** | 1.078/1.000 (107,8 %) | 2.567/20.000 TB-h | ostalo **~259 GPU-h** |
| `project_465003886` | **0 / 15.000 (0 %)** | 0/1.000 | 0/90.000 TB-h | **86 dana računanja, 176 dana do brisanja podataka** |

- `465003886` = „False-Success Benchmark and Evidence Gate at scale on LUMI-G (phase 2)" (EHPC-AIF-2026FL01-1969).
- **Ukupno raspoloživo ≈ 15.259 GPU-h**, ne 5.000. Plan od ~900 GPU-h je onda ~6 % novog granta, a ne 18 %.
- Sve nove jobove slati sa `-A project_465003886`; stari projekt čuvati samo za repove.
- `sacct`/`sacctmgr` trenutno ne rade (slurmdbd nedostupan poslije zatvaranja) — stanje se čita preko `lumi-allocations`.
