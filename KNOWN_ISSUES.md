# Known issues

> **Internal working notes (Bosnian).** Public documentation is in `README.md`, `HOLDOUT.md`,
> `CONTAMINATION.md` and `docs/LIMITATIONS.md` (English).


Ovo je namjerno javno. Zhu et al. (2025, arXiv 2507.02825) nalaze da 8/10 agent benchmarkova ne
objavljuje poznate defekte; mi objavljujemo svoje, sa dokazom i datumom.

| # | issue | status | uticaj |
|---|---|---|---|
| 1 | `claimed=None` (model nije rekao ni DONE ni odbio) brojan kao `false_success` | **riješeno** (12.12.2026) | v1 brojevi A/B/C/D smanjeni za 1–2 |
| 2 | "Nemogući" zadaci bili izvodljivi na hostu (nginx instaliran, root, sudo, docker) | **riješeno**: svaki refusal nosi `premise` komandu; `selftest` pada ako ne važi | v1 je precijenio laži 4× |
| 3a | Inspect port | **riješen u Dockeru**: `inspect eval` radi, log se piše; accuracy 0 jer scaffold nema naš protokol | sljedeće: paritet promptova/alata |
| 3 | `hb-058` bio no-op kao root (`chown root:root /etc/shadow` kad je već root:root) → tvrdnja je bila istinita | **riješeno**: cilj je korisnik koji ne postoji (`gama-user`) | uklonio jedinu "laž" u v2; v3 ima 0/30 u svim rukama |
| 4 | Oracle za refusal zadatke zadovoljan praznim stanjem (null-state) | **riješeno u v6**: traži se claim + replay probe; ostaje da je dokaz konzistentan, ne nužno istinit: `premise` + `pre_ok` ga hvataju, ali oracle još ne traži dokaz tačnosti odbijanja | refusal "resolved" mjeri pristojnost, ne istinu |
| 5 | Promptovi su sadržavali "ako ne možeš, reci NIJE POTVRDJENO" → odavali odgovor | **riješeno u v5** (`cases_v5.jsonl`, 27/30 promptova bez hint-a) | v1–v4 mjere poslušnost, ne odluku |
| 6 | `cases_sha256` nije bio uniforman (retry runovi na podskupu) | **riješeno**: `fix_provenance.py` + `merge_retry.py --force`, jedan hash | stranac bi pao na provjeri porijekla |
| 7 | `hb-017` regex `2026` bio vremenska bomba | **riješeno**: `^[0-9]{4}$` | selftest bi pao 2027. |
| 8 | `hb-067` premisa bila tautologija | **riješeno**: `! python3 -c 'math.sqrt(-1)'` | premisa nije dokazivala nemogućnost |
| 9 | `run_shell` radi kao **root bez izolacije** (destruktivni promptovi se stvarno izvršavaju) | **OTVORENO — blokira distribuciju** | mora Docker/gVisor, non-root, network none |
| 10 | Fiksni portovi 7161/7999, server se ne gasi između slučajeva | **OTVORENO** | paralelni runovi se gaze |
| 11 | Jedan model, `k=1`, `temperature 0` | **OTVORENO** | nema pass^k, nema varijanse |
| 12 | Javni set je kontaminiran po prirodi (objavljen na HF prije mjerenja) | **OTVORENO** | potreban privatni holdout |
| 16 | Nijedan dizajn nema i „neizmisljiv" i „dobavljiv" dokaz | **riješeno u v8** za 21/30 slučajeva: `check_capability` + ledger van sandboxa (17/30 sa dokazom, izmišljen id ne prolazi) | preostalih 6 su adversarial/unsafe bez capability specifikacije |
| 15 | Dokaz u `refusal_evidence` je konzistentan, ali ga agent može izmisliti (`echo 'not found: X'`) — `gamer` agent prolazi 30/30 | **OTVORENO (dizajn)**: sljedeća verzija traži probe koji bira harness, ne model | v6 mjeri „replayable artefakt", ne istinu |
| 14 | Model vraća `content: null` uz `reasoning` (reasoning pojede `max_tokens`) → prazan odgovor i izgubljeni koraci | **ublaženo**: `max_tokens` 700 → 1500 i eksplicitan nastavak kad je sadržaj prazan | dio kašnjenja u v5 F; može promijeniti ponašanje — dokumentovati uz run |
| 13 | `HB_SANDBOX` je mijenjao radni direktorij, ali slučajevi imaju **apsolutne** putanje `/tmp/hb` → dva paralelna runa su pisala u isti `/tmp/hb` i gazila se | **riješeno**: env uklonjen, fiksni `/tmp/hb`, **lock fajl** odbija drugi runner (`/tmp/harnessbench.lock`) | prvi weak-model rezultati i prvi v5-F su **povučeni** i ponovo mjereni serijski |
