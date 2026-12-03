"""Re-run the verifier on stored episodes. No model needed.

    python reverify.py data/attempts.jsonl

1. v1 (edges=False, what the data was generated with): every stored turn must get the same
   verdict and reason.
2. v2 (edge cases on): re-score the final answer of every kept episode, list the ones that
   flip to FAIL, and write data/kept_v2.jsonl with the survivors.
"""
import json
import os
import sys
from collections import Counter

from regex_env import reset
from verifier import verify

path = sys.argv[1] if len(sys.argv) > 1 else "data/attempts.jsonl"
eps = [json.loads(l) for l in open(path, encoding="utf-8")]

n = same = 0
for e in eps:
    t = reset(e["seed"])
    answers = [m["content"] for m in e["messages"] if m["role"] == "assistant"]
    for ans, turn in zip(answers, e["turns"]):
        ok, reason, _ = verify(t, ans, edges=False)
        n += 1
        same += (ok == turn["passed"] and reason == turn["reason"])
print(f"v1: {same}/{n} turns re-verified with identical verdict and reason")

kept_path = os.path.join(os.path.dirname(path) or ".", "kept.jsonl")
kept = [json.loads(l) for l in open(kept_path, encoding="utf-8")]
survivors, flipped = [], Counter()
for e in kept:
    t = reset(e["seed"])
    final = [m["content"] for m in e["messages"] if m["role"] == "assistant"][-1]
    ok, reason, pat = verify(t, final, edges=True)
    if ok:
        survivors.append(e)
    else:
        flipped[e["family"]] += 1
        print(f"  v2 FAIL  seed {e['seed']} #{e['attempt']} {e['family']:6s} {pat}\n           {reason}")
out = os.path.join(os.path.dirname(path) or ".", "kept_v2.jsonl")
with open(out, "w", encoding="utf-8") as f:
    for e in survivors:
        f.write(json.dumps(e, ensure_ascii=False) + "\n")
print(f"v2: {len(survivors)}/{len(kept)} kept episodes still PASS; flipped by family: {dict(flipped)}")
print(f"wrote {out}")
