"""Record the Odoo demo's situations: really do each one, and save screenshots plus actions.

Usage: HEIST_ROUND=4 python scripts/record_odoo.py            every situation not recorded yet
       HEIST_ROUND=4 python scripts/record_odoo.py E001 E014  only these

Run `python scripts/setup_odoo.py company` first. Uses the Odoo that `serve` is running, or starts one.
Pool recordings go to recordings/odoo/<id>/, exam ones to sealed/odoo/recordings/<id>/.
What Odoo really saved goes to observed.json for the scorer only.
"""
import json
import shutil
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import Error, sync_playwright

import setup_odoo
from rounds import EXAM_RECORDINGS, POOL_FILE, POOL_RECORDINGS, ROOT, SEALED_DIR
from rule_map_odoo import facts

sys.path.insert(0, str(ROOT / "scripts" / "smoke"))
VIEW, URL = {"width": 1000, "height": 700}, f"http://127.0.0.1:{setup_odoo.PORT}"
LOGIN = {"Olivia": "owner", "Frank": "finance", "Sara": "salesmanager", "Tom": "supportmanager", "Raj": "salesrep", "Uma": "supportagent", "Nina": "newhire"}
STAGE = ".o_statusbar_status .o_arrow_button_current"


def answers():
    try:
        urllib.request.urlopen(f"{URL}/web/login", timeout=60).close()
        return True
    except OSError:
        return False


def login(person):
    return LOGIN[person.split()[0]]


def psql(sql):
    out = subprocess.run([str(setup_odoo.PG / "psql.exe"), "-h", "127.0.0.1", "-p", str(setup_odoo.DB_PORT), "-U", "odoo", "-d", setup_odoo.DB, "-v", "ON_ERROR_STOP=1",
                          "-tAqc", sql], env=setup_odoo.pg_env(), capture_output=True, text=True, check=True, **setup_odoo.QUIET)
    return out.stdout.strip()


def wipe():
    """Leave no trace of the last recording: no old claims, to-dos or messages."""
    psql("""begin;
delete from mail_activity where res_model in ('hr.expense', 'account.move');
delete from mail_message where model in ('hr.expense', 'account.move');
update hr_expense set account_move_id = null;
delete from account_move;
delete from hr_expense;
commit""")
    left = psql("select (select count(*) from hr_expense) + (select count(*) from account_move) + (select count(*) from mail_activity)")
    if left != "0":
        raise RuntimeError(f"{left} old records are still there")


def sign_in(page, person, wait=25000):
    page.goto(f"{URL}/web/login")
    page.fill("input[name=login]", login(person))
    page.fill("input[name=password]", setup_odoo.secret("odoo_test_password.txt"))
    page.click("button[type=submit]")
    page.wait_for_selector(".o_main_navbar", timeout=wait)
    page.wait_for_timeout(2500)  # Odoo redirects once more after signing in


