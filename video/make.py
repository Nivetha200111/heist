"""Render the demo video from the published page's data and run 1's saved files. Free: no model calls.

Usage: python scripts/build_site.py && python video/make.py [--stills DIR]
Needs ffmpeg on the PATH. Writes video/heist-demo.mp4.
"""
import io
import json
import subprocess
import sys
import tempfile
import textwrap
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS, WORKERS, BASE = 30, 9, "http://heist.test/"

VOICE = json.loads((ROOT / "video/voice.json").read_text(encoding="utf-8"))
SPOKEN = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(ROOT / "video/voice.mp3")], capture_output=True, text=True, check=True).stdout)


def when(t):
    """Where a moment in voice.mp3 lands in the video, after the added pauses."""
    return round(VOICE["lead"] + t + sum(extra for at, extra in VOICE["pauses"] if t > at) - sum(b - a for a, b in VOICE["skip"] if t > a), 3)


def timeline():
    # scenes start a touch before their line, so the picture is there when the voice is
    scenes = [{"start": max(0, when(s["start"]) - .15), "c": [when(c) for c in s["c"]]} for s in VOICE["scenes"]]
    scenes[0]["start"] = 0
    return {"length": when(SPOKEN) + VOICE["tail"], "scenes": scenes}


def sound_filter(length):
    # (stop here, start again here, silence to add between)
    joins = sorted([(at, at, extra) for at, extra in VOICE["pauses"]] + [(a, b, 0) for a, b in VOICE["skip"]]) + [(SPOKEN, SPOKEN, VOICE["tail"])]
    pieces = [(a, b, e) for a, (b, _, e) in zip([0, *(j[1] for j in joins)], joins)]
    # each piece fades over 12 ms at both ends, so a join can never tick
    parts = [f"[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS,afade=t=in:d=0.012,afade=t=out:st={max(0, b - a - 0.012):.3f}:d=0.012,apad=pad_dur={e}[p{i}]" for i, (a, b, e) in enumerate(pieces)]
    joined = "".join(f"[p{i}]" for i in range(len(parts)))
    return (";".join(parts) + f";{joined}concat=n={len(parts)}:v=0:a=1,adelay={int(VOICE['lead'] * 1000)}:all=1,acompressor=threshold=-20dB:ratio=3:attack=8:release=180,volume={VOICE['gain']}dB,aresample=48000,pan=stereo|c0=c0|c1=c0,asplit[v1][v2];"
            f"[2:a]dynaudnorm=f=400:g=21:m=8,aresample=48000,aloop=loop=-1:size=2e9,atrim=0:{length},volume={VOICE['music']}dB,afade=t=out:st={length - 2.6}:d=2.6[m0];"
            f"[m0][v2]sidechaincompress=threshold=0.05:ratio=2.5:attack=80:release=600[m1];[v1][m1]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.84:level=false[a]")


