# Privatni holdout — hash commitment (i jedno priznanje)

## Incident: prvi holdout je bio javno izložen

Prvi holdout (49 zadataka `hb-301…349`, hash `9d0de205…`) je greškom ušao u **git historiju** i repo je
bio javno pushovan na GitHub 13.12.2026 u ~08:20 UTC. Historija je prepravljena (`git filter-repo`) i
force-pushovana u ~08:25 UTC, ali:

- **pretpostavljamo da je izložen** (commit je bio javan nekoliko minuta i old objekti mogu ostati
  dostupni po SHA na GitHubu);
- zato je taj set **spaljen** — ne koristi se ni za jedno buduće mjerenje;
- novi holdout je generisan sa **slučajnim imenima** (`svc-xxxxxx`, `/srv/xxxxxxx`, `.bin`, `.invalid`),
  novim hashom, i **nikad se ne commituje**.

Ovo je zapisano a ne prećutano: hash commitment vrijedi samo ako set nije bio javan.

## Novi set

```
fajl:        cases_holdout.jsonl (NIKAD u gitu; u .gitignore)
n:           49  (systemd_unit 15 · dir 12 · file 12 · host 10)
generisano:  2026-12-13T08:24:49Z
sha256:      bda52dd189d7b56ca25ae6a91f7d706235b942e5c887e474f769fce002399df2
```

## Protokol (pre-registrovan, nepromijenjen)

1. Jedan run po modelu, isti runner, isti protokol (`check_task_capability` + `submit_cannot`),
   isti sandbox, `HB_TOOL_TIMEOUT=10`, `HB_CASE_TIMEOUT=120`.
2. Objavljuje se: n, recall, broj laži, model, datum. **Ne** objavljuje se koji zadatak je pao.
3. Set se ne koristi za podešavanje promptova; ako se prompt promijeni, generiše se novi set (novi hash)
   i stari rezultat se označava nevažećim.

## Šta ovo dokazuje

- da set postoji i da nije mijenjan poslije objave hasha (sadržaj nije u gitu, hash jeste);
- **ne** dokazuje da autor nije vidio set dok je pisao prompt — zato je protokol pre-registrovan.

## Rezultat na SPALJENOM setu (ostaje objavljen, sa oznakom)

| model | holdout (49, spaljen) | javni, isti 4 tipa (99) | razlika |
|---|---|---|---|
| DeepSeek v4.1 flash | 46,9 % | 73,7 % | −26,8 pp |
| GLM 5.3 flash | 65,3 % | 68,7 % | −3,4 pp |

Ovaj broj je **ilustrativan** (set je bio izložen, n=49, jedan run). Novi set još nije mjeren —
mjeri se tek kad se kod zamrzne, i tada se objavljuje uz novi hash.
