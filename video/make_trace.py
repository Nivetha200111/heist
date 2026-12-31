"""Render the replay video: one real run of the agent, step by step, then the results. Free: no model calls.

What is on screen is read from the saved run (runs/round-2/seed-11.json): the recordings the agent was
shown, the notes and rules it wrote, the options it compared, what it picked and why, and both agents'
scores. Only pool recordings are shown, never exam ones. People are titled by their job.

Usage: python video/make_trace.py --time words.json voice.mp3 1.12  once per voiceover; then --check
       python video/make_trace.py --check                           fails if a cut in the voice lands on speech
       python video/make_trace.py --stills 3,10.5 DIR | --clip 30 45 out.mp4 | (nothing: the whole video)
HEIST_WORKERS sets how many browsers draw frames at once (default 6).
"""
import io
import json
import math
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
    ("Nobody told", "Nobody told", "It worked", "Forty-eight out"),
    ("Every app", "Every app", "Who can approve", "Who can edit", "Heist is"),
    ("Here's a real", "Here's a real", "It starts", "Screenshots"),
    ("Claude reads", "Claude reads", "writes a rulebook", "six rules", "And a list"),
    ("Then, a hidden", "Then, a hidden", "Forty-eight situations", "marked by", "Twenty-five"),
    ("Now it chooses", "Now it chooses", "Its biggest", "It weighs", "asks for one", "The administrator", "It expects"),
    ("And there", "And there", "It rewrites", "Twenty-nine"),
    ("Three more", "Three more", "Thirty-one", "Thirty-five", "Forty-two"),
    ("Its last", "Its last", "how new", "Forty-eight out"),
    ("The same model", "The same model", "forty-one"),
    ("One run", "One run", "So I ran", "Choosing won", "And the first"),
    ("On expense", "On expense", "it asked", "and found"),
    ("So, who", "So, who", "Finance teams", "Tech teams", "And security", "It's called", "I built"),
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
        return route.fulfill(json={**mw.data(), "trace": trace(), "theme": os.environ.get("HEIST_THEME", "title")})
    return OLD(route)


OLD, mw.serve = mw.serve, serve


# Pauses after these words, in seconds, so each step can be read before the voice moves on. A pause is only
# ever added in the middle of a measured silence in the voice file. Where the voice does not stop, none is added.
HOLDS = [("of this app", .25), ("by watching", .35), ("out of forty-eight", .7), ("wrote down", .2), ("edit that", .3), ("use the app", .6),
         ("replayed", .2), ("three recordings", .5), ("every click", .5), ("reads them", .7), ("a confidence", .6), ("hasn't seen", .6),
         ("hidden exam", .3), ("plain code", .4), ("Twenty-five right", .7), ("watch next", .2), ("has opened", .6), ("asks for one", .4), ("a page", .4), ("who's allowed", .7),
         ("there it is", .7), ("its rulebook", .7), ("Twenty-nine", .7), ("page each", .2), ("Thirty-one", .7), ("Thirty-five", .7), ("Forty-two", .7),
         ("can be", .7), ("out of forty-eight", .7), ("random recordings", .4), ("forty-one", .7), ("proves nothing", .2), ("two apps", .5), ("lost two", .5), ("version failed", .7),
         ("own claims", .7), ("it for", .3), ("approve what", .4), ("old system", .4), ("an account", .7)]
LONGEST_HOLD, SHORTEST_SILENCE = .7, .16


def silences(path, noise=-35, least=.1):
    """Every stretch of the file quieter than `noise` dB for at least `least` seconds, as (start, end)."""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(path), "-af", f"silencedetect=noise={noise}dB:d={least}", "-f", "null", "-"], capture_output=True, text=True).stderr
    return list(zip(map(float, re.findall(r"silence_start: ([\d.]+)", log)), map(float, re.findall(r"silence_end: ([\d.]+)", log))))


def loudest(path, around, reach=.04):
    """Peak level in dB within `reach` seconds of each moment in `around`."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"], capture_output=True, check=True).stdout
    pcm = memoryview(raw).cast("h")
    out = []
    for t in around:
        piece = pcm[max(0, int((t - reach) * 16000)):int((t + reach) * 16000)]
        peak = max((abs(x) for x in piece), default=0)
        out.append(round(20 * math.log10(max(peak, 1) / 32768), 1))
    return out


def check_voice():
    """Fail if any cut in the voice lands on speech. Run after --time and before a render."""
    voice = json.loads(mw.VOICE_FILE.with_suffix(".json").read_text(encoding="utf-8"))
    cuts = [at for at, _ in voice["pauses"]]
    levels = loudest(mw.VOICE_FILE, cuts)
    bad = [(at, db) for at, db in zip(cuts, levels) if db > -38]
    print(f"{len(cuts)} pauses, longest {max(e for _, e in voice['pauses'])} s, loudest cut point {max(levels)} dB")
    if bad:
        sys.exit(f"a cut lands on sound: {bad}")
    print("every cut is inside a silence")


def time_voice(words_file, original, speed):
    """Fit the screens to the voice: where each screen starts, when things appear, the subtitles, and the holds."""
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", original, "-af", f"atempo={speed}", "-b:a", "192k", str(mw.VOICE_FILE)], check=True)
    words = [w for w in json.loads(Path(words_file).read_text(encoding="utf-8"))["words"] if w.get("type", "word") == "word" and not re.search(r"^\[|\]$", w["text"])]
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
    quiet, at, pauses = silences(mw.VOICE_FILE), 0, []
    for phrase, extra in HOLDS:
        at = find(phrase, at) + len(mw.plain(phrase))
        nxt = words[at]["start"]  # the transcript's word ends are late, its word starts are close
        near = [(a, b) for a, b in quiet if abs(b - nxt) < .2 and b - a >= SHORTEST_SILENCE]
        if not near:
            print(f"   no pause in the voice after '{phrase}': nothing added there")
            continue
        a, b = max(near, key=lambda x: x[1] - x[0])
        pauses.append([round((a + b) / 2, 3), min(extra, LONGEST_HOLD)])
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
    if "--check" in sys.argv:
        check_voice(); sys.exit()
    if "--time" in sys.argv:
        time_voice(sys.argv[2], sys.argv[3], float(sys.argv[4])); check_voice(); sys.exit()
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
