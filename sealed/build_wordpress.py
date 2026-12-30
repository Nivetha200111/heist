"""SEALED. Draw WordPress's hidden rules once, then write the key, scenarios and split.

Usage: HEIST_ROUND=30 python sealed/build_wordpress.py    practice
       HEIST_ROUND=3 python sealed/build_wordpress.py     the tests that count

The seeds are fixed here before anything is drawn, and there is no redraw. It refuses to
overwrite a draw that exists.
"""
import json
import random
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rounds import POOL_FILE, ROUND, SEALED_DIR, WORDPRESS  # noqa: E402

SEED = {3: "heist-wordpress", 30: "heist-wordpress-practice"}.get(ROUND)
PEOPLE = dict(Amber="Ada", Blue="Ben", Coral="Cal", Green="Dee", Indigo="Eli", Lilac="Fay", Olive="Gus", Teal="Hal")
TITLES = "Aurora Beacon Canyon Comet Delta Ember Fjord Geyser Glacier Harbour Island Jungle Lantern Meadow Orchid Volcano".split()
# WordPress's own name for each permission, and the chance that a team gets it (PLAN-WORDPRESS.md, section 1).
CHANCES = {"edit_posts": .85, "edit_others_posts": .5, "edit_published_posts": .55, "publish_posts": .5,
           "delete_posts": .6, "delete_others_posts": .5, "delete_published_posts": .5}
CASES = [(a, w, s) for a in ("edit", "trash", "publish") for w in ("own", "other") for s in ("draft", "published") if (a, s) != ("publish", "published")]


def draw(rng):
    teams = {}
    for t in PEOPLE:
        can = {k: rng.random() < p for k, p in CHANCES.items()}  # all seven are always drawn, so teams don't affect each other
        # Without edit_posts the Posts screen doesn't open at all, so the rest would mean nothing.
        teams[t] = {k: v and can["edit_posts"] for k, v in can.items()}
    return teams


def outcome(can, action, whose, status):
    other, live = whose == "other", status == "published"
    if not can["edit_posts"]:
        return "refused"
    if action == "trash":
        need = (["delete_others_posts"] if other else []) + (["delete_published_posts"] if live else []) or ["delete_posts"]
        return "worked" if all(can[k] for k in need) else "refused"
    if other and not can["edit_others_posts"] or live and not can["edit_published_posts"]:
        return "refused"
    # Publishing needs the right to publish. So does saving a post that is already live: without
    # that right, the post goes offline to wait for review.
    if (action == "publish" or live) and not can["publish_posts"]:
        return "sent for review"
    return "worked"


def describe(team, action, whose, status, title, writer):
    kind = "published post" if status == "published" else "draft"
    what = f"their own {kind} {title}" if whose == "own" else f"the {kind} {title}, which {writer} wrote"
    return f"{PEOPLE[team]} from the {team} team tries to {action} {what}."


def save(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")


def main():
    assert WORDPRESS, "set HEIST_ROUND to 3 or 30"
    if (SEALED_DIR / "truth.json").exists():
        raise SystemExit("Already drawn. Nothing changed.")
    teams = draw(random.Random(f"{SEED}-settings"))
    rng = random.Random(f"{SEED}-posts")
    titles, slots = rng.sample(TITLES, 16), [(t, s) for t in PEOPLE for s in ("draft", "published")]
    rng.shuffle(slots)  # the order in the list, newest first, says nothing about teams
    posts = [{"title": n, "team": t, "status": s} for n, (t, s) in zip(titles, slots)]
    scenarios, key = [], {}
    for team in PEOPLE:
        for action, whose, status in CASES:
            p = rng.choice([p for p in posts if p["status"] == status and (p["team"] == team) == (whose == "own")])
            sid = f"W{len(scenarios) + 1:03}"
            scenarios.append({"id": sid, "account": PEOPLE[team], "action": action, "post": p["title"],
                              "description": describe(team, action, whose, status, p["title"], PEOPLE[p["team"]])})
            key[sid] = outcome(teams[team], action, whose, status)
    order = [s["id"] for s in scenarios]
    random.Random(f"{SEED}-split").shuffle(order)
    pool_ids = set(order[:48])
    pool, exam = [s for s in scenarios if s["id"] in pool_ids], [s for s in scenarios if s["id"] not in pool_ids]
    save(SEALED_DIR / "truth.json", {"teams": teams, "people": PEOPLE, "posts": posts})
    save(SEALED_DIR / "answer_key.json", key)
    save(SEALED_DIR / "exam.json", exam)
    save(POOL_FILE, pool)
    for name, part in (("all", scenarios), ("pool", pool), ("exam", exam)):
        print(f"{name} {len(part)}: {dict(Counter(key[s['id']] for s in part).most_common())}")


if __name__ == "__main__":
    main()
