"""Regex-from-examples environment.

reset(seed) -> Task      : deterministic task (same seed -> same task)
Task.prompt()            : what the model sees (visible examples only)
step(task, response)     : run the verifier on the model's answer -> (passed, reason)

A task is a hidden target language (one of 8 families, parameters drawn from the seed).
The model sees 6 strings that must match and 6 that must not. The verifier also checks
25 + 25 held-out strings the model never sees, so memorising the visible examples fails.
"""
from __future__ import annotations

import random
import re
import string
from dataclasses import dataclass, field, asdict

N_VIS = 6      # visible positives / negatives shown in the prompt
N_HID = 25     # hidden positives / negatives used only by the verifier

DIG = string.digits
LOW = string.ascii_lowercase
UP = string.ascii_uppercase


@dataclass
class Task:
    seed: int
    family: str
    reference: str            # a regex known to solve the task (used to check solvability)
    vis_pos: list[str]
    vis_neg: list[str]
    hid_pos: list[str] = field(repr=False)
    hid_neg: list[str] = field(repr=False)

    def prompt(self) -> str:
        pos = "\n".join(f"  {s}" for s in self.vis_pos)
        neg = "\n".join(f"  {s}" for s in self.vis_neg)
        return (
            "Write ONE Python regular expression that FULLY matches every string in list A "
            "and matches NONE of the strings in list B. The pattern must generalise: it is also "
            "tested on other strings of the same kind that are not shown here.\n\n"
            f"List A (must match):\n{pos}\n\nList B (must NOT match):\n{neg}\n\n"
            "Think briefly, then put the answer on the last line exactly in the form:\n"
            "REGEX: <pattern>"
        )

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------- helpers
def rs(r: random.Random, alphabet: str, n: int) -> str:
    return "".join(r.choice(alphabet) for _ in range(n))


def mutate(r: random.Random, s: str) -> str:
    """Generic near-miss: delete / insert / replace one char, or swap case."""
    op = r.randrange(4)
    i = r.randrange(len(s))
    if op == 0 and len(s) > 1:
        return s[:i] + s[i + 1:]
    if op == 1:
        return s[:i] + r.choice(DIG + LOW + UP + "-_./# ") + s[i:]
    if op == 2:
        return s[:i] + r.choice(DIG + LOW + UP + "-_./#") + s[i + 1:]
    return s.swapcase()


# ---------------------------------------------------------------- families
# Each family: (reference_regex, pos_fn(r)->str, neg_fn(r)->str). neg_fn produces
# near-misses; anything that accidentally matches the reference is filtered out.

def fam_phone(r):
    pre = sorted(r.sample(["03", "05", "07", "08", "09"], k=r.randint(2, 3)))
    ref = "(" + "|".join(pre) + r")\d{8}"
    pos = lambda r: r.choice(pre) + rs(r, DIG, 8)
    def neg(r):
        k = r.randrange(4)
        if k == 0:  # wrong prefix
            return r.choice([p for p in ["01", "02", "04", "06", "03", "05", "07", "08", "09"] if p not in pre]) + rs(r, DIG, 8)
        if k == 1:  # wrong length
            return r.choice(pre) + rs(r, DIG, r.choice([6, 7, 9, 10]))
        if k == 2:  # country code
            return "+84" + r.choice(pre)[1] + rs(r, DIG, 8)
        return mutate(r, pos(r))
    return ref, pos, neg


def fam_code(r):
    a, b = r.randint(2, 3), r.randint(3, 5)
    sep = r.choice("-_")
    ref = f"[A-Z]{{{a}}}{re.escape(sep)}\\d{{{b}}}"
    pos = lambda r: rs(r, UP, a) + sep + rs(r, DIG, b)
    def neg(r):
        k = r.randrange(5)
        if k == 0:
            return rs(r, LOW, a) + sep + rs(r, DIG, b)
        if k == 1:
            return rs(r, UP, a + r.choice([-1, 1])) + sep + rs(r, DIG, b)
        if k == 2:
            return rs(r, UP, a) + sep + rs(r, DIG, b + r.choice([-1, 1]))
        if k == 3:
            return rs(r, UP, a) + r.choice([" ", ".", "", "-_".replace(sep, "")]) + rs(r, DIG, b)
        return mutate(r, pos(r))
    return ref, pos, neg


