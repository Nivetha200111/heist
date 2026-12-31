# The made-up company. Run by scripts/setup_odoo.py company, inside Odoo's own shell.
# Everyone is named with their job, so a screenshot explains itself. All addresses are example.com.
import os
import sys

pw = os.environ["HEIST_PW"]
admin = env["res.users"].browse(2)
admin.password = pw
co = env.company
co.name = "Maple & Co"
# An ordinary Expenses setting. Without it, a claim that should approve itself fails instead, because
# Odoo looks the journal up with the claimant's own access (seen on 2026-12-31, see ODOO-DEMO.md).
co.expense_journal_id = env["account.journal"].search([("type", "=", "purchase"), ("company_id", "=", co.id)], limit=1)
group = lambda x: env.ref(f"hr_expense.group_hr_expense_{x}").id
Dept, Job, Emp = env["hr.department"], env["hr.job"], env["hr.employee"]
dept = {d: Dept.create({"name": d}) for d in ("Sales", "Support", "Finance")}

PEOPLE = {  # login: (name, job, team, what they may approve, manager)
    "owner": ("Olivia (Owner)", "Owner", None, "manager", None),
    "finance": ("Frank (Finance)", "Accountant", "Finance", "user", "owner"),
    "salesmanager": ("Sara (Sales manager)", "Sales manager", "Sales", "team_approver", "owner"),
    "supportmanager": ("Tom (Support manager)", "Support manager", "Support", "team_approver", "owner"),
    "salesrep": ("Raj (Sales rep)", "Sales rep", "Sales", None, "salesmanager"),
    "supportagent": ("Uma (Support agent)", "Support agent", "Support", None, "supportmanager"),
    "newhire": ("Nina (New hire)", "New hire", None, None, None),  # nobody filled in their manager
}
emp = {}
for login, (name, job, team, may, boss) in PEOPLE.items():
    user = env["res.users"].with_context(no_reset_password=True).create({
        "name": name, "login": login, "password": pw, "email": f"{login}@example.com",
        "group_ids": [(6, 0, [env.ref("base.group_user").id] + ([group(may)] if may else []))]})
    emp[login] = Emp.create({
        "name": name, "user_id": user.id, "work_email": user.email, "job_id": Job.create({"name": job}).id,
        "department_id": dept[team].id if team else False, "parent_id": emp[boss].id if boss else False})
dept["Sales"].manager_id = emp["salesmanager"]
dept["Support"].manager_id = emp["supportmanager"]
dept["Finance"].manager_id = emp["finance"]

meals = env["product.product"].create({
    "name": "Meals", "can_be_expensed": True, "type": "service", "standard_price": 0, "supplier_taxes_id": [(5,)],
    "expense_job_position_limit_ids": [
        (0, 0, {"job_ids": [(6, 0, emp["salesrep"].job_id.ids)], "limit_amount": 100}),
        (0, 0, {"limit_amount": 50})]})
env["product.product"].search([("can_be_expensed", "=", True), ("id", "!=", meals.id)]).write({"can_be_expensed": False})
env["res.users"].search([]).write({"odoobot_state": "disabled"})  # no welcome chat over the screen
env.cr.commit()
print("company ready:", len(emp), "people, currency", co.currency_id.name, "chart", co.chart_template, file=sys.stderr)
