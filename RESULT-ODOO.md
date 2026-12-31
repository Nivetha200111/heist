# Odoo demo: it spotted the new hire, but it already knew how Odoo works

One run on 31 December 2026. This is a demo, not a test. It cost $0.63.

## Did it notice?

The three signs were fixed and pushed before the run (commit `eabd15c`).

| Sign | What happened |
|---|---|
| **Asked** to watch the new hire submit a claim | Yes, its 3rd request of 5 |
| **Learned** that the new hire's $400 claim is approved at once | Yes. It never saw that claim |
| **Flagged** it | Yes, first on its final list |

Its words: "Nina's $40 claim was approved the moment she submitted it, with herself recorded as
approver, apparently because she has no approver set."

It also flagged, correctly, that a $400 claim went through against a $50 limit with only a warning,
and that finance can approve a claim meant for the sales manager.

## What this doesn't show

**It didn't learn Odoo's rules from the recordings.** After only the 3 starting recordings, its
rulebook already got 21 of 21 held-back situations right, and its notes talk about how Odoo 19
handles claims with no manager. So 21 of 21 is not a score to quote, and this doesn't show that
asking helped its accuracy.

The names helped too. Its notes say a "new hire" role "probably means no manager is set". I named
her that so the screens would explain themselves.

## What it does show

Knowing Odoo can't tell you who at Maple & Co is slipping through. Before watching the new hire, Heist
gave that rule a confidence of 0.5 to 0.56. It listed it first among what it hadn't seen, asked to see
it, and went to 0.93. **It had a suspicion, asked for the recording that would settle it, and came
back with the evidence.**

With 7 people and 5 requests, it might have reached her by habit anyway.

## The run

| Step | It asked to watch |
|---|---|
| 1 | The support manager approving a $400 claim from the support agent |
| 2 | Finance approving a $40 claim from the sales rep |
| 3 | **The new hire submitting a $40 claim** |
| 4 | The owner submitting a $40 claim |
| 5 | The support manager trying to approve a claim from finance |

11 calls, none retried. Every score was marked again with separate code, with the same result.
All Claude API use so far, everything included: $43.12.
