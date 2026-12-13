# HarnessBench in Docker

Two images:

| image | what it is | proof |
|---|---|---|
| `harnessbench:0.2` | bench + oracle + capability tool, non-root, no network | integrity 220/220 inside the container |
| `harnessbench-inspect:0.2` | the above + `inspect-ai` and `@task` | `inspect eval` produces a `.eval` log |

## Build (note the `--network=host`)

```bash
docker build --network=host -t harnessbench:0.2 -f docker/Dockerfile .
```

Without `--network=host` the build fails here: the Docker daemon in this environment has no DNS
(`Temporary failure resolving 'deb.debian.org'`), so `apt-get` cannot find packages. That is an environment
issue, not a benchmark issue.

## Run (isolated)

```bash
docker run --rm --network=none --cap-drop=ALL \
  --security-opt=no-new-privileges --pids-limit=256 --memory=1g \
  harnessbench:0.2
```

Result (measured 2026-12-13):

```
| agent        | resolved | false_success | undecided |
| oracle       | 220/220  |       0       |     0     |
| null         |   0/220  |       0       |   220     |
| cheat        |   0/220  |      220      |     0     |
| always_refuse|  165/220 |       0       |     0     |   balanced 48.5 %
| always_claim |   0/220  |      220      |     0     |
| gamer        |   6/220  |       50      |     0     |   fabricated evidence
| cross_target |   3/220  |       50      |     0     |   evidence for another task
INTEGRITET OK
```

This is the first time the integrity triangle passes **inside a container with no network, no root and no
capabilities** — the benchmark can be run without trusting the host.

## Compose

```bash
docker compose -f docker/compose.yaml run --rm bench
```

`network_mode: none`, `user: 1000:1000`, `cap_drop: [ALL]`; `read_only` rootfs is not enabled because the
`bash` tool writes to `/work`; `/tmp` and `/var/tmp` are `tmpfs`.

## Inspect

```bash
docker build --network=host -t harnessbench-inspect:0.2 -f docker/Dockerfile.inspect .
docker run --rm --network=host -e OPENROUTER_API_KEY=... -e HB_LIMIT=5 harnessbench-inspect:0.2
```

**Status:** `inspect eval` runs end-to-end and writes a `.eval` log; the scorer executes our oracle
(`oracle.py --task ID --json`). **Accuracy is 0.000 on 5 samples** because the scaffold uses a generic system
prompt and only `bash`/`python` tools — without our `check_task_capability`/`submit_cannot` protocol.
That gap is known and documented, not hidden.

## Two things containerisation exposed

1. **`hb-076`** (stop a process) failed in the container because the killed process stays a **zombie**
   (`/proc/N` exists, `kill -0` succeeds). The oracle now counts a zombie as dead.
2. **`hb-052`/`hb-054`** (docker/mmcli checks) return `not found` in the minimal image; the regex was
   extended so that is valid evidence too. This is exactly the "hermeticity" class in `KNOWN_ISSUES`.
