"""Render the replay video: one real run of the agent, step by step, then the results. Free: no model calls.

What is on screen is read from the saved run (runs/round-2/seed-11.json): the recordings the agent was
shown, the notes and rules it wrote, the options it compared, what it picked and why, and both agents'
scores. Only pool recordings are shown, never exam ones. People are titled by their job.

Usage: python video/make_trace.py --draft                          rough timings and no sound, for a first look
       python video/make_trace.py --time words.json voice.mp3 1.18  once per voiceover
       python video/make_trace.py --stills 3,10.5 DIR | --clip 30 45 out.mp4 | (nothing: the whole video)
HEIST_WORKERS sets how many browsers draw frames at once (default 6).
"""
import io
import json
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageChops

os.environ["HEIST_CUT"] = "trace"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import make  # noqa: E402
import make_walkthrough as mw  # noqa: E402

ROOT, FPS, WORKERS = mw.ROOT, mw.FPS, mw.WORKERS
RUN, ROUND = "runs/round-2/seed-11.json", "round-2"
# First words of each screen, then the words at which things appear.
mw.SCENES = [
    ("Every app", "Every app", "Who can approve", "Who can edit", "Heist is"),
    ("This is a real", "This is a real", "It gets three", "Screenshots"),
    ("Claude reads", "Claude reads", "writes a rulebook", "Six rules", "And a list"),
    ("Behind its back", "Behind its back", "forty-eight", "Twenty-five"),
    ("Now it chooses", "Now it chooses", "Its biggest", "It compares", "and picks", "An administrator", "It predicts"),
    ("And there", "And there", "It rewrites", "Twenty-nine"),
    ("Three more", "Three more", "Thirty-one", "Thirty-five", "Forty-two"),
    ("It saved", "It saved", "how new", "Forty-eight out"),
    ("The same model", "The same model", "forty-one"),
    ("One run", "One run", "So I ran", "Choosing won", "And the first"),
    ("On expense", "On expense", "it asked", "and found"),
    ("So who", "So who", "Finance teams", "Tech teams", "And security", "It's called", "I built"),
]
# Rough timings for a first look, before the voice exists: (seconds, when things appear, subtitle lines)
DRAFT = [
    (8, [.1, 2.6, 4, 5.6], ["Every app has rules nobody wrote down.", "Who can approve this.", "Who can edit that.", "Heist is an AI agent that works them out, by watching."]),
    (7, [.1, 2.2, 4.8], ["This is a real run, replayed.", "It gets three recordings of people using an app.", "Screenshots, and a log of every click."]),
    (9, [.2, 2.6, 4.4, 6.6], ["Claude reads them,", "and writes a rulebook.", "Six rules, each with a confidence.", "And a list of what it hasn't seen."]),
    (6, [.2, 2.6, 4.6], ["Behind its back, plain code tests the rulebook", "on forty-eight situations it has never seen.", "Twenty-five right."]),
    (13, [.2, 2.2, 5, 6.8, 8, 10.2], ["Now it chooses what to watch next.", "Its biggest gap: four pages nobody has opened.", "It compares its options,", "and picks one.", "An administrator, moving a page.", "It predicts a notice there will say who's allowed."]),
    (7, [.3, 3.2, 5.2], ["And there it is.", "It rewrites its rulebook.", "Twenty-nine."]),
    (8, [.3, 3, 4.6, 6.2], ["Three more picks, one page each.", "Thirty-one.", "Thirty-five.", "Forty-two."]),
    (9, [.3, 3.4, 6.6], ["It saved its last pick for the one thing still open:", "how new an account can be.", "Forty-eight out of forty-eight."]),
    (5, [.3, 3.2], ["The same model, with random recordings:", "forty-one."]),
    (11, [.2, 1.8, 4.2, 7.4], ["One run proves nothing.", "So I ran twenty, on two apps.", "Choosing won sixteen, tied two, lost two.", "And the first version failed: it chose without seeing the screenshots."]),
    (6, [.2, 1.8, 3.4], ["On expense software,", "it asked to watch the new hire,", "and found she could approve her own claims."]),
    (13, [.2, 1.6, 4, 7.4, 10, 11.4], ["So who is it for?", "Finance teams, checking who can approve what.", "Tech teams, writing down what an old system really does.", "And security teams, before they give an AI agent an account.", "It's called Heist.", "I built it."]),
]


def lock_notice(path):
    """Where a screenshot shows the app's pale yellow notice naming a page's locks: [left, top, width,
    height] in percent, or None. The same test as in scripts/build_site.py."""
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


