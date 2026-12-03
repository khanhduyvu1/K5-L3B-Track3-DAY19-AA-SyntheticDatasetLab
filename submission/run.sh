#!/bin/sh
# Generate (or resume) the dataset, then recount. Safe to rerun: finished episodes are skipped.
cd "$(dirname "$0")"
pgrep -x ollama >/dev/null || (ollama serve >/dev/null 2>&1 &)
until ollama list >/dev/null 2>&1; do sleep 1; done
ollama pull qwen2.5-coder:7b
python3 generate.py --model qwen2.5-coder:7b --seeds 100-131 --k 3 --out data/attempts.jsonl
python3 stats.py data/attempts.jsonl
