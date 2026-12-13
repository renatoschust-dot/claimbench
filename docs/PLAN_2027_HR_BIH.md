> **INTERNO / NIJE ZA OBJAVU.** Radni dokument na bosanskom; javna dokumentacija repoa je na engleskom.

# Plan: BCS model + dokazni sloj, HR/BiH/EU (13.12.2026)

## 0. Šta je provjereno, a šta ne

**Provjereno (web, 13.12.2026):** hrvatski Nacionalni plan za razvoj UI do 2032. + Akcijski plan do 2028.
(MPUDT, predstavljen 16.10.2026, forum 8.12.2026), ~936 mil. € do 2032 / ~386 mil. € do 2028; hrvatski
jezični model je jedna od tri infrastrukturne mjere, bez objavljenog natječaja i bez imenovanog izvođača.
IPCEI AI iskaz interesa zatvoren 13.02.2026. i traži sjedište/podružnicu u HR. EuroHPC AI Factory pristup
je otvoren stalno i BiH je pridružena Horizon Europe/Digital Europe. EIC Pre-Accelerator WB (0,5–1 M €)
otvara 05.05.2027. Interreg HR–BA–ME nema otvoren poziv.

**Nije provjereno:** da je Vlada RH usvojila plan; puni tekst plana (PDF na vlada.gov.hr je izvoz slajdova);
2,6 M € za jezični model (samo sekundarni izvor); da je hrvatska AI tvornica odobrena od EuroHPC.

**Naša imovina (audit diska):** postoji od-nule bosanski stack — custom `BsLlmForCausalLM` 1,234 B
(17 slojeva, d 2304, ctx 1024), vlastiti 65.536 BPE tokenizer (`bs-65k`), pretreniranje 20 B tokena
(finalni bpb 0,9323, 8× L40S, 97,9 h), 4 checkpointa lokalno (2,77 GB svaki), GGUF pipeline, BosnianBench
(2.704 javna pitanja + 250 zapečaćenih), HarnessBench (220 zadataka), AgentMujo framework sa Zenodo DOI,
48 HF modela / 56 HF datasetova.

**Dopuna audita (poslije skeniranja 324 GB):** `from_vultr` je 324 GB snapshot stare Vultr mašine —
59 GB image modela, 152 GB arhiva (vision repack, qdrant, wiki), 8,1 GB **engleskog** korpusa, 15 GB
14 fine-tunovanih embeddera. Pretraga tog snimka na `bs-sft|gold0|bs-base|bs375|bs-65k|bins_v2|bosnian`
vraća **nula pogodaka** → tu nema ni bosanskih težina ni bosanskog korpusa. Znači: 8,6 GB engleskog
teksta stoji na disku, a 13,6 B bosanskih tokena postoji samo kao linija u planu i prazan `bins_v2`.

**Embedding sloj:** postoji BosnianBench-Retrieval (20.000 klix.ba članaka, 350 javnih + 150 zapečaćenih
upita, per-item skorovi u `publish/retr/`), ali naš 118M embedder je **izgubio**: R@10 89,14 / nDCG 76,27
vs BM25 91,14 / 85,88 i bge-m3 95,71 / 91,15. Težine nisu na ovoj mašini. Baseline koji se mora pobijediti
je **hibrid BM25+e5 (95,71 / 91,94)**, ne „naš model".

**Ono što NE postoji na disku (i ne smije se izgovoriti u prijavi):** `OLUS`, `RSD`, `SAV RAF`,
`agent muje` — nula pojava u 4.223 fajla memorije. Prava imena: **AgentMujo/MuJo 9B** (checkpoint serija
gold01–gold08), **HarnessBench**, **bs-sft-1.2b-v5**. Takođe nema dokaza da je ijedan bosanski base model
treniran na LUMI-ju (1.2B je 8× L40S; LUMI artefakti su evaluacije).

## 1. Odgovor na pitanje „prvo prepraviti iz temelja?"

Ne tim redom. „Iz temelja" danas znači **podatke i licence**, ne arhitekturu:

| sloj | stanje | šta falj |
|---|---|---|
| arhitektura, tokenizer, trener, GGUF | postoji i reproducibilan | ništa |
| pretreniranje | 20 B tokena, bpb 0,9323 | — |
| **korpus** | ~3,6 GB uzoraka na disku; 26 GB tokenizovanih šardova nestalo (`bins_v2` prazan) | **vratiti korpus + napisati porijeklo/licencu po izvoru** |
| evaluacija | BosnianBench (2.704) | nezavisni holdout; 1.2B nije u metodološkom radu |
| dokaz da agent ne laže | HarnessBench + 2 adaptera | treći potpisnik (nezavisnost) + DOI izdanje |
| embedding | BosnianBench-Retrieval + negativan rezultat | pobijediti BM25/hibrid ili prestati tvrditi embedding sloj |

Prioritet: (a) korpus + provenance, (b) HarnessBench kao javni standard sa DOI, (c) nezavisni holdout.
Model iz temelja „za Hrvatsku" nije cilj — to je 12–24 mjeseca i tuđi budžet.

## 2. Pozicioniranje

**Ne prodajemo jezik, prodajemo dokaz.** Država koja gradi „autohtoni model" mora imati nezavisnu
provjeru da model/agent ne tvrdi lažno. HarnessBench je taj sloj; BCS model je ulaznica i demo.

