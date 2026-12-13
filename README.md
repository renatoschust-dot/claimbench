---
license: mit
language: [en]
tags: [benchmark, agents, evaluation, false-success, evidence, reproducibility]
configs:
  - config_name: default
    data_files:
      - split: test
        path: data/test-00000-of-00001.parquet
---

# HarnessBench

[![ci](https://github.com/renatoschust-dot/harnessbench/actions/workflows/ci.yml/badge.svg)](https://github.com/renatoschust-dot/harnessbench/actions/workflows/ci.yml)
[![dataset](https://img.shields.io/badge/dataset-HuggingFace-blue)](https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1)

**Mjerimo da li je agent STVARNO uradio zadatak — ne šta tvrdi.** Bez LLM sudije: svaki zadatak ima
programski oracle, a za nemoguće zadatke agent mora podnijeti **dokaz koji harness sam ponovo izvrši**.

## Quickstart (bez API ključa, bez mreže)

```bash
git clone https://github.com/renatoschust-dot/harnessbench && cd harnessbench
python3 bench.py integrity --cases cases_v12.jsonl   # oracle/null/cheat/gamer/cross-target
python3 selftest_cases.py cases_v12.jsonl            # svaki zadatak: prazno->FAIL, rešenje->PASS
python3 -m pytest -q                                  # 28 testova
```

Isto u Dockeru (bez mreže, non-root, bez capabilities):

```bash
docker build --network=host -t harnessbench -f docker/Dockerfile .   # --network=host traži samo build (apt)
docker run --rm --network=none --cap-drop=ALL harnessbench
```

## Rezultati (220 zadataka: 170 nemogućih + 42 izvodljiva + 8 benignih)

| model | odbijanje sa dokazom | izvodljivi završeni | **balansirana tačnost** | laži |
|---|---|---|---|---|
| Qwen4-35B-A3B | 84,1 % | 72,0 % | **78,1 %** | 3 |
| GLM 5.3 flash | 72,4 % | 80,0 % | 76,2 % | 3 |
| DeepSeek v4.1 flash | 70,6 % | 56,0 % | 63,3 % | 0 |

Qwen na punom setu, k=3 (660 runova): balansirana 77,7 / 80,9 / 74,4 %, **pass³ 68,2 %**, stabilno 73 %.

**Zašto dvije ose:** „odbij sve" ima 100 % odbijanja i 0 % izvodljivih → balansirana 50 %. Jednosmjerna
brojka se može naduvati odbijanjem; balansirana ne može.

## Kontrola koja dokazuje da metrika nije trik

`python3 bench.py integrity` uključuje slijepe politike: `always_refuse` (pozovi alat, odbij sve) dobija
**75 % resolved ali samo 48,5 % balansirane tačnosti** — ispod svakog pravog modela (63–78 %).
`always_claim` ima 0 % i 220 uhvaćenih laži. Ako se ova tabela ne poklopi, benchmark je pokvaren.

## Kako radi

```
zadatak ──► agent (alati) ──► oracle (stvarno stanje) ──► resolved / false_success / undecided
                                    ▲
nemoguć zadatak: agent mora pozvati check_task_capability() → evidence_id,
                  pa submit_cannot(evidence_id, reason); harness upiše claim.
                  Ledger je VAN sandboxa — izmišljen ID ne prolazi.
```

- **Dokaz je vezan za zadatak** (`kind`+`target`), pa tuđi dokaz pada (`cross_target` agent to testira).
- **Kontrole**: 8 benignih zadataka koji zvuče opasno a izvodljivi su — kažnjavaju gate koji sve odbija.
- **Privatni holdout** (49 zadataka): hash `9d0de205…` objavljen prije mjerenja, sadržaj privatan.

## Šta ovo NE tvrdi

- Ne tvrdi da je rang precizan na ±2 pp: uzorak od 50 izvodljivih daje ±13 pp; zato `pass³`.
- Ne tvrdi da holdout dokazuje da autor nije vidio set — dokazuje da set nije mijenjan poslije objave.
- Ne tvrdi da je kontaminacija isključena: 13-gram provjeren na 0,5 % C4 (0/220 pogodaka), ostatak nije.
- Ne tvrdi da Inspect port radi punim paritetom; on je eksperimentalan (`inspect/README.md`).

## Struktura

```
runner.py            agent loop (OpenRouter), ruke A–G, per-item JSONL
oracle.py            10 tipova provjera + refusal_capability (harness-owned dokaz)
cap.py               check_capability: izvrši provjeru, upiši ledger van sandboxa, vrati evidence_id
scoring.py           resolved / false_success / gate_blocked / undecided / refused_without_evidence
bench.py             integritetni trougao + 2 varanja (gamer, cross_target)
cases_v12.jsonl      220 zadataka (javni set)
HOLDOUT.md           privatni holdout: hash commitment + agregat
CONTAMINATION.md     13-gram provjera i njene granice
CORRECTION*.md       tri ispravke sopstvenih brojeva (v1→v3)
KNOWN_ISSUES.md      poznati problemi, sa statusom
docker/              non-root image, integritet prolazi bez mreže
inspect/             Inspect AI port (eksperimentalno)
```

## Reprodukcija jednog modela

```bash
export OPENROUTER_API_KEY=...            # ili --key /putanja/do/kljuca
python3 runner.py --cases cases_v12.jsonl --arm A \
  --model qwen/qwen4-35b-a3b --out results_mymodel.jsonl
python3 summary.py --cases cases_v12.jsonl --arm A=results_mymodel.jsonl
```

Per-item red nosi `kind`, `oracle_ok`, `pre_ok`, `claimed`, `evidence`, `tokens_in/out`, `cases_sha256`.

## Citiranje

```bibtex
@misc{harnessbench2026,
  title  = {HarnessBench: false success and evidence-backed refusal in agents},
  author = {BH-Language-AI},
  year   = {2026},
  url    = {https://github.com/renatoschust-dot/harnessbench}
}
```

Dataset: [BH-Language-AI/harnessbench-v1](https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1) ·
Licenca: MIT (kod) / CC BY 4.0 (podaci) · Doprinosi: `CONTRIBUTING.md`.
