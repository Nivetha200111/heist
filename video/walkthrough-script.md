# The demonstration video's script

Written for two viewers: a recruiter, who gives it about 20 seconds, and a lead AI engineer, who
looks for what was measured and what wasn't. Two test readers went through a draft in those roles.
Both wanted the finding first and the evidence before the company uses, so that's the order.

Voice: Mia Moore (ElevenLabs, an AI voice), one take, sped up 12%.
Made by `video/make_walkthrough.py`. Every number on screen is read from the saved runs.

| Screen | Words |
|---|---|
| What it found | I left one setting empty in a test company's expense software. An AI agent watched a few ordinary claims, then asked to see the new hire's. It was approved, by the new hire. I built that agent. It's called Heist. |
| What it does, and how it scored | Heist watches recordings of an app, works out who is allowed to do what, and chooses what to watch next. I scored its predictions on situations it had never seen. Choosing its own recordings, it got ninety-eight percent right. With random ones, eighty-three. |
| Step 1: record | A Playwright script plays each person in Odoo, and saves screenshots and a log. Twenty-one situations are kept hidden from it, to test it later. |
| Step 2: learn | Claude Opus reads three recordings and returns rules as JSON. For the new hire, it reports a confidence of zero point five. |
| Step 3: choose | Then it chooses. It estimates how much each option would settle, and picks the new hire's claim. |
| What the new recording shows | Approved at once, by the new hire. Its confidence goes to zero point nine three, and it flags the gap. |
| The catch | Now the catch. I planted that gap, and Claude already knows Odoo. It scored twenty-one out of twenty-one before asking anything. So this run shows how Heist works, not that asking helps. |
| The test | For evidence, I used the software behind Wikipedia, with rules picked at random by code. Both versions start with the same three recordings. One gets five more at random. The other chooses. Plain code then marks their predictions on forty-eight situations neither has watched. |
| Two rounds | The pass mark came first: ten points ahead, in four runs of five. Round one failed: eighty-five against eighty-four. The part that chooses never saw a screenshot. I changed several things at once, so I can't say which mattered. On fresh rules: ninety-eight against eighty-three, ahead in all five runs. |
| WordPress | On WordPress, the bar was five points. Ten runs: eighty-one against seventy-one. But it mostly won by watching whichever user group it hadn't seen yet. A simple rule with no AI might do as well, and I haven't tested that. About one answer in five is still wrong. |
| Where a company could use it | Where could a company use this? Finding gaps in who can approve what is the use I've shown, in a test company. Mapping an old system before replacing it, and checking an account before an AI agent gets it, are ideas I haven't tested. |
| Every test so far | Every run is in this table, including the ones that don't count. All the Claude calls cost about forty-three dollars. |
| What's in the project | That's Heist: an agent that chooses what to watch, three apps recorded by script, tests with the pass mark set first, and the failure kept in. Next: a simple baseline, and an app the model doesn't know. Full results are linked in the post. |

## What the test readers would still challenge

- Round 2's instructions were improved on the same app, with its old rules. The video says so on screen, not in the voice.
- Five runs per round is a small test.
- Random recordings are a weak opponent. A rule with no AI that watches the least-seen group hasn't been tried.
- The confidence figures are the model's own. Nobody has checked how often a 0.9 is right.
- The Odoo gap was planted, and there's no run with nothing planted to show it stays quiet.
- Several things changed between round 1 and round 2, and none was tested on its own.
