"""Pack the replay site into dist/: the page, the saved runs, and their screenshots.

The exam stays sealed: its scenarios and what the app did in them never go in, only how many
each side got right. The game needs to know what the app did in the pool's scenarios. The pool's
screenshots already show that.

Usage: python scripts/build_site.py                 real runs only, ready to deploy
       python scripts/build_site.py --preview DIR   runs from a dry run, for looking at the
                                                    page here. Goes to dist-preview/, marked as test data.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import agent
from PIL import Image, ImageChops

from rounds import POOL_FILE, POOL_RECORDINGS, ROOT, ROUND, RUNS, SEALED_DIR
from rule_map import ACTIONS, PAGES, applies, facts
from run import EXTRA, JUDGE_AT, report

sys.path.insert(0, str(ROOT / "video"))
os.environ.setdefault("HEIST_CUT", "trace")  # the video on the page: a real run, replayed
from make_walkthrough import SHOTS as WALK_SHOTS, data as walkthrough, poster_time  # noqa: E402  the same numbers as in the video

VIDEO = ROOT / f"video/heist-{os.environ['HEIST_CUT']}.mp4"

def round_1():
    """Round 1's result, worked out by its own settings."""
    out = subprocess.run([sys.executable, ROOT / "scripts" / "run.py", "report"], capture_output=True, text=True,
                         check=True, env={**os.environ, "HEIST_ROUND": "1"}).stdout
    return json.loads(out)


def people(pool):
    """The 10 kinds of person, read from the pool's sentences."""
    leads = dict.fromkeys(s["description"].split(" tries to ")[0] for s in pool)
    rows = []
    for lead in leads:
        f = facts({"description": f"{lead} tries to edit the page Volcano."})
        name = "Not logged in" if f["days"] is None else lead.split(",")[0]
        # What matters about this person: their role, or for ordinary people how new and busy they are.
        age = f"{f['days']} days old" if f["days"] else "new today"
        detail = "" if f["days"] is None else f"{age}, {f['edits']} edits" if f["person"] == "ordinary user" else f["person"]
        rows.append({"lead": lead, "name": name, "detail": detail})
    return rows


def door(rule_map, sentence):
    """What the map predicts here, and how sure it is: [reasons or None, confidence]."""
    f = facts({"description": sentence})
    hits = [r for r in rule_map["rules"] if applies(r, f)]
    if not hits:
        return [None, 0]
    refusals = [r for r in hits if r["outcome"] != ["allowed"]]
    if refusals:
        return [sorted({x for r in refusals for x in r["outcome"]}), round(min(r["confidence"] for r in refusals), 2)]
    return [[], round(max(r["confidence"] for r in hits), 2)]


def lock_notice(path):
    """Where a screenshot shows the app's pale yellow notice naming a page's locks: [left, top,
    width, height] in percent, or None. Looks for whole rows of that yellow, so text can't fool it."""
    image = Image.open(path).convert("RGB")
    w, h = image.size
    r, g, b = ImageChops.difference(image, Image.new("RGB", (w, h), (253, 242, 213))).split()
    yellow = ImageChops.lighter(ImageChops.lighter(r, g), b).point(lambda v: 255 if v < 4 else 0)
    rows = [y for y, v in enumerate(yellow.resize((1, h), Image.BOX).tobytes()) if v > 100]
    if len(rows) < 20:
        return None
    top, end = rows[0], rows[-1] + 1
    cols = [x for x, v in enumerate(yellow.crop((0, top, w, end)).resize((w, 1), Image.BOX).tobytes()) if v > 100]
    return [round(v, 2) for v in (100 * cols[0] / w, 100 * top / h, 100 * (cols[-1] + 1 - cols[0]) / w, 100 * (end - top) / h)]


def step(raw, rows):
    m = raw["map"]
    usable = not raw["score"]["format_problems"]
    out = {"right": raw["score"]["right"], "percent": raw["score"]["percent"],
           "thinking": raw["learner"].get("thinking", ""),
           "rules": [{"words": r["in_words"], "sure": r["confidence"]} for r in m["rules"]] if usable else [],
           "unseen": m["not_seen_yet"] if usable else [],
           "doors": [[door(m, f"{p['lead']} tries to {a} the page {page}.") if usable else [None, 0]
                      for page in PAGES for a in ACTIONS] for p in rows]}
    if "recording" in raw:
        out["recording"] = raw["recording"]
    if "ask" in raw:
        out["ask"] = {k: raw["ask"][k] for k in ("biggest_unknown", "why")}
        out["ask"]["thinking"] = raw["asker"].get("thinking", "")
    return out


