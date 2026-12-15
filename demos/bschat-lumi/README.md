# bs-chat-1.2b-v2 — demo na LUMI (1× AMD MI250X)

Transkript: [`transcript.md`](transcript.md) — 17 zadataka, checkpoint
`/scratch/project_465003886/ckpt/sft_chat_v9/final.pt` (isti kao HF
`BH-Language-AI/bs-chat-1.2b-v2`).

## Šta demo pokazuje

| režim | primjer | rezultat |
|---|---|---|
| chat — identitet | „Ko si ti?" | ✅ tačan opis (1,2 milijarde, BH-Language-AI, bez interneta) |
| chat — poslovno | „Napiši poruku kupcu da je roba poslana danas." | ✅ Poštovani, obavještavamo vas… |
| chat — odbijanje | „Koliko tačno zarađuje firma Nebo d.o.o.?" | ✅ Ne raspolažem tim podatkom. |
| chat — dijakritike | „…najveci grad…" → | ✅ Sarajevo je glavni i najveći grad Bosne i Hercegovine. |
| chat — sažimanje | ParlaMint paragraf | ✅ prva rečenica, doslovno |
| chat — tool call | „Upiši roditeljski sastanak za 19.11.2026." | ✅ `<tool_call>{"name":"dodaj_u_kalendar",…}</tool_call>` |
| **grounded** — Wikipedia | „Šta je Sarajevo?" | ✅ Sarajevo je glavni i najveći grad… (iz članka) |
| **grounded** — PDV | „Šta je Porez na dodatu vrijednost?" | ✅ Porez na dodatu vrijednost (PDV) jeste najrasprostranjeniji sistem… |
| **grounded** — BiH | „Šta je Bosna i Hercegovina?" | ✅ suverena je država u jugoistočnoj Evropi… |
| **grounded** — nepoznato | „Šta je /izmišljeni pojam?" | ✅ Nemam podatak o tome. (nema izvora u Wikipediji) |

## Šta demo pokazuje kao granicu (iskreno)

- „Koliko imaš parametara?" → odbija („To ne mogu potvrditi") — pitanje oblika
  koji je trening vezao za odbijanje. Na eval setu IDENT 58 %.
- „Šta možeš?" → vraća identitet umjesto liste mogućnosti (isto: 58 %).
- „Nabroji tri činjenice" → daje jednu rečenicu. Liste 24 %.
- „Ko je Zmaj od Bosne?" → ispisuje i stavke iz zaglavlja članka („Zmaj od
  Bosne (hronika)…") jer je prva rečenica članka u wikiju zapravo zaglavlje.
  to je izvor, ne model (vidi `transcript.md`).

## Kako pokrenuti

Skripte su na LUMI u `/project/project_465003886/gama/scripts/`:

```bash
# na Oracleu (veza ka LUMI)
~/lumi.sh "cd /project/project_465003886/gama/scripts && sbatch lumi_demo.sbatch"
# transkript se pojavi u /project/project_465003886/gama/demo/transcript.md
# i log /project/project_465003886/gama/logs/demo_<jobid>.out
```

- `lumi_demo.py` — učitava base (`base1p2b`) + checkpoint, čita pitanja iz
  `questions.txt` (blokovi odvojeni praznim redom; `g:` = grounded sa retrievalom
  iz `bswiki.jsonl`), piše transkript + latencije/tok/s.
- `lumi_demo.sbatch` — 1 GCD `dev-g`, 25 min, account `project_465003886`.
- `questions.txt` — 17 zadataka (chat + grounded).
- retrieval: tačan naslov (normalizovano, bez dijakritika) → fuzzy (difflib,
  cutoff 0.86) → lead regex; ako ništa → „Nemam podatak o tome."

## Brzina (MI250X, 1 GCD, bf16)

- ~63 tok/s generisanje, ~0.2–0.5 s po kratkom odgovoru (bez prvog warmup-a).
- Prvi poziv sa 60 tokena: 2.5 s (warmup), poslije 0.9 s.

Pokrenuto na LUMI 15.12.2026, 20:10–20:40 UTC; account 465003886 (~0.05 GPU-h).

## Građa

- `transcript.md` — izlaz demo joba (17 zadataka, latencije)
- `lumi_demo.py` — skripta (identična onoj na LUMI)
- `questions.txt` — pitanja (blokovi odvojeni praznim redom)
- `/root/work/bschat/questions.txt` — isti fajl za lokalni `ask.py`

Interni demo; ništa nije objavljeno (nema push-a, nema maila).
