"""Work out voice.json from a voiceover and its word timings, so a new voice needs no hand timing.

Usage: python video/time_voice.py words.json original.mp3 [speed]
words.json holds ElevenLabs' word timings for original.mp3. This writes video/voice.mp3, sped up without changing its
pitch, and video/voice.json.
"""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# One line per scene: its first words, then the words at which each thing appears.
SCENES = [
    ("This AI", "forty-eight", "Nobody told"),
    ("Most workplace", "nobody", "New people", "So I"),
    ("It's a loop", "Record", "Learn", "Ask for", "Then go", "At the end"),
    ("I tested", "software behind", "running on", "with rules"),
    ("First it", "watches", "Playwright", "saves", "with a short", "The notes"),
    ("Claude Opus", "turns", "Who", "which page", "what happens", "and how"),
    ("It also knows", "Here"),
    ("And now", "favourite", "It doesn't", "It works"),
    ("And what does", "The boss"),
    ("When the app", "But the", "One recording"),
    ("Now watch", "Each square", "It starts", "Then it", "And asks", "And asks", "Until all", "light up"),
    ("No AI", "Plain", "every answer", "what the app"),
    ("On average", "ninety-eight", "eighty-three"),
    ("So what do", "The rulebook", "train new", "show what", "catch a"),
    ("Recording tools", "Recording", "Heist", "I'm still"),
]


def plain(text):
    return re.sub(r"[^a-z0-9' -]", "", text.lower()).split()


def main():
    speed = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", sys.argv[2], "-af", f"atempo={speed}", "-b:a", "192k", str(HERE / "voice.mp3")], check=True)
    words = [w for w in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["words"] if w.get("type", "word") == "word"]
    said, here, scenes = [(plain(w["text"]) or [""])[0] for w in words], 0, []

    for w in words:
        w["start"] /= speed

    def find(phrase, start):
        want = plain(phrase)
        return next(i for i in range(start, len(said)) if said[i:i + len(want)] == want)

    for first, *moments in SCENES:
        here = at = find(first, here)
        c = []
        for m in moments:
            at = find(m, at)
            c.append(round(words[at]["start"], 2))
            at += m != first.split()[0]
        scenes.append({"start": round(words[here]["start"], 2), "c": c})
        here += 1
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(HERE / "voice.mp3"), "-af", "silencedetect=noise=-38dB:d=0.15", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    quiet = [(float(a), float(b)) for a, b in zip(re.findall(r"silence_start: ([\d.]+)", log), re.findall(r"silence_end: ([\d.]+)", log))]
    pauses = []
    for s in scenes[1:]:  # a breath before each scene, inside the silence already there
        a, b = min(quiet, key=lambda q: abs(q[1] - s["start"]))
        assert abs(b - s["start"]) < 0.4, f"no silence near {s['start']}"
        pauses.append([round((a + b) / 2, 2), 0.1])
    about = "Written by time_voice.py. Times in seconds inside voice.mp3. pauses: [where, extra silence]. c holds the moments things appear."
    (HERE / "voice.json").write_text(json.dumps({"about": about, "lead": 0.35, "tail": 2.4, "gain": 10, "music": -10, "skip": [], "pauses": pauses, "scenes": scenes}, indent=1) + "\n",
                                     encoding="utf-8", newline="\n")
    print(len(scenes), "scenes", [s["start"] for s in scenes])


if __name__ == "__main__":
    main()
