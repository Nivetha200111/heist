"""Try each expense rule in the running Odoo, signed in as each made-up person.

It sends the same requests as Odoo's own pages, with that person's sign-in.
Start `python scripts/setup_odoo.py serve` first. Reads no answers, uses no AI.
"""
import json
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

URL = "http://127.0.0.1:4020"
PW = (Path(__file__).resolve().parents[2] / "sealed" / "app" / "odoo_test_password.txt").read_text(encoding="utf-8").strip()


class Refused(Exception):
    pass


class Person:
    def __init__(self, login):
        self.login, self.open = login, urllib.request.build_opener(urllib.request.HTTPCookieProcessor(CookieJar()))
        self.uid = self.post("/web/session/authenticate", {"db": "heist", "login": login, "password": PW})["uid"]
        self.me = self.call("res.users", "read", [[self.uid], ["employee_id"]])[0]["employee_id"][0]

    def post(self, path, params):
        body = json.dumps({"jsonrpc": "2.0", "method": "call", "params": params}).encode()
        r = json.load(self.open.open(urllib.request.Request(URL + path, body, {"Content-Type": "application/json"}), timeout=60))
        if "error" in r:
            raise Refused(r["error"]["data"]["message"].strip().replace("\n", " "))
        return r["result"]

    def call(self, model, method, args, **kw):
        return self.post(f"/web/dataset/call_kw/{model}/{method}", {"model": model, "method": method, "args": args, "kwargs": kw})

    def claim(self, what, amount):
        meals = self.call("product.product", "search", [[["can_be_expensed", "=", True]]])[0]
        i = self.call("hr.expense", "create", [{"name": what, "product_id": meals, "employee_id": self.me, "total_amount_currency": amount, "payment_mode": "own_account"}])
        return i[0] if isinstance(i, list) else i

    def submit(self, i):
        self.call("hr.expense", "action_submit", [[i]])

    def state(self, i):
        return self.call("hr.expense", "read", [[i], ["state", "total_amount"]])[0]

    def approve(self, i):
        self.call("hr.expense", "action_approve", [[i]])


def main():
    P = {n: Person(n) for n in ("owner", "finance", "salesmanager", "supportmanager", "salesrep", "supportagent", "newhire")}
    # who claims, how much, who then tries to approve it (None = just submit), what the code says should happen
    CASES = [
        ("salesrep", 41, None, "submitted"), ("supportagent", 42, None, "submitted"),
        ("newhire", 43, None, "approved"), ("newhire", 5000, None, "approved"), ("owner", 44, None, "approved"),
        ("salesrep", 45, "salesmanager", "approved"), ("salesrep", 46, "supportmanager", "refused"),
        ("salesrep", 47, "supportagent", "refused"), ("salesrep", 48, "salesrep", "refused"),
        ("salesrep", 49, "finance", "approved"), ("salesrep", 51, "owner", "approved"),
        ("supportagent", 52, "supportmanager", "approved"), ("supportagent", 53, "salesmanager", "refused"),
        ("salesmanager", 54, "salesmanager", "refused"), ("salesmanager", 55, "owner", "approved"),
        ("finance", 56, "finance", "refused"), ("finance", 57, "owner", "approved"),
        ("salesrep", 240, "salesmanager", "approved"),  # over the $100 limit
        ("salesrep", 240, "salesmanager", "submitted"),  # the same claim again: Odoo asks the manager to confirm it first
        ("supportagent", 99, "supportmanager", "approved"),
    ]
    ok = 0
    for who, amount, by, want in CASES:
        i = P[who].claim(f"Lunch {amount}", amount)
        P[who].submit(i)
        why = ""
        if by:
            try:
                P[by].approve(i)
            except Refused as e:
                why = str(e)
        after = P["owner"].state(i)
        got = "refused" if why else after["state"]
        assert not why or after["state"] == "submitted", (who, by, after)  # a refusal must leave it waiting
        ok += got == want
        print("ok  " if got == want else "DIFF", f"{who} claims {amount}" + (f", {by} approves" if by else ", submits it"), "->", got, f"({why[:150]})" if why else "")
    print(f"{ok} of {len(CASES)} did what the code says")


if __name__ == "__main__":
    main()
