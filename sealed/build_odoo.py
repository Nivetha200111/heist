"""SEALED. Draw the demo's situations, their answers and the pool/exam split, once.

The answers are worked out here from Odoo's code and the made-up company. The recorder then
checks each one against the real app. Usage: python sealed/build_odoo.py
"""
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rule_map_odoo import STAFF, facts  # noqa: E402

SEALED, DATA = ROOT / "sealed" / "odoo", ROOT / "data" / "odoo"
AMOUNTS = [40, 400]  # the same two for everyone, so no option stands out
MANAGER = {"Frank (Finance)": "Olivia (Owner)", "Sara (Sales manager)": "Olivia (Owner)", "Tom (Support manager)": "Olivia (Owner)",
           "Raj (Sales rep)": "Sara (Sales manager)", "Uma (Support agent)": "Tom (Support manager)"}  # the owner and the new hire have none


def answer(f):
    if f["action"] == "submit":
        return "waiting" if f["claimant"] in MANAGER else "approved"
    if f["approver"] == "Olivia (Owner)":
        return "approved"
    if f["approver"] == f["claimant"]:
        return "refused"
    return "approved" if f["approver"] == "Frank (Finance)" or MANAGER.get(f["claimant"]) == f["approver"] else "refused"


def main():
    if (SEALED / "answer_key.json").exists():
        raise SystemExit("already drawn. It is drawn once.")
    rng = random.Random("heist-odoo-demo")
    # Claims that approve themselves never wait, so "someone approves it" only exists for the other five people.
    texts = [f"{p} submits a ${a} meal claim." for p in STAFF for a in AMOUNTS]
    for claimant in [p for p in STAFF if p in MANAGER]:
        for approver in STAFF:
            a = rng.choice(AMOUNTS)
            texts.append(f"{approver} tries to approve " + (f"their own ${a} meal claim." if approver == claimant else f"a ${a} meal claim from {claimant}."))
    rng.shuffle(texts)
    items = [{"id": f"E{i:03}", "description": t} for i, t in enumerate(texts, 1)]
    key = {s["id"]: answer(facts(s)) for s in items}
    # One amount of everyone's own submission goes to each side. The rest is split 3 to 2.
    exam = set()
    for p in STAFF:
        exam.add(rng.choice([s["id"] for s in items if facts(s)["action"] == "submit" and facts(s)["claimant"] == p]))
    exam |= set(rng.sample([s["id"] for s in items if facts(s)["action"] == "approve"], 14))
    pool = [s for s in items if s["id"] not in exam]
    # The start: one everyday recording of each result, drawn at random. A claim that approves itself is never one of them.
    kinds = [[s["id"] for s in pool if facts(s)["action"] == a and key[s["id"]] == r] for a, r in (("submit", "waiting"), ("approve", "approved"), ("approve", "refused"))]
    start = [rng.choice(k) for k in kinds]
    SEALED.mkdir(exist_ok=True)
    DATA.mkdir(exist_ok=True)
    for path, what in ((DATA / "pool.json", pool), (DATA / "start.json", start), (SEALED / "exam.json", [s for s in items if s["id"] in exam]), (SEALED / "answer_key.json", key)):
        path.write_text(json.dumps(what, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(items), "situations,", len(pool), "in the pool,", len(exam), "in the exam. Start:", [s["description"] for i in start for s in pool if s["id"] == i])


if __name__ == "__main__":
    main()