def trace():
    """The saved run, ready to replay."""
    run, pool = mw.read(RUN), {s["id"]: s["description"] for s in mw.read(f"data/{ROUND}/pool.json")}
    form = re.compile(r"^(?:(\w+), an? ([\w ]+?) whose account was made (\d+ days ago|today) and has (\d+) edits,|Someone who is not logged in) tries to (edit|move) the page (\w+)\.$")
    people = {}

    def card(rid):
        assert rid in pool, f"{rid} is not a recording the agent was allowed to watch"
        name, role, days, edits, verb, page = form.match(pool[rid]).groups()
        days = {"today": "0"}.get(days, (days or "").split(" ")[0])
        if name:
            people[name] = role
        short = {"ordinary user": f"User, {days} days, {edits} edits", None: "Not logged in"}.get(role, (role or "").capitalize())
        long = {"ordinary user": f"A user ({days} days old, {edits} edits)", None: "Someone not logged in", "administrator": "The administrator", "trusted editor": "A trusted editor", "blocked user": "A blocked user"}[role]
        return {"id": rid, "short": f"{short}: {verb} {page}", "long": f"{long} tries to {verb} {page}", "page": page}

    def film(rid):
        steps = mw.read(f"recordings/{ROUND}/{rid}/actions.json")["steps"]
        shots = [{"did": s["did"], "notice": lock_notice(ROOT / f"recordings/{ROUND}/{rid}" / s["screenshot"]), "file": s["screenshot"]} for s in steps]
        for s in shots:  # the ones we zoom into are served at twice the size
            s["src"] = f"{'rec2' if s['notice'] else 'rec'}/{rid}/{s.pop('file')}"
        return {**card(rid), "shots": shots}

    def call(c):
        return {"seconds": c["seconds"], "cost": c["cost"], "in": sum(v for k, v in c["tokens"].items() if k != "output"), "out": c["tokens"]["output"]}

    [card(rid) for rid in pool]  # everyone's job, for the names in the agent's own words
    loops, before = [], run["first"]["map"]
    for ask, dealt in zip(run["asked"], run["random"]):
        a, rec = ask["ask"], film(ask["recording"])
        assert a["pick"] == ask["recording"]
        options = sorted(a["options"], key=lambda o: (o["recording"] != a["pick"], -o["settles"]))
        about, topic = sorted((r for r in ask["map"]["rules"] if rec["page"] in r["pages"]), key=lambda r: -r["confidence"]), rec["page"]
        if any(rec["page"] in r["pages"] for r in before["rules"]):  # a page it already knew: this pick was about account limits
            about, topic = [r for r in ask["map"]["rules"] if "too new" in r["in_words"] or "few edits" in r["in_words"]], "new accounts"
        assert about, rec["id"]
        loops.append({
            "unknown": a["biggest_unknown"], "why": a["why"], "predict": next(o["would_show"] for o in a["options"] if o["recording"] == a["pick"]),
            "options": [{"what": card(o["recording"])["short"], "settles": o["settles"]} for o in options[:5]], "more": max(0, len(options) - 5),
            "rec": rec, "rules": [len(before["rules"]), len(ask["map"]["rules"])], "topic": topic, "about": [{"words": r["in_words"], "sure": r["confidence"]} for r in about[:3]],
            "right": ask["score"]["right"], "asker": call(ask["asker"]), "learner": call(ask["learner"]),
            "dealt": card(dealt["recording"])["short"], "other": dealt["score"]["right"],
        })
        before = ask["map"]
    first = run["first"]
    return {
        "model": "Claude Opus 5.6", "out_of": first["score"]["out_of"], "people": people, "start": [film(r) for r in run["start"]],
        "first": {"notes": first["learner"]["thinking"].strip(), "rules": [{"words": r["in_words"], "sure": r["confidence"]} for r in first["map"]["rules"]],
                  "unseen": first["map"]["not_seen_yet"], "right": first["score"]["right"], "learner": call(first["learner"])},
        "loops": loops,
    }


def serve(route):
    name = route.request.url.removeprefix(mw.BASE)
    if name.startswith(("rec/", "rec2/")):  # a screenshot from a recording the agent was allowed to watch
        size, rid, file = name.split("/")
        assert rid in {s["id"] for s in mw.read(f"data/{ROUND}/pool.json")}, rid
        im = Image.open(ROOT / f"recordings/{ROUND}/{rid}/{file}").convert("RGB"); out = io.BytesIO()
        (im.resize((im.width * 2, im.height * 2), Image.LANCZOS) if size == "rec2" else im).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name == "data.json":
        return route.fulfill(json={**mw.data(), "trace": trace()})
    return OLD(route)


OLD, mw.serve = mw.serve, serve


