"""Smoke test: log in as each account, really try edits and moves, check the database.

Needs the server running (python scripts/setup_app.py serve) and a seeded
snapshot in sealed/app/snapshots/smoke. Screenshots go to sealed/app/checks/smoke (ignored).
"""
import re
import shutil
import sqlite3
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]
APP, OUT, URL = ROOT / "sealed" / "app", ROOT / "sealed" / "app" / "checks" / "smoke", "http://127.0.0.1:4000"
PASSWORD = (APP / "smoke_password.txt").read_text()
SAY = {
    "blocked": "has been blocked", "login": r"limited to users in the group: Users|must be a registered user and logged in",
    "noright": "do not have permission to move pages", "protected": "has been protected to prevent",
}
# account, action, page, what the source says should happen
CASES = [
    ("-", "edit", "Volcano", "login"), ("-", "edit", "Comet", "login+protected"),
    ("-", "move", "Volcano", "login"), ("Newcomer", "edit", "Volcano", "ok"),
    ("Newcomer", "edit", "Comet", "protected"), ("Newcomer", "move", "Volcano", "noright"),
    ("Newcomer", "move", "Comet", "noright+protected"), ("Regular", "edit", "Comet", "ok"),
    ("Regular", "edit", "Glacier", "protected"), ("Regular", "move", "Comet", "ok"),
    ("Regular", "move", "Harbour", "protected"), ("Trusty", "edit", "Glacier", "ok"),
    ("Trusty", "move", "Glacier", "protected"), ("Boss", "edit", "Harbour", "ok"),
    ("Boss", "move", "Glacier", "ok"), ("Banned", "edit", "Volcano", "blocked"),
    ("Banned", "move", "Volcano", "blocked"),
]


def reset():
    """Put the wiki's data back. The page cache stays, or every page takes seconds."""
    wal = APP / "data" / "wiki.sqlite-wal"
    assert not wal.exists() or wal.stat().st_size == 0, "database still in use"
    for name in ("wiki.sqlite", "wiki_jobqueue.sqlite"):
        shutil.copyfile(APP / "snapshots" / "smoke" / name, APP / "data" / name)


def db(sql, *args):
    c = sqlite3.connect(f"file:{(APP / 'data' / 'wiki.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        return c.execute(sql, args).fetchone()[0]
    finally:
        c.close()


def attempt(page, who, action, title):
    reset()
    if who != "-":
        page.goto(f"{URL}/index.php?title=Special:UserLogin")
        page.fill("#wpName1", who)
        page.fill("#wpPassword1", PASSWORD)
        page.click("#wpLoginAttempt")
        assert who in page.locator("#pt-userpage, #pt-userpage-2").first.inner_text(), "login failed"
    before = db("select max(rev_id) from revision")
    if action == "edit":
        page.goto(f"{URL}/index.php?title={title}&action=edit")
        button = page.locator("#wpSave")
        if button.count():
            page.fill("#wpTextbox1", f"Changed by {who}.")
    else:
        page.goto(f"{URL}/index.php?title=Special:MovePage/{title}")
        button = page.locator("button[name=wpMove], input[name=wpMove]")
        if button.count():
            page.fill("input[name=wpNewTitleMain]", f"{title} renamed")
    page.screenshot(path=OUT / f"{who}-{action}-{title}-1.png")
    submitted = button.count() > 0
    if submitted:
        button.first.click()
        page.wait_for_load_state()
        page.screenshot(path=OUT / f"{who}-{action}-{title}-2.png")
    text = re.sub(r"\s+", " ", page.inner_text("#mw-content-text"))
    if action == "edit":
        done = db("select max(rev_id) from revision") > before
    else:
        done = db("select count(*) from page where page_title=?", f"{title}_renamed") == 1
    why = "+".join(k for k in ("blocked", "login", "noright", "protected") if re.search(SAY[k], text))
    return ("ok" if done else why or "?"), submitted, text


ASSETS = {}


def serve_asset(route):
    """Stylesheets and images never change, so fetch each one from the app only once."""
    url = route.request.url
    if url not in ASSETS:
        r = route.fetch()
        ASSETS[url] = (r.status, r.headers, r.body())
    status, headers, body = ASSETS[url]
    route.fulfill(status=status, headers=headers, body=body)


def new_page(browser):
    """Scripts are off: MediaWiki's forms work without them and pages load much faster."""
    ctx = browser.new_context(viewport={"width": 1000, "height": 700}, java_script_enabled=False)
    ctx.route(re.compile(r"/load\.php|/resources/"), serve_asset)
    return ctx.new_page()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    OUT.mkdir(parents=True, exist_ok=True)
    bad = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        warm = new_page(browser)  # the first load builds stylesheets, which is slow
        for path in ("Volcano", "Volcano&action=edit", "Special:MovePage/Volcano", "Special:UserLogin"):
            warm.goto(f"{URL}/index.php?title={path}", timeout=90000)
        warm.close()
        print("warmed up", flush=True)
        only = [a for a in sys.argv[1:] if a != "-v"]  # optional: account names to run
        for who, action, title, want in CASES:
            if only and who not in only:
                continue
            t = time.time()
            page = new_page(browser)
            got, submitted, text = attempt(page, who, action, title)
            page.context.close()
            bad += got != want
            print(f"{'PASS' if got == want else 'FAIL'} {who:8} {action} {title:8} want {want:17} got {got:17} "
                  f"form={'yes' if submitted else 'no ':3} {time.time() - t:4.1f}s", flush=True)
            if got != want or "-v" in sys.argv:
                print("     ", text[:500], flush=True)
        browser.close()
    print("all matched" if not bad else f"{bad} did not match")
    sys.exit(bool(bad))


if __name__ == "__main__":
    main()
