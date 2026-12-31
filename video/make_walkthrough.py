"""Render the demonstration video: the Odoo run step by step, then every test so far. Free: no model calls.

Usage: python video/make_walkthrough.py --time words.json original.mp3 1.12   first, once per voiceover
       python video/make_walkthrough.py [--stills 1,2.5,4 DIR]
Every number, rule, request and line of code on screen is read from the repo's saved files.
Needs ffmpeg on the PATH. Writes video/heist-walkthrough.mp4.
HEIST_CUT=fast builds the short animated cut instead: video/fast.html, voice-fast.*, heist-fast.mp4.
The replay of a real run is built by make_trace.py (video/trace.html, voice-trace.*, heist-trace.mp4).
HEIST_CUT=study builds the eval study in 3D (three.js, fetched once into video/vendor/): video/study.html, voice-study.*, heist-study.mp4.
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "video"))
import make  # noqa: E402

CUT = os.environ.get("HEIST_CUT", "walkthrough")
VOICE_FILE = ROOT / f"video/voice-{CUT}.mp3"
FPS, WORKERS, BASE = 30, int(os.environ.get("HEIST_WORKERS", 6)), "http://heist.test/"
# Every worker draws with the same graphics backend, so frames match. HEIST_GL=gpu uses the graphics card instead of software.
GL = ["--ignore-gpu-blocklist"] + (["--enable-gpu", "--use-angle=d3d11"] if os.environ.get("HEIST_GL") == "gpu" else ["--enable-unsafe-swiftshader", "--use-angle=swiftshader"])
# First words of each scene, then the words at which things appear.
SCENES = [
    ("I left", "I left", "one setting", "empty", "It was approved"),
    ("Heist watches", "Heist watches", "works out", "and chooses", "I scored", "Choosing its", "With random"),
    ("A Playwright", "A Playwright", "plays", "and saves", "Twenty-one", "are kept", "to test"),
    ("Claude Opus", "and returns", "rules", "as JSON", "For the", "it reports", "zero"),
    ("Then it", "Then it", "It estimates", "how much", "and picks"),
    ("Approved", "Approved", "by the new", "Its confidence", "and it flags"),
    ("Now the catch", "It scored", "before asking", "So this run", "not that"),
    ("For evidence", "Both versions", "One gets", "The other", "Plain code"),
    ("The pass mark", "Round one", "The part", "On fresh", "ahead in all"),
    ("On WordPress", "Ten runs", "eighty-one", "But it", "About one"),
    ("Where could", "Where could", "Finding gaps", "is the use", "Mapping", "and checking"),
    ("Every run", "All the", "forty-three"),
    ("That's Heist", "an agent", "three apps", "tests with", "and the failure", "Next", "Full results"),
]
POSTER = 5  # the screen whose last moment is the page's still
if CUT == "study":
    POSTER = 5
    SCENES = [
        ("Can an AI", "Can an AI", "what it needs", "I ran"),
        ("The task", "The agent watches", "writes down", "Who can approve", "Who can edit"),
        ("Two agents", "Two agents", "Same model", "Same three", "Then five", "at random", "chooses its own"),
        ("Then an exam", "Then an exam", "Situations", "Plain code", "pass mark"),
        ("Study one", "Study one", "The choosing agent", "The random one", "It failed", "Why", "choosing blind"),
        ("Study two", "Study two", "I rebuilt", "fresh rules", "Ninety-eight", "eighty-three", "in all five", "Show me"),
        ("Study three", "Study three", "Ten runs", "Eighty-one", "seventy-one"),
        ("Across all", "Across all", "won sixteen", "tied two", "lost two"),
        ("One more test", "One more test", "A new hire", "fifty percent", "It asked", "Ninety-three"),
        ("An agent that", "An agent that", "from a few", "It's called", "I built"),
    ]
if CUT == "trace":  # its screens are listed in make_trace.py
    POSTER = 4
if CUT == "fast":
    POSTER = 4
    SCENES = [
        ("A new hire", "A new hire", "approved", "I hid", "my AI agent", "It did", "It's called"),
        ("Step one", "A script", "plays every", "and records"),
        ("Step two", "Claude watches", "and writes", "About the new", "it's unsure"),
        ("Step three", "It chooses", "It asks"),
        ("Approved", "Approved", "By the new", "Its confidence", "and it flags"),
        ("But does", "But does", "I tested", "Two versions", "One watches", "Heist chooses"),
        ("Version one", "Version one", "failed", "It was no", "It was choosing"),
        ("So I rebuilt", "So I rebuilt", "Fresh rules", "Heist got", "Random recordings", "On WordPress", "by ten"),
        ("Where could", "Where could", "Finding gaps", "Mapping", "Checking"),
        ("Python", "Python", "Three real", "scored runs", "That's Heist", "I built"),
    ]
# Recordings Heist was allowed to watch. Never the exam ones.
SHOTS = {"odoo-sara-1": "recordings/odoo/E029/1.png", "odoo-sara-2": "recordings/odoo/E029/2.png", "odoo-approve": "recordings/odoo/E018/2.png", "odoo-refused": "recordings/odoo/E040/1.png",
         "odoo-new-1": "recordings/odoo/E017/1.png", "odoo-new-2": "recordings/odoo/E017/2.png", "wiki-boss": "recordings/round-2/R098/2.png", "wp": "recordings/wordpress/W019/2.png"}


def read(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def load_voice():
    make.VOICE = json.loads(VOICE_FILE.with_suffix(".json").read_text(encoding="utf-8"))
    make.SPOKEN = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VOICE_FILE)], capture_output=True, text=True, check=True).stdout)


def plain(text):
    return re.sub(r"[^a-z0-9' -]", "", text.lower()).split()


def time_voice(words_file, original, speed):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", original, "-af", f"atempo={speed}", "-b:a", "192k", str(VOICE_FILE)], check=True)
    words = [w for w in json.loads(Path(words_file).read_text(encoding="utf-8"))["words"] if w.get("type", "word") == "word" and not w["text"].startswith("[")]
    for w in words:
        w["start"] /= speed
    said, here, scenes = [(plain(w["text"]) or [""])[0] for w in words], 0, []

    def find(phrase, start):
        want = plain(phrase)
        return next(i for i in range(start, len(said)) if said[i:i + len(want)] == want)

    for first, *moments in SCENES:
        here = at = find(first, here)
        c = []
        for m in moments:
            at = find(m, at)
            c.append(round(words[at]["start"], 2))
            at += 1
        scenes.append({"start": round(words[here]["start"], 2), "c": c})
        here = at
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(VOICE_FILE), "-af", "silencedetect=noise=-38dB:d=0.15", "-f", "null", "-"], capture_output=True, text=True).stderr
    quiet = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: ([\d.]+)", log), re.findall(r"silence_end: ([\d.]+)", log))]
    pauses = []
    for s in scenes[1:]:
        a, b = min(quiet, key=lambda q: abs(q[1] - s["start"]))
        assert abs(b - s["start"]) < 0.5, f"no silence near {s['start']}"
        s["start"] = round(b, 2)
        pauses.append([round((a + b) / 2, 2), 0.35 if CUT == "walkthrough" else 0.2])
    # subtitles: one sentence at a time, long ones split into even parts, at a comma where there is one nearby
    lines, sentence = [], []
    size = lambda ws: len(" ".join(x["text"] for x in ws))  # noqa: E731
    for w in words:
        sentence.append(w)
        if not re.search(r"[.?!]$", w["text"]):
            continue
        while sentence:
            parts = -(-size(sentence) // 72)
            goal = size(sentence) / parts
            cut = len(sentence) if parts == 1 else min(range(1, len(sentence)), key=lambda n: abs(size(sentence[:n]) - goal) - 14 * bool(re.search(r"[,:]$", sentence[n - 1]["text"])))
            lines.append([round(sentence[0]["start"], 2), " ".join(x["text"] for x in sentence[:cut])])
            sentence = sentence[cut:]
    about = "Voice: Mia Moore, ElevenLabs. Written by make_walkthrough.py --time. Times in seconds inside voice-walkthrough.mp3."
    if CUT == "study":  # let the two pay-offs land: the administrator, and 93%
        pauses[5][1], pauses[-1][1] = 0.45, 0.9
    VOICE_FILE.with_suffix(".json").write_text(json.dumps({"about": about, "lead": 0.4, "tail": 3.5 if CUT == "walkthrough" else 2.4, "gain": 9, "music": -70 if CUT == "walkthrough" else -25, "skip": [], "pauses": pauses, "scenes": scenes, "lines": lines}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(scenes), "scenes", [s["start"] for s in scenes], len(lines), "subtitles")


def poster_time():
    """A still for the page: the end of the screen where the new recording is shown."""
    load_voice()
    return round(make.timeline()["scenes"][POSTER + 1]["start"] - 0.4, 2)


def data():
    d, pool = read("runs/odoo/demo.json"), {s["id"]: s["description"] for s in read("data/odoo/pool.json")}
    assert set(d["start"]) == {"E029", "E018", "E040"} and d["asked"][2]["recording"] == "E017"
    steps, third = [d["first"], *d["asked"]], d["asked"][2]
    nina = [next(r for r in reversed(s["map"]["rules"]) if "submit" in r["actions"] and "Nina (New hire)" in r["claimants"]) for s in steps]
    calls = [json.loads(line) for line in (ROOT / "runs/odoo/calls.jsonl").read_text(encoding="utf-8").splitlines()]
    calls = [{"call": c["call"], "in": sum(v for k, v in c["tokens"].items() if k != "output"), "out": c["tokens"]["output"], "seconds": c["seconds"], "cost": c["cost"]} for c in calls]

    def runs(pattern):
        out = []
        for p in sorted(ROOT.glob(pattern)):
            r = json.loads(p.read_text(encoding="utf-8"))
            out.append([r["random"][4]["score"]["percent"], r["asked"][4]["score"]["percent"], r["counted"]])
        return out

    def curve(pattern):
        """Average score before asking, then after each of the first 5 extra recordings."""
        rs = [r for r in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(ROOT.glob(pattern))) if r["counted"]]
        mean = lambda xs: round(sum(xs) / len(xs), 1)  # noqa: E731
        return {arm: [mean([r["first"]["score"]["percent"] for r in rs])] + [mean([r[arm][i]["score"]["percent"] for r in rs]) for i in range(5)] for arm in ("random", "asked")}

    def study():
        """Figures for the eval-study cut, counted from the saved runs."""
        get = lambda pattern: [r for r in (json.loads(p.read_text(encoding="utf-8")) for p in sorted(ROOT.glob(pattern))) if r["counted"]]  # noqa: E731
        two, every = get("runs/round-2/seed-*.json"), get("runs/seed-*.json") + get("runs/round-2/seed-*.json") + get("runs/wordpress/seed-*.json")
        pairs = [(r["random"][4]["score"]["percent"], r["asked"][4]["score"]["percent"]) for r in every]
        names = {x["id"]: x["description"] for x in read("data/round-2/pool.json")}
        admin = sum("an administrator" in names[r["asked"][0]["recording"]] for r in two)
        tally = [sum(a > b for b, a in pairs), sum(a == b for b, a in pairs), sum(a < b for b, a in pairs)]
        assert tally == [16, 2, 2] and admin == 5 and len(pairs) == 20, (tally, admin)
        return {"tally": tally, "admin": [admin, len(two)], "exam": [two[0]["random"][4]["score"]["right"], two[0]["asked"][4]["score"]["right"], two[0]["asked"][4]["score"]["out_of"]],
                "wp_exam": len(read("sealed/wordpress/exam.json")), "why": two[0]["asked"][0]["ask"]["why"]}

    first, two, wp, wp0 = runs("runs/seed-*.json"), runs("runs/round-2/seed-*.json"), runs("runs/wordpress/seed-*.json"), runs("runs/wordpress-practice/seed-*.json")
    practice, one = [r for r in first if not r[2]], [r for r in first if r[2]]
    tries = [[[one[n - 1][0], read(f"runs/round-2/tryout-{v}-{n}.json")[4]["score"]["percent"], False] for n in ns] for v, ns in (("v2", range(1, 6)), ("v3", range(2, 6)))]
    assert [len(x) for x in (practice, one, two, wp0, wp, *tries)] == [1, 5, 5, 1, 10, 5, 4]
    spent = sum(json.loads(line)["cost"] for p in ROOT.glob("runs/**/calls.jsonl") for line in p.read_text(encoding="utf-8").splitlines())

    def lines(path, starts):
        source = (ROOT / path).read_text(encoding="utf-8").splitlines()
        return "\n".join(next(x for x in source if x.strip().startswith(s)).strip() for s in starts)

    return {
        "pool": len(pool), "exam": len(read("sealed/odoo/exam.json")), "wiki": [len(read("data/round-2/pool.json")), len(read("sealed/round-2/exam.json"))],
        "rule": {k: v for k, v in nina[0].items() if v not in (None, [])}, "sure": [r["confidence"] for r in nina], "right": [s["score"]["right"] for s in steps],
        "options": [{"what": pool[o["recording"]], "settles": o["settles"]} for o in third["ask"]["options"]], "unknown": third["ask"]["biggest_unknown"], "flagged": third["map"]["worth_checking"][0],
        "asked": [pool[a["recording"]] for a in d["asked"]], "calls": calls, "model": d["model"], "effort": d["effort"], "log": read("recordings/odoo/E029/actions.json")["steps"],
        "record": lines("scripts/record_odoo.py", ['page.fill("input[name=login]"', "total.fill(", 'press("Submit")', "page.screenshot(", "steps.append("]),
        "score": lines("scripts/score.py", ["guesses = {}", "right = len(exam)"]),
        "film": [s["id"] for s in read("data/odoo/pool.json")][::2][:12], "curves": {"one": curve("runs/seed-*.json"), "two": curve("runs/round-2/seed-*.json")},
        "study": study(),
        "one": one, "two": two, "wp": wp, "practice": practice, "tries": tries, "wp0": wp0, "spent": spent,
    }


def serve(route):
    name = route.request.url.removeprefix(BASE)
    if name.startswith("thumb/"):  # a small copy of a recording the agent was allowed to watch
        rid = name[6:]
        assert rid in {s["id"] for s in read("data/odoo/pool.json")}, rid
        im = Image.open(ROOT / f"recordings/odoo/{rid}" / read(f"recordings/odoo/{rid}/actions.json")["steps"][-1]["screenshot"]).convert("RGB"); out = io.BytesIO()
        im.resize((500, round(im.height * 500 / im.width)), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name.startswith("vendor/"):  # three.js, MIT licence, fetched once and not committed
        f = ROOT / "video" / name
        if not f.exists():
            f.parent.mkdir(exist_ok=True)
            urllib.request.urlretrieve("https://cdn.jsdelivr.net/npm/three@0.170.0/" + {"three.module.js": "build/three.module.js", "RoundedBoxGeometry.js": "examples/jsm/geometries/RoundedBoxGeometry.js", "RoomEnvironment.js": "examples/jsm/environments/RoomEnvironment.js"}[f.name], f)
        return route.fulfill(path=f, content_type="text/javascript")
    if name.startswith("shot/"):
        im = Image.open(ROOT / SHOTS[name[5:]]).convert("RGB"); out = io.BytesIO()
        im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name == "voice.json":
        return route.fulfill(json={**make.timeline(), "lines": [[make.when(t), text] for t, text in make.VOICE["lines"]]})
    if name == "data.json":
        return route.fulfill(json=data())
    return route.fulfill(path=ROOT / f"video/{CUT}.html") if name == f"{CUT}.html" else route.fulfill(status=404)


def shoot(job):
    load_voice()
    folder, times = job
    with sync_playwright() as p:
        b = p.chromium.launch(args=GL); g = b.new_page(viewport={"width": 960, "height": 540}, device_scale_factor=2)
        errors = []; g.on("pageerror", lambda e: errors.append(str(e))); g.route(BASE + "**", serve); g.goto(BASE + f"{CUT}.html")
        length = g.evaluate("ready"); assert g.evaluate("document.fonts.check('700 20px Archivo') && document.fonts.check(\"500 15px 'JetBrains Mono'\")"), "font missing"
        for n, t in times or []:
            g.evaluate("async t => { render(t); await Promise.all([...document.images].filter((i) => i.src).map((i) => i.decode())); }", t)
            g.screenshot(path=f"{folder}/{n:05}.jpg", type="jpeg", quality=95)
        b.close(); assert not errors, errors
    return length


if __name__ == "__main__":
    if "--time" in sys.argv:
        time_voice(sys.argv[2], sys.argv[3], float(sys.argv[4])); sys.exit()
    if "--stills" in sys.argv:
        out = sys.argv[-1]; Path(out).mkdir(parents=True, exist_ok=True)
        print("length", shoot((out, [(i, float(t)) for i, t in enumerate(sys.argv[sys.argv.index("--stills") + 1].split(","))]))); sys.exit()
    length = shoot(("", None)); total = round(length * FPS); load_voice()
    with tempfile.TemporaryDirectory() as tmp:
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(shoot, [(tmp, [(n, n / FPS) for n in range(k, total, WORKERS)]) for k in range(WORKERS)]))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", str(VOICE_FILE), "-i", str(ROOT / "video/music.mp3"),
                        "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];" + make.sound_filter(length), "-map", "[v]", "-map", "[a]", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-t", str(length), "-movflags", "+faststart", str(ROOT / f"video/heist-{CUT}.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
