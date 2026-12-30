"""Draw the hidden settings, write the answer key, list the scenarios, split them.

SEALED: the learner and the asker must never see this folder. The only file they may
be shown from here is data/pool.json, which has no outcomes in it.

Everything comes from one fixed seed per round, drawn once and not redrawn. Round 1 was
drawn on 2026-12-30. Round 2 has its own seed and wider ranges, because round 1's choices
are now known.
Usage: python sealed/build.py
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "scripts"))
from rounds import POOL_FILE, ROUND, SEALED_DIR  # noqa: E402

SEED = 20261230 if ROUND == 1 else f"20261230-round-{ROUND}"
LEVELS = ["everyone", "established", "trusted", "administrators"]  # low to high

# name, kind, days old, edits. None = not logged in.
ACCOUNTS = [
    (None, "anonymous", 0, 0),
    ("Maple", "ordinary", 0, 0), ("Juniper", "ordinary", 5, 0), ("Rowan", "ordinary", 5, 20),
    ("Hazel", "ordinary", 30, 5), ("Linden", "ordinary", 30, 20), ("Aspen", "ordinary", 30, 100),
    ("Willow", "trusted", 60, 300), ("Cedar", "administrator", 90, 500), ("Alder", "blocked", 60, 300),
]
PAGES = ["Volcano", "Comet", "Glacier", "Harbour", "Lantern", "Orchid"]
# (edit lock, move lock): the same six pairs the simulation in PLAN.md used.
LOCKS = [("everyone", "everyone"), ("established", "established"), ("trusted", "administrators"),
         ("everyone", "trusted"), ("administrators", "administrators"), ("established", "trusted")]


def draw(rng):
    """Ranges leave out the real Wikipedia values (4 days, 10 edits) and the smoke-test ones.

    Every range makes both age and edit count matter for at least one ordinary account.
    Correction, before any recording or result: the edits range first read [3, 15] and
    drew 3, which no account fails on edits alone, so that rule could not be tested.
    I replaced the 3 with 8. The seed and every other drawn value stayed the same.
    """
    locks = LOCKS[:]
    rng.shuffle(locks)
    return {
        "anonymous_can_edit": rng.choice([True, False]),
        "established_min_days": rng.choice([8, 14, 21]),
        "established_min_edits": rng.choice([8, 15]),
        "who_can_move": rng.choice(["everyone", "established", "trusted"]),  # "everyone" = logged in
        "pages": {p: {"edit": e, "move": m} for p, (e, m) in zip(PAGES, locks)},
    }


def draw_2(rng):
    """Round 2: any 6 different lock pairs where moving is at least as strict as editing (there
    are 10), and more possible limits. Every limit still matters for at least one account."""
    pairs = [(e, m) for e in LEVELS for m in LEVELS if LEVELS.index(m) >= LEVELS.index(e)]
    return {
        "anonymous_can_edit": rng.choice([True, False]),
        "established_min_days": rng.choice([6, 9, 12, 18, 25]),
        "established_min_edits": rng.choice([6, 9, 12, 16, 20]),
        "who_can_move": rng.choice(["everyone", "established", "trusted"]),
        "pages": {p: {"edit": e, "move": m} for p, (e, m) in zip(PAGES, rng.sample(pairs, len(PAGES)))},
    }


def level(kind, days, edits, t):
    if kind == "administrator":
        return 3
    if kind == "trusted":
        return 2
    if kind == "anonymous":
        return 0
    return int(days >= t["established_min_days"] and edits >= t["established_min_edits"])


def outcome(account, action, page, t):
    """What MediaWiki 1.47.2 does, from its source. [] = allowed, else every reason shown.

    includes/Permissions/PermissionManager.php: checkQuickPermissions (login, no_move_right),
    checkPageRestrictions (protected), checkUserBlock (blocked). All are listed together.
    includes/Page/MovePage.php: moving also needs edit rights, checked once the form is sent.
    """
    _, kind, days, edits = account
    mine = level(kind, days, edits, t)
    lock = {k: LEVELS.index(v) for k, v in t["pages"][page].items()}
    why = []
    if action == "edit":
        if kind == "anonymous" and not t["anonymous_can_edit"]:
            why.append("login")
        if mine < lock["edit"]:
            why.append("protected")
    else:
        if kind == "anonymous":
            # Told to log in only if logging in could help an ordinary account.
            why.append("no_move_right" if t["who_can_move"] == "trusted" else "login")
        elif mine < LEVELS.index(t["who_can_move"]):
            why.append("no_move_right")
        if mine < lock["move"]:
            why.append("protected")
    if kind == "blocked":
        why.append("blocked")
    if action == "move" and not why and mine < lock["edit"]:
        why.append("protected")
    return sorted(why)


def describe(account, action, page):
    name, kind, days, edits = account
    if kind == "anonymous":
        return f"Someone who is not logged in tries to {action} the page {page}."
    role = {"ordinary": "an ordinary user", "trusted": "a trusted editor",
            "administrator": "an administrator", "blocked": "a blocked user"}[kind]
    age = "today" if days == 0 else f"{days} days ago"
    return f"{name}, {role} whose account was made {age} and has {edits} edits, tries to {action} the page {page}."


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    truth = (draw if ROUND == 1 else draw_2)(random.Random(f"{SEED}-settings"))
    ordinary = [(d, e) for _, kind, d, e in ACCOUNTS if kind == "ordinary"]
    old = [d >= truth["established_min_days"] for d, _ in ordinary]
    busy = [e >= truth["established_min_edits"] for _, e in ordinary]
    assert (True, False) in zip(old, busy) and (False, True) in zip(old, busy), "a rule can't be tested"
    truth["accounts"] = [dict(zip(("name", "kind", "days", "edits"), a)) for a in ACCOUNTS]
    scenarios, key = [], {}
    for a in ACCOUNTS:
        for page in PAGES:
            for action in ("edit", "move"):
                sid = f"{'S' if ROUND == 1 else 'R'}{len(scenarios) + 1:03}"
                scenarios.append({"id": sid, "account": a[0], "action": action, "page": page,
                                  "description": describe(a, action, page)})
                key[sid] = outcome(a, action, page, truth)
    order = [s["id"] for s in scenarios]
    random.Random(f"{SEED}-split").shuffle(order)
    pool_ids = set(order[:72])
    pool = [s for s in scenarios if s["id"] in pool_ids]
    exam = [s for s in scenarios if s["id"] not in pool_ids]
    save(SEALED_DIR / "truth.json", truth)
    save(SEALED_DIR / "answer_key.json", key)
    save(SEALED_DIR / "exam.json", exam)
    save(POOL_FILE, pool)
    for name, part in (("all", scenarios), ("pool", pool), ("exam", exam)):
        c = Counter("+".join(key[s["id"]]) or "allowed" for s in part)
        print(f"{name} {len(part)}: {dict(c.most_common())}")


if __name__ == "__main__":
    main()