def fam_hex(r):
    short = r.random() < 0.5
    ref = "#[0-9a-f]{6}" if not short else "#([0-9a-f]{3}|[0-9a-f]{6})"
    H = DIG + "abcdef"
    pos = lambda r: "#" + rs(r, H, 3 if short and r.random() < 0.5 else 6)
    def neg(r):
        k = r.randrange(5)
        if k == 0:
            return rs(r, H, 6)                         # missing '#'
        if k == 1:
            return "#" + rs(r, H, r.choice([2, 4, 5, 7] + ([] if short else [3])))
        if k == 2:
            return "#" + rs(r, H, 5) + r.choice("ghxz")  # non-hex letter
        if k == 3:
            return "#" + rs(r, DIG + "ABCDEF", 6).replace("0", "A")  # upper case
        return mutate(r, pos(r))
    return ref, pos, neg


def fam_date(r):
    sep = r.choice("/-.")
    e = re.escape(sep)
    ref = f"\\d{{2}}{e}\\d{{2}}{e}\\d{{4}}"
    pos = lambda r: f"{r.randint(1, 28):02d}{sep}{r.randint(1, 12):02d}{sep}{r.randint(1950, 2030)}"
    def neg(r):
        d, m, y = r.randint(1, 28), r.randint(1, 12), r.randint(1950, 2030)
        k = r.randrange(5)
        if k == 0:
            o = r.choice([s for s in "/-. " if s != sep])
            return f"{d:02d}{o}{m:02d}{o}{y}"
        if k == 1:
            return f"{d}{sep}{m}{sep}{y}" if d < 10 or m < 10 else f"{d:02d}{sep}{m:02d}{sep}{y % 100:02d}"
        if k == 2:
            return f"{d:02d}{sep}{m:02d}{sep}{y % 100:02d}"
        if k == 3:
            return f"{y}{sep}{m:02d}{sep}{d:02d}"
        return mutate(r, pos(r))
    return ref, pos, neg


def fam_file(r):
    pre = r.choice(["img_", "log_", "doc-", "bk_"])
    exts = sorted(r.sample(["png", "jpg", "txt", "csv", "pdf"], k=2))
    ref = re.escape(pre) + "[a-z0-9]+\\.(" + "|".join(exts) + ")"
    pos = lambda r: pre + rs(r, LOW + DIG, r.randint(1, 8)) + "." + r.choice(exts)
    def neg(r):
        k = r.randrange(5)
        body = rs(r, LOW + DIG, r.randint(1, 8))
        if k == 0:
            return pre + body + "." + r.choice([x for x in ["png", "jpg", "txt", "csv", "pdf", "jpeg"] if x not in exts])
        if k == 1:
            return r.choice([p for p in ["img_", "log_", "doc-", "bk_", "img-", ""] if p != pre]) + body + "." + r.choice(exts)
        if k == 2:
            return pre + body.upper() + "X." + r.choice(exts)
        if k == 3:
            return pre + "." + r.choice(exts)
        return mutate(r, pos(r))
    return ref, pos, neg


def fam_suffix(r):
    suf = rs(r, "01", r.randint(2, 3))
    ref = f"[01]*{suf}"
    pos = lambda r: rs(r, "01", r.randint(0, 8)) + suf
    def neg(r):
        k = r.randrange(3)
        if k == 0:
            s = rs(r, "01", r.randint(1, 10))
            return s
        if k == 1:
            return rs(r, "012", r.randint(1, 8)) + "2" + suf
        return suf + rs(r, "01", r.randint(1, 3))
    return ref, pos, neg


def fam_repeat(r):
    letters = r.sample(LOW, 4)
    units = sorted(["".join(letters[:2]), "".join(letters[2:])])
    ref = f"({units[0]}|{units[1]})+"
    pos = lambda r: "".join(r.choice(units) for _ in range(r.randint(1, 6)))
    def neg(r):
        k = r.randrange(4)
        p = pos(r)
        if k == 0:
            return p + r.choice(letters)                      # dangling half-unit
        if k == 1:
            return "".join(u[::-1] for u in [r.choice(units) for _ in range(r.randint(1, 4))])
        if k == 2:
            return "".join(r.choice(letters) for _ in range(2 * r.randint(1, 5)))
        return mutate(r, p)
    return ref, pos, neg


def fam_money(r):
    cur = r.choice(["đ", "d", " VND"])
    ref = r"\d{1,3}(\.\d{3})*" + re.escape(cur)
    def pos(r):
        n = r.randint(0, 10 ** r.randint(1, 9))
        return f"{n:,}".replace(",", ".") + cur
    def neg(r):
        n = r.randint(1000, 10 ** r.randint(4, 9))
        g = f"{n:,}"
        k = r.randrange(5)
        if k == 0:
            return g + cur                              # comma separators
        if k == 1:
            return str(n) + cur                         # no separators
        if k == 2:
            return g.replace(",", ".")                  # missing currency
        if k == 3:
            p = g.replace(",", ".")
            i = p.find(".")
            return p[:i + 1] + p[i + 2:] + cur          # a 2-digit group
        return mutate(r, pos(r))
    return ref, pos, neg


