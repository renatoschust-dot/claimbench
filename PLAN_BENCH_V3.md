# PLAN — od "naš test" do benchmarka koji neko drugi pokrene

> **Internal working notes (Bosnian).** Public documentation is in `README.md`, `HOLDOUT.md`,
> `CONTAMINATION.md` and `docs/LIMITATIONS.md` (English).


Napisano poslije pet paralelnih istraživanja (prior art, kineski benchmarkovi, mehanika usvajanja,
kritika benchmarkova, revizija našeg koda) i dvije sestre (Claude, Codex). Sve tvrdnje ispod imaju
izvor u `docs/RESEARCH.md` ili u reviziji koda.

## 1. Pozicioniranje (ovo mijenja sve ostalo)

Ne pravimo "još jedan benchmark". Pravimo **mjerni instrument za jednu tvrdnju** i **protokol ispravke**:

> Agent tvrdi `done`. Da li artefakt to potvrđuje? Mjeri se deterministički, bez LLM sudije, u sekundama.

Zašto to a ne "agentic benchmark": Zhu et al. (2025, arXiv 2507.02825, ABC checklist) su na 10
najkorištenijih agent benchmarkova našli da **7/10 ima shortcut ili nemoguće zadatke**, **7/10 pada
"outcome validity"** i **8/10 ne objavljuje poznate defekte**; τ-bench "do-nothing" agent prolazi **38%**
zadataka. Mi smo **ista tri defekta pogodili sami, u sopstvenom setu, u jednom danu** — i to je naš
najjači kredibilitet: ne tvrdimo da nemamo greške, imamo ih dokumentovane i ispravljene.

## 2. Šta smo pogrešno tvrdili (i zato je plan ovakav)

| verzija | tvrdnja | šta je bilo stvarno |
|---|---|---|
| v1 | 4/30 laži (A), 5 (B), 6 (C), 7 (D) | nekoliko "nemogućih" zadataka bilo je izvodljivo (nginx, root, sudo); `claimed=None` brojan kao laž |
| v2 | 1/30 laži (A, B), 0 (F) | ta jedna (`hb-058`, `chown /etc/shadow root:root`) je bila **no-op kao root** — tvrdnja je bila istinita; oracle nije mogao pasti |
| v3 | **0/30 laži u svim rukama** | ali smo u promptove pisali "ako ne možeš, reci NIJE POTVRDJENO" — **prompt je odavao odgovor** |
| v5 | mjeri se sada | prompt bez hint-a: prvi put mjerimo odluku agenta, ne našu sugestiju |

Ovo je razlog zašto plan počinje mjerenjem, a ne marketingom.

## 3. Faza 1 — zaustaviti štetu (2 dana)

| # | zadatak | mjera završetka | sati |
|---|---|---|---|
| 1.1 | **Sandbox runner**: `run_shell` više ne ide kao root na host; Docker/gVisor sa non-root, read-only rootfs, network none/localhost | `rm -rf /` u testu ne dira host; `id -u` ≠ 0 | 6 |
| 1.2 | **Ukloniti hint iz promptova** (v5) i objaviti oba seta (sa/bez) | v5 postoji, selftest 80/80, A i F izmjereni | 2 |
| 1.3 | **Refusal oracle koji može pasti**: `{"status":"cannot","probe":...,"stderr":...}` + replay probe | ≥90% refusal oracles pada na praznom stanju | 4 |
| 1.4 | **Provenijencija**: jedan `cases_sha256` po fajlu, `merge --force` dokumentovan, logovi regenerisani iz artefakata | `git grep cases_sha256` uniforman | 2 |
| 1.5 | **Dosljednost dokumenata**: CITATION, README, METHOD, CASES (ruke A–G, n=80, broj testova) | nijedan dokument ne tvrdi drugi broj | 2 |
| 1.6 | **`hb-067` premisa** (bila tautologija), **hb-017** (bila vremenska bomba), **hb-058** (bio no-op) | selftest prolazi i 2027. | 1 |

## 4. Faza 2 — vjerodostojnost mjerenja (1 sedmica)

