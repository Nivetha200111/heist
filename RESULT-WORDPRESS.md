# WordPress result: it passed

After 5 extra recordings, the ones Heist asked for gave a more accurate rule map than random
ones, by more than the bar I had set. But almost all of the win can be put down to one simple habit (below).

| Pass rule, fixed beforehand | Needed | Got |
|---|---|---|
| Average lead over random | 5 points | **10.0 points** (80.6% against 70.6%) |
| Tests where Heist was ahead | 8 of 10 | **9 of 10** (1 tie, none behind) |

The bar was lower than the Wikipedia test's 10 points, and the test had twice as many runs. Both
were chosen before any results, because a simulation showed there was less to win here.

| Test | Random | Heist asked | Lead |
|---|---|---|---|
| 21 | 22 | 26 | 4 |
| 22 | 23 | 26 | 3 |
| 23 | 24 | 26 | 2 |
| 24 | 19 | 26 | 7 |
| 25 | 24 | 25 | 1 |
| 26 | 24 | 24 | 0 |
| 27 | 23 | 26 | 3 |
| 28 | 24 | 26 | 2 |
| 29 | 22 | 26 | 4 |
| 30 | 21 | 27 | 6 |

Scores are how many of 32 unseen situations were predicted exactly. All 120 saved rule maps were
rescored with separate code, with the same result.

## How it won (worked out after seeing the results)

**49 of its 50 requests were for a team it hadn't watched yet.** After 5 extra recordings it had
seen 7.8 of the 8 teams on average, against 5.7 for random. A fixed habit of "watch the team seen
least so far" would do much the same. That habit was not tested on the real app. In the simulation
it scored about 78%. So this shows that choosing beats random, not that Heist chooses better than
a simple habit.

## What it got wrong

In all 10 tests it missed that the Lilac team can trash other people's posts and its own published
ones, though Lilac can't even edit other people's posts. Those three situations, and a similar one
for the Coral team, are 40 of its 62 mistakes. WordPress never explains its rules, and Heist
assumed they would be sensible.

## What this doesn't show

- That it works on any app. It has now passed on two, both private copies with made-up rules.
- That 80.6% is good enough to rely on. About 1 answer in 5 was wrong.

## Cost

$14.55 for these 10 tests (160 calls), plus $1.32 for the practice test: $15.87 of the $19 allowed.
All Claude API use so far, both apps: $42.49.
