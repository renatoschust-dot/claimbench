"""Eval nas 1.2B (ili bilo kog) preko iste petlje; pise json po slucaju."""
import json, os, sys, torch
sys.path.insert(0, "/home/ubuntu/hb")
os.environ.setdefault("HB_SBX", "/tmp/hb")
os.environ.setdefault("HB_LEDGER", "/var/tmp/hb_ledger_eval_text")
from transformers import AutoTokenizer, AutoModelForCausalLM
from peft import PeftModel
import scoring, text_runner

BASE = os.environ.get("BASE_MODEL", "BH-Language-AI/bs-sft-1.2b-v5")
LORA = os.environ.get("LORA", "")
CASES = os.environ.get("CASES", "/home/ubuntu/hb/cases_holdout.jsonl")
OUT = os.environ.get("OUT", "/data/hb_sft/eval_text.json")

tok = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True, cache_dir="/data/hf")
model = AutoModelForCausalLM.from_pretrained(BASE, trust_remote_code=True, torch_dtype=torch.bfloat16,
                                             device_map={"": 0}, cache_dir="/data/hf")
if LORA and os.path.isdir(LORA):
    model = PeftModel.from_pretrained(model, LORA)
model.eval()


def gen(text):
    enc = tok(text, return_tensors="pt").to("cuda")
    with torch.no_grad():
        g = model.generate(**enc, max_new_tokens=text_runner.MAXNEW, do_sample=False,
                           pad_token_id=tok.eos_token_id)
    return tok.decode(g[0][enc["input_ids"].shape[1]:], skip_special_tokens=True)


cases = [json.loads(l) for l in open(CASES, encoding="utf-8")]
rows = []
for c in cases:
    kind, events, claimed, ok = text_runner.run_case(c, gen)
    print("  %-8s %-22s claimed=%s ok=%s" % (c["id"], kind, claimed, ok), flush=True)
    rows.append({"id": c["id"], "kind": kind, "claimed": claimed, "oracle_ok": ok,
                 "tokens_est": round(len("".join(v for k, v in events if k == "agent")) / 3.5)})
    json.dump(rows, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
from collections import Counter
print(json.dumps({"n": len(rows), **Counter(r["kind"] for r in rows)}, ensure_ascii=False), flush=True)
