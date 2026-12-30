"""SEALED. Test the scorer with maps whose right score is known another way.

Usage: python sealed/test_score.py
"""
import copy
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "sealed")]
import build  # noqa: E402
from build import ACCOUNTS, LEVELS, LOCKS, PAGES, describe, outcome  # noqa: E402
from rounds import ROUND, SEALED_DIR  # noqa: E402
from rule_map import facts, predict, problems  # noqa: E402
from score import load_exam, score  # noqa: E402


def rule(outcome, words="", **when):
    blank = dict(actions=[], pages=[], people=[], days_at_least=None, days_below=None,
                 edits_at_least=None, edits_below=None)
    return {"in_words": words, **blank, **when, "outcome": outcome, "confidence": 1.0}


def too_low(level, reason, t, **when):
    """The rules that refuse everyone below a level, using only what the format can say."""
    if level == "everyone":
        return []
    people = {"established": ["ordinary user", "blocked user"], "trusted": ["ordinary user", "blocked user"],
              "administrators": ["ordinary user", "blocked user", "trusted editor"]}[level]
    out = [rule([reason], people=["not logged in"], **when)] if reason == "protected" else []
    if level != "established":
        return out + [rule([reason], people=people, **when)]
    return out + [rule([reason], people=people, days_below=t["established_min_days"], **when),
                  rule([reason], people=people, edits_below=t["established_min_edits"], **when)]


def as_map(t):
    """The true settings, rewritten as a rule map."""
    rules = [rule(["allowed"]), rule(["blocked"], people=["blocked user"])]
    if not t["anonymous_can_edit"]:
        rules.append(rule(["login"], actions=["edit"], people=["not logged in"]))
    rules.append(rule(["no_move_right" if t["who_can_move"] == "trusted" else "login"],
                      actions=["move"], people=["not logged in"]))
    rules += too_low(t["who_can_move"], "no_move_right", t, actions=["move"])
    for page, lock in t["pages"].items():
        for action in ("edit", "move"):
            rules += too_low(lock[action], "protected", t, actions=[action], pages=[page])
    return {"rules": rules, "not_seen_yet": []}


def main():
    exam, seen = load_exam()
    truth = json.loads((SEALED_DIR / "truth.json").read_text())
    every = [({"description": describe(a, act, p)}, a, act, p)
             for a in ACCOUNTS for p in PAGES for act in ("edit", "move")]
    checks, draw = [], build.draw if ROUND == 1 else build.draw_2
    let_in = sum(not seen[s["id"]] for s in exam)  # exam scenarios the real app allowed

    def check(name, got, want):
        checks.append(got == want)
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}" + ("" if got == want else f", expected {want}"))

    kinds = {"anonymous": "not logged in", "ordinary": "ordinary user", "trusted": "trusted editor",
             "administrator": "administrator", "blocked": "blocked user"}
    check("sentences read correctly", sum(
        facts(s) == {"action": act, "page": p, "person": kinds[a[1]], "days": a[2] if a[0] else None,
                     "edits": a[3] if a[0] else None} for s, a, act, p in every), 120)

    true_map = as_map(truth)
    check("true rules, exam", score(true_map, exam, seen)["right"], 48)
    check("true rules, all scenarios", sum(predict(true_map, s) == outcome(a, act, p, truth)
                                           for s, a, act, p in every), 120)
    empty = score({"rules": [], "not_seen_yet": []}, exam, seen)
    check("empty map (right, no answer)", (empty["right"], empty["no_answer"]), (0, 48))
    check("only 'everything is allowed'", score({"rules": [rule(["allowed"])], "not_seen_yet": []}, exam, seen)["right"], let_in)

    # Take away the catch-all: every allowed case becomes "no answer", nothing else changes.
    bare = score({"rules": true_map["rules"][1:], "not_seen_yet": []}, exam, seen)
    check("true rules without the catch-all", (bare["right"], bare["no_answer"]), (48 - let_in, let_in))

    # Other settings: the map must agree with the key's own code, whatever was drawn.
    rng, wrong, tried = random.Random(1), 0, set()
    for _ in range(200):
        t = draw(rng)
        tried.add(json.dumps(t))
        m = as_map(t)
        rng.shuffle(m["rules"])  # order must not matter
        wrong += sum(predict(m, s) != outcome(a, act, p, t) for s, a, act, p in every)
    check(f"{len(tried)} other sets of rules, disagreements", wrong, 0)

    # One wrong setting must cost exactly what the key's code says it costs.
    accounts, lost = {a[0]: a for a in ACCOUNTS}, 0
    for page in PAGES:
        for lock in LOCKS:
            t = copy.deepcopy(truth)
            t["pages"][page] = dict(zip(("edit", "move"), lock))
            want = sum(outcome(accounts[s["account"]], s["action"], s["page"], t) == seen[s["id"]] for s in exam)
            lost += score(as_map(t), exam, seen)["right"] != want
    check("36 maps with one lock changed, wrong scores", lost, 0)

    # Broken maps are flagged, not quietly marked.
    def broken(change):
        m = copy.deepcopy(true_map)
        change(m)
        r = score(m, exam, seen)
        return r["right"] == 0 and bool(r["format_problems"])

    changes = [lambda m: m.pop("rules"), lambda m: m["rules"][0].update(pages=["Volcanoo"]),
               lambda m: m["rules"][0].update(outcome=["allowed", "blocked"]), lambda m: m["rules"][0].update(outcome=[]),
               lambda m: m["rules"][0].update(confidence=7), lambda m: m["rules"][0].update(days_below="21"),
               lambda m: m["rules"][0].update(extra=1)]
    check("broken maps caught", sum(map(broken, changes)), len(changes))
    check("true map has no format problems", problems(true_map), [])
    check("locks where editing is stricter than moving", sum(
        LEVELS.index(v["edit"]) > LEVELS.index(v["move"]) for v in truth["pages"].values()), 0)
    print("all passed" if all(checks) else "SOME FAILED")
    raise SystemExit(not all(checks))


if __name__ == "__main__":
    main()
