"""Render the LinkedIn video from the published page's own data. Free: no model calls.

Usage: python scripts/build_site.py && python video/make.py [--stills DIR]
Needs ffmpeg on the PATH. Writes video/heist-linkedin.mp4.
"""
import io
import subprocess
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
FPS, WORKERS, BASE = 30, 4, "http://heist.test/"


def serve(route):
    name = route.request.url.removeprefix(BASE)
    if name.startswith("big/"):  # smooth enlargement, so the zoomed screens stay readable
        im = Image.open(ROOT / "dist/shots" / name[4:]).convert("RGB"); out = io.BytesIO()
        im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(out, "PNG")
        return route.fulfill(body=out.getvalue(), content_type="image/png")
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
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{tmp}/%05d.jpg", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                        "-vf", "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                        "-c:v", "libx264", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-movflags", "+faststart", str(ROOT / "video/heist-linkedin.mp4")], check=True)
    print(f"{length:.1f}s, {total} frames")
