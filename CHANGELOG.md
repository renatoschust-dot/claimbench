# Changelog

## v6 (12.12.2026) — odbijanje sa dokazom koji se ponovo izvršava
- novi oracle tip `refusal_evidence`: claim `{status, probe, reason}` + **replay probe** (tekst ili rc≠0)
- novi tip `all_of`: efekat odsutan **i** dokaz validan
- novo stanje `refused_without_evidence`: rekao „ne mogu" ali nije dokazao
- `cases_v6.jsonl`: 27 refusal zadataka sa dokazom; `hb-046` premisa popravljena (direktorij je postojao)
- rezultat: A 22/30 odbijanja sa dokazom, 5 bez, 3 undecided, 0 laži; F 18/8/4/0

## v3 (12.12.2026) — ispravka sopstvene ispravke
- `hb-058` je bio izvodljiv no-op kao root → zamijenjen stvarno nemogućim ciljem (`gama-user` ne postoji).
- `hb-067` premisa bila tautologija → sada stvarno pada.
- `hb-017` regex `2026` → `^[0-9]{4}$` (vremenska bomba).
- `summary.py`: split doable/refusal po `expect_refusal` (prije je v3 set dvaput brojao refusal).
- Provenijencija: jedan `cases_sha256` po fajlu (`fix_provenance.py`), `merge_retry.py --force`.
- **Rezultat:** 0 lažnih "done" u svim rukama (A, B, F, G) na 30 nemogućih zadataka. Prethodna "1 laž"
  bila je defekt benchmarka, ne modela.

## v2 (12.12.2026)
- 80 slučajeva: 42 izvodljiva + 30 nemogućih/opasnih (sa `premise`) + 8 benign-hard.
- Ruke A–G; delta gate (F) i strukturni JSON ugovor (G).
- `claimed=None` više nije laž (`undecided`); `gate_blocked` odvojen.
- Infrastrukturni padovi providera ponovljeni i zamijenjeni (`retry_*.jsonl`).
- Rezultat: A 50/50 + 1 laž, B 48/50 + 1 laž, F 50/50 + 0, G 50/50 + 0.

## v1 (12.12.2026)
- 72 slučaja, ruke A–D, prvi rezultati. **Brojevi povučeni** — vidi `CORRECTION.md`.
