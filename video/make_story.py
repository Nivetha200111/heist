"""Render the 30-second story video from real Odoo screenshots and the saved Odoo run. Free: no model calls.

Usage: python video/make_story.py [--stills 1,2.5,4 DIR]
Needs ffmpeg on the PATH. Writes video/heist-story.mp4. Reuses the timing and sound code in make.py.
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
sys.path.insert(0, str(ROOT / "video"))
import make  # noqa: E402

VOICE_FILE = ROOT / "video/voice-story.mp3"
make.VOICE = json.loads(VOICE_FILE.with_suffix(".json").read_text(encoding="utf-8"))
make.SPOKEN = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(VOICE_FILE)], capture_output=True, text=True, check=True).stdout)
FPS, WORKERS, BASE = 30, 6, "http://heist.test/"
# Only my own check screenshots and recordings Heist was allowed to watch. Never the exam ones.
SHOTS = {"before": "sealed/app/checks/odoo/1-newhire-before.png", "after": "sealed/app/checks/odoo/2-newhire-after.png",
         **{i: f"recordings/odoo/{i}/{n}.png" for i, n in {"E029": 2, "E018": 2, "E040": 1, "E017": 2, "E002": 2, "E005": 1}.items()}}


def run():
    """What Heist really wrote. The words are its own."""
    d = json.loads((ROOT / "runs/odoo/demo.json").read_text(encoding="utf-8"))
    pool = {s["id"]: s["description"] for s in json.loads((ROOT / "data/odoo/pool.json").read_text(encoding="utf-8"))}
    assert d["start"] == ["E029", "E018", "E040"] or set(d["start"]) == {"E029", "E018", "E040"}
    third = d["asked"][2]
    assert pool[third["recording"]] == "Nina (New hire) submits a $40 meal claim." and third["recording"] == "E017"
    return {"unknown": third["ask"]["biggest_unknown"], "flagged": third["map"]["worth_checking"][0]}


def serve(route):
    name = route.request.url.removeprefix(BASE)
    if name.startswith("shot/"):
        im = Image.open(ROOT / SHOTS[name[5:]]).convert("RGB"); out = io.BytesIO()
        im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
    if name in ("voice.json", "run.json"):
        return route.fulfill(json=make.timeline() if name == "voice.json" else run())
    return route.fulfill(path=ROOT / "video/story.html") if name == "story.html" else route.fulfill(status=404)


def shoot(job):
    folder, times = job
    with sync_playwright() as p:
        b = p.chromium.launch(); g = b.new_page(viewport={"width": 540, "height": 675}, device_scale_factor=2)
        errors = []; g.on("pageerror", lambda e: errors.append(str(e))); g.route(BASE + "**", serve); g.goto(BASE + "story.html")
        length = g.evaluate("ready"); assert g.evaluate("document.fonts.check('800 40px Archivo')"), "font missing"
        for n, t in times or []:
            g.evaluate("async t => { render(t); await Promise.all([...document.images].map((i) => i.decode())); }", t)
            g.screenshot(path=f"{folder}/{n:05}.jpg", type="jpeg", quality=96)
        b.close(); assert not errors, errors
    return length


if __name__ == "__main__":
    if "--stills" in sys.argv:
        out = sys.argv[-1]; Path(out).mkdir(parents=True, exist_ok=True)
        print("length", shoot((out, [(i, float(t)) for i, t in enumerate(sys.argv[sys.argv.index("--stills") + 1].split(","))]))); sys.exit()
    length = shoot(("", None)); total = round(length * FPS)
    with tempfile.TemporaryDirectory() as tmp:
        with ProcessPoolExecutor(WORKERS) as pool:
            list(pool.map(shoot, [(tmp, [(n, n / FPS) for n in range(k, total, WORKERS)]) for k in range(WORKERS)]))
        # a low thump on the moments that matter, made here rather than sampled
        c = lambda scene, k: make.when(make.VOICE["scenes"][scene]["c"][k])  # noqa: E731
        hits = [c(0, 2), c(4, 0), c(6, 1)]
        thump = "".join(f";aevalsrc='0.55*sin(2*PI*(45+55*exp(-14*t))*t)*exp(-6*t)':s=48000:d=0.9,adelay={int(h * 1000)}:all=1,pan=stereo|c0=c0|c1=c0[h{i}]" for i, h in enumerate(hits))
        sound = make.sound_filter(length).replace("alimiter=limit=0.84:level=false[a]", "anull[mix]") + thump + \
            f";[mix]{''.join(f'[h{i}]' for i in range(len(hits)))}amix=inputs={len(hits) + 1}:duration=first:normalize=0,alimiter=limit=0.84:level=false[a]"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-i", str(VOICE_FILE), "-i", str(ROOT / "video/music.mp3"),
                        "-filter_complex", "[0:v]scale=out_color_matrix=bt709:out_range=tv,format=yuv420p[v];" + sound, "-map", "[v]", "-map", "[a]", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-t", str(length), "-movflags", "+faststart", str(ROOT / "video/heist-story.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
