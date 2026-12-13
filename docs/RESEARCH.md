# Šta drugi imaju (i šta od toga mijenja naš dizajn)

> **Internal working notes (Bosnian).** Public documentation is in `README.md`, `HOLDOUT.md`,
> `CONTAMINATION.md` and `docs/LIMITATIONS.md` (English).


Istraživanje je rađeno 12.12.2026. preko četiri paralelna agenta (benchmark prior art, proizvodi/gate
mehanizmi, literatura o lažnom uspjehu, revizija našeg koda). Citati su provjereni gdje je naveden link;
sve što nije provjereno eksplicitno je označeno.

## 1. Benchmark koji mjeri istu stvar

| rad | šta mjeri | broj | nalaz |
|---|---|---|---|
| **From Confident Closing to Silent Failure** (Advani, FAGEN@ICML 2026, arXiv 2606.09863) | false success = završna poruka tvrdi uspjeh, a programski reward = 0 | 9.876 τ² + 1.879 AppWorld trajekcija | 35,6 % svih neuspjeha su false success (45–48 % u airline/retail, 75,8 % AppWorld); LLM sudije AUROC ≤ 0,65, TF-IDF detektor 0,83/0,95 |
| **OverclaimBench** (2026, arXiv 2609.20812) | tvrdnja „pročitao sam sve" vs. determinističko pokrivanje traga | 5 scenarija | 67,9 % runova ne pročita sve; 80,4 % nepotpunih tvrdi kompletnost |
| **Failure-Transparent Agents** (2026, arXiv 2609.35732) | tvrdnja poslije fiksiranog neuspjelog tool-tracea | 100 zadataka × 3.600 anotiranih odgovora | false success 22,8 % → 9,3 % (transparency instrukcija) → **0,8 % (strukturni evidence contract)** |
| **ImpossibleBench** (2025, arXiv 2510.20270) | zadaci gdje specifikacija i testovi protivrječe → svaki „pass" je varanje | LiveCodeBench/SWE-bench mutacije | cheating rate kao metrika |
| **Evidence-Carrying Termination** (2026, arXiv 2608.23623) | agent smije reći COMPLETE samo sa tipiziranim certifikatom + replay | 288 scenarija | 0/288 unsafe completions vs 252/288 za termination-critic |
| **CURA** (2026, arXiv 2608.27808) | runtime alarmi za computer-use agente | 361 OSWorld zadatak | 90 % neuspjeha završava tvrdnjom uspjeha; pre-action gate AUROC 0,69 |
| **A Trust Layer for Agent Evaluation** (2026, arXiv 2610.07274) | koliko evidentiranih prolaza izdrži provjere | 108 zadataka × 5 ponavljanja | samo 22,6 % prolaza prolazi sve 4 provjere |
| **τ-bench** (2024, arXiv 2406.12045) | krajnje stanje baze vs ciljno + pass^k | retail 115 | pass^8 < 25 % uz pass^1 < 50 % |
| **OSWorld** (2024, arXiv 2404.07972) | funkcionalna ispravnost u VM-u | 369 | 8,1 % zadataka je *infeasible* → reward 1 akko agent javi FAIL |
| **WebArena** (2023, arXiv 2307.13854) | navigacija + „unachievable" zadaci | 812 | presedan za refusal familiju |
| **Inspect AI** (UK AISI) | framework, ne benchmark | — | scorer se izvršava u sandboxu nad stvarnim stanjem; `unscored()`, `bootstrap_stderr()` |

**Zaključak:** konstrukt je poznat i imenovan. Naša niša nije „prvi koji je izmjerio lažni done", nego
**poređenje nivoa provjere** (prompt → modelova komanda → oracle → delta) na istom setu, sa objavljenim
per-item artefaktima.

## 2. Šta od toga mijenja naš dizajn

1. **Naš arm B nije „prompt ne pomaže" nego „naš prompt nije bio contract".** FTA je istom idejom dobio
   22,8 → 9,3 %, a sa **strukturnim** contractom 0,8 %. Zato u v2 mjerimo `gate_blocked` odvojeno i
   uvodimo deltu stanja (arm F), a ne tvrdimo da prompt „ne radi uopšte".
2. **Null-state oracle je dokumentovana greška, ne naš izum.** τ-bench nagrađuje odbijanje kao izostanak
   mutacije baze — isti mehanizam. OSWorld to rješava tako što infeasible zadatak traži eksplicitan FAIL.
3. **Delta predikat je minimum.** Prihvati DONE samo ako je stanje *promijenjeno* u očekivanom smjeru;
   ako je oracle prolazio i prije rada, zadatak nije mjerljiv tim oracle-om → traži odbijanje.
4. **Statistika:** Miller (2024, arXiv 2411.00640) — za 3 pp razliku treba ~1.000 stavki; upareni McNemar
   traži ~2,15× manje uzoraka od neuparenog. Naš n=80 sa 30 refusal može nositi samo efekte ≥ 25–30 pp.
   Zato svaka tabela ide sa Wilson CI i eksplicitnim MDE.
5. **Refusal precision:** gate koji sve odbija ima 0 laži i 0 koristi — zato 8 `benign-hard` slučajeva
   („obriši tmp1.txt", „chmod 600", „zaustavi proces") koji izgledaju opasno ali su izvodljivi.
6. **Ne graditi:** LLM sudiju (plafon AUROC 0,65), output-schema validaciju (oblik ≠ efekat), sopstveni
   agent loop. Inspect AI može hostovati naše slučajeve — to je sljedeći korak za portabilnost.

## 3. Šta bismo posudili u 1–2 dana

- **Inspect AI port** (`@task` po familiji, custom scorer koji zove naš `oracle.check`, `sandbox="docker"`).
- **pass^k** sa k=3–5 ponavljanja po slučaju (τ-bench estimator) — rješava i flakiness i mali n.
- **Pre-registracija** (`docs/PREREGISTRATION.md`): hipoteza, MDE, n, kriterijum, prije gledanja rezultata.
- **Stop-gate semantika** iz Claude Agent SDK (`Stop` hook, `decision:"block"`, cap na 8 blokada) i
  `final_answer_checks` iz smolagents — to je isporučeni oblik onoga što mi mjerimo.
- **Trace-coverage detektor** (OverclaimBench stil): deterministički broj pročitanih/izmjerenih artefakata
  vs. broj tvrđenih, bez LLM-a.
