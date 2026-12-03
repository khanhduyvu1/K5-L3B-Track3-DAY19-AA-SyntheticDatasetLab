"""Filter + count. Reads every episode, writes the dataset, prints numbers anyone can recompute.

    python stats.py data/attempts.jsonl

Writes next to the input:
  kept.jsonl       episodes the verifier PASSed, de-duplicated on (seed, final regex)
  rejected.jsonl   every FAILed episode, with the reason of its last turn
  stats.md         the tables below
"""
import json
import os
import sys
from collections import Counter, defaultdict


def main(path):
    eps = [json.loads(l) for l in open(path, encoding="utf-8")]
    out_dir = os.path.dirname(path) or "."
    kept, rejected, dup, seen = [], [], 0, set()
    for e in eps:
        if not e["passed"]:
            rejected.append(e)
            continue
        key = (e["model"], e["seed"], e["final_regex"])
        if key in seen:
            dup += 1
            continue
        seen.add(key)
        kept.append(e)

    def dump(name, rows):
        with open(os.path.join(out_dir, name), "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
    dump("kept.jsonl", kept)
    dump("rejected.jsonl", rejected)

    L = []
    models = sorted({e["model"] for e in eps})
    for m in models:
        E = [e for e in eps if e["model"] == m]
        tasks = defaultdict(list)
        for e in E:
            tasks[e["seed"]].append(e["passed"])
        n_pass = sum(e["passed"] for e in E)
        mixed = sum(1 for v in tasks.values() if any(v) and not all(v))
        some = sum(1 for v in tasks.values() if any(v))
        first_turn = sum(e["turns"][0]["passed"] for e in E)
        K = Counter(len(v) for v in tasks.values())
        L += [f"## {m}", "",
              f"- episodes: {len(E)} ({len(tasks)} tasks x {dict(K)} episodes/task, "
              f"up to {E[0]['max_turns']} turns, "
              f"{E[0].get('sampling') or 'temperature %s' % E[0]['temperature']})",
              f"- PASS: {n_pass}/{len(E)} = {n_pass / len(E):.1%} "
              f"(on turn 1: {first_turn}/{len(E)} = {first_turn / len(E):.1%})",
              f"- tasks with >=1 PASS: {some}/{len(tasks)}; with both PASS and FAIL: {mixed}/{len(tasks)}",
              f"- kept after dedupe: {sum(e['model'] == m for e in kept)} "
              f"(dropped {sum(1 for e in E if e['passed']) - sum(e['model'] == m for e in kept)} duplicate regexes)",
              "", "| family | episodes | PASS | pass rate |", "|---|--:|--:|--:|"]
        fam = defaultdict(lambda: [0, 0])
        for e in E:
            fam[e["family"]][0] += 1
            fam[e["family"]][1] += e["passed"]
        for f_, (n, p) in sorted(fam.items()):
            L.append(f"| {f_} | {n} | {p} | {p / n:.0%} |")
        turn = Counter(e["n_turns"] for e in E if e["passed"])
        L += ["", "PASS by turn: " + ", ".join(f"turn {t}: {c}" for t, c in sorted(turn.items())), "",
              "| reason of last turn (FAIL) | episodes |", "|---|--:|"]
        rs = Counter(e["final_reason"].split(":")[0] for e in E if not e["passed"])
        for r, c in rs.most_common():
            L.append(f"| {r} | {c} |")
        L.append("")
    L.insert(0, f"# Stats for {path}\n\nTotal episodes {len(eps)}, kept {len(kept)}, "
                f"rejected {len(rejected)}, duplicate PASS dropped {dup}.\n")
    text = "\n".join(L)
    open(os.path.join(out_dir, "stats.md"), "w", encoding="utf-8").write(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "data/attempts.jsonl")
