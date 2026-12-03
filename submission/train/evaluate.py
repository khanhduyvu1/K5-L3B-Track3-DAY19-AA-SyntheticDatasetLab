"""Evaluate a (possibly LoRA-adapted) MLX model on unseen tasks with verifier v2.

    python train/evaluate.py --out train/eval_base.jsonl
    python train/evaluate.py --adapter train/adapters --out train/eval_sft.jsonl

Seeds 200-263 (8 tasks per family, never used for training), one single-turn answer per task,
greedy decoding (temperature 0) so base and SFT are compared on identical inputs.
"""
import argparse
import json
import os
import sys
import time
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from mlx_lm import load, generate  # noqa: E402
from regex_env import reset  # noqa: E402
from verifier import verify  # noqa: E402

MODEL = "mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit"

ap = argparse.ArgumentParser()
ap.add_argument("--model", default=MODEL)
ap.add_argument("--adapter", default=None)
ap.add_argument("--seeds", default="200-263")
ap.add_argument("--out", required=True)
a = ap.parse_args()

lo, hi = (int(x) for x in a.seeds.split("-"))
model, tok = load(a.model, adapter_path=a.adapter)
fam_n, fam_p, why = Counter(), Counter(), Counter()
with open(a.out, "w", encoding="utf-8") as f:
    for seed in range(lo, hi + 1):
        t = reset(seed)
        prompt = tok.apply_chat_template([{"role": "user", "content": t.prompt()}],
                                         add_generation_prompt=True, tokenize=False)
        t0 = time.time()
        resp = generate(model, tok, prompt=prompt, max_tokens=384, verbose=False)
        ok, reason, pat = verify(t, resp)
        fam_n[t.family] += 1
        fam_p[t.family] += ok
        why[reason.split(":")[0]] += 1
        f.write(json.dumps({"seed": seed, "family": t.family, "adapter": a.adapter, "passed": ok,
                            "reason": reason, "regex": pat, "response": resp,
                            "secs": round(time.time() - t0, 2)}, ensure_ascii=False) + "\n")
        print(f"seed {seed} {t.family:7s} {'PASS' if ok else 'FAIL'}  {reason[:60]}", flush=True)
n, p = sum(fam_n.values()), sum(fam_p.values())
print(f"\n{'SFT ' + a.adapter if a.adapter else 'base'}: PASS {p}/{n} = {p / n:.1%}")
print("by family:", {k: f"{fam_p[k]}/{fam_n[k]}" for k in sorted(fam_n)})
print("reasons:", dict(why.most_common()))
