"""Build the SFT set for the training experiment from the verified dataset.

    python train/make_sft.py            # reads data/kept_v2.jsonl, writes train/sft/{train,valid}.jsonl

Each example = (original task prompt -> the answer that PASSed verifier v2). Seeds 100-131 only;
evaluation uses seeds 200+ so no task is seen in training. Valid split: every 7th example
(mlx-lm needs a validation file; with ~21 examples it is only a sanity check, not a metric).
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "..", "data", "kept_v2.jsonl")
OUT = os.path.join(HERE, "sft")

rows = []
for line in open(SRC, encoding="utf-8"):
    e = json.loads(line)
    prompt = e["messages"][0]["content"]
    answer = [m["content"] for m in e["messages"] if m["role"] == "assistant"][-1]
    rows.append({"seed": e["seed"], "family": e["family"],
                 "messages": [{"role": "user", "content": prompt},
                              {"role": "assistant", "content": answer}]})

os.makedirs(OUT, exist_ok=True)
train = [r for i, r in enumerate(rows) if i % 7 != 6]
valid = [r for i, r in enumerate(rows) if i % 7 == 6]
for name, part in (("train", train), ("valid", valid)):
    with open(os.path.join(OUT, f"{name}.jsonl"), "w", encoding="utf-8") as f:
        for r in part:
            f.write(json.dumps({"messages": r["messages"]}, ensure_ascii=False) + "\n")
fam = {}
for r in train:
    fam[r["family"]] = fam.get(r["family"], 0) + 1
print(f"{len(rows)} verified examples -> train {len(train)}, valid {len(valid)}; train by family {fam}")
