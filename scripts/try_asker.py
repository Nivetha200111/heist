"""Try the round 2 asker on ROUND 1's rules, which are already known, so nothing new is spoiled.

It starts from round 1's saved starting points and is compared with round 1's saved random
arms. None of this counts. Usage: python scripts/try_asker.py NAME SEED [SEED ...]
"""
import json
import os
import sys
from concurrent.futures import ThreadPoolExecutor

os.environ["HEIST_ROUND"] = "1"
import agent  # noqa: E402
from rounds import POOL_FILE, ROOT, RUNS  # noqa: E402
from score import load_exam, score  # noqa: E402

agent.BUDGET = 15.00  # shared with the counted runs of round 2


def main():
    import anthropic

    name, seeds = sys.argv[1], sys.argv[2:]
    client, exam = anthropic.Anthropic(max_retries=5), load_exam()
    pool = {s["id"]: s for s in json.loads(POOL_FILE.read_text(encoding="utf-8"))}
    out = ROOT / "runs" / "round-2"
    out.mkdir(parents=True, exist_ok=True)
    ledger = agent.Ledger(out / "calls.jsonl")

    def one(seed):
        old = json.loads((RUNS / f"seed-{seed}.json").read_text(encoding="utf-8"))
        path = out / f"tryout-{name}-{seed}.json"
        steps = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
        while len(steps) < 5:
            n = len(steps) + 1
            seen = old["start"] + [s["recording"] for s in steps]
            now = (steps[-1] if steps else old["first"])["map"]
            answer, asker = agent.ask_2(client, ledger, f"tryout {name} {seed} ask {n}", now, [pool[i] for i in seen],
                                        [s for i, s in pool.items() if i not in seen],
                                        [s["ask"] for s in steps], 5 - len(steps))
            rule_map, learner = agent.learn(client, ledger, f"tryout {name} {seed} learn {n}", seen + [answer["pick"]])
            marks = score(rule_map, *exam)
            del marks["mistakes"]
            steps.append({"recording": answer["pick"], "ask": answer, "asker": asker, "map": rule_map, "score": marks, "learner": learner})
            path.write_text(json.dumps(steps, indent=1) + "\n", encoding="utf-8", newline="\n")
        line = [old["first"]["score"]["percent"]] + [s["score"]["percent"] for s in steps]
        return (f"seed {seed}: new {line}  at 5: new {line[5]}, old {old['asked'][4]['score']['percent']}, "
                f"random {old['random'][4]['score']['percent']}")

    with ThreadPoolExecutor(5) as jobs:
        for line in jobs.map(one, seeds):
            print(line, flush=True)
    print(f"${ledger.spent:.2f} of $15 spent on round 2 so far")


if __name__ == "__main__":
    main()