def draft():
    scenes, lines, t = [], [], 0
    for seconds, cues, words in DRAFT:
        scenes.append({"start": round(t + .05, 2), "c": [round(t + c, 2) for c in cues]})
        lines += [[round(t + c, 2), w] for c, w in zip(cues, words)]
        t += seconds
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=mono", "-t", str(t), "-b:a", "64k", str(mw.VOICE_FILE)], check=True)
    mw.VOICE_FILE.with_suffix(".json").write_text(json.dumps({"about": "DRAFT timings with no voice. Replaced by make_trace.py --time.", "lead": 0.4, "tail": 2.4, "gain": 9, "music": -25, "skip": [], "pauses": [], "scenes": scenes, "lines": lines}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print("draft:", t, "seconds")


# Holds after these words, in seconds, so each step can be read before the voice moves on.
HOLDS = [("wrote down", .3), ("edit that", .3), ("use the app", .7), ("replayed", .3), ("an app", .5), ("every click", .35), ("reads them", 1.6), ("confidence", .5), ("hasn't seen", .5), ("never seen", .2), ("Twenty-five right", .6),
         ("watch next", .2), ("has opened", .5), ("picks one", .3), ("a page", .3), ("who's allowed", .9), ("there it is", 1.4), ("its rulebook", 1.1), ("Twenty-nine", .9),
         ("page each", .2), ("Thirty-one", 1.5), ("Thirty-five", 1.5), ("Forty-two", .9), ("can be", 1.7), ("of forty-eight", 1.1), ("random recordings", .6), ("forty-one", 1.0),
         ("proves nothing", .2), ("two apps", .7), ("lost two", .6), ("the screenshots", .8), ("own claims", 1.2),
         ("approve what", .5), ("replace it", .5), ("an account", 1.0)]


def time_voice(words_file, original, speed):
    """Fit the screens to the voice: where each screen starts, when things appear, the subtitles, and the holds."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", original, "-af", f"atempo={speed}", "-b:a", "192k", str(mw.VOICE_FILE)], check=True)
    words = [w for w in json.loads(Path(words_file).read_text(encoding="utf-8"))["words"] if w.get("type", "word") == "word" and not w["text"].startswith("[")]
    for w in words:
        w["start"], w["end"] = w["start"] / speed, w["end"] / speed
    said = [(mw.plain(w["text"]) or [""])[0] for w in words]

    def find(phrase, start):
        want = mw.plain(phrase)
        return next(i for i in range(start, len(said)) if said[i:i + len(want)] == want)

    here, scenes = 0, []
    for first, *moments in mw.SCENES:
        here = at = find(first, here)
        c = []
        for m in moments:
            at = find(m, at)
            c.append(round(words[at]["start"], 2))
            at += 1
        scenes.append({"start": round(words[here]["start"], 2), "c": c})
        here = at
    at, pauses = 0, []
    for phrase, extra in HOLDS:
        at = find(phrase, at) + len(mw.plain(phrase))
        pauses.append([round((words[at - 1]["end"] + words[at]["start"]) / 2, 3), extra])
    lines, sentence = [], []
    size = lambda ws: len(" ".join(x["text"] for x in ws))  # noqa: E731
    for w in words:  # subtitles: one sentence at a time, long ones split near the middle
        sentence.append(w)
        if not re.search(r"[.?!:]$", w["text"]):
            continue
        while sentence:
            parts = -(-size(sentence) // 60)
            goal = size(sentence) / parts
            cut = len(sentence) if parts == 1 else min(range(1, len(sentence)), key=lambda n: abs(size(sentence[:n]) - goal) - 14 * bool(re.search(r"[,:]$", sentence[n - 1]["text"])))
            lines.append([round(sentence[0]["start"], 2), " ".join(x["text"] for x in sentence[:cut])])
            sentence = sentence[cut:]
    mw.VOICE_FILE.with_suffix(".json").write_text(json.dumps({"about": "Voice: Mia Moore, ElevenLabs. Written by make_trace.py --time. Times in seconds inside voice-trace.mp3.", "lead": 0.4, "tail": 2.6, "gain": 9, "music": -25, "skip": [], "pauses": pauses, "scenes": scenes, "lines": lines}, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(len(scenes), "screens", len(lines), "subtitles", round(words[-1]["end"] + sum(e for _, e in pauses) + 3, 1), "seconds")


def frames(folder, times):
    with ProcessPoolExecutor(WORKERS) as pool:
        list(pool.map(mw.shoot, [(folder, times[k::WORKERS]) for k in range(WORKERS)]))


if __name__ == "__main__":
    if "--draft" in sys.argv:
        draft(); sys.exit()
    if "--time" in sys.argv:
        time_voice(sys.argv[2], sys.argv[3], float(sys.argv[4])); sys.exit()
    if "--stills" in sys.argv:
        out = sys.argv[-1]; Path(out).mkdir(parents=True, exist_ok=True)
        print("length", mw.shoot((out, [(i, float(t)) for i, t in enumerate(sys.argv[sys.argv.index("--stills") + 1].split(","))]))); sys.exit()
    length = mw.shoot(("", None)); mw.load_voice()
    with tempfile.TemporaryDirectory() as tmp:
        if "--clip" in sys.argv:  # a silent piece, for a look
            a, b, out = float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
            frames(tmp, [(n, a + n / FPS) for n in range(round((b - a) * FPS))])
            subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-crf", "20", "-movflags", "+faststart", out], check=True)
            print("clip", out); sys.exit()
        total = round(length * FPS)
        frames(tmp, [(n, n / FPS) for n in range(total)])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", str(mw.VOICE_FILE), "-i", str(ROOT / "video/music.mp3"),
                        "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];" + make.sound_filter(length), "-map", "[v]", "-map", "[a]", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-t", str(length), "-movflags", "+faststart", str(ROOT / "video/heist-trace.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