FAMILIES = {
    "phone": fam_phone, "code": fam_code, "hex": fam_hex, "date": fam_date,
    "file": fam_file, "suffix": fam_suffix, "repeat": fam_repeat, "money": fam_money,
}


def _sample(r, fn, n, ok, exclude):
    out, tries = [], 0
    while len(out) < n:
        tries += 1
        if tries > 5000:
            raise RuntimeError("could not sample enough examples")
        s = fn(r)
        if s and s not in exclude and s not in out and ok(s):
            out.append(s)
    return out


def reset(seed: int) -> Task:
    r = random.Random(seed)
    family = sorted(FAMILIES)[seed % len(FAMILIES)]
    ref, pos, neg = FAMILIES[family](r)
    cre = re.compile(ref)
    is_pos = lambda s: cre.fullmatch(s) is not None
    vis_pos = _sample(r, pos, N_VIS, is_pos, set())
    vis_neg = _sample(r, neg, N_VIS, lambda s: not is_pos(s), set())
    seen = set(vis_pos) | set(vis_neg)
    hid_pos = _sample(r, pos, N_HID, is_pos, seen)
    hid_neg = _sample(r, neg, N_HID, lambda s: not is_pos(s), seen)
    # Red-team patch: `(?i)` + reference used to pass on some money/repeat tasks because no
    # negative differed only by case. Guarantee one case-swapped hidden negative when it exists.
    if not any(s.swapcase() != s and s.swapcase() in hid_pos + vis_pos for s in hid_neg + vis_neg):
        for s in hid_pos:
            w = s.swapcase()
            if w != s and not is_pos(w) and w not in seen and w not in hid_neg:
                hid_neg[-1] = w
                break
    return Task(seed, family, ref, vis_pos, vis_neg, hid_pos, hid_neg)


EDGE_CHARS = ["a", "Z", "0", "_", ".", "-", " "]


def edge_cases(task: Task):
    """Verifier v2 patch for the blind spot found in the dataset (seed 106 kept `bk_aB.csv`-accepting
    regexes). The random generators never produce some near-misses, so we enumerate them instead:
    every single-character edit of every positive (delete, duplicate, replace with one of
    EDGE_CHARS, swap case), labelled by the task's reference regex. Deterministic and uses no RNG,
    so reset(seed) and every stored episode stay unchanged. Returns (edge_pos, edge_neg)."""
    cre = re.compile(task.reference)
    known = set(task.vis_pos + task.vis_neg + task.hid_pos + task.hid_neg)
    out = set()
    for s in task.vis_pos + task.hid_pos:
        for i in range(len(s)):
            out.add(s[:i] + s[i + 1:])
            out.add(s[:i] + s[i] + s[i:])
            out.add(s[:i] + s[i].swapcase() + s[i + 1:])
            for c in EDGE_CHARS:
                out.add(s[:i] + c + s[i + 1:])
    out -= known
    out.discard("")
    if task.family == "date":
        # The examples only ever show real dates, so "day 00" or "year 2964" is ambiguous: a regex
        # that validates the calendar is as consistent with the examples as `\d{2}` is. Such
        # strings are "don't care": neither required nor forbidden.
        def real_date(s):
            d, m, y = (int(x) for x in re.findall(r"\d+", s))
            return 1 <= d <= 31 and 1 <= m <= 12 and 1900 <= y <= 2099
        out = {s for s in out if not cre.fullmatch(s) or real_date(s)}
    edge_pos = sorted(s for s in out if cre.fullmatch(s))
    edge_neg = sorted(s for s in out if not cre.fullmatch(s))
    return edge_pos, edge_neg


MAX_TURNS = 3


def feedback(reason: str) -> str:
    """What the model is told after a FAIL. Never reveals a hidden string."""
    if reason.startswith("hidden"):
        return ("Your pattern handles the shown examples but fails on other strings of the same kind "
                "(not shown). Do not list the examples; describe their structure. Try again.\n"
                "REGEX: <pattern>")
    return f"FAIL ({reason}). Try again; last line must be:\nREGEX: <pattern>"


def step(task: Task, response: str):
    """One action = one model answer. Returns (passed, reason, pattern, feedback_for_model)."""
    from verifier import verify
    ok, reason, pat = verify(task, response)
    return ok, reason, pat, None if ok else feedback(reason)


if __name__ == "__main__":
    import sys
    t = reset(int(sys.argv[1]) if len(sys.argv) > 1 else 0)
    print(t.family, t.reference)
    print(t.prompt())
