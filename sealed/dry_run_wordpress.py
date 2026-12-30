"""SEALED. Run the whole WordPress test with a stand-in for the model, to check the plumbing.

It uses the practice set. The stand-in reads real outcomes, so its numbers mean NOTHING. It
writes to a folder you name, never to runs/.

Usage: HEIST_ROUND=30 python sealed/dry_run_wordpress.py <output folder>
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
import run  # noqa: E402
import words_wordpress as words  # noqa: E402
from rounds import POOL_FILE, ROUND, RUNS, SEALED_DIR  # noqa: E402
from rule_map import facts  # noqa: E402

POOL = {s["description"]: s for s in json.loads(POOL_FILE.read_text(encoding="utf-8"))}
SEEN = json.loads((SEALED_DIR / "observed.json").read_text())
requests, lock = [], threading.Lock()


def rule(outcome, words, confidence, **when):
    return {"in_words": words, "teams": [], "actions": [], "whose": [], "status": [], **when, "outcome": outcome, "confidence": confidence}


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
        texts = [b["text"] for b in self.req["messages"][0]["content"] if b["type"] == "text"]
        stop = "max_tokens" if self.n == 5 else "end_turn"  # one failed call, to test the retry
        if "rules" in self.req["output_config"]["format"]["schema"]["properties"]:
            rules = [rule("worked", "STAND-IN: everything else works.", 0.2)]
            for s in (POOL[t.removeprefix("RECORDING: ")] for t in texts if t.startswith("RECORDING: ")):
                f = facts(s)
                rules.append(rule(SEEN[s["id"]], "STAND-IN", 0.9, teams=[f["team"]], actions=[f["action"]], whose=[f["whose"]], status=[f["status"]]))
            answer = {"rules": rules, "not_seen_yet": ["STAND-IN"]}
        else:
            numbers = [int(n) for n in re.findall(r"^(\d+): ", texts[-1].split("COULD BE RECORDED NEXT")[1], re.M)]
            answer = {"options": [{"number": n, "would_show": "STAND-IN", "settles": 1} for n in numbers[:4]],
                      "biggest_unknown": "STAND-IN", "why": "STAND-IN", "pick": random.Random(self.n).choice(numbers)}
        return NS(model=self.req["model"], stop_reason=stop,
                  usage=NS(input_tokens=3000, cache_creation_input_tokens=2500, cache_read_input_tokens=None, output_tokens=1000),
                  content=[NS(type="thinking", thinking="STAND-IN"), NS(type="text", text=json.dumps(answer))])


def main():
    assert ROUND == 30, "this uses the practice set"
    out = Path(sys.argv[1]).resolve()
    assert ROOT / "runs" not in (out, *out.parents), "never mix a dry run with real results"
    run.COUNTED, agent.BUDGET = list(range(21, 31)), 16.00  # as in the tests that count
    client = NS(messages=NS(stream=Stream))
    real, run.EXTRA = run.EXTRA, 3  # stop partway, then carry on, as after an interruption
    run.run(run.COUNTED, client, out, "DRY RUN: not a real result")
    run.EXTRA, before = real, len(requests)
    run.run(run.COUNTED, client, out, "DRY RUN: not a real result")
    result = run.report(out)

    sent = json.dumps([{**r, "messages": [[b for b in r["messages"][0]["content"] if b["type"] == "text"]]} for r in requests])
    exam = json.loads((SEALED_DIR / "exam.json").read_text(encoding="utf-8"))
    calls = 10 * (1 + real * 3) + 1  # the 1 is a retry
    old = r"Volcano, |autoconfirm|not logged in|account's age|move the page|protected"
    checks = {
        f"{calls} calls, one of them a retry": len(requests) == calls, "carried on without repeating": before == 10 * (1 + 3 * 3) + 1,
        "all 10 seeds finished": result["finished"], "judged on 5 extra recordings": (real, result["judged_at"], run.START) == (5, 5, 3),
        "no exam scenario was ever sent": not any(json.dumps(s["description"])[1:-1] in sent for s in exam),
        "no exam answers saved": "mistakes" not in "".join(p.read_text() for p in out.glob("seed-*.json")),
        "only WordPress's instructions were used": {r["system"] for r in requests} == {words.LEARNER, words.ASKER_2},
        "nothing left over from the Wikipedia test": not re.search(old, sent + words.LEARNER + words.ASKER_2),
        "the asker sees which teams were watched": sent.count("WHO HAS BEEN WATCHED\\\\nAmber team: ") + sent.count("WHO HAS BEEN WATCHED\\nAmber team: ") > 0,
        "each score is out of 32": {json.loads(p.read_text())["first"]["score"]["out_of"] for p in out.glob("seed-*.json")} == {32},
    }
    for seed in run.COUNTED:
        d = json.loads((out / f"seed-{seed}.json").read_text(encoding="utf-8"))
        for arm in ("random", "asked"):
            ids = d["start"] + [s["recording"] for s in d[arm]]
            checks[f"seed {seed} {arm}: all different, all from the pool"] = len(set(ids)) == 8 and set(ids) <= {s["id"] for s in POOL.values()}
    # 5 points of 32 answers over 10 seeds is 16 extra right answers in all, and 8 seeds must be ahead.
    v = lambda gaps: run.verdict(gaps, 32)  # noqa: E731
    checks["pass rule"] = (v([2] * 8 + [0, 0]), v([2] * 7 + [1, 0, 0]), v([8, 8, 0, 0, 0, 0, 0, 0, 0, 0]), v([3] * 8 + [-4, -4]), v([3] * 7 + [0, 0, 0])) == (True, False, False, True, False)
    ledger = agent.Ledger(out / "none.jsonl")
    ledger.spent = agent.BUDGET - 0.5
    try:
        ledger.hold()
        checks["stops at the budget"] = False
    except RuntimeError:
        checks["stops at the budget"] = True
    bad = [n for n, ok in checks.items() if not ok]
    print("\n".join(f"{'ok  ' if ok else 'FAIL'} {n}" for n, ok in checks.items() if not n.startswith("seed")), f"\n{len(checks) - len(bad)} of {len(checks)} checks passed")
    raise SystemExit(bool(bad))


if __name__ == "__main__":
    main()
