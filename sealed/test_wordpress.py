"""SEALED. Test WordPress's marking on made-up draws, with maps whose right score is known another way.

It never opens a round's real draw. Usage: HEIST_ROUND=30 python sealed/test_wordpress.py
"""
import copy
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "sealed")]
from build_wordpress import CASES, CHANCES, PEOPLE, describe, draw, outcome  # noqa: E402
from rounds import WORDPRESS  # noqa: E402
from rule_map import facts, predict, problems  # noqa: E402
from score import score  # noqa: E402

assert WORDPRESS, "set HEIST_ROUND to 3 or 30"
WHOSE = {"own": "their own", "other": "someone else's"}
EVERY = [({"id": f"{t}{n}", "description": describe(t, *c, "Comet", "Zed")}, t, c) for t in PEOPLE for n, c in enumerate(CASES)]


def rule(outcome, **when):
    return {"in_words": "", "teams": [], "actions": [], "whose": [], "status": [], **when, "outcome": outcome, "confidence": 1.0}


def as_map(teams):
    """The true settings as a rule map, one permission at a time."""
    rules, other, live = [rule("worked")], {"whose": ["someone else's"]}, {"status": ["published"]}
    for t, can in teams.items():
        def lacks(permission, result, **when):
            if not can[permission]:
                rules.append(rule(result, teams=[t], **when))
        lacks("edit_posts", "refused")
        lacks("edit_others_posts", "refused", actions=["edit", "publish"], **other)
        lacks("edit_published_posts", "refused", actions=["edit"], **live)
        lacks("publish_posts", "sent for review", actions=["publish"])
        lacks("publish_posts", "sent for review", actions=["edit"], **live)
        lacks("delete_posts", "refused", actions=["trash"], whose=["their own"], status=["draft"])
        lacks("delete_others_posts", "refused", actions=["trash"], **other)
        lacks("delete_published_posts", "refused", actions=["trash"], **live)
    return {"rules": rules, "not_seen_yet": []}


def main():
    checks = []

    def check(name, got, want):
        checks.append(got == want)
        print(f"{'ok  ' if got == want else 'FAIL'} {name}: {got}" + ("" if got == want else f", expected {want}"))

    check("sentences read correctly", sum(facts(s) == {"team": t, "action": a, "whose": WHOSE[w], "status": st} for s, t, (a, w, st) in EVERY), 80)
    exam, rng = [s for s, _, _ in EVERY], random.Random(1)
    wrong = wrong_one = 0
    for _ in range(300):
        teams = draw(rng)
        seen = {s["id"]: outcome(teams[t], *c) for s, t, c in EVERY}
        m = as_map(teams)
        rng.shuffle(m["rules"])  # order must not matter
        wrong += score(m, exam, seen)["right"] != 80
        other = copy.deepcopy(teams)  # one wrong permission costs exactly what the key's code says it costs
        t, k = rng.choice(list(PEOPLE)), rng.choice(list(CHANCES))
        other[t][k] = not other[t][k]
        want = sum(outcome(other[x], *c) == seen[s["id"]] for s, x, c in EVERY)
        wrong_one += score(as_map(other), exam, seen)["right"] != want
    check("300 sets of rules, true map not scoring 80 of 80", wrong, 0)
    check("300 maps with one wrong permission, wrong scores", wrong_one, 0)
    empty = score({"rules": [], "not_seen_yet": []}, exam, seen)
    check("empty map (right, no answer)", (empty["right"], empty["no_answer"]), (0, 80))
    check("only 'everything works'", score({"rules": [rule("worked")], "not_seen_yet": []}, exam, seen)["right"], sum(v == "worked" for v in seen.values()))
    changes = [lambda m: m.pop("rules"), lambda m: m["rules"][0].update(teams=["Pink"]), lambda m: m["rules"][0].update(outcome=["worked"]),
               lambda m: m["rules"][0].update(outcome="maybe"), lambda m: m["rules"][0].update(confidence=7), lambda m: m["rules"][0].update(extra=1)]
    caught = 0
    for change in changes:
        b = copy.deepcopy(m)
        change(b)
        r = score(b, exam, seen)
        caught += r["right"] == 0 and bool(r["format_problems"])
    check("broken maps caught", caught, len(changes))
    check("true map has no format problems", problems(m), [])
    check("strongest result wins", predict({"rules": [rule("refused"), rule("sent for review"), rule("worked")]}, exam[0]), "refused")
    print("all passed" if all(checks) else "SOME FAILED")
    raise SystemExit(not all(checks))


if __name__ == "__main__":
    main()
