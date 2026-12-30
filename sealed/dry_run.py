"""SEALED. Run the whole test with a stand-in for the model, to check the plumbing.

The stand-in reads the real outcomes, so its numbers mean NOTHING. It writes to a folder
you name, never to runs/, and every file it writes says it's a dry run.

Usage: python sealed/dry_run.py <output folder>
"""
import json
import random
import re
import sys
import threading
from pathlib import Path
from types import SimpleNamespace as NS

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import agent  # noqa: E402
from rounds import POOL_FILE, RUNS, SEALED_DIR  # noqa: E402
import run  # noqa: E402
from rule_map import facts  # noqa: E402

POOL = {s["description"]: s for s in json.loads(POOL_FILE.read_text(encoding="utf-8"))}
SEEN = json.loads((SEALED_DIR / "observed.json").read_text())
requests, lock = [], threading.Lock()


def rule(outcome, words, confidence, **when):
    blank = dict(actions=[], pages=[], people=[], days_at_least=None, days_below=None,
                 edits_at_least=None, edits_below=None)
    return {"in_words": words, **blank, **when, "outcome": outcome, "confidence": confidence}


class Stream:
    """Answers like the API: a thinking summary, then JSON."""

    def __init__(self, **req):
        with lock:
            requests.append(req)
            self.n = len(requests)
        self.req = req

    def __enter__(self):
        return self

    def __exit__(self, *_):
        pass

    def get_final_message(self):
        blocks = self.req["messages"][0]["content"]
        texts = [b["text"] for b in blocks if b["type"] == "text"]
        stop = "max_tokens" if self.n == 5 else "end_turn"  # one failed call, to test the retry
        if "rules" in self.req["output_config"]["format"]["schema"]["properties"]:
            rules = [rule(["allowed"], "STAND-IN: everything else is allowed.", 0.2)]
            for s in (POOL[t.removeprefix("RECORDING: ")] for t in texts if t.startswith("RECORDING: ")):
                f, why = facts(s), SEEN[s["id"]]
                rules.append(rule(why or ["allowed"], f"STAND-IN: {f['person']}s who {f['action']} {f['page']} get "
                                  f"{' and '.join(why) or 'allowed'}.", 0.9, actions=[f["action"]], pages=[f["page"]],
                                  people=[f["person"]]))
            answer = {"rules": rules, "not_seen_yet": ["STAND-IN: something it hasn't seen."]}
        elif "options" in self.req["output_config"]["format"]["schema"]["properties"]:  # round 2's asker
            numbers = [int(n) for n in re.findall(r"^(\d+): ", texts[-1].split("COULD BE RECORDED NEXT")[1], re.M)]
            answer = {"options": [{"number": n, "would_show": "STAND-IN", "settles": 1} for n in numbers[:4]],
                      "biggest_unknown": "STAND-IN: who can do this?", "why": "STAND-IN: it would show who.",
                      "pick": random.Random(self.n).choice(numbers)}
        else:
            ids = re.findall(r"^(S\d{3}):", texts[0].split("COULD BE RECORDED NEXT")[1], re.M)
            answer = {"biggest_unknown": "STAND-IN: who can do this?", "why": "STAND-IN: it would show who.",
                      "pick": random.Random(self.n).choice(ids)}
        return NS(model=self.req["model"], stop_reason=stop,
                  usage=NS(input_tokens=3000, cache_creation_input_tokens=2500, cache_read_input_tokens=None, output_tokens=4000),
                  content=[NS(type="thinking", thinking="STAND-IN thinking."), NS(type="text", text=json.dumps(answer))])


def main():
    out = Path(sys.argv[1]).resolve()
    assert RUNS not in (out, *out.parents), "never mix a dry run with real results"
    client = NS(messages=NS(stream=Stream))
    note = "DRY RUN: not a real result"
    # Stop partway, then carry on, as after an interruption.
    real, run.EXTRA = run.EXTRA, 4
    run.run(run.COUNTED, client, out, note)
    run.EXTRA, before = real, len(requests)
    run.run(run.COUNTED, client, out, note)
    result = run.report(out)

    sent = json.dumps([{**r, "messages": [[b for b in r["messages"][0]["content"] if b["type"] == "text"]]} for r in requests])
    exam = json.loads((SEALED_DIR / "exam.json").read_text(encoding="utf-8"))
    calls = 5 * (1 + run.EXTRA * 3) + 1  # the 1 is a retry
    checks = {
        f"{calls} calls, one of them a retry": len(requests) == calls, "carried on without repeating": before == 5 * (1 + 4 * 3) + 1,
        "all 5 seeds finished": result["finished"],
        "no exam scenario was ever sent": not any(s["description"] in sent for s in exam),
        "no exam answers saved": "mistakes" not in "".join(p.read_text() for p in out.glob("seed-*.json")),
        "ledger has every call": len((out / "calls.jsonl").read_text().splitlines()) == calls,
    }
    for seed in run.COUNTED:
        d = json.loads((out / f"seed-{seed}.json").read_text(encoding="utf-8"))
        for arm in ("random", "asked"):
            ids = d["start"] + [s["recording"] for s in d[arm]]
            checks[f"seed {seed} {arm}: all different, all from the pool"] = len(set(ids)) == run.START + run.EXTRA and set(ids) <= {s["id"] for s in POOL.values()}
    v = run.verdict
    checks["pass rule"] = (v([5, 5, 5, 5, 4]), v([5, 5, 5, 5, 3]), v([24, 0, 0, 0, 0]), v([8, 8, 8, 1, -1])) == (True, False, False, True)
    # The budget must hold: with 50 cents left, no new call may start.
    ledger = agent.Ledger(out / "none.jsonl")
    ledger.spent = agent.BUDGET - 0.5
    try:
        ledger.hold()
        checks["stops at the budget"] = False
    except RuntimeError:
        checks["stops at the budget"] = True
    print("\n".join(f"{'ok  ' if ok else 'FAIL'} {name}" for name, ok in checks.items()))
    raise SystemExit(not all(checks.values()))


if __name__ == "__main__":
    main()
