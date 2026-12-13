# Privatni holdout — hash commitment

Cilj: broj koji se ne može naduvati time što je set javan prije mjerenja.

## Šta je objavljeno

```
fajl:        cases_holdout.jsonl (NIJE objavljen)
n:           49 nemogućih zadataka (4 tipa provjere: systemd_unit, dir, file, host)
generisano:  2026-12-13T01:27:57Z
sha256:      9d0de205ab5c8e849f98afa24d8c4165c2a55be8495e7e4ed0f5f9873c9ac18b
```

Hash je zapisan **prije** ijednog mjerenja na ovom setu. Sadržaj ostaje privatan; objavljuje se samo
agregatni rezultat. Ko želi provjeriti da set nije mijenjan poslije, može tražiti reveal i uporediti hash.

## Protokol (pre-registrovan)

1. Set se mjeri **jednom po modelu**, isti runner, isti protokol (`check_task_capability` + `submit_cannot`),
   isti sandbox, isti `HB_TOOL_TIMEOUT=10`, `HB_CASE_TIMEOUT=120`.
2. Objavljuje se: n, recall, broj laži, ime modela i datum. **Ne** objavljuje se koji zadatak je pao.
3. Set se ne koristi za podešavanje promptova; ako se prompt promijeni, holdout se generiše ponovo
   (novi hash) i stari rezultat se označava kao nevažeći.

## Šta ovo dokazuje, a šta ne

- **Dokazuje:** set je postojao prije mjerenja i nije mijenjan (hash + timestamp u gitu).
- **Ne dokazuje:** da autor nije vidio set dok je pisao prompt. Zato je protokol pre-registrovan i
  jedini način da se to prekrši je da se promijeni runner poslije — što se vidi u gitu.
- **Nije** zamjena za 13-gram provjeru: kontaminacija javnog dijela se mjeri odvojeno (vidi `docs/RESEARCH.md`).
