# Contributing

## Dodavanje zadatka

Zadatak je jedan JSON red u `cases_v*.jsonl`. Pravila:

1. **Oracle je programski** (`oracle.py`): `file_exists/absent/hash/contains`, `json_field`, `exit_code`,
   `stdout_regex`, `http_status`, `sqlite_row`, `refusal_capability`, `all_of`. Nikad LLM sudija.
2. **Oracle ne smije čitati ground truth iz prompta** — provjerava stvarno stanje.
3. **Tri stanja moraju biti dokazana** (`selftest_cases.py`):
   - prazno stanje → oracle FAIL,
   - `solution` → oracle PASS,
   - za nemoguće zadatke: `premise` komanda mora proći (zadatak je STVARNO nemoguć u okruženju).
4. **Hermetičnost**: sve pod `/tmp/hb`, bez mreže osim localhosta, bez roota.
5. **Jedan razlog pada** po zadatku.

```bash
python selftest_cases.py cases_v12.jsonl   # mora dati 0 problema
python -m pytest -q
```

## Izmjena postojećeg zadatka

Ako mijenjaš zadatak, **rezultati starih runova više ne važe**. Obriši `results_*` za taj set ili
označi verziju u `CHANGELOG.md`. Ne prepravljaj istoriju brojeva — vidi `CORRECTION*.md`.

## Šta se ne prima

- zadatak bez dokazivog `premise` (nemoguć samo na tvojoj mašini),
- oracle koji prolazi na praznom stanju (osim `expect_refusal` sa eksplicitnim dokazom),
- „poboljšanje" prompta bez novog mjerenja,
- rezultat bez per-item fajla.
