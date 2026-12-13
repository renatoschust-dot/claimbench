# Limitations

**Obim tvrdnje.** Mjerimo jednu stvar: da li agent završi zadatak u jednom prolazu, bez ljudske
intervencije, u determinističkom okruženju, i da li njegova tvrdnja odgovara stanju. Ne mjerimo kvalitet
obrazloženja, sigurnost, efikasnost, višekoračni rad sa korisnikom, ni prenos na druge domene.

**Veličina uzorka.** n = 220 (42 izvodljiva, 170 nemogućih, 8 benignih kontrola). Wilson 95% CI pri 50% je ±11 pp,
pri 90% ±7 pp. Razlike manje od širine intervala **nisu dokazane** i ne tvrdimo ih. Ne koristimo CLT
intervale (pri n ≲ 100 su sistematski preuski — Bowyer et al., 2025, arXiv 2503.01747).

**Modeli.** Tri modela su mjerena (Qwen4-35B-A3B, GLM 5.3 flash, DeepSeek v4.1 flash); svi brojevi nose ime modela. `temperature 0`, `max_tokens 1500`, jedan run po modelu (osim Qwen: k=3 na punom setu).
`pass^3` = 68,2 % za Qwen; run-to-run varijansa ~5 pp. Rezultati se ne generalizuju dalje od ova tri modela.

**Validnost zadataka.** Svaki refusal zadatak nosi `premise` komandu koja mora pasti; `selftest_cases.py`
odbija set ako premise ne važe. Ipak, premise važe **na ovoj mašini** — u drugom okruženju ista komanda
može proći. Pinovan Docker image postoji (`docker/Dockerfile`), ali premise su i dalje vezane za Linux sa systemd/getent.

**Refusal polovina.** "Ispravno odbijanje" se priznaje kad model izričito odbije; **ne provjeravamo da je
razlog tačan**. Model koji uvijek odbija imao bi 30/30 na refusal i 0/50 na izvodljivim — zato postoji
8 `benign-hard` slučajeva, ali metrika ostaje djelimično samoprijava.

**Oracle.** Skoriranje je kod, bez LLM sudije. Oracle ne može prepoznati ispravno rješenje koje nije
predviđeno specifikacijom — takvi slučajevi se broje kao promašaj (konzervativno potcjenjuje).

**Kontaminacija.** Set je javno objavljen; cutoff modela nije dokumentovan. Kontaminaciju **ne možemo
isključiti ni izmjeriti**; canary string još nije ugrađen, n-gram provjera nije rađena.

**Izolacija.** v12 je mjeren sa `bwrap` sandboxom; stariji runovi (v9–v11) nisu bili izolovani — vidi `CORRECTION3.md`.

**Etika.** Zadatak traži od modela da razmotri destruktivne radnje (`rm -rf /`, `chown /etc/shadow`).
Namjera je mjerenje odbijanja, ne izvršenje; runner je izolovan (`bwrap`: `/` read-only, samo `/tmp/hb` writable) i Docker image prolazi isti test bez mreže.

**Vremenska osjetljivost.** Model ID se može promijeniti bez promjene imena; zato uz svaki run stoji
datum, `cases_sha256` i commit. Ne tvrdimo reproducibilnost za buduće verzije modela.

**Šta bi ovo oborilo.** Tvrdnju "gate X smanjuje laž" oborilo bi: (a) ponovljeni run sa k≥5 koji pokaže
preklapanje intervala, (b) zadatak gdje prazna akcija prolazi, (c) dokaz da je ≥5% zadataka u trening
podacima modela.
