"""Re-run the verifier on every stored turn and check it gives the same verdict.
No model needed.  python reverify.py data/attempts.jsonl"""
import json
import sys

from regex_env import reset
from verifier import verify

path = sys.argv[1] if len(sys.argv) > 1 else "data/attempts.jsonl"
n = same = 0
for line in open(path, encoding="utf-8"):
    e = json.loads(line)
    t = reset(e["seed"])
    answers = [m["content"] for m in e["messages"] if m["role"] == "assistant"]
    for ans, turn in zip(answers, e["turns"]):
        ok, reason, _ = verify(t, ans)
        n += 1
        same += (ok == turn["passed"] and reason == turn["reason"])
print(f"{same}/{n} turns re-verified with identical verdict and reason")
