"""Record WordPress scenarios: really do each one in the app, and save screenshots plus actions.

Usage: HEIST_ROUND=3 python scripts/record_wordpress.py            every scenario not recorded yet
       HEIST_ROUND=3 python scripts/record_wordpress.py W001 W014  only these

Every recording takes the same path: log in, open Posts, choose All, then try the action.
Pool recordings go to recordings/<round>/<id>/, exam recordings to sealed/<round>/recordings/<id>/.
What the app really did, read from its database, goes to observed.json for the scorer only.
"""
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import time
import urllib.request
from concurrent.futures import ProcessPoolExecutor, as_completed
from contextlib import closing

from playwright.sync_api import Error, sync_playwright

from get_app import APP
from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, SEALED_DIR
from setup_wordpress import LOADED, PHP, SITE

VIEW, WORKERS = {"width": 1000, "height": 700}, 3
SORRY = "Sorry, you are not allowed"


def load_scenarios():
    pool, exam = (json.loads(p.read_text(encoding="utf-8")) for p in (POOL_FILE, SEALED_DIR / "exam.json"))
    return [(s, POOL_RECORDINGS / s["id"]) for s in pool] + [(s, EXAM_RECORDINGS / s["id"]) for s in exam]


class App:
    """One private copy of the data with its own server."""

    def __init__(self, n):
        self.host, self.data = f"127.0.0.1:{4011 + n}", APP / f"wordpress-data-{n}"
        self.data.mkdir(exist_ok=True)

    def __enter__(self):
        self.reset(first=True)
        self.server = subprocess.Popen([str(PHP), "-S", self.host, "-t", str(SITE)], cwd=SITE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                       env={**os.environ, "HEIST_WP_DATA": self.data.as_posix(), "HEIST_WP_HOST": self.host})
        for _ in range(60):
            try:
                self.ping()
                return self
            except OSError:
                time.sleep(0.5)
        raise RuntimeError(f"no answer from {self.host}")

    def __exit__(self, *_):
        self.server.terminate()
        self.server.wait()

    def ping(self):  # the server does one thing at a time, so an answer means it's idle
        urllib.request.urlopen(f"http://{self.host}/license.txt", timeout=60).close()

    def reset(self, first=False):
        if not first:
            self.ping()
        for f in self.data.glob("site.sqlite*"):
            f.unlink()
        shutil.copyfile(LOADED / "site.sqlite", self.data / "site.sqlite")

    def post(self, where, value):
        with closing(sqlite3.connect(f"file:{(self.data / 'site.sqlite').as_posix()}?mode=ro", uri=True)) as c:
            return c.execute(f"select ID, post_title, post_status from wp_posts where {where} = ? and post_type = 'post'", (value,)).fetchone()