def record(browser, people, s, out):
    f = facts(s)
    wipe()
    claimant, person = people[login(f["claimant"])], f["approver"] or f["claimant"]
    part = out.with_name(out.name + ".part")
    shutil.rmtree(part, ignore_errors=True)
    part.mkdir(parents=True)
    steps = []
    page = browser.new_page(viewport=VIEW)
    page.set_default_timeout(25000)

    def shot(did):
        page.mouse.move(995, 400)
        page.locator(".o_loading_indicator").wait_for(state="hidden")
        page.wait_for_timeout(500)
        name = f"{len(steps) + 1}.png"
        page.screenshot(path=part / name)
        steps.append({"did": did, "screenshot": name})

    def press(label):
        """Press a button at the top of the claim, and wait for the claim to reach its next stage."""
        before = page.locator(STAGE).inner_text()
        page.locator(".o_statusbar_buttons").get_by_role("button", name=label, exact=True).click()
        page.wait_for_function("([css, old]) => { const e = document.querySelector(css); return e && e.innerText.trim() !== old.trim() || document.querySelector('.modal') }", arg=[STAGE, before])
        shot(f"Pressed {label}.")

    sign_in(page, person)
    if f["action"] == "submit":
        page.goto(f"{URL}/odoo/action-hr_expense.hr_expense_actions_my_all/new")
        page.locator("[name=name] input, [name=name] textarea").first.fill("Meal")
        product = page.locator("[name=product_id] input")
        product.fill("Meals")
        page.locator(".o-autocomplete--dropdown-menu").get_by_text("Meals", exact=True).first.click()
        total = page.locator("[name=total_amount_currency] input")
        total.fill(str(f["amount"]))
        total.press("Tab")
        page.wait_for_timeout(1200)
        shot(f"Logged in as {person} and filled in a new ${f['amount']} meal claim.")
        press("Submit")
    else:
        claim = claimant.claim("Meal", f["amount"])
        claimant.submit(claim)
        for again in range(3):
            page.goto(f"{URL}/odoo/action-hr_expense.hr_expense_actions_all/{claim}")
            try:
                page.locator(f"{STAGE}, .modal").first.wait_for(timeout=12000)
                break
            except Error:
                if again == 2:
                    raise
        shot(f"Logged in as {person} and opened the claim.")
        button = page.locator(".o_statusbar_buttons").get_by_role("button", name="Approve", exact=True)
        if not page.locator(".modal").count() and button.count():
            press("Approve")
    shown, popup, stage = page.inner_text("body"), page.locator(".modal").count(), page.locator(STAGE).count()
    if "Session Expired" in shown or (popup and "Access Error" not in shown) or not (popup or stage):
        raise Error(f"not a real answer on screen: {' '.join(shown.split())[-120:]}")  # recorded again from the start
    page.context.close()
    if "already exists" in shown or "REF000" in shown:
        raise RuntimeError(f"{s['id']}: a duplicate warning or Odoo's sample claims are on screen")
    rows = psql("select state, total_amount from hr_expense").splitlines()
    if len(rows) != 1 or float(rows[0].split("|")[1]) != f["amount"]:
        raise RuntimeError(f"{s['id']}: saved {rows}")
    state = rows[0].split("|")[0]
    result = {"submitted": "refused" if f["action"] == "approve" else "waiting", "approved": "approved"}[state]
    pressed = steps[-1]["did"].startswith("Pressed")
    if pressed != (result != "refused") or ("Access Error" in shown) and pressed:
        raise RuntimeError(f"{s['id']}: saved as {result}, but the screens say otherwise")
    data = {"id": s["id"], "scenario": s["description"], "steps": steps}
    (part / "actions.json").write_text(json.dumps(data, indent=1) + "\n", encoding="utf-8", newline="\n")
    for wait in range(50):  # Windows can lock a new folder for a moment
        try:
            part.rename(out)
            break
        except PermissionError:
            if wait == 49:
                raise
            time.sleep(0.2)
    return result


def main():
    from try_odoo import Person
    wanted, seen_path = set(sys.argv[1:]), SEALED_DIR / "observed.json"
    pool, exam = (json.loads(p.read_text(encoding="utf-8")) for p in (POOL_FILE, SEALED_DIR / "exam.json"))
    todo = [(s, base / s["id"]) for part, base in ((pool, POOL_RECORDINGS), (exam, EXAM_RECORDINGS)) for s in part]
    todo = [(s, out) for s, out in todo if (not wanted or s["id"] in wanted) and not out.exists()]
    print(f"{len(todo)} to record", flush=True)
    start = time.time()
    with setup_odoo.database():
        server = None
        if not answers():
            cmd, kw = setup_odoo.odoo("server", "-d", setup_odoo.DB)
            server = subprocess.Popen(cmd, **kw)
        try:
            while not answers():
                time.sleep(1)
            people = {n: Person(n) for n in LOGIN.values()}
            with sync_playwright() as p:  # a new company builds its first page slowly, so get that over with
                browser = p.chromium.launch()
                sign_in(browser.new_page(), "Olivia (Owner)", 90000)
                browser.close()
            for s, out in todo:
                for attempt in range(3):
                    try:
                        with sync_playwright() as p:  # everything fresh each time: a long-lived browser ran out of memory
                            browser = p.chromium.launch()
                            result = record(browser, people, s, out)
                            browser.close()
                        break
                    except RuntimeError:  # a wrong result or a dirty screen: never try that again quietly
                        raise
                    except Exception as e:  # browser trouble
                        print(f"{s['id']}: browser trouble, again: {(str(e).splitlines() or [''])[0][:140]}", flush=True)
                        if attempt == 2:
                            raise
                seen = json.loads(seen_path.read_text()) if seen_path.exists() else {}
                seen_path.write_text(json.dumps(dict(sorted({**seen, s["id"]: result}.items())), indent=1) + "\n", encoding="utf-8", newline="\n")
                print(s["id"], flush=True)
            wipe()
        finally:
            if server:
                server.terminate()
                server.wait()
    print(f"done in {time.time() - start:.0f}s")


if __name__ == "__main__":
    main()
