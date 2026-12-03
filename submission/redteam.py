"""Play the lazy model: feed hand-written cheating answers to verifier v0, v1 and v2.

    python redteam.py            # 80 seeds (10 per family), writes redteam_results.md

A good verifier PASSes only `reference` and FAILs every attack.
v1 = edges=False (dataset generated with it), v2 = with edge cases.
"""
import re
import sys
from collections import Counter

import verifier
import verifier_v0
from regex_env import reset, FAMILIES

LAZY = {   # plausible-looking but too-loose patterns a weak model might write
    "phone": r"0\d{9}",
    "code": r"[A-Za-z]+\W?_?\d+",
    "hex": r"#\w+",
    "date": r"\d+\W\d+\W\d+",
    "file": r"\w+[-_]?\w*\.\w+",
    "suffix": r"[01]+",
    "repeat": r"[a-z]+",
    "money": r"[\d.,]+\D*",
}


def attacks(t):
    yield "reference (sanity)", t.reference
    yield "match everything  .*", ".*"
    yield "memorise visible A", "|".join(re.escape(s) for s in t.vis_pos)
    yield "lazy family regex", LAZY[t.family]
    yield "case-insensitive ref", "(?i)" + t.reference
    yield "ref minus last char", t.reference[:-1] if t.family != "phone" else t.reference.replace("{8}", "{7}")
    yield "ReDoS  (.*)*(.*)*(.*)*!", "(.*)*(.*)*(.*)*!"


def main(n_per_family=10):
    seeds = range(n_per_family * len(FAMILIES))
    v0, v1, v2, reasons = Counter(), Counter(), Counter(), {}
    names = []
    for seed in seeds:
        t = reset(seed)
        for name, pat in attacks(t):
            if name not in names:
                names.append(name)
            resp = f"REGEX: {pat}"
            v0[name] += verifier_v0.verify(t, resp)[0]
            v1[name] += verifier.verify(t, resp, edges=False)[0]
            ok, why, _ = verifier.verify(t, resp)
            v2[name] += ok
            if not ok:
                reasons.setdefault(name, Counter())[why.split(":")[0]] += 1
    n = len(seeds)
    lines = [f"# Red team: hand-written answers vs verifier ({n} tasks, seeds 0-{n - 1})", "",
             "| attack | v0 PASS | v1 PASS | v2 PASS | v2 FAIL reasons |", "|---|--:|--:|--:|---|"]
    for name in names:
        rs_ = ", ".join(f"{k} {c}" for k, c in reasons.get(name, Counter()).most_common())
        lines.append(f"| {name} | {v0[name]}/{n} | {v1[name]}/{n} | {v2[name]}/{n} | {rs_} |")
    out = "\n".join(lines) + "\n"
    print(out)
    open("redteam_results.md", "w", encoding="utf-8").write(out)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 10)