def run_one():
    """What the AI really wrote in run 1. People are named by role; the wording of rules and reasons is its own."""
    read = lambda path: json.loads((ROOT / path).read_text(encoding="utf-8"))
    run, site = read("runs/round-2/seed-11.json"), read("dist/data.json")
    who = lambda r: {8: "The administrator", 3: "A 5-day-old user", 0: "Someone logged out", 9: "A blocked user"}[r["row"]]
    page = lambda r: site["pages"][r["col"] // 2]
    does = lambda r: ("edits ", "renames ")[r["col"] % 2] + page(r)
    first, ask = run["first"]["map"], run["asked"][0]["ask"]
    films = [site["recordings"][o["recording"]] for o in ask["options"]]
    options = sorted(({"what": f"{who(r)} {does(r)}", "settles": o["settles"]} for o, r in zip(ask["options"], films)), key=lambda o: -o["settles"])
    source = (ROOT / "scripts/score.py").read_text(encoding="utf-8").splitlines()
    keep = [i for i, line in enumerate(source) if line.startswith(("A prediction is right only", "full set of refusal")) or "guesses = {}" in line or "right = len(exam)" in line]
    assert len(keep) == 4, "score.py changed: check the code shown in the video"
    sys.path.insert(0, str(ROOT / "scripts"))
    from rule_map import predict  # which exam questions each rulebook got right: only right or wrong goes in the video
    exam, seen = read("sealed/round-2/exam.json"), read("sealed/round-2/observed.json")
    right = [[predict(step["map"], s) == seen[s["id"]] for s in exam] for step in [run["first"], *run["asked"]]]
    assert [sum(r) for r in right] == [step["score"]["right"] for step in [run["first"], *run["asked"]]], "doesn't match the saved scores"
    recordings = {"edit": "R057", "refused": "R078", "boss": run["asked"][0]["recording"]}
    return {
        "films": recordings, "notes": [s["did"] for s in read("recordings/round-2/pool/R057/actions.json")["steps"]] if (ROOT / "recordings/round-2/pool/R057").is_dir() else [s["did"] for s in site["recordings"]["R057"]["shots"]],
        "rule": next(r for r in first["rules"] if r["pages"] == ["Glacier"]), "not_seen": first["not_seen_yet"][0], "blank": ["Volcano", "Comet", "Harbour", "Orchid"],
        "options": options, "why": ask["why"].split(". ")[0] + ".", "learned": next(r for r in run["asked"][0]["map"]["rules"] if r["pages"] == ["Volcano"] and r["actions"] == ["move"]),
        "scores": [run["first"]["score"]["right"], *(a["score"]["right"] for a in run["asked"])],
        "right": right,
        "requests": [f"{who(r)[0].lower()}{who(r)[1:]} {does(r)}" for r in (site["recordings"][a["recording"]] for a in run["asked"])],
        "code": textwrap.fill(f"{source[keep[0]]} {source[keep[1]]}", 42, initial_indent="# ", subsequent_indent="# ") + "\n\n" + "\n".join(source[i].strip() for i in keep[2:]),
    }


def serve(route):
    name = route.request.url.removeprefix(BASE)
    if name.startswith("big/"):  # smooth enlargement, so the zoomed screens stay readable
        im = Image.open(ROOT / "dist/shots" / name[4:]).convert("RGB"); out = io.BytesIO()
        im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name == "voice.json":
        return route.fulfill(json=timeline())
    if name == "run.json":
        return route.fulfill(json=run_one())
    path = ROOT / ("video/scene.html" if name == "scene.html" else f"dist/{name}")
    return route.fulfill(path=path) if path.is_file() else route.fulfill(status=404)


def shoot(job):
    folder, times = job
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 540, "height": 675}, device_scale_factor=2)
        errors = []; g.on("pageerror", lambda e: errors.append(str(e))); g.route(BASE + "**", serve); g.goto(BASE + "scene.html")
        length = g.evaluate("ready"); assert g.evaluate("document.fonts.check('800 40px Archivo')"), "font missing"
        for n, t in times or []:
            g.evaluate("async t => { render(t); await Promise.all([...document.images].map((i) => i.decode())); }", t)
            g.screenshot(path=f"{folder}/{n:05}.jpg", type="jpeg", quality=97)
        b.close(); assert not errors, errors
    return length


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; Path(out).mkdir(parents=True, exist_ok=True)
        length = shoot((out, [(i, float(t)) for i, t in enumerate(sys.argv[sys.argv.index("--stills") + 1].split(","))])); print("length", length); sys.exit()
    length = shoot(("", None)); total = round(length * FPS)
    with tempfile.TemporaryDirectory() as tmp:
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(shoot, [(tmp, [(n, n / FPS) for n in range(k, total, WORKERS)]) for k in range(WORKERS)]))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", str(ROOT / "video/voice.mp3"), "-i", str(ROOT / "video/music.mp3"),
                        "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];" + sound_filter(length), "-map", "[v]", "-map", "[a]", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(ROOT / "video/heist-demo.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
