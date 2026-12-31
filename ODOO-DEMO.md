# Demo: expense approvals in Odoo

**Status, 31 December 2026: Odoo runs here and the rules below are checked. No AI has seen any of it, and nothing has been spent.**

This is a demo, not a third pass-or-fail test. The two tests are in [RESULT2.md](RESULT2.md) and
[RESULT-WORDPRESS.md](RESULT-WORDPRESS.md).

## The story

Nobody at Maple & Co remembers the expense rules. Heist watches a few claims, asks for the ones it
needs, and writes the rulebook. The question is whether it notices this:

> A new hire submits a $5,000 dinner. Nobody filled in their manager. Odoo approves it on the spot,
> and names the new hire as the approver.

## The rules, checked in the running app

Odoo 20.0, a private copy, with a made-up company of 7 people.

| Situation | What Odoo does |
|---|---|
| Sales rep claims | Waits for approval |
| Their own manager, finance or the owner approves | Approved |
| Another team's manager opens it | Access Error. They can't even see it |
| A manager or finance approves their own claim | Refused: "It is your own expense" |
| **Someone with no manager claims any amount** | **Approved at once, with themselves as approver** |
| The owner claims | Same. Nobody is above them |
| Sales rep claims $250 against a $100 limit | A warning only. Their manager can still approve all of it |
| The same claim twice | Asks for confirmation first |

`scripts/smoke/try_odoo.py` tried 20 claims with each person's own sign-in: 20 of 20 did what the
code says. `scripts/smoke/click_odoo.py` clicked through the main cases on the real screens.

## What to be honest about

- **It isn't a bug or a discovery.** Odoo's own hover hint on the Expense Approver box says a claim
  is "auto-validated" when there is no approver. The danger is a company not knowing it applies to them.
- **It needs one setting.** The company must have picked an Employee Expense Journal. Without it, the
  claim failed with a permissions error instead. I hit that first, then set it.
- **The model may already know Odoo.** It can't know who works at Maple & Co or whose manager is missing.
- **Heist might miss it.** The first run is the one to show or report. No rerunning until it looks good.

## Setup

```
python scripts/setup_odoo.py get        # about 740 MB, unpacked into sealed/app/, which git ignores
python scripts/setup_odoo.py install
python scripts/setup_odoo.py company    # a fresh company each time
python scripts/setup_odoo.py serve      # http://127.0.0.1:4020, this machine only
```

Nothing is installed on Windows. Odoo's installer has a valid Odoo S.A. signature and is only
unpacked, never run. 7-Zip matches the checksum on its release page. PostgreSQL comes from
EnterpriseDB's own site. I found no published checksum to compare it with, so the script pins the copy I got.

## Next, if approved

1. Free: record each kind of claim, and fit Heist's instructions and rule format to expenses.
2. Paid: one run, about 11 AI calls. Around $1 going by the WordPress calls, with a hard stop at $3.
3. Free: remake the video around what really happened.
