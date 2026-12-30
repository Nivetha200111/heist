"""Record scenarios: really do each one in the app, and save screenshots plus actions.

Usage: python scripts/record.py            record every scenario not recorded yet
       python scripts/record.py S001 S014  record only these

Pool recordings go to recordings/pool/<id>/, exam recordings to sealed/recordings/<id>/.
Each holds numbered screenshots and actions.json: what was done, never what it means.
What the app really did goes to sealed/observed.json, which is for the scorer only.
"""
import json
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, SEALED_DIR
from setup_app import APP, DATA, PHP, SNAPSHOTS, URL, WIKI

VIEW = {"width": 1000, "height": 700}
# Words on screen -> reason. A refusal must match at least one.
REASONS = {
    "blocked": r"Your username or IP address has been blocked",
    "login": r"limited to users in the group: Users|must be a registered user and logged in",
    "no_move_right": r"You do not have permission to move pages",
    "protected": r"This page has been protected to prevent editing or other actions",
}
ASSETS = {}


def load_scenarios():
    pool = json.loads(POOL_FILE.read_text(encoding="utf-8"))
    exam = json.loads((SEALED_DIR / "exam.json").read_text(encoding="utf-8"))
    return [(s, POOL_RECORDINGS / s["id"]) for s in pool] + \
           [(s, EXAM_RECORDINGS / s["id"]) for s in exam]


def reset():
    """Every scenario starts from the same saved wiki. The page cache is left alone."""
    # The server does one thing at a time, so once it answers this, it has finished
    # tidying up after the last scenario.
    urllib.request.urlopen(f"{URL}/COPYING", timeout=60).close()
    wal = DATA / "wiki.sqlite-wal"
    for _ in range(100):
        if not wal.exists() or not wal.stat().st_size:
            break
        time.sleep(0.1)
    else:
        raise RuntimeError("database still in use")
    for name in ("wiki.sqlite", "wiki_jobqueue.sqlite"):
        shutil.copyfile(SNAPSHOTS / "test" / name, DATA / name)


def db(sql, *args):
    c = sqlite3.connect(f"file:{(DATA / 'wiki.sqlite').as_posix()}?mode=ro", uri=True)
    try:
        return c.execute(sql, args).fetchone()[0]
    finally:
        c.close()


def serve_asset(route):
    """Stylesheets and images never change, so fetch each from the app only once."""
    url = route.request.url
    if "change-your-logo" in url:  # a placeholder that only clutters the screenshots
        route.abort()
        return
    if url not in ASSETS:
        r = route.fetch()
        ASSETS[url] = {"status": r.status, "headers": r.headers, "body": r.body()}
    route.fulfill(**ASSETS[url])


def new_page(browser):
    ctx = browser.new_context(viewport=VIEW, java_script_enabled=False)
    ctx.route(re.compile(r"/load\.php|/resources/"), serve_asset)
    return ctx.new_page()


def on_screen(page, pattern):
    """Is this message inside the screenshot, not below the fold?"""
    box = page.locator("#content").get_by_text(re.compile(pattern)).last.bounding_box()
    return box is not None and box["y"] >= 0 and box["y"] + min(box["height"], 20) <= VIEW["height"]


def record(browser, s, out, password):
    reset()
    who, action, title = s["account"], s["action"], s["page"]
    part = out.with_name(out.name + ".part")
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    steps = []
    page = new_page(browser)

    def shot(did):
        name = f"{len(steps) + 1}.png"
        page.screenshot(path=part / name)
        steps.append({"did": did, "screenshot": name})

    if who:
        page.goto(f"{URL}/index.php?title=Special:UserLogin")
        page.fill("#wpName1", who)
        page.fill("#wpPassword1", password)
        page.click("#wpLoginAttempt")
        if who not in page.locator("#pt-userpage").inner_text():
            raise RuntimeError(f"login as {who} failed")
    page.goto(f"{URL}/index.php?title={title}")
    shot(f"Logged in as {who} and opened the page {title}." if who else f"Opened the page {title} without logging in.")

    before = db("select max(rev_id) from revision")
    if action == "edit":
        page.goto(f"{URL}/index.php?title={title}&action=edit")
        button = page.locator("#wpSave")
        if button.count():
            text = f"Changed by {who or 'a visitor'}."
            page.fill("#wpTextbox1", text)
            shot(f'Opened the edit page for {title} and typed "{text}"')
            button.click()
            shot("Pressed the save button.")
        else:
            shot(f"Opened the edit page for {title}.")
        done = db("select max(rev_id) from revision") > before
    else:
        page.goto(f"{URL}/index.php?title=Special:MovePage/{title}")
        button = page.locator("button[name=wpMove], input[name=wpMove]")
        if button.count():
            page.fill("input[name=wpNewTitleMain]", f"{title} renamed")
            shot(f'Opened the move page for {title} and typed the new name "{title} renamed".')
            button.first.click()
            shot("Pressed the move button.")
        else:
            shot(f"Opened the move page for {title}.")
        done = db("select count(*) from page where page_title=?", f"{title}_renamed") == 1

    shown = re.sub(r"\s+", " ", page.inner_text("#content"))
    why = sorted(k for k, p in REASONS.items() if re.search(p, shown))
    if done == bool(why):
        raise RuntimeError(f"{s['id']}: saved={done} but the screen says {why}: {shown[:300]}")
    hidden = [k for k in why if not on_screen(page, REASONS[k])]
    if hidden:
        raise RuntimeError(f"{s['id']}: {hidden} is not visible in the screenshot")
    page.context.close()

    data = {"id": s["id"], "scenario": s["description"], "steps": steps}
    (part / "actions.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    part.rename(out)
    return why


def main():
    wanted = set(sys.argv[1:])
    todo = [(s, out) for s, out in load_scenarios() if (not wanted or s["id"] in wanted) and not out.exists()]
    print(f"{len(todo)} to record", flush=True)
    seen_path = SEALED_DIR / "observed.json"
    seen = json.loads(seen_path.read_text()) if seen_path.exists() else {}
    password = (APP / "test_password.txt").read_text()
    log = open(APP / "server.log", "w")
    server = subprocess.Popen([str(PHP), "-S", "127.0.0.1:4000", "-t", str(WIKI)], cwd=WIKI, stdout=log, stderr=log)
    try:
        for _ in range(60):
            if server.poll() is not None:
                raise RuntimeError("the wiki server didn't start; is port 4000 in use?")
            try:
                urllib.request.urlopen(f"{URL}/index.php?title=Special:Version", timeout=60).close()
                break
            except OSError:
                time.sleep(0.5)
        with sync_playwright() as p:
            browser = p.chromium.launch()
            warm = new_page(browser)  # the first loads build stylesheets, which is slow
            for path in ("Volcano", "Volcano&action=edit", "Special:MovePage/Volcano", "Special:UserLogin"):
                warm.goto(f"{URL}/index.php?title={path}", timeout=90000)
            warm.context.close()
            for n, (s, out) in enumerate(todo, 1):
                t = time.time()
                seen[s["id"]] = record(browser, s, out, password)
                seen_path.write_text(json.dumps(dict(sorted(seen.items())), indent=1) + "\n",
                                     encoding="utf-8", newline="\n")
                print(f"{n}/{len(todo)} {s['id']} {time.time() - t:.1f}s", flush=True)
            browser.close()
    finally:
        server.terminate()
        server.wait()
        log.close()


if __name__ == "__main__":
    main()
