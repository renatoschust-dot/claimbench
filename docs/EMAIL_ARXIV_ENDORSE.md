# Draft: arXiv endorsement (NE poslano)

arXiv traži **personalni endorsement kod** (6 znakova) za prvi submission u kategoriji, jer od 2026.
institucionalni mejl sam ne prolazi.

Kome pisati: osoba koja je već objavila u `cs.SE` ili `cs.CL` (poznanik, mentor, koautor).

```
Subject: arXiv endorsement for cs.SE (HarnessBench: 220 deterministic agent tasks)

Zdravo [ime],

radim mali benchmark koji mjeri da li agent STVARNO uradi zadatak ili lažno tvrdi uspjeh:
220 zadataka, programski oracle (bez LLM sudije), Docker, rang tri modela, privatni holdout.
Kod: https://github.com/renatoschust-dot/harnessbench
Dataset: https://huggingface.co/datasets/BH-Language-AI/harnessbench-v1

Trebam endorsement kod za cs.SE da bih poslao preprint (jedan rad, ~9 strana, fokus na
protokol mjerenja i tri ispravke sopstvenih brojeva — ne na "novi benchmark").

Ako možeš: https://arxiv.org/auth/endorse?x=ENDORSEMENT_CODE (kod mi javi u odgovoru).

Hvala,
[ime]
```

## Šta rad treba da tvrdi (iz istraživanja)

- **Ne** „prvi benchmark za false success" — arXiv 2606.09863 i 2609.20812 to već imaju.
- **Da**: task suite + mjerljiv protokol (evidence-carrying termination, case-bound dokaz,
  integritetni trougao sa tri vrste varanja), rang tri modela sa `pass^3`, i **tri objavljene
  ispravke sopstvenih brojeva** (v1→v3) kao doprinos o tome kako benchmarkovi pucaju.
- Sekcija Limitations je već napisana (`docs/LIMITATIONS.md`) i može se skoro prepisati.
