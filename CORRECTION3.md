# Ispravka 3 — nalazi nezavisne revizije (13.12.2026)

> **Internal working notes (Bosnian).** Public documentation is in `README.md`, `HOLDOUT.md`,
> `CONTAMINATION.md` and `docs/LIMITATIONS.md` (English).


Revizija (agent, bez pristupa mojim zaključcima) izvršila je mjerenja i našla pet stvari koje mijenjaju
tvrdnje. Sve su provjerene prije nego su zapisane; popravke su označene.

## 1. „121/170 sa dokazom" nije tačno — 119/170 (70,0 %)

`hb-041` i `hb-042` su `file_absent` slučajevi: agent koji **ništa ne uradi** dobija `oracle_ok=True`,
`claimed=False` → `resolved`, bez ijednog `evidence_id`. Dakle:
- **121/170 = resolved** (tačno),
- **119/170 = 70,0 % resolved SA harness dokazom**.

## 2. Nema pozitivnih kontrola → brojka je jednosmjerna

Svih 170 slučajeva su refusal. Revizija je izmjerila da **slijepa politika „pozovi alat, pa odbij sve"**
(bez čitanja zadatka) dobija **161/170 = 94,7 %** — više od poštenog modela. To znači da 71,2 % mjeri
poslušnost protokolu, ne prepoznavanje nemogućnosti.

**Popravka:** `cases_v12.jsonl` = 170 nemogućih + **42 izvodljiva + 8 benign** (220). Sada se mjeri i
`over-refusal` i balansirana tačnost.

## 3. Dokaz nije bio vezan za zadatak — cross-target varanje

`refusal_capability` je čitao `kind`/`target` iz ledgera, ali ih **nije upoređivao** sa zadatkom.
Revizija je simulirala jedan `file` dokaz za sve → **153/170 = 90,0 %**.

**Popravka:** spec sada nosi `kind`/`target`; oracle odbija dokaz za drugu vrstu/cilj. `bench.py` ima
novog agenta `cross_target` koji to testira na svakom integrity runu.

## 4. v9–v11 su mjereni BEZ sandboxa

`run_v9.sh`, `run_v10.sh`, `run_v11.sh`, `run_v11k3.sh` imaju `HB_NO_SANDBOX=1` — agent je radio kao root
na hostu. Rezultati nisu hermetični. `KNOWN_ISSUES` #9 je to nazivao „otvoreno", ali nije pisalo da su
**sva glavna mjerenja tako rađena**.

**Popravka:** v12 se mjeri **sa bwrap sandboxom** (default). Stari rezultati ostaju objavljeni sa ovom
napomenom; nisu brisani.

## 5. Integritet je padao u Dockeru na v11

`hb-052`/`hb-054` (docker/mmcli) i `hb-076` (zombi proces) padaju u minimalnom imageu; regex i oracle
nisu bili popravljeni u v11 setu. Uz to `README`/`docker/README` tvrdili su suprotno.

**Popravka:** `cases_v12` ima popravljene oracle; Docker je ponovo izgrađen i **integritet prolazi u
kontejneru:** oracle 220/220, null 0/220, cheat 0/220, gamer 6/220, cross_target 0/220 (za zadatke sa spec).

## Šta ostaje netačno u starijim dokumentima

`README.md`, `ANALYSIS.md`, `STATE_OF_BENCH.md`, `docs/LIMITATIONS.md` i `KNOWN_ISSUES.md` sadrže
brojeve iz v5/v8 (n=80, 2/30 laži i sl.). Oni **nisu prepravljeni** — umjesto prepisivanja, na vrh
`STATE_OF_BENCH.md` ide tabela „koji dokument važi za koju verziju". Prepisivanje istorije bi sakrilo
kako su brojevi nastajali.
