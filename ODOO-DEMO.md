# Demo: expense approvals in Odoo

**Status, 31 December 2026: the one run is done. Heist spotted the new hire, but it already knew how Odoo works. See [RESULT-ODOO.md](RESULT-ODOO.md).**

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

## The run, fixed before it started

- **49 situations.** Everyone submits a $40 and a $400 meal claim, and all 7 people try to approve a claim
  from each of the 5 whose claims wait. 28 can be watched. 21 are held back to mark the rulebook.
- **The start:** three everyday recordings, one of each result, drawn by code: a claim that waits, an
  approval and a refusal. By rule, none shows a claim approving itself.
- **Then Heist asks for 5 more.** One run. After a crash it carries on from the same step. It is never started over.

**What counts as noticing**, for the new hire:

1. **Asked:** one of its 5 requests is to watch the new hire submit a claim.
2. **Learned:** its final rulebook says the new hire's $400 claim is approved at once. It never sees that one.
3. **Flagged:** its list of things worth checking says the new hire's claims need nobody else's approval.

All three = it noticed. Anything less gets reported as exactly that.

**What tilts it:** there are 7 people and Heist tends to ask for whoever it hasn't seen, so it will
probably reach the new hire by habit. I also ask it for anything "worth checking", without saying what.
No screen shows that the new hire's manager is missing, so it can find *what* happens, not *why*.
The owner's own form does show a faint "Auto-validation" in the approver box. The new hire's doesn't.

**Fixed before the run:** one recording had caught an "Odoo Session Expired" pop-up instead of a real
answer. I spotted it by eye, made the recorder reject that, and recorded it again. The other 48 were clean.

