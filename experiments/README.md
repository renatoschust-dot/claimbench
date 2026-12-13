# Experiment scripts (arhiva)

> **Internal working notes (Bosnian).** Public documentation is in `README.md`, `HOLDOUT.md`,
> `CONTAMINATION.md` and `docs/LIMITATIONS.md` (English).


Ove skripte su **tačno ono što je pokrenuto** za objavljene rezultate — zato su u repou, ali nisu
prenosive: sadrže putanje sa mašine na kojoj su rađene (`/root/work/harnessbench`, ključ na
`/root/.config/opencode/secrets/openrouter.key`).

Za reprodukciju koristi `runner.py` direktno (vidi README):

```bash
export OPENROUTER_API_KEY=...
python3 runner.py --cases cases_v12.jsonl --arm A --model <model> --out results_x.jsonl
```

Paralelni runovi: `shard.py` + jedan `runner.py` po shardu sa `HB_SBX=/tmp/hb_w<k>` i
`HB_LEDGER=/var/tmp/hb_ledger_w<k>`.
