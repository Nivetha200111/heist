"""Click through the main expense cases on Odoo's real screens and save a picture of each.

Start `python scripts/setup_odoo.py serve` first. Usage: python scripts/smoke/click_odoo.py <folder for pictures>
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

from try_odoo import PW, URL, Person

OUT = Path(sys.argv[1])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as pw:
        b = pw.chromium.launch()

        def as_person(login):
            for old in b.contexts:  # one person at a time, to save memory
                old.close()
            page = b.new_context(viewport={"width": 1280, "height": 800}).new_page()
            page.goto(f"{URL}/web/login")
            page.fill("input[name=login]", login)
            page.fill("input[name=password]", PW)
            page.click("button[type=submit]")
            page.wait_for_selector(".o_main_navbar")
            page.wait_for_timeout(2500)  # the first sign-in redirects once more, and Odoo never goes idle
            return page

        def look(page, claim, name):
            page.goto(f"{URL}/odoo/action-hr_expense.hr_expense_actions_all/{claim}")
            try:
                page.wait_for_selector(".o_form_view .o_statusbar_status", timeout=15000)
            except Exception:
                pass
            page.wait_for_timeout(700)
            page.screenshot(path=OUT / f"{name}.png")

        def stage(page):
            on = page.locator(".o_statusbar_status .o_arrow_button_current")
            return on.first.inner_text().strip() if on.count() else "no page"

        def press(page, text, name, then):
            """Click, then wait for the claim to reach the stage we expect. If it doesn't, the picture shows what it did."""
            button(page, text).first.click()
            try:
                page.locator(".o_statusbar_status .o_arrow_button_current", has_text=then).wait_for(timeout=15000)
                page.locator(".o_loading_indicator").wait_for(state="hidden", timeout=15000)
            except Exception:
                pass
            page.wait_for_timeout(400)
            page.screenshot(path=OUT / f"{name}.png")

        def button(page, text):
            return page.locator(".o_statusbar_buttons button:visible, .o_control_panel button:visible").get_by_text(text, exact=True)

        people = {n: Person(n) for n in ("newhire", "salesrep", "salesmanager")}
        big, small, over, own = (people["newhire"].claim("Team dinner", 5000), people["salesrep"].claim("Client lunch", 40),
                                 people["salesrep"].claim("Client dinner", 250), people["salesmanager"].claim("Team lunch", 45))
        p = as_person("newhire")
        look(p, big, "1-newhire-before")
        before = stage(p)
        press(p, "Submit", "2-newhire-after", "Approved")
        print("new hire submits $5,000:", before, "->", stage(p))

        p = as_person("salesrep")
        for claim, name in ((small, "3-rep-40"), (over, "4-rep-250-over-limit")):
            look(p, claim, name)
            warn = p.locator(".alert-warning:visible")
            press(p, "Submit", f"{name}-submitted", "Submitted")
            print("sales rep submits", name, "->", stage(p), "| approve button:", button(p, "Approve").count(), "| warning:", " ".join(warn.first.inner_text().split()) if warn.count() else None)

        p = as_person("supportmanager")
        p.goto(f"{URL}/odoo/action-hr_expense.hr_expense_actions_all/{small}")
        p.get_by_text("Access Error").first.wait_for(timeout=20000)
        p.wait_for_timeout(500)
        p.screenshot(path=OUT / "5-wrong-manager.png")
        print("support manager opens the sales rep's claim -> Access Error")

        people["salesmanager"].submit(own)
        p = as_person("salesmanager")
        look(p, own, "6-manager-own-claim")
        print("sales manager on their own claim -> approve button:", button(p, "Approve").count(), "|", stage(p))
        look(p, over, "7-manager-over-limit")
        warn = p.locator(".alert-warning:visible")
        print("sales manager sees:", " ".join(warn.first.inner_text().split()) if warn.count() else None)
        press(p, "Approve", "8-manager-approved-over-limit", "Approved")
        print("sales manager approves $250 over a $100 limit ->", stage(p))
        b.close()


if __name__ == "__main__":
    main()
