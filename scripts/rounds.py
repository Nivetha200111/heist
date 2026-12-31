"""Where each round keeps its files. Finished rounds stay exactly as they were.

HEIST_ROUND picks the round. The default is 2.
  1, 2   the software behind Wikipedia
  3      WordPress, the tests that count
  30     WordPress, practice: its own made-up rules, never counted
  4      Odoo expense claims: a demo, one run, not a test
"""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ROUND = int(os.environ.get("HEIST_ROUND", "2"))
WORDPRESS, ODOO = ROUND in (3, 30), ROUND == 4
_sub = {1: "", 2: "round-2", 3: "wordpress", 30: "wordpress-practice", 4: "odoo"}[ROUND]
POOL_FILE = ROOT / "data" / _sub / "pool.json"
SEALED_DIR = ROOT / "sealed" / _sub  # truth, answer key, exam, what the app did
EXAM_RECORDINGS = SEALED_DIR / "recordings"
POOL_RECORDINGS = ROOT / "recordings" / (_sub or "pool")
RUNS = ROOT / "runs" / _sub
