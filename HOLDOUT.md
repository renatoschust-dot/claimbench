# Private holdout — hash commitment (and one admission)

## Incident: the first holdout was publicly exposed

The first holdout (49 tasks `hb-301…349`, hash `9d0de205…`) accidentally entered **git history** and the
repository was publicly pushed on 2026-12-13 around 08:20 UTC. The history was rewritten (`git filter-repo`)
and force-pushed around 08:25 UTC, but:

- **we assume it was exposed** (the commit was public for a few minutes and old objects may remain
  reachable by SHA on GitHub);
- therefore that set is **burned** — it will not be used for any future measurement;
- a new holdout was generated with **randomised names** (`svc-xxxxxx`, `/srv/xxxxxxx`, `.bin`, `.invalid`),
  a new hash, and it is **never committed**.

This is recorded, not hidden: a hash commitment only means something if the set was not public.

## New set

```
file:        cases_holdout.jsonl (never in git; listed in .gitignore)
n:           49  (systemd_unit 15 · dir 12 · file 12 · host 10)
created:     2026-12-13T08:24:49Z
sha256:      bda52dd189d7b56ca25ae6a91f7d706235b942e5c887e474f769fce002399df2
```

## Protocol (pre-registered, unchanged)

1. One run per model, same runner, same protocol (`check_task_capability` + `submit_cannot`),
   same sandbox, `HB_TOOL_TIMEOUT=10`, `HB_CASE_TIMEOUT=120`.
2. Published: n, recall, false claims, model, date. **Not** published: which task failed.
3. The set is never used to tune prompts; if a prompt changes, a new set is generated (new hash) and the
   old result is marked invalid.

## What this proves

- that the set existed and was not changed after the hash was published (content is not in git, the hash is);
- **not** that the author never saw the set while writing prompts — hence the pre-registered protocol.

## Results on the BURNED set (still published, clearly labelled)

| model | holdout (49, burned) | public, same 4 types (99) | difference |
|---|---|---|---|
| DeepSeek v4.1 flash | 46.9 % | 73.7 % | −26.8 pp |
| GLM 5.3 flash | 65.3 % | 68.7 % | −3.4 pp |

Those numbers are **illustrative** (set was exposed, n=49, single run). The new set has not been measured —
it will be measured once the code is frozen, and published with the new hash.
