"""Run the test: same start, then more recordings each (10 in round 1, 5 after that), random
against asked. HEIST_ROUND picks the round: see rounds.py.

Usage: python scripts/run.py practice     the practice seed, never counted
       python scripts/run.py counted      the counted seeds
       python scripts/run.py report       the result so far, against the pass rule

Every step is saved to runs/ as it finishes. Run the same command again to carry on
after an interruption.
"""
import json
import random
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import agent
from rounds import POOL_FILE, ROUND, RUNS
from score import load_exam, score

START, EXTRA, JUDGE_AT = 3, 10 if ROUND == 1 else 5, 5
PRACTICE, COUNTED = {1: ([0], [1, 2, 3, 4, 5]), 2: ([], [11, 12, 13, 14, 15]), 3: ([], list(range(21, 31))), 30: ([20], [])}[ROUND]
# The pass rule: average lead in points, and how many seeds must be ahead. Fixed in the plan before any results.
BAR, AHEAD = (5, 8) if ROUND in (3, 30) else (10, 4)


def draws(seed, pool_ids):
    """The 3 shared recordings, and arm A's 10 random ones."""
    order = random.Random(f"heist-{seed}").sample(sorted(pool_ids), START + EXTRA)
    return order[:START], order[START:]


class Seed:
    def __init__(self, seed, pool, exam, out, note):
        self.seed, self.exam, self.path, self.lock = seed, exam, out / f"seed-{seed}.json", threading.Lock()
        self.pool = {s["id"]: s for s in pool}
        self.start, self.random_ids = draws(seed, self.pool)
        if self.path.exists():
            self.data = json.loads(self.path.read_text(encoding="utf-8"))
            if self.data["start"] != self.start or self.data["model"] != agent.MODEL:
                raise RuntimeError(f"{self.path.name} is from a different setup")
        else:
            self.data = {"seed": seed, "counted": seed in COUNTED, "note": note, "model": agent.MODEL,
                         "effort": agent.EFFORT, "start": self.start, "first": None, "random": [], "asked": []}

    def save(self):
        with self.lock:
            part = self.path.with_suffix(".part")
            part.write_text(json.dumps(self.data, indent=1) + "\n", encoding="utf-8", newline="\n")
            part.replace(self.path)

    def learned(self, client, ledger, label, ids):
        rule_map, record = agent.learn(client, ledger, label, ids)
        marks = score(rule_map, *self.exam)
        del marks["mistakes"]  # these give away exam answers
        return {"map": rule_map, "score": marks, "learner": record}

    def first(self, client, ledger):
        if not self.data["first"]:
            self.data["first"] = self.learned(client, ledger, f"seed {self.seed} start", self.start)
            self.save()

    def arm(self, name, client, ledger):
        steps = self.data[name]
        while len(steps) < EXTRA:
            n = len(steps) + 1
            seen = self.start + [s["recording"] for s in steps]
            if name == "random":
                step = {"recording": self.random_ids[n - 1]}
            else:
                now = (steps[-1] if steps else self.data["first"])["map"]
                left = [s for i, s in self.pool.items() if i not in seen]
                args = client, ledger, f"seed {self.seed} ask {n}", now, [self.pool[i] for i in seen], left
                answer, record = agent.ask(*args) if ROUND == 1 else \
                    agent.ask_2(*args, [s["ask"] for s in steps], EXTRA - len(steps))
                step = {"recording": answer["pick"], "ask": answer, "asker": record}
            step |= self.learned(client, ledger, f"seed {self.seed} {name} {n}", seen + [step["recording"]])
            steps.append(step)
            self.save()
            print(f"seed {self.seed} {name:6} +{n:<2} {step['score']['percent']:5.1f}%  ${ledger.spent:.2f} so far", flush=True)


def run(seeds, client, out, note=""):
    out.mkdir(parents=True, exist_ok=True)
    pool = json.loads(POOL_FILE.read_text(encoding="utf-8"))
    exam, ledger = load_exam(), agent.Ledger(out / "calls.jsonl")
    todo = [Seed(s, pool, exam, out, note) for s in seeds]
    with ThreadPoolExecutor(6) as jobs:
        list(jobs.map(lambda s: s.first(client, ledger), todo))
        for job in [jobs.submit(s.arm, arm, client, ledger) for s in todo for arm in ("random", "asked")]:
            job.result()
    print(f"done, ${ledger.spent:.2f} spent in total")


def verdict(extra_right, out_of=48):
    """The pass rule: 10 points or more on average and ahead in at least 4 of 5 (PLAN.md),
    or for WordPress 5 points and 8 of 10 (PLAN-WORDPRESS.md).

    extra_right is how many more exam answers arm B got right in each seed. Whole numbers,
    so rounding can't decide the result.
    """
    return 100 * sum(extra_right) >= BAR * out_of * len(COUNTED) and sum(g > 0 for g in extra_right) >= AHEAD


def report(out):
    done = []
    for seed in COUNTED:
        path = out / f"seed-{seed}.json"
        if path.exists():
            d = json.loads(path.read_text(encoding="utf-8"))
            if min(len(d["random"]), len(d["asked"])) == EXTRA:
                done.append(d)
    out_of = done[0]["first"]["score"]["out_of"] if done else 48
    curve = {arm: [sum((d["first"] if k == 0 else d[arm][k - 1])["score"]["right"] for d in done) / len(done) / out_of * 100
                   for k in range(EXTRA + 1)] for arm in ("random", "asked")} if done else {}
    extra = [d["asked"][JUDGE_AT - 1]["score"]["right"] - d["random"][JUDGE_AT - 1]["score"]["right"] for d in done]
    result = {"seeds_done": [d["seed"] for d in done], "judged_at": JUDGE_AT, "gaps": [round(100 * g / out_of, 1) for g in extra], "curve": curve,
              "finished": bool(done) and len(done) == len(COUNTED), "passed": verdict(extra, out_of) if done and len(done) == len(COUNTED) else None}
    return result


def main():
    what, out = (sys.argv[1:] or [""])[0], RUNS
    if what == "report":
        print(json.dumps(report(out), indent=1))
    elif what == "counted" or what == "practice" and PRACTICE:
        import anthropic
        run(PRACTICE if what == "practice" else COUNTED, anthropic.Anthropic(max_retries=5), out)
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    main()
