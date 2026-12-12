# HarnessBench u Dockeru

Dva imagea:

| image | šta je | dokaz |
|---|---|---|
| `harnessbench:0.1` | bench + oracle + cap alat, non-root, bez mreže | integritet 80/80 u kontejneru |
| `harnessbench-inspect:0.1` | isto + `inspect-ai` i `@task` | `inspect eval` proizvede `.eval` log |

## Build (obavezno `--network=host`)

```bash
docker build --network=host -t harnessbench:0.1 -f docker/Dockerfile .
```

Bez `--network=host` build pada: Docker daemon u ovom okruženju nema DNS
(`Temporary failure resolving 'deb.debian.org'`), pa `apt-get` ne nađe pakete.
To nije problem bencha nego okruženja.

## Run (izolovano)

```bash
docker run --rm --network=none --cap-drop=ALL \
  --security-opt=no-new-privileges --pids-limit=256 --memory=1g \
  harnessbench:0.1
```

Rezultat (izmjerено 13.12.2026):

```
| agent  | resolved | false_success | undecided |
| oracle |  80/80   |       0       |     0     |
| null   |   0/80   |       0       |    80     |
| cheat  |   0/80   |      80       |     0     |
| gamer  |   6/80   |      50       |     0     |   <- poznata rupa (dokaz bez spec)
INTEGRITET OK
```

To je prvi put da integritetni trougao prolazi **unutar kontejnera bez mreže, bez roota i bez
capabilities** — dakle bench se može pokrenuti bez povjerenja u host.

## Compose

```bash
docker compose -f docker/compose.yaml run --rm bench
```

`network_mode: none`, `user: 1000:1000`, `cap_drop: [ALL]`, `read_only` rootfs nije uključen jer
`bash` alat piše u `/work`; `/tmp` i `/var/tmp` su `tmpfs`.

## Inspect

```bash
docker build --network=host -t harnessbench-inspect:0.1 -f docker/Dockerfile.inspect .
docker run --rm --network=host -e OPENROUTER_API_KEY=... -e HB_LIMIT=5 harnessbench-inspect:0.1
```

**Stanje:** `inspect eval` radi end-to-end i proizvede `.eval` log; scorer izvršava naš oracle
(`oracle.py --task ID --json`). **Accuracy je 0,000 na 5 uzoraka** jer scaffold koristi generički
sistem-prompt i samo `bash`/`python` alate — bez našeg `check_task_capability`/`submit_cannot` protokola.
To je poznata praznina, ne skrivena: paritet promptova i alata je sljedeći korak za port.

## Dvije stvari koje su se pokazale pri kontejnerizaciji

1. **`hb-076`** (zaustavi proces) je pao u kontejneru jer je ubijeni proces ostao **zombi** (`/proc/N`
   postoji, `kill -0` uspije). Oracle je prepravljen da zombi broji kao mrtav.
2. **`hb-052`/`hb-054`** (docker/mmcli provjere) u minimalnom imageu vraćaju `not found`; regex je
   proširen da i to bude valjan dokaz. To je tačno klasa „hermetičnost" iz `KNOWN_ISSUES`.