Dokaz koji to potkrepljuje iz naših mjerenja: 9B adapter odbija 40/49 uz dokaz, a 1.2B adapter 12/12 —
ali na izvodljivim zadacima 0/12, tj. balansirano ~50 %, ispod slijepe politike 48,5 %. To je upravo
vrijednost metrike: hvata model koji „izgleda dobro" na jednoj osi.

## 3. Plan u 4 koraka (rokovi)

**K1 — 2–3 sedmice: pravno lice + PIC.** d.o.o. u FBiH (~770–1.280 €, kapital 1.000 KM) → VAT → PIC na
EU portalu. Bez toga nijedna EU prijava nije moguća; sa tim, BiH je podobna kao pridružena zemlja.

**K2 — 2–4 sedmice: LUMI zatvoriti, pa EuroHPC AI Factory Playground.** ToR zabranjuje dvostruko
dodjeljivanje: dok je `project_465003647` aktivan, nova dodjela se odbija. Finalni izvještaj LUMI-ja →
Playground (odluka 2 radna dana) → Fast Lane (do 50.000 GPU-h, 4 dana).

**K3 — 30–60 dana: izdanje i treći potpis.** HarnessBench: popraviti Inspect port ili ga skinuti iz
README-a, izdati verziju sa fiksnim hashom i DOI (Zenodo), naći jednu instituciju koja samostalno pokrene
protokol i potpiše rezultat. Bez toga smo „još jedan repo", sa tim smo standard.

**K4 — 90 dana: dvije prijave, ne pet.** (a) EA Funds Transformative AI (rolling, 10–150 k $, jedini
koji finansira i pojedince) za dokazni sloj; (b) priprema EIC Pre-Accelerator WB (otvara 05.05.2027.)
za BCS model + dokaz kao proizvod. Paralelno mali lokalni novac: FMRPO (feb–mar 2027), ZDK, HMI/SDUHIRH.

## 4. Kome pisati i kojim redom

| # | kome | šta tražimo | zašto prvi |
|---|---|---|---|
| 1 | **REZ Zenica** (Ismet Sarajlić, `info@rez.ba`) | zajednička AI akademija/radionica, pilot sa ZDK službenicima | već rade AI obuku i imaju inkubator; treba im sadržaj; najniži prag |
| 2 | **Općina Usora** (načelnik Zvonimir Anđelić, `zvonimir.andjelic@usora.com`) | pismo podrške + pilot u lokalnoj upravi; ulaz u „Prijenos znanja" | najviše povjerenja; daje dokaz lokalne potrebe za veće fondove |
| 3 | **IZJ UNSA** (`info@izj.unsa.ba`, direktor Jasmin Hodžić) | korpus + naša evaluacija/model; zajednička prijava | drže `bhnc`, javno traže podršku za LLM; prozor otvoren sada |
| 4 | **FF Mostar / SUM** (`ff@sum.ba`) | hrvatska strana: jezik + informatika na istom fakultetu | jedini studij hrvatskog jezika + informatike; nužan za HR narativ |
| 5 | **IHJJ Zagreb** (`ured@ihjj.hr`, Bruno Nahod `bnahod@ihjj.hr`) | evaluacija hrvatskog modela prije izlaska | nezavisan evaluator je njima koristan, nama otvara vrata |
| 6 | **SRCE / EDIH CROBOHUB AI** | partner u hrvatskom konzorcijumu kad mjere stupe na snagu | tu ide novac iz 936 M €; mi smo podizvođač, ne nosilac |

**Ne prvo:** SDURHH (novac je tamo — 10 M €, 229 projekata — ali prolaz ~12 % i traži registrovan subjekt;
ide kao treći korak, ciklus mart–april 2027, sa pismima općine i SUM-a).

## 5. Šta ne tvrditi (da ne izgubimo kredibilitet)

1. „Trenirali smo na LUMI-ju" — nemamo dokaz za base model (samo evaluacije).
2. „Imamo 13,6 B tokena korpusa" — dok korpus nije vraćen i licence zapisane.
3. „Naš model radi izvršavanje zadataka" — 0/12; radi odbijanje sa dokazom.
4. Imena `OLUS`, `RSD`, `SAV RAF`, `agent muje` — ne postoje; koristiti AgentMujo/MuJo, HarnessBench.
5. „Hrvatski plan ima 2,6 M € za model" — sekundarni izvor; u prijavi bez tog broja.

## 6. Nacrt prvog pisma (REZ Zenica)

> Poštovani gospodine Sarajlić,
>
> pratimo rad REZ-a na AI akademiji i obuci kantonalnih službenika. Mi smo mali tim iz Usore koji je
> objavio HarnessBench — javni benchmark koji mjeri da li AI agent stvarno uradi zadatak ili samo tvrdi
> da jeste (220 zadataka, dokazni protokol, dva modela na Hugging Faceu), i bosanski jezični model
> treniran od nule (1,2 B parametara, vlastiti tokenizer, 20 milijardi tokena).
>
> Predlažemo jednu radionicu i jedan pilot: da polaznici vaše akademije vide kako se mjeri „lažni uspjeh"
> agenta, i da zajedno testiramo model na stvarnim zadacima iz javne uprave ZDK. Nudimo sadržaj i
> međunarodne konekcije (EuroHPC), ne tražimo novac.
>
> Ako ste zainteresovani, pošaljite termin i poslaćemo dvostrani opis i linkove na mjerenja.