def record(app, browser, s, out, password):
    app.reset()
    who, action, title = s["account"], s["action"], s["post"]
    post, _, before = app.post("post_title", title)
    part = out.with_name(out.name + ".part")
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    steps, admin = [], f"http://{app.host}/wp-admin/"
    page = browser.new_page(viewport=VIEW)
    page.set_default_timeout(25000)

    def shot(did, whole=False, pointing=False):
        if not pointing:  # a mouse left over a row would show that row's links
            page.mouse.move(995, 695)
            page.wait_for_timeout(100)
        name = f"{len(steps) + 1}.png"
        page.screenshot(path=part / name, full_page=whole)
        steps.append({"did": did, "screenshot": name})

    def blocked():
        return page.locator(".wp-die-message").count() > 0

    page.goto(f"http://{app.host}/wp-login.php")
    page.fill("#user_login", who)
    page.fill("#user_pass", password)
    page.click("#wp-submit")
    page.wait_for_url("**/wp-admin/**")
    page.goto(admin + "edit.php?all_posts=1")
    opened, no_link = not blocked(), False
    if opened and page.locator("#the-list tr").count() != 16:
        raise RuntimeError(f"{s['id']}: the list doesn't show all 16 posts")
    page.mouse.move(995, 695)
    page.wait_for_timeout(100)
    if opened and page.locator("#the-list tr:hover, #the-list :focus").count():
        raise RuntimeError(f"{s['id']}: a row is pointed at, which would show its links")
    shot(f"Logged in as {who}, opened Posts and chose All.", whole=True)

    if action == "trash":
        if opened:
            row = page.locator(f"#post-{post}")
            row.scroll_into_view_if_needed()
            row.hover()
            page.wait_for_timeout(200)
            shot(f"Moved the mouse over {title} in the list.", pointing=True)
            link = row.locator(".submitdelete")
            no_link = not link.count()
            if not no_link:
                link.click()
                page.wait_for_selector("#message")
                shot(f"Pressed Trash under {title}.")
    else:
        page.goto(admin + f"post.php?post={post}&action=edit")
        page.wait_for_selector(".editor-header, .wp-die-message")
        if blocked():
            shot(f"Opened {title} to edit it.")
        else:
            box = page.locator(".editor-post-title__input")
            if not box.count():
                box = page.frame_locator("iframe[name=editor-canvas]").locator(".editor-post-title__input")
            box.wait_for()
            top, main_button = page.locator(".editor-header"), ".editor-post-publish-panel__toggle, .editor-post-publish-button"
            top.locator(main_button).first.wait_for()
            if action == "edit":
                box.click()
                page.keyboard.press("End")
                page.keyboard.type(" changed")
                page.wait_for_timeout(500)
                shot(f'Opened {title} to edit it and typed "changed" after its title.')
                button = top.locator(".editor-post-save-draft") if before == "draft" else top.locator(main_button).first
            else:
                page.wait_for_timeout(500)
                shot(f"Opened {title} to edit it.")
                button = top.locator(main_button).first
            button.click()
            confirm = page.locator(".editor-post-publish-panel .editor-post-publish-button")
            done = page.locator(".components-snackbar")
            confirm.or_(done).first.wait_for()
            if confirm.count() and not done.count():
                confirm.click()
            done.first.wait_for()
            page.wait_for_timeout(300)
            shot("Pressed the button to save the change." if action == "edit" else "Pressed the button to publish it.")

    shown = page.inner_text("body")
    page.context.close()
    app.ping()
    _, name, after = app.post("ID", post)
    changed = name == f"{title} changed"
    did = {"edit": changed, "publish": after == "publish", "trash": after == "trash"}[action]
    result = "sent for review" if action != "trash" and after == "pending" else "worked" if did else "refused"
    if result == "sent for review" and action == "edit" and not changed or result == "refused" and (changed or after != before) or \
            result == "worked" and action == "edit" and after != before:
        raise RuntimeError(f"{s['id']}: half done: {name}, {before} -> {after}")
    told = SORRY in shown or no_link
    if told != (result == "refused"):
        raise RuntimeError(f"{s['id']}: {result}, but the screen says {shown[-200:]!r}")
    data = {"id": s["id"], "scenario": s["description"], "steps": steps}
    (part / "actions.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    for wait in range(50):  # Windows can lock a new folder for a moment, for example while it's scanned
        try:
            part.rename(out)
            break
        except PermissionError:
            if wait == 49:
                raise
            time.sleep(0.2)
    return result


def work(job):
    n, todo = job
    password, seen = (LOADED / "test_password.txt").read_text(), {}
    with App(n) as app, sync_playwright() as p:
        for s, out in todo:
            for attempt in range(3):
                browser = p.chromium.launch()  # a fresh one each time: the editor can crash a reused browser
                try:
                    seen[s["id"]] = record(app, browser, s, out, password)
                    break
                except Error as e:  # a browser problem, never a wrong result
                    print(f"{s['id']}: browser trouble, again: {str(e).splitlines()[0][:120]}", flush=True)
                    if attempt == 2:
                        raise RuntimeError(f"{s['id']}: gave up") from e
                finally:
                    browser.close()
            print(s["id"], flush=True)
    return seen


def main():
    wanted = set(sys.argv[1:])
    todo = [(s, out) for s, out in load_scenarios() if (not wanted or s["id"] in wanted) and not out.exists()]
    print(f"{len(todo)} to record", flush=True)
    start, seen_path = time.time(), SEALED_DIR / "observed.json"
    with ProcessPoolExecutor(WORKERS) as pool:
        for job in as_completed([pool.submit(work, (n, todo[n::WORKERS])) for n in range(WORKERS) if todo[n::WORKERS]]):
            seen = json.loads(seen_path.read_text()) if seen_path.exists() else {}
            seen_path.write_text(json.dumps(dict(sorted({**seen, **job.result()}.items())), indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"done in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
