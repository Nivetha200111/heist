"""Render the LinkedIn video from the published page's own data. Free: no model calls.

Usage: python scripts/build_site.py && python video/make.py [--stills DIR]
Needs ffmpeg on the PATH. Writes video/heist-linkedin.mp4.
"""
import io
import json
import subprocess
import sys
import tempfile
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
    scenes = [{k: (max(0, when(v) - .15) if k == "start" else when(v)) for k, v in s.items()} for s in VOICE["scenes"]]
    scenes[0]["start"] = 0
    return {"length": when(SPOKEN) + VOICE["tail"], "scenes": scenes}


def voice_filter():
    # (stop here, start again here, silence to add between)
    joins = sorted([(at, at, extra) for at, extra in VOICE["pauses"]] + [(a, b, 0) for a, b in VOICE["skip"]]) + [(SPOKEN, SPOKEN, VOICE["tail"])]
    pieces = [(a, b, e) for a, (b, _, e) in zip([0, *(j[1] for j in joins)], joins)]
    parts = [f"[1:a]atrim={a}:{b},asetpts=PTS-STARTPTS,apad=pad_dur={e}[p{i}]" for i, (a, b, e) in enumerate(pieces)]
    joined = "".join(f"[p{i}]" for i in range(len(parts)))
    return ";".join(parts) + f";{joined}concat=n={len(parts)}:v=0:a=1,adelay={int(VOICE['lead'] * 1000)}:all=1,volume=3.3dB,alimiter=limit=0.84:level=false,aresample=48000,pan=stereo|c0=c0|c1=c0[a]"


def serve(route):
    name = route.request.url.removeprefix(BASE)
    if name.startswith("big/"):  # smooth enlargement, so the zoomed screens stay readable
        im = Image.open(ROOT / "dist/shots" / name[4:]).convert("RGB"); out = io.BytesIO()
        im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name == "voice.json":
        return route.fulfill(json=timeline())
    path = ROOT / ("video/scene.html" if name == "scene.html" else f"dist/{name}")
    return route.fulfill(path=path) if path.is_file() else route.fulfill(status=404)


def shoot(job):
    folder, times = job
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 540, "height": 675}, device_scale_factor=2)
        errors = []; g.on("pageerror", lambda e: errors.append(str(e))); g.route(BASE + "**", serve); g.goto(BASE + "scene.html")
        length = g.evaluate("ready"); assert g.evaluate("document.fonts.check('800 40px Archivo')"), "font missing"
        for n, t in times or []:
            g.evaluate("async t => { render(t); await $('pic').decode(); }", t)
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
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", str(ROOT / "video/voice.mp3"),
                        "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];" + voice_filter(), "-map", "[v]", "-map", "[a]", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(ROOT / "video/heist-linkedin.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
