"""SFT za nas 1.2B (BsLlmForCausalLM, ctx 1024): ucimo tekst protokol, ne tool-calling."""
import json, os, torch
from datasets import Dataset
from transformers import AutoTokenizer, AutoModelForCausalLM, Trainer, TrainingArguments
from peft import LoraConfig, get_peft_model

BASE = "BH-Language-AI/bs-sft-1.2b-v5"
DATA = os.environ.get("DATA", "/data/hb_sft/sft_text.jsonl")
OUT = os.environ.get("OUT", "/data/hb_sft/lora_text")
EPOCHS = float(os.environ.get("EPOCHS", "3"))
MAXLEN = 1024

tok = AutoTokenizer.from_pretrained(BASE, trust_remote_code=True, cache_dir="/data/hf")
if tok.pad_token is None:
    tok.pad_token = tok.eos_token
model = AutoModelForCausalLM.from_pretrained(BASE, trust_remote_code=True, torch_dtype=torch.bfloat16,
                                             device_map={"": 0}, cache_dir="/data/hf")
try:
    model.gradient_checkpointing_enable()
except Exception as e:      # custom arhitektura (BsLlmForCausalLM) ne podrzava; 1.2B staje bez toga
    print("bez gradient checkpointinga:", e)
cfg = LoraConfig(r=16, lora_alpha=32, target_modules=["qkv", "proj", "gate", "up", "down"],
                 lora_dropout=0.05, bias="none", task_type="CAUSAL_LM")
model = get_peft_model(model, cfg)
model.print_trainable_parameters()

rows = [json.loads(l) for l in open(DATA, encoding="utf-8")]
print("primjera:", len(rows), "| predugi (>1024) se odbacuju")


def enc(r):
    ids = tok(r["text"], truncation=True, max_length=MAXLEN, add_special_tokens=False)["input_ids"]
    ids = ids + [tok.eos_token_id]
    return {"input_ids": ids, "labels": list(ids), "attention_mask": [1] * len(ids)}


ds = Dataset.from_list([{"text": r["text"]} for r in rows]).map(enc, remove_columns=["text"])
ds = ds.filter(lambda x: len(x["input_ids"]) <= MAXLEN)
print("za trening:", len(ds))


def collate(batch):
    n = max(len(b["input_ids"]) for b in batch)
    pad = tok.pad_token_id
    out = {"input_ids": [], "labels": [], "attention_mask": []}
    for b in batch:
        k = n - len(b["input_ids"])
        out["input_ids"].append(b["input_ids"] + [pad] * k)
        out["labels"].append(b["labels"] + [-100] * k)   # padding ide DESNO, kao i u input_ids
        out["attention_mask"].append([0] * k + b["attention_mask"])
    return {k: torch.tensor(v) for k, v in out.items()}


args = TrainingArguments(
    output_dir="/data/hb_sft/train_text_out", num_train_epochs=EPOCHS,
    per_device_train_batch_size=2, gradient_accumulation_steps=8, learning_rate=1e-4,
    logging_steps=5, save_strategy="no", bf16=True, report_to=[], optim="adamw_torch",
    remove_unused_columns=False, dataloader_num_workers=0)
Trainer(model=model, args=args, train_dataset=ds, data_collator=collate).train()
model.save_pretrained(OUT)
tok.save_pretrained(OUT)
print("SAVED", OUT)
