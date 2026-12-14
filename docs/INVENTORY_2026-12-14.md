> **INTERNO.** Inventar koda i artefakata, izmjereno 14.12.2026. Metoda: `git clone --depth 1` svih javnih repoa +
lokalni `os.walk` brojanje linija po ekstenzijama; isključeni `.git`, `node_modules`, `site-packages`, `vendor`,
`third_party`, `dist`, `build`, `models`, `datasets`, `backups`, `out`.

# Inventar: koliko smo koda napravili

## 1. Sažetak

| sloj | broj |
|---|---|
| javnih GitHub repoa | **69** (16 ličnih + 46 gamai-io + 7 BH-Language-AI), 9 arhiviranih |
| repoa sa kodom | 64 |
| **linija koda u repozitorijima** | **316.457** (bez 237.785 linija generisanog SQL dumpa) |
| dokumentacije u repozitorijima | 79.647 linija |
| lokalni kod van gita (jedinstveni projekti) | ~119.000 linija |
| **procjena ukupno našeg koda** | **~435.000 linija** |
| sirovo na disku (uključujući kopije/backupove/vendor) | ~5,9 mil. linija — **nije** naš kod |

## 2. Najveći projekti (linije koda, iz klonova)

| # | projekat | linija | jezici |
|---|---|---|---|
| 1 | `gamai-io/gama-l` | 74.839 | Python 240 fajlova, shell, PS1 |
| 2 | `gamai-io/gama-mandate` | 46.424 | Python 267 |
| 3 | `BH-Language-AI/agentmujo-training` | 22.676 | Python 142 |
| 4 | `gamai-io/invoice-evidence` | 19.493 | Python 85 |
| 5 | `gamai-io/gama-decision-os` | 16.140 | Python 80 |
| 6 | `gamai-io/agentmujo-training` (stariji) | 13.629 | Python 138 |
| 7 | `BH-Language-AI/bh-decision` | 9.389 | Python 57, TS 19 |
| 8 | `gamai-io/dsc` | 8.822 | Python 74 |
| 9 | `gamai-io/evidence-first-agent-runtime` | 8.691 | Python 64 |
| 10 | `renatoschust-dot/gama-learn` | 8.522 | Python 13 + UI |
| 11 | `gamai-io/gamai-tripwire` | 7.061 | Python 51 |
| 12 | `gamai-io/gamai-guard` | 5.568 | Python 49 |
| 13 | `gamai-io/sigil-profile` | 5.214 | Python 34 |
| 14 | **`renatoschust-dot/claimbench`** | **3.981** | Python 42 + 27 shell skripti |

`renatoschust-dot/ple-gama-harness` ima 237.785 linija **SQL** u 16 fajlova — to je podatkovni dump, ne kod; zato isključen.

## 3. Jezici (repozitoriji, bez SQL dumpa)

```
Python     297.325 → ~60k bez duplih vendored fajlova (vidi §5)
YAML        22.890
HTML         5.533
Shell        5.415
JS           5.305
TS           3.182
CSS          1.706
Rust         1.322
TOML         1.295
Go             713
```

## 4. Registri i artefakti

| registar | broj | dokaz |
|---|---|---|
| PyPI paketi | **6** | gama-mandate 1.2.1 (21.164 dl/30d), gama-decision-os 3.3.0 (3.688), proofgate-runtime 0.3.16 (3.173), sigil-profile 0.22.16 (1.439), gamacua 0.1.7 (781), gama-fastpath 0.1.4 (216) |
| MCP servera (zvanični registar) | 9 | `registry.modelcontextprotocol.io` |
| HF modela / datasetova | 69 / 91 | 113.951 preuzimanja (55 % isti 9B u 9 repoa) |
| Zenodo DOI | 5 | AgentMujo 1.9.0, cua v1.2.0, … |
| Oracle skripti | 4.478 fajla / 271.593 linija | uglavnom kopije harnessa |

## 5. Zašto je sirovi broj 5,9 mil. pogrešan

Isti fajlovi postoje u više kopija:

```
/opt/gama-harness/research   1.843.794 linija  (korpus, ne naš kod)
/opt/gama-harness/_changes     476.686          (snapshotovi izmjena)
/srv/migrate                 1.920.674          (migracija cijelog diska)
/root/gamaos/out               224.960
/root/gamaos/backups            74.798
gama_harness.py                75.402  × 4 kopije
```

Zato: **jedinstveni naš kod ≈ 435.000 linija**, sve ostalo su kopije, snapshotovi i vendor.

## 6. Šta od ovoga ima vanjski trag

- 1 tuđi fork (`D-Aldin/agentmujo-training`), 0 tuđih PR-ova, 1 zvjezdica.
- 3 tuđa kvantizovana izdanja našeg 9B modela (`mradermacher`, 7.218 dl).
- 0 citata na svih 5 DOI.
