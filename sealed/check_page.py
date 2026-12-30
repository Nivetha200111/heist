"""Check that each plain-word rule on the page is what the AI's saved map really said at that step.

Usage: python scripts/build_site.py && python sealed/check_page.py
"""
import json
from pathlib import Path

root = Path(__file__).resolve().parent.parent
d = json.loads((root / "dist/data.json").read_text(encoding="utf-8"))
truth = json.loads((root / "sealed/round-2/truth.json").read_text(encoding="utf-8"))
run = next(s for s in d["seeds"] if s["counted"])
maps = {3: run["first"], **{4 + i: s for i, s in enumerate(run["asked"])}}
names = [p["name"] for p in d["people"]]


def allowed(step, page, action):
    col = d["pages"].index(page) * 2 + d["actions"].index(action)
    return {names[i] for i, row in enumerate(maps[step]["doors"]) if row[col][0] == []}


ADMIN, TRUSTED, ALL = {"Cedar"}, {"Cedar", "Willow"}, set(names) - {"Alder"}
both = [(p, a) for p in d["pages"] for a in d["actions"]]
for s in range(3, 9):  # a rule stays on the page once written, so it has to hold at every later step
    assert all("Alder" not in allowed(s, p, a) for p, a in both), "blocked"
    assert all("Not logged in" not in allowed(s, p, "move") for p in d["pages"]), "login"
    assert allowed(s, "Glacier", "edit") == allowed(s, "Glacier", "move") == ADMIN
    if s >= 4: assert allowed(s, "Volcano", "move") == ADMIN
    if s >= 5: assert allowed(s, "Harbour", "edit") == ALL and "Maple" not in allowed(s, "Harbour", "move") and "Aspen" in allowed(s, "Harbour", "move")
    if s >= 6: assert allowed(s, "Comet", "move") == TRUSTED
    if s >= 7: assert allowed(s, "Orchid", "edit") == allowed(s, "Orchid", "move") == TRUSTED
assert all("Rowan" not in allowed(8, p, "move") for p in d["pages"]), "5 days old"
picks = [d["recordings"][s["recording"]] for s in run["asked"]]
assert [(names[r["row"]], d["pages"][r["col"] // 2]) for r in picks] == [("Cedar", "Volcano"), ("Cedar", "Harbour"), ("Cedar", "Comet"), ("Cedar", "Orchid"), ("Rowan", "Glacier")]
assert all(any("mark" in s for s in r["shots"]) for r in picks[:4])
assert (truth["established_min_days"], truth["established_min_edits"]) == (6, 16)
print("every rule on the page matches the AI's saved maps")
