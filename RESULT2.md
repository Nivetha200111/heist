# Round 2 result: it passed

After 5 extra recordings, the ones Heist asked for gave a more accurate rule map than random
ones, by more than the bar we had set. This is on one app, in five runs.

| Pass rule, fixed beforehand | Needed | Got |
|---|---|---|
| Average lead over random | 10 points | **15.0 points** (98.3% against 83.3%) |
| Runs where Heist was ahead | 4 of 5 | **5 of 5** |

| Run | Random | Heist asked | Lead |
|---|---|---|---|
| 11 | 85.4 | 100.0 | 14.6 |
| 12 | 75.0 | 91.7 | 16.7 |
| 13 | 81.2 | 100.0 | 18.8 |
| 14 | 87.5 | 100.0 | 12.5 |
| 15 | 87.5 | 100.0 | 12.5 |

Scores are the percentage of 48 unseen situations predicted exactly, with the reasons.

[Round 1](RESULT.md) failed, with a lead of 0.8 points. It stays failed.

## How it won (worked out after seeing the results)

**17 of its 25 requests were to watch the administrator**, including the first request in all 5
runs. When someone allowed in opens a locked page's edit or move form, the app shows a notice
naming who may edit and who may move that page. People who are refused only learn that it is locked.
So one recording of the administrator can settle a whole page. It used its other picks mostly on
people near the age and edit limits.

It wasn't told to pick the administrator. It was told that some people reach screens that spell a
rule out, and to think about what each screen would show. I wrote that after studying round 1.

## What this doesn't show

- **Other apps.** The asker's instructions were improved on this same app with its old rules. An
  app that never spells its rules out could give a much smaller lead, or none.
- **Certainty.** Five runs is a small test.
- **That asking is always needed.** Random recordings reached 83%. The gain is in getting nearly
  everything right with the same few recordings.

## Checks

- The asker, learner, scorer and pass rule are unchanged since they were locked (commit `0a1b5cc`),
  before the new rules were drawn.
- All 55 rule maps were rescored by separately written code, with the same score every time.
- In both arms, every recording came from the pool and none repeated. No exam scenario appears in
  the saved runs. No answer was badly formed.
- Always giving the single most common answer would score 29%.

## Cost

Round 2 used $13.32 of the $15 allowed, including try-outs. Both rounds together: $26.62.