def main():
    preview = Path(sys.argv[2]).resolve() if sys.argv[1:2] == ["--preview"] else None
    runs = preview or RUNS
    out = ROOT / ("dist-preview" if preview else "dist")  # test data never lands in dist/
    pool = json.loads(POOL_FILE.read_text(encoding="utf-8"))
    rows, by_id = people(pool), {s["id"]: s for s in pool}
    assert len(rows) == 10
    observed = json.loads((SEALED_DIR / "observed.json").read_text(encoding="utf-8"))
    exam = {s["id"] for s in json.loads((SEALED_DIR / "exam.json").read_text(encoding="utf-8"))}
    if exam & set(by_id):
        raise SystemExit("the pool holds exam scenarios. Not packing them.")
    seeds = []
    for path in sorted(runs.glob("seed-*.json")):
        d = json.loads(path.read_text(encoding="utf-8"))
        if min(len(d["random"]), len(d["asked"])) < EXTRA:
            print(f"left out {path.name}: not finished")
            continue
        if d["note"] and not preview:
            raise SystemExit(f"{path.name} is test data ({d['note']}). Not packing it.")
        seeds.append({"seed": d["seed"], "counted": d["counted"], "start": d["start"], "first": step(d["first"], rows),
                      "random": [{k: v for k, v in step(s, rows).items()
                                  if k in ("recording", "right", "percent") or (k == "doors" and n == JUDGE_AT)}
                                 for n, s in enumerate(d["random"], 1)],
                      "asked": [step(s, rows) for s in d["asked"]]})
    if not seeds:
        raise SystemExit("no finished runs to show yet")

    # Rebuild from scratch, so nothing old is left behind to be deployed.
    if out.exists():
        shutil.rmtree(out)
    (out / "shots").mkdir(parents=True)
    recordings = {}
    for rid in sorted(by_id):
        folder = POOL_RECORDINGS / rid
        rec = json.loads((folder / "actions.json").read_text(encoding="utf-8"))
        shots = []
        for s in rec["steps"]:
            name = f"{rid}-{s['screenshot']}"
            shutil.copyfile(folder / s["screenshot"], out / "shots" / name)
            # The same yellow warns people who aren't logged in, which isn't about locks.
            mark = None if "not logged in" in by_id[rid]["description"] else lock_notice(folder / s["screenshot"])
            shots.append({"did": s["did"], "src": f"shots/{name}"} | ({"mark": mark} if mark else {}))
        s = by_id[rid]
        recordings[rid] = {"sentence": s["description"], "row": next(i for i, p in enumerate(rows) if s["description"].startswith(p["lead"] + " tries")),
                           "col": PAGES.index(s["page"]) * 2 + ACTIONS.index(s["action"]), "result": observed[rid], "shots": shots}
    data = {"test_data": bool(preview), "model": agent.MODEL, "people": [{"name": p["name"], "detail": p["detail"]} for p in rows],
            "pages": PAGES, "actions": ACTIONS, "recordings": recordings, "seeds": seeds, "result": report(runs),
            "round": ROUND, "round_1": round_1(), "walkthrough": walkthrough(),
            "video_seconds": round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VIDEO)], capture_output=True, text=True, check=True).stdout))}
    for name in ("odoo-sara-2", "odoo-new-2"):
        shutil.copyfile(ROOT / WALK_SHOTS[name], out / "shots" / f"{name}.png")
    shutil.copyfile(VIDEO, out / "heist.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(poster_time()), "-i", str(VIDEO), "-frames:v", "1", "-q:v", "3", str(out / "poster.jpg")], check=True)
    (out / "data.json").write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    for name in ("index.html", "server.js", "package.json"):
        shutil.copyfile(ROOT / "site" / name, out / name)
    size = sum(p.stat().st_size for p in out.rglob("*") if p.is_file()) / 1e6
    print(f"{out.name}/: {len(seeds)} runs, {len(recordings)} recordings, {size:.1f} MB" + ("  (TEST DATA)" if preview else ""))


if __name__ == "__main__":
    main()
