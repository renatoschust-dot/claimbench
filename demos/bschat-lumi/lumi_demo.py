#!/usr/bin/env python3
"""lumi_demo.py — interaktivni demo bs-chat-1.2b-v2 (v9) na LUMI GPU.

Pokrece se preko lumi_demo.sbatch (1 GCD). Cita pitanja iz fajla ili stdin:
  - svako pitanje -> odgovor bez teksta (chat)
  - "g: <pitanje>" -> retrieval iz bosanske Wikipedije + grounded odgovor
  - "x" -> izlaz

Izlaz: markdown transkript (pitanje + odgovor + latency + tok/s), zapisuje se u
/project/project_465003886/gama/demo/transcript.md
"""
import json, os, re, sys, time, torch
from transformers import AutoTokenizer, AutoModelForCausalLM
from torch.nn.attention import sdpa_kernel, SDPBackend

BASE = "/project/project_465003886/gama/base1p2b"
CKPT = os.environ.get("CKPT", "/scratch/project_465003886/ckpt/sft_chat_v9/final.pt")
WIKI = os.environ.get("WIKI", "/scratch/project_465003886/wiki/bswiki.jsonl")
OUT = os.environ.get("OUT", "/project/project_465003886/gama/demo/transcript.md")
QS = os.environ.get("QS", "/scratch/project_465003886/demo/questions.txt")

SYS = ("Ti si bosanski asistent. Ako korisnik traži radnju, pozovi odgovarajući alat. "
       "Odgovori isključivo jednim pozivom alata u formatu:\n"
       '<tool_call>{"name": "ime_alata", "arguments": {...}}</tool_call>\nNe izmišljaj argumente.')

tok = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True)
model = AutoModelForCausalLM.from_pretrained(BASE, trust_remote_code=True, dtype=torch.bfloat16).cuda().eval()
sd = torch.load(CKPT, map_location="cpu", weights_only=True)
miss, unexp = model.load_state_dict(sd, strict=False)
print(json.dumps({"loaded": CKPT, "missing": len(miss), "unexpected": len(unexp)}), flush=True)


def gen(prompt, n=140, sysline=False):
    pre = ("Sistem: " + SYS + "\n" if sysline else "") + "Korisnik: " + prompt + "\nAsistent:"
    ids = tok(pre, return_tensors="pt").to("cuda")
    t0 = time.time()
    with torch.no_grad(), sdpa_kernel(SDPBackend.EFFICIENT_ATTENTION):
        out = model.generate(**ids, max_new_tokens=n, do_sample=False,
                             pad_token_id=tok.eos_token_id, eos_token_id=tok.eos_token_id)
    dt = time.time() - t0
    raw = tok.decode(out[0][ids["input_ids"].shape[1]:], skip_special_tokens=True)
    return "\n".join(l.rstrip() for l in raw.split("\n")).strip(), dt, int(out.shape[1] - ids["input_ids"].shape[1])


# ---- retrieval nad bosanskom Wikipedijom ----
CLEAN = re.compile(r"\[\[(?:[^\]|]*\|)?([^\]]*)\]\]")


def bare(s):
    return re.sub(r"[^a-z0-9 ]", "", s.lower().translate(str.maketrans("čćžšđ", "cczsd"))).strip()


def clean(p):
    p = CLEAN.sub(r"\1", p)
    p = re.sub(r"\{\{[^{}]*\}\}", " ", p)
    p = re.sub(r"<[^>]+>", " ", p)
    return re.sub(r"\s+", " ", p).strip()


IDX = None
if os.path.exists(WIKI):
    IDX = {}
    for line in open(WIKI, encoding="utf-8"):
        a = json.loads(line)
        IDX[bare(a["title"])] = a
    print(json.dumps({"wiki_articles": len(IDX)}), flush=True)


def find(q):
    if not IDX:
        return None, None
    q = q.strip().rstrip("?.! ")
    for pre in ("šta je ", "sta je ", "šta znaš o ", "sta znas o ", "objasni ukratko šta je ",
                "objasni ukratko sta je ", "objasni pojam ", "ukratko objasni pojam ", "ko je ",
                "koja je ", "koji je ", "gdje se nalazi ", "gde se nalazi ", "čime se bavi ", "cime se bavi "):
        if q.lower().startswith(pre):
            q = q[len(pre):]
            break
    b = bare(q)
    if b in IDX:
        return IDX[b], "exact"
    import difflib
    m = difflib.get_close_matches(b, list(IDX.keys()), n=1, cutoff=0.86)
    if m:
        return IDX[m[0]], "fuzzy"
    # posljednje: pretraga lead-a (prva recenica) — tacan token na pocetku lead-a
    import re as _re
    for key, a in IDX.items():
        if not a.get("text"): continue
        lead = bare(clean(a["text"][0])[:200])
        if b and _re.search(r"\b" + _re.escape(b) + r"\b", lead):
            return a, "lead"
    return None, None


def grounded(q):
    a, how = find(q)
    if not a:
        return "Nemam podatak o tome.", "nije nadjen", 0.0, 0
    ctx = ""
    for p in a["text"]:
        p = clean(p)
        if not p:
            continue
        if len(ctx) + len(p) > 640:
            if not ctx:
                ctx = p[:640].strip()
            break
        ctx = (ctx + " " + p).strip()
        if len(ctx) >= 450:
            break
    ans, dt, nt = gen("Odgovori na osnovu teksta.\nPitanje: %s\nTekst: %s" % (q, ctx))
    return ans, "izvor: %s [%s]" % (a["title"], how), dt, nt


def main():
    # zadaci su razdvojeni praznim redom (blok-po-blok u fajlu)
    blocks, cur = [], []
    for l in open(QS, encoding="utf-8"):
        z = l.rstrip("\n")
        if not z.strip():
            if cur: blocks.append("\n".join(cur)); cur = []
            continue
        if z.startswith("#"): continue
        cur.append(z)
    if cur: blocks.append("\n".join(cur))
    qs = [b for b in blocks if b.strip()]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    lines = ["# bs-chat-1.2b-v2 demo na LUMI (MI250X)\n", "checkpoint: `%s`\n" % CKPT]
    for q in qs:
        is_grounded = q.startswith("g:")
        if is_grounded:
            q = q[2:].strip()
            ans, info, dt, nt = grounded(q)
            mode = "grounded"
        else:
            sysline = q.lower().startswith("upiši") or "zakaži" in q.lower()
            ans, dt, nt = gen(q, sysline=sysline)
            info = "chat" + (" + system" if sysline else "")
            mode = "chat"
        tps = nt / dt if dt else 0
        print("\n=== [%s] Q: %s" % (mode, q), flush=True)
        if info.startswith("izvor"):
            print("    %s" % info, flush=True)
        print("    A: %s" % ans.replace("\n", "\n       "), flush=True)
        print("    %.2fs, %d tok, %.1f tok/s" % (dt, nt, tps), flush=True)
        lines.append("\n## [%s] %s\n" % (mode, q))
        if info.startswith("izvor") or info == "nije nadjen":
            lines.append("%s\n" % info)
        lines.append("```\n%s\n```\n_%.2fs, %d tok, %.1f tok/s_\n" % (ans, dt, nt, tps))
    open(OUT, "w", encoding="utf-8").write("\n".join(lines))
    print("\nTRANSCRIPT: " + OUT, flush=True)


main()
