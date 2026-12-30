"""Where each round keeps its files. Round 1 stays exactly as it was.

Set HEIST_ROUND=1 to work with round 1. The default is round 2.
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUND = int(os.environ.get("HEIST_ROUND", "2"))
_sub = "" if ROUND == 1 else f"round-{ROUND}"
POOL_FILE = ROOT / "data" / _sub / "pool.json"
SEALED_DIR = ROOT / "sealed" / _sub  # truth, answer key, exam, what the app did
EXAM_RECORDINGS = SEALED_DIR / "recordings"
POOL_RECORDINGS = ROOT / "recordings" / (_sub or "pool")
RUNS = ROOT / "runs" / _sub
