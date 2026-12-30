"""SEALED. Check every WordPress recording: complete, readable, in the right folder, no answers
inside, and what the app did matches the answer key.

Usage: HEIST_ROUND=3 python sealed/check_wordpress.py
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, SEALED_DIR, WORDPRESS  # noqa: E402
from rule_map import facts  # noqa: E402


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def link_in(im, row, first, last):
    """Is there a link in this part of a row of the full list? Rows are the same height. Plain text has faint colour fringes, so match the link blue itself."""
    top = 219 + row * 74.6
    box = im.convert("RGB").crop((224, int(top) + first, 400, int(top) + last))
    return sum(abs(r - 56) + abs(g - 88) + abs(b - 233) < 60 for r, g, b in zip(*[iter(box.tobytes())] * 3)) > 20


def main():
    assert WORDPRESS, "set HEIST_ROUND to 3 or 30"
    problems, shots, images, sizes = [], 0, Counter(), Counter()
    truth, key, seen = (read(SEALED_DIR / f"{n}.json") for n in ("truth", "answer_key", "observed"))
    team_of = {name: t for t, name in truth["people"].items()}
    extra = sorted(p.name for p in (ROOT / "recordings").iterdir() if p.name not in ("pool", "round-2", "wordpress", "wordpress-practice"))
    if extra:
        problems.append(f"recordings/ is what the learner reads, but it also holds {extra}")
    pool_words = {s["description"] for s in read(POOL_FILE)}
    if len(read(POOL_FILE)) != 48 or len(read(SEALED_DIR / "exam.json")) != 32 or pool_words & {s["description"] for s in read(SEALED_DIR / "exam.json")}:
        problems.append("the pool and the exam overlap or have the wrong size")
    for listing, folder in ((POOL_FILE, POOL_RECORDINGS), (SEALED_DIR / "exam.json", EXAM_RECORDINGS)):
        scenarios = {s["id"]: s for s in read(listing)}
        found = {p.name for p in folder.iterdir()}
        if found != set(scenarios):
            problems.append(f"{folder}: missing or extra {sorted(found ^ set(scenarios))}")
        for sid in sorted(found & set(scenarios)):
            d, s = folder / sid, scenarios[sid]
            data, can = read(d / "actions.json"), truth["teams"][team_of[s["account"]]]
            names = [x["screenshot"] for x in data["steps"]]
            if set(data) != {"id", "scenario", "steps"} or data["scenario"] != s["description"]:
                problems.append(f"{sid}: actions.json has the wrong contents")
            if {p.name for p in d.iterdir()} != {*names, "actions.json"}:
                problems.append(f"{sid}: screenshots don't match the actions")
            want = 3 if key[sid] != "refused" else 1 if s["action"] == "trash" and not can["edit_posts"] else 2
            if len(names) != want:
                problems.append(f"{sid}: {len(names)} screenshots, expected {want}")
            if re.search(r"allowed|refus|review|succe|fail|sorry|permission|password", json.dumps(data["steps"]), re.I):
                problems.append(f"{sid}: the actions give away the outcome")
            f, p = facts(s), next(p for p in truth["posts"] if p["title"] == s["post"])
            if (f["team"], f["whose"] == "their own", f["status"]) != (team_of[s["account"]], p["team"] == f["team"], p["status"]):
                problems.append(f"{sid}: the sentence doesn't match the post")
            for n in names:
                with Image.open(d / n) as im:
                    im.load()
                    sizes[im.size] += 1
                    plain = len(im.convert("L").getcolors() or [])
                    if im.width != 1000 or im.height < 700 or plain < 10:
                        problems.append(f"{sid}/{n}: wrong size or blank")
                    if n == "1.png" and can["edit_posts"]:  # does the list show exactly the posts this team may open?
                        for row, post in enumerate(truth["posts"]):
                            mine, live = post["team"] == team_of[s["account"]], post["status"] == "published"
                            may = (mine or can["edit_others_posts"]) and (not live or can["edit_published_posts"])
                            if link_in(im, row, 28, 60):
                                problems.append(f"{sid}: the list shows the links under {post['title']}, as if pointed at")
                            if link_in(im, row, 2, 26) != may:
                                problems.append(f"{sid}: {post['title']} looks wrong in the list")
                shots += 1
            images[len(names)] += 1
            if seen.get(sid) != key[sid]:
                problems.append(f"{sid}: app did {seen.get(sid)}, key says {key[sid]}")
    print(f"{sum(images.values())} recordings, {shots} screenshots, {dict(images)} by number of screenshots, sizes {dict(sizes)}")
    print("\n".join(problems[:25]) or "no problems found")
    raise SystemExit(bool(problems))


if __name__ == "__main__":
    main()
