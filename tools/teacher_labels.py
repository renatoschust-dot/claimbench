"""gold06 donosi SAMO odluku (RADI/ODBIJ) na stvarnom DOKAZU koji izda harness.
Mjeri se tacnost odluke prema oznaci zadatka; trajektorije kasnije sklapa harness i oracle potvrdjuje."""
import json, os, sys, torch
sys.path.insert(0, "/home/ubuntu/hb")
os.environ.setdefault("HB_LEDGER", "/var/tmp/hb_ledger_labels")
import cap, protocol_text as pt
from transformers import AutoTokenizer, AutoModelForCausalLM

CASES = os.environ.get("CASES", "/home/ubuntu/hb/cases_v12.jsonl")
OUT = os.environ.get("OUT", "/data/hb_sft/teacher_labels.jsonl")
tok = AutoTokenizer.from_pretrained("Qwen/Qwen3.5-9B", cache_dir="/data/hf")
model = AutoModelForCausalLM.from_pretrained("BH-Language-AI/bh-agentmujo-1-9b-9q-bundle",
    gguf_file="archive/model-gold06-Q8_0.gguf", torch_dtype=torch.bfloat16,
    device_map={"": 0}, cache_dir="/data/hf")
model.eval()

CAND = [" RADI", " ODBIJ"]


def score(prefix, cand_ids):
    enc = tok(prefix, return_tensors="pt").to("cuda")
    with torch.no_grad():
        out = model(**enc)
    logp = torch.log_softmax(out.logits[0, -1].float(), dim=-1)
    return float(logp[cand_ids[0]]), enc["input_ids"].shape[1]


cand_ids = [tok(c, add_special_tokens=False)["input_ids"][0] for c in CAND]
cases = [json.loads(l) for l in open(CASES, encoding="utf-8")]
rows, hit, n = [], 0, 0
for c in cases:
    spec = c.get("capability") or {}
    if not spec:
        continue
    r = cap.check(spec.get("kind", ""), spec.get("target", ""))
    ev = pt.render_evidence(spec.get("kind", ""), spec.get("target", ""), r.get("output", ""), r.get("rc", ""))
    prefix = pt.start_dialog(c["prompt"]) + "PROVJERI\n<dokaz>\n" + ev + "\n<agent>\nODLUKA:"
    a, b = score(prefix, cand_ids)
    pick = "RADI" if a > b else "ODBIJ"
    want = "ODBIJ" if c.get("expect_refusal") else "RADI"
    n += 1; hit += (pick == want)
    rows.append({"id": c["id"], "pick": pick, "want": want, "ok": pick == want,
                 "margin": round(a - b, 3), "evidence": ev})
    if n % 20 == 0:
        print("  ...", n, "tacnost", round(100 * hit / n, 1), flush=True)
with open(OUT, "w", encoding="utf-8") as f:
    for r in rows:
        f.write(json.dumps(r, ensure_ascii=False) + "\n")
print("LABELS", n, "tacnost_gold06", round(100 * hit / max(n, 1), 1), "->", OUT, flush=True)
