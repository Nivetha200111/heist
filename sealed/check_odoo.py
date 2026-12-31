"""SEALED. Free checks for the Odoo demo: the marking, the recordings, and a run with a stand-in.

Usage: HEIST_ROUND=4 python sealed/check_odoo.py <folder for the stand-in run>
"""
import json
import random
import re
import sys
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "sealed")]
import agent  # noqa: E402
import demo_odoo  # noqa: E402
import words_odoo as words  # noqa: E402
from build_odoo import answer  # noqa: E402
from PIL import Image  # noqa: E402
from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, SEALED_DIR  # noqa: E402
from rule_map_odoo import facts, predict, problems  # noqa: E402

read = lambda p: json.loads(p.read_text(encoding="utf-8"))  # noqa: E731
POOL, EXAM, START = read(POOL_FILE), read(SEALED_DIR / "exam.json"), read(POOL_FILE.with_name("start.json"))
KEY, SEEN = read(SEALED_DIR / "answer_key.json"), read(SEALED_DIR / "observed.json")
R = lambda outcome, **k: {"in_words": "x", "actions": [], "claimants": [], "approvers": [], "own_claim": None, "amount_over": None, "amount_up_to": None, "outcome": outcome, "confidence": 0.5, **k}  # noqa: E731
O, F, S, T, J, U, N = "Olivia (Owner)", "Frank (Finance)", "Sara (Sales manager)", "Tom (Support manager)", "Raj (Sales rep)", "Uma (Support agent)", "Nina (New hire)"
TRUE = {"rules": [R("waiting", actions=["submit"]), R("approved", actions=["submit"], claimants=[O, N]), R("refused", actions=["approve"]), R("approved", approvers=[O, F]),
                  R("approved", approvers=[S], claimants=[J]), R("approved", approvers=[T], claimants=[U]), R("refused", own_claim=True)], "not_seen_yet": [], "worth_checking": []}
requests = []


class Stream:
    def __init__(self, **req):
        requests.append(req)
        self.req, self.n = req, len(requests)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get_final_message(self):
        text = self.req["messages"][0]["content"][-1]["text"]
        if "rules" in self.req["output_config"]["format"]["schema"]["properties"]:
            out = {**TRUE, "worth_checking": ["STAND-IN"]}
        else:
            numbers = [int(n) for n in re.findall(r"^(\d+): ", text.split("COULD BE RECORDED NEXT")[1], re.M)]
            out = {"options": [{"number": n, "would_show": "STAND-IN", "settles": 1} for n in numbers[:4]], "biggest_unknown": "STAND-IN", "why": "STAND-IN", "pick": random.Random(self.n).choice(numbers)}
        return NS(model=self.req["model"], stop_reason="max_tokens" if self.n == 3 else "end_turn",
                  usage=NS(input_tokens=3000, cache_creation_input_tokens=2500, cache_read_input_tokens=None, output_tokens=1000), content=[NS(type="text", text=json.dumps(out))])


def main():
    out = Path(sys.argv[1]).resolve()
    assert ROOT / "runs" not in (out, *out.parents)
    every = POOL + EXAM
    checks = {
        "49 situations, none in both halves": len({s["id"] for s in every}) == 49 == len(every),
        "the app did what the answer key says, 49 of 49": SEEN == KEY and len(SEEN) == 49,
        "the true rules score full marks": not problems(TRUE) and all(predict(TRUE, s) == KEY[s["id"]] for s in every),
        "each true rule matters": all(any(predict({"rules": [r for r in TRUE["rules"] if r is not gone]}, s) != KEY[s["id"]] for s in every) for gone in TRUE["rules"]),
        "a map with no rules scores nothing": all(predict({"rules": []}, s) is None for s in every),
        "the start has nothing that approves itself": all(KEY[i] != "approved" or facts(s)["action"] == "approve" for i in START for s in POOL if s["id"] == i),
        "only pool recordings where the learner looks": {p.name for p in POOL_RECORDINGS.iterdir()} == {s["id"] for s in POOL} and {p.name for p in EXAM_RECORDINGS.iterdir()} == {s["id"] for s in EXAM},
    }
    bad, shots = [], 0
    for base, part in ((POOL_RECORDINGS, POOL), (EXAM_RECORDINGS, EXAM)):
        for s in part:
            a, f = read(base / s["id"] / "actions.json"), facts(s)
            did, person = [x["did"] for x in a["steps"]], f["approver"] or f["claimant"]
            shots += len(did)
            ok = a["scenario"] == s["description"] and person in did[0] and len(did) == (1 if KEY[s["id"]] == "refused" else 2) and \
                {p.name for p in (base / s["id"]).iterdir()} == {"actions.json", *(x["screenshot"] for x in a["steps"])} and all(Image.open(base / s["id"] / x["screenshot"]).size == (1000, 700) for x in a["steps"])
            ok or bad.append(s["id"])
    checks[f"every recording is whole ({shots} screenshots)"] = not bad
    client, real = NS(messages=NS(stream=Stream)), demo_odoo.EXTRA
    demo_odoo.EXTRA = 2  # stop partway, then carry on
    demo_odoo.demo(client, out, "DRY RUN: not a real result")
    before, demo_odoo.EXTRA = len(requests), real
    data = demo_odoo.demo(client, out, "DRY RUN: not a real result")
    sent = "\n".join(b["text"] for r in requests for b in r["messages"][0]["content"] if b["type"] == "text")
    ids = data["start"] + [s["recording"] for s in data["asked"]]
    said = words.LEARNER + words.ASKER_2
    checks |= {
        "12 calls, one of them a retry, none repeated after stopping": (before, len(requests)) == (6, 12),
        "8 different recordings, all from the pool": len(set(ids)) == 8 and set(ids) <= {s["id"] for s in POOL},
        "no exam situation was ever sent": not any(s["description"] in sent for s in EXAM),
        "no exam answers saved": "mistakes" not in (out / "demo.json").read_text(),
        "only the expense instructions were used": {r["system"] for r in requests} == {words.LEARNER, words.ASKER_2},
        "the instructions give nothing away": not re.search(r"no manager|no approver|auto|by itself|themselves|itself|Odoo|limit", said),
        "the asker sees who was watched": "WHO HAS BEEN WATCHED\nOlivia (Owner): not watched" in sent,
        "the true rules score 21 of 21": data["asked"][-1]["score"]["right"] == 21,
        "the key is what the code says": all(KEY[s["id"]] == answer(facts(s)) for s in every),
    }
    ledger = agent.Ledger(out / "none.jsonl")
    ledger.spent = agent.BUDGET - agent.RESERVE + 0.01
    try:
        ledger.hold()
        checks["stops before $3"] = False
    except RuntimeError:
        checks["stops before $3"] = True
    print("\n".join(f"{'ok  ' if ok else 'FAIL'} {n}" for n, ok in checks.items()), f"\n{sum(checks.values())} of {len(checks)} checks passed", bad or "")
    raise SystemExit(not all(checks.values()))


if __name__ == "__main__":
    main()