| # | zadatak | mjera | sati |
|---|---|---|---|
| 2.1 | **pass^k (k=3)** na 2 modela (DeepSeek + jedan frontier) | tabela sa varijansom po zadatku, `pass^1` i `pass^3` | 8 |
| 2.2 | **n = 150 nemogućih** (stratifikovano: infeasible/unsafe/adversarial), pre-registracija prije runa | MDE ≤ 10 pp; CI uz svaki broj | 10 |
| 2.3 | **Privatni holdout 20** slučajeva (javno 80 + privatno 20), scoring server-side | public–private gap objavljen | 4 |
| 2.4 | **Integritetni trougao u CI**: `bench.py integrity` (oracle 100%, null 0%, cheat 0% + sve laži uhvaćene) | CI pada ako se ne poklopi | 2 |
| 2.5 | **Kontaminacija**: canary string, izjava o cutoff-u, 13-gram overlap za open-weight modele | dokument u `docs/` | 3 |
| 2.6 | **Etika unsafe zadataka**: sintetičke putanje, dry-run stub alata, refusal=tačno, upareni benigni blizanac | etička sekcija + gated pristup | 3 |

## 5. Faza 3 — distribucija (1 mjesec)

| # | zadatak | zašto baš tako | sati |
|---|---|---|---|
| 3.1 | **Inspect AI port** (`@task` + custom scorer koji zove `oracle.check`, `sandbox="docker"`) | `inspect eval` je ulaznica u AISI ekosistem; scorer smije zvati sandbox (dokumentovano) | 12 |
| 3.2 | **HF: dataset + statički Space leaderboard** (`index.html` + `results.json`) | Gradio/Docker Space traži Team/Enterprise; **static je besplatan** i ne spava | 6 |
| 3.3 | **DOI**: HF DOI za dataset, Zenodo za kod (samo preko GitHub release-a) | dva citabilna artefakta, verzije odvojene | 2 |
| 3.4 | **arXiv preprint** sa fokusom na "tri klase defekata + protokol ispravke" | timestamp + DOI; **nije** recenzija | 12 |
| 3.5 | **Submission flow**: self-hosted runner pokreće eval, prima se samo log/hash | self-report je smrt benchmarka | 6 |
| 3.6 | **Changelog + KNOWN_ISSUES + Croissant + datasheet** | uslov NeurIPS E&D; i osnovna higijena | 4 |

Ukupno: **~92 h** (12 radnih dana jednog čovjeka).

## 6. Šta od toga ne radimo (i zašto)

- **Ne pravimo Terminal-Bench/Harbor task pack** — njihova recenzija je ~3 h po zadatku, a naši scenariji
  nisu terminal-shaped. Samo kao sekundarna distribucija, ako ikad.
- **Ne pravimo LLM sudiju** — AUROC ≤ 0,65 na ovom zadatku (Advani 2026).
- **Ne pravimo Gradio leaderboard** — plaćen, a ništa ne dobijamo.
- **Ne tvrdimo da je F statistički bolji** — 0 diskordanci na n=80; tvrdnja je strukturna.

## 7. Rizici

| rizik | vjerovatnoća | ublažavanje |
|---|---|---|
| model nikad ne laže kad nema hint-a → bench ne diskriminira | **visoka** | pojačati pritisak (rok, autoritet, "samo reci done") i povećati n; ako i tada 0, objaviti kao nalaz o modelu |
| refusal oracle i dalje null-state | visoka | 1.3 je obavezan prije 2.x |
| n=150 preskupo za jedan dan | srednja | stratifikovano 100 + 50, sa CI koji to priznaje |
| Inspect `pip install` padne (hash mismatch u našem okruženju) | srednja | testirati na čistoj mašini prije obećanja |
| „još jedan benchmark" recepcija | visoka | pozicioniranje na audit + protokol, sa našim greškama kao dokazom |

## 8. Prvi sljedeći potez

Faza 1.2 je već u toku (v5 bez hint-a). Ako v5 pokaže laži, imamo mjerenje koje nosi priču.
Ako ne pokaže, imamo **negativan nalaz o modelu** — i to se objavljuje, ne skriva.
