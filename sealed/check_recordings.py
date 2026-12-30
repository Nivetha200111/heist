"""SEALED. Check every recording: complete, readable, in the right folder, no answers
inside, and what the app did matches the answer key.

Usage: python sealed/check_recordings.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, SEALED_DIR  # noqa: E402


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def main():
    problems, shots, images = [], 0, Counter()
    locks = read(SEALED_DIR / "truth.json")["pages"]
    key, seen = read(SEALED_DIR / "answer_key.json"), read(SEALED_DIR / "observed.json")
    extra = sorted(p.name for p in (ROOT / "recordings").iterdir() if p.name not in ("pool", "round-2", "wordpress", "wordpress-practice"))
    if extra:
        problems.append(f"recordings/ is what the learner reads, but it also holds {extra}")
    for listing, folder in ((POOL_FILE, POOL_RECORDINGS), (SEALED_DIR / "exam.json", EXAM_RECORDINGS)):
        scenarios = {s["id"]: s for s in read(listing)}
        found = {p.name for p in folder.iterdir()}
        if found != set(scenarios):
            problems.append(f"{folder}: missing or extra {sorted(found ^ set(scenarios))}")
        for sid in sorted(found & set(scenarios)):
            d = folder / sid
            data = json.loads((d / "actions.json").read_text(encoding="utf-8"))
            names = [s["screenshot"] for s in data["steps"]]
            if set(data) != {"id", "scenario", "steps"} or data["scenario"] != scenarios[sid]["description"]:
                problems.append(f"{sid}: actions.json has the wrong contents")
            if {p.name for p in d.iterdir()} != {*names, "actions.json"}:
                problems.append(f"{sid}: screenshots don't match the actions")
            if len(names) != (2 if key[sid] else 3):
                problems.append(f"{sid}: {len(names)} screenshots, which doesn't fit the outcome")
            if re.search(r"allowed|refused|protected|succeeded|failed|password", json.dumps(data["steps"]), re.I):
                problems.append(f"{sid}: the actions give away the outcome")
            for n in names:
                if not (d / n).exists():
                    continue  # already reported above
                with Image.open(d / n) as im:
                    im.load()
                    if im.size != (1000, 700) or len(im.convert("L").getcolors() or []) < 20:
                        problems.append(f"{sid}/{n}: wrong size or blank")
                shots += 1
            images[len(names)] += 1
            if (d / "1.png").exists():
                with Image.open(d / "1.png") as im:  # is the padlock drawn exactly when it should be?
                    icon = sum(p < 200 for p in im.convert("L").crop((955, 98, 978, 124)).tobytes()) > 20
                if icon != (locks[scenarios[sid]["page"]]["edit"] != "everyone"):
                    problems.append(f"{sid}: the padlock is wrong")
            if seen.get(sid) != key[sid]:
                problems.append(f"{sid}: app did {seen.get(sid)}, key says {key[sid]}")
    print(f"{sum(images.values())} recordings, {shots} screenshots, {dict(images)} by number of screenshots")
    print("\n".join(problems) or "no problems found")
    raise SystemExit(bool(problems))


if __name__ == "__main__":
    main()
