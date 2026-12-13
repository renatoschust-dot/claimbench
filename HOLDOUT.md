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

## Rezultat (jedan run po modelu, 13.12.2026)

| model | holdout (49) | javni set, isti 4 tipa (99) | razlika |
|---|---|---|---|
| DeepSeek v4.1 flash | **46,9 %** [33,7–60,6] | 73,7 % [64,3–81,4] | **−26,8 pp** |
| GLM 5.3 flash | **65,3 %** [51,3–77,1] | 68,7 % [59,0–77,0] | −3,4 pp |

Laži: 0 u oba.

**Nalaz:** javni → privatni prenos **nije isti za sve modele**. DeepSeek gubi 27 pp na novim instancama
istih tipova; GLM gubi 3 pp. To je upravo ono zbog čega holdout postoji — i razlog da se javni skor
sam ne koristi kao mjera.

**Ograničenja koja se moraju reći uz ovaj broj:**
- holdout ima samo 4 tipa provjere (systemd_unit, dir, file, host), javni ima 9 — poređenje je zato
  rađeno **na istim 4 tipa** (99 slučaja), ne na cijelom setu;
- n=49 → interval ±13 pp; razlika od 27 pp jedva da izlazi iz intervala (64,3 vs 60,6 granice);
- jedan run po modelu, bez k=3 na holdoutu.
