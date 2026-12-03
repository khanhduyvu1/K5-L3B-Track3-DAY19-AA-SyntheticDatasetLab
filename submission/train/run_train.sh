#!/bin/sh
# Training experiment: distil the verified 7b answers into qwen2.5-coder 1.5B (MLX, LoRA), then
# compare base vs SFT on 64 unseen tasks with verifier v2. Apple Silicon only. ~15 min on an M2.
set -e
cd "$(dirname "$0")/.."
[ -x .venv/bin/python ] || { python3 -m venv .venv && .venv/bin/pip install mlx-lm; }
python3 reverify.py data/attempts.jsonl          # writes data/kept_v2.jsonl
python3 train/make_sft.py                        # writes train/sft/{train,valid}.jsonl
.venv/bin/python train/evaluate.py --out train/eval_base.jsonl
NO_COLOR=1 .venv/bin/python -m mlx_lm lora --model mlx-community/Qwen2.5-Coder-1.5B-Instruct-4bit \
  --train --data train/sft --adapter-path train/adapters --iters 90 --batch-size 2 --num-layers 16 \
  --learning-rate 2e-5 --mask-prompt --steps-per-eval 30 --val-batches 1 --max-seq-length 2048 --seed 0 \
  > train/train.log 2>&1
.venv/bin/python train/evaluate.py --adapter train/adapters --out train/eval_sft.jsonl
