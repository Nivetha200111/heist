"""Try edits, publishing and trashing in the real WordPress as five made-up users. No model.

Each attempt starts from the same data in a fresh browser. The result on screen and in the
database must both match what WordPress's own permission code says.
Usage: python scripts/setup_wordpress.py && python scripts/smoke/try_wordpress.py [name of one user]
"""
import json
import os
import secrets
import shutil
import sqlite3
import subprocess
import sys
import time
from contextlib import closing
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import setup_wordpress as w

U, OUT, DB, SEEDED = f"http://{w.HOST}/wp-admin/", w.APP / "checks" / "wordpress", w.DATA / "site.sqlite", w.APP / "snapshots" / "wordpress-smoke.sqlite"
TRIES = [t.split() for t in """Ann edit Comet|Ann edit Harbour|Ann edit Lantern|Ben edit Lantern|Ben edit Orchid|Cal edit Comet|Cal edit Orchid|Dee edit Comet
|Ann publish Harbour|Ben publish Orchid|Cal publish Harbour|Admin publish Orchid|Ann trash Harbour|Ann trash Comet|Cal trash Lantern|Dee trash Comet|Ben trash Orchid""".replace("\n", "").split("|")]


def fresh(source):
    for f in w.DATA.glob("site.sqlite*"):
        f.unlink()
    shutil.copyfile(source, DB)


def saved(post):
    with closing(sqlite3.connect(f"file:{DB.as_posix()}?mode=ro", uri=True)) as c:
        return c.execute("select post_title, post_status from wp_posts where ID = ?", (post,)).fetchone()


def attempt(g, action, title, post):
    """Returns what the screen showed."""
    if action == "trash":
        g.goto(U + "edit.php?all_posts=1")
        if g.locator(".wp-die-message").count():
            return g.locator(".wp-die-message").inner_text()
        row = g.locator(f"#post-{post}"); row.hover()
        link = row.locator(".submitdelete")
        if not link.count():
            return "no Trash link"
        link.click(); g.wait_for_selector("#message")
        return g.locator("#message").inner_text().split("\n")[0]
    g.goto(U + f"post.php?post={post}&action=edit")
    g.wait_for_selector(".editor-header, .wp-die-message", timeout=20000)
    if g.locator(".wp-die-message").count():
        return g.locator(".wp-die-message").inner_text()
    bar = g.locator(".editor-header")
    if action == "edit":
        box = g.locator(".editor-post-title__input")
        if not box.count():
            box = g.frame_locator("iframe[name=editor-canvas]").locator(".editor-post-title__input")
        box.click(); g.keyboard.press("End"); g.keyboard.type(" changed")
        save = bar.get_by_role("button", name="Save", exact=False)
        if save.count():
            save.first.click()
        else:  # may edit but not publish: the only button is Submit for Review
            bar.locator(".editor-post-publish-panel__toggle, .editor-post-publish-button").first.click()
            panel = g.locator(".editor-post-publish-panel .editor-post-publish-button")
            g.wait_for_timeout(1000)
            if panel.count():
                panel.click()
    else:
        bar.locator(".editor-post-publish-panel__toggle, .editor-post-publish-button").first.click()
        g.locator(".editor-post-publish-panel .editor-post-publish-button").click()
    g.wait_for_selector(".components-snackbar", timeout=15000)
    return g.locator(".components-snackbar").first.inner_text().split("\n")[0]


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    fresh(w.CLEAN / "site.sqlite")
    password = secrets.token_urlsafe(12)
    r = w.php(Path(__file__).with_name("wordpress.php"), capture_output=True, text=True, check=True, env={**os.environ, "HEIST_PASSWORD": password})
    d = json.loads(r.stdout); shutil.copyfile(DB, SEEDED); good = 0
    tries = [t for t in TRIES if len(sys.argv) < 2 or sys.argv[1] == t[0]]
    for n, (who, action, title) in enumerate(tries):
        for again in range(2):
            fresh(SEEDED); t = time.time()
            server = subprocess.Popen([str(w.PHP), "-S", w.HOST, "-t", str(w.SITE)], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            try:
                with sync_playwright() as p:
                    b = p.chromium.launch(); g = b.new_page(viewport={"width": 1000, "height": 700}); g.set_default_timeout(20000)
                    g.goto(f"http://{w.HOST}/wp-login.php")
                    g.fill("#user_login", who); g.fill("#user_pass", password if who != "Admin" else (w.APP / "wordpress_password.txt").read_text()); g.click("#wp-submit"); g.wait_for_url("**/wp-admin/**")
                    shown = attempt(g, action, title, d["posts"][title]); g.screenshot(path=OUT / f"{n:02}-{who}-{action}-{title}.png"); b.close()
                break
            except Error as e:
                shown = "STOPPED: " + str(e).split("\n")[0]
            finally:
                server.terminate(); server.wait()
        name, status = saved(d["posts"][title])
        before = d["status"][title]
        did = {"edit": name.endswith("changed"), "publish": status == "publish", "trash": status == "trash"}[action]
        result = "worked" if did else "refused"
        if action != "trash" and status == "pending":
            result = "sent for review"
        can = d["can"][who][title]  # from WordPress's own permission code
        want = "worked" if can[action] else "refused"
        if action == "publish" and can["edit"] and not can["publish"] or action == "edit" and before == "publish" and can["edit"] and not can["publish"]:
            want = "sent for review"  # a published post goes offline when someone without the right to publish saves it
        ok = result == want and not shown.startswith("STOPPED"); good += ok
        line = f"{'ok ' if ok else 'BAD'} {who} {action} {title}: {result}; screen: {shown[:70]}; saved: {name}, {status}; {time.time() - t:.0f}s{' (2nd go)' if again else ''}"
        print(line, flush=True)
    print(f"{good} of {len(tries)} did what WordPress's own code says")


if __name__ == "__main__":
    main()
