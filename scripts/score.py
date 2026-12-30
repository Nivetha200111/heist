"""Mark a rule map on the exam scenarios (48, or 32 for WordPress). Plain code, no model.

A prediction is right only if it matches everything the real app did: allowed, or the
full set of refusal reasons. No answer counts as wrong. Confidence is not used.

Usage: python scripts/score.py map.json            the score only
       python scripts/score.py map.json --details  also list the mistakes (gives away
                                                   exam answers: never show the learner)
"""
import json
import sys
from pathlib import Path

from rounds import SEALED_DIR as SEALED
from rule_map import predict, problems


def load_exam():
    def read(name):
        return json.loads((SEALED / name).read_text(encoding="utf-8"))

    exam, seen, key = read("exam.json"), read("observed.json"), read("answer_key.json")
    differ = [s["id"] for s in exam if seen[s["id"]] != key[s["id"]]]
    if differ:
        raise RuntimeError(f"the app and the answer key disagree on {differ}")
    return exam, seen


def score(rule_map, exam, seen):
    """A map in the wrong format scores 0 and says so, so it isn't mistaken for bad learning."""
    bad = problems(rule_map)
    guesses = {} if bad else {s["id"]: predict(rule_map, s) for s in exam}
    mistakes = [{"id": s["id"], "scenario": s["description"], "predicted": guesses.get(s["id"]),
                 "really": seen[s["id"]]} for s in exam if guesses.get(s["id"]) != seen[s["id"]]]
    right = len(exam) - len(mistakes)
    return {"right": right, "out_of": len(exam), "percent": round(100 * right / len(exam), 1),
            "no_answer": sum(m["predicted"] is None for m in mistakes),
            "format_problems": bad, "mistakes": mistakes}


def main():
    result = score(json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")), *load_exam())
    if "--details" not in sys.argv:
        del result["mistakes"]
    print(json.dumps(result, indent=1))


if __name__ == "__main__":
    main()
