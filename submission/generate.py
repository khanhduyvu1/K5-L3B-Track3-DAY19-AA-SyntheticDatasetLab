"""Run a local model on N tasks x K episodes, verify every turn, write every episode.

    ollama serve &
    python generate.py --model qwen2.5-coder:7b --seeds 100-131 --k 3 --out data/attempts.jsonl

An episode: reset(seed) -> model answers -> step() verifies -> on FAIL the model gets the
feedback and tries again, up to MAX_TURNS turns. Every episode (PASS or FAIL) is written
with each turn's verdict and reason, so `python stats.py <file>` can recount everything.
Appends and skips (model, seed, attempt) already in the file, so an interrupted run resumes.
"""
import argparse
import json
import os
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

from regex_env import reset, step, MAX_TURNS

OLLAMA_URL = "http://localhost:11434/api/chat"


class Ollama:
    def __init__(self, model, temperature):
        self.model, self.temperature = model, temperature

    def reply(self, api_messages, seed):
        """Returns (text, content to append to api_messages)."""
        body = json.dumps({
            "model": self.model, "messages": api_messages, "stream": False,
            "options": {"temperature": self.temperature, "seed": seed, "num_predict": 384},
        }).encode()
        req = urllib.request.Request(OLLAMA_URL, body, {"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=300) as r:
            text = json.load(r)["message"]["content"]
        return text, text



def episode(backend, task, seed, max_turns):
    api = [{"role": "user", "content": task.prompt()}]
    transcript = [{"role": "user", "content": task.prompt()}]
    turns = []
    for turn in range(max_turns):
        text, content = backend.reply(api, seed * 10 + turn)
        ok, reason, pat, fb = step(task, text)
        turns.append({"regex": pat, "passed": ok, "reason": reason})
        api.append({"role": "assistant", "content": content})
        transcript.append({"role": "assistant", "content": text})
        if ok:
            break
        if turn < max_turns - 1:
            api.append({"role": "user", "content": fb})
            transcript.append({"role": "user", "content": fb})
    return transcript, turns


def parse_seeds(s):
    a, _, b = s.partition("-")
    return range(int(a), int(b or a) + 1)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5-coder:7b")
    ap.add_argument("--seeds", default="100-131")
    ap.add_argument("--k", type=int, default=3)
    ap.add_argument("--turns", type=int, default=MAX_TURNS)
    ap.add_argument("--temperature", type=float, default=0.8)
    ap.add_argument("--workers", type=int, default=1, help="parallel episodes")
    ap.add_argument("--out", default="data/attempts.jsonl")
    a = ap.parse_args()

    backend = Ollama(a.model, a.temperature)

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    done = set()
    if os.path.exists(a.out):
        for line in open(a.out, encoding="utf-8"):
            d = json.loads(line)
            done.add((d["model"], d["seed"], d["attempt"]))

    jobs = [(seed, i) for seed in parse_seeds(a.seeds) for i in range(a.k)
            if (a.model, seed, i) not in done]
    lock = threading.Lock()
    f = open(a.out, "a", encoding="utf-8")

    def run(job):
        seed, i = job
        t = reset(seed)
        t0 = time.time()
        try:
            msgs, turns = episode(backend, t, seed * 1000 + i, a.turns)
        except Exception as e:   # API/network error: not an episode, nothing written; rerun resumes
            print(f"seed {seed:4d} #{i} ERROR {type(e).__name__}: {e}"[:200], flush=True)
            return
        last = turns[-1]
        rec = {"model": a.model, "seed": seed, "attempt": i, "family": t.family,
               "temperature": a.temperature,
               "max_turns": a.turns, "passed": last["passed"], "n_turns": len(turns),
               "final_regex": last["regex"], "final_reason": last["reason"],
               "turns": turns, "messages": msgs, "secs": round(time.time() - t0, 2)}
        with lock:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
            print(f"seed {seed:4d} #{i} {t.family:7s} {'PASS' if last['passed'] else 'FAIL'} "
                  f"t={len(turns)}  {last['reason'][:60]}  ({rec['secs']}s)", flush=True)

    with ThreadPoolExecutor(a.workers) as ex:
        list(ex.map(run, jobs))
    f.close()


if __name__ == "__main__":
    main()
