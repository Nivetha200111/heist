"""The Odoo demo: 3 everyday recordings, then 5 that Heist asks for. One run, not a test.

Usage: HEIST_ROUND=4 python scripts/demo_odoo.py
Every step is saved as it finishes. The same command carries on after an interruption. It never starts a second run.
"""
import json

import agent
from rounds import POOL_FILE, ROUND, RUNS
from score import load_exam, score

EXTRA = 5


def demo(client, out, note=""):
    assert ROUND == 4, "set HEIST_ROUND=4"
    out.mkdir(parents=True, exist_ok=True)
    pool = {s["id"]: s for s in json.loads(POOL_FILE.read_text(encoding="utf-8"))}
    start, path = json.loads(POOL_FILE.with_name("start.json").read_text()), out / "demo.json"
    exam, ledger = load_exam(), agent.Ledger(out / "calls.jsonl")
    data = json.loads(path.read_text(encoding="utf-8")) if path.exists() else \
        {"note": note, "model": agent.MODEL, "effort": agent.EFFORT, "start": start, "first": None, "asked": []}
    assert (data["start"], data["model"]) == (start, agent.MODEL), "that file is from a different setup"

    def save():
        part = path.with_suffix(".part")
        part.write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
        part.replace(path)

    def learned(label, ids):
        rule_map, record = agent.learn(client, ledger, label, ids)
        marks = score(rule_map, *exam)
        del marks["mistakes"]  # these give away exam answers
        return {"map": rule_map, "score": marks, "learner": record}

    if not data["first"]:
        data["first"] = learned("start", start)
        save()
    while len(data["asked"]) < EXTRA:
        steps, n = data["asked"], len(data["asked"]) + 1
        seen = start + [s["recording"] for s in steps]
        now = (steps[-1] if steps else data["first"])["map"]
        answer, record = agent.ask_2(client, ledger, f"ask {n}", now, [pool[i] for i in seen], [s for i, s in pool.items() if i not in seen],
                                     [s["ask"] for s in steps], EXTRA - len(steps))
        steps.append({"recording": answer["pick"], "ask": answer, "asker": record, **learned(f"asked {n}", seen + [answer["pick"]])})
        save()
        print(f"+{n} {pool[answer['pick']]['description']}  {steps[-1]['score']['right']} of {len(exam[0])}  ${ledger.spent:.2f} so far", flush=True)
    print(f"done, ${ledger.spent:.2f} spent")
    return data


if __name__ == "__main__":
    import anthropic
    demo(anthropic.Anthropic(max_retries=5), RUNS)
