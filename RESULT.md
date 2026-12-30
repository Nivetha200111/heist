# Result: it failed

With the same number of recordings, the ones Heist asked for did **not** give a clearly more
accurate rule map than random ones.

| | Needed | Got |
|---|---|---|
| Average lead after 5 extra recordings | 10 points or more | **0.8 points** (84.6% against 83.8%) |
| Runs where Heist was ahead | at least 4 of 5 | **2 of 5** (1 tie, 2 behind) |

| Run | Random at 5 | Heist at 5 | Gap |
|---|---|---|---|
| 1 | 75.0% | 77.1% | +2.1 |
| 2 | 81.3% | 91.7% | +10.4 |
| 3 | 83.3% | 79.2% | -4.2 |
| 4 | 87.5% | 83.3% | -4.2 |
| 5 | 91.7% | 91.7% | 0.0 |

![Average accuracy against extra recordings](results.png)

| Extra recordings | 0 | 1 | 2 | 3 | 4 | **5** | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Random | 64.2 | 69.2 | 72.5 | 77.9 | 76.3 | **83.8** | 82.9 | 85.0 | 88.8 | 91.3 | 91.7 |
| Heist | 64.2 | 69.2 | 80.0 | 80.4 | 84.2 | **84.6** | 87.5 | 90.0 | 90.8 | 92.1 | 93.8 |

Heist's average was never behind, but the lead never reached 10 points at any step. The original
rule, judged at 10 recordings, would have failed too (2.1 points, 2 of 5 runs).

## What did work

The learner. From 8 recordings it predicted about 84% of 48 unseen situations exactly, with the
reason, whichever way the recordings were chosen.

## Why asking didn't help (worked out afterwards, so a lead and not a finding)

- **One rule fooled it every time.** Anyone can edit the page Volcano, but only trusted editors can
  move it. After 5 requests, Heist got the same 4 Volcano questions wrong in all 5 runs. That is 20
  of its 37 mistakes.
- **It hadn't looked.** In none of the 5 runs had it asked to see anyone move Volcano by then. It
  assumed an ordinary page and was 70% to 90% sure. In 3 runs its own notes said it was unsure about
  Volcano, and it still asked about something else.
- **Many requests confirmed what it already believed.** Its rules already predicted 14 of its 25
  requested recordings (random: 19 of 25).

Something to try next: make it look at each page and action once before it digs into a doubt. That
would be a new test, with new hidden rules, because these ones are now known.

## What to know about this test

- 5 runs is few. A small real advantage could be hidden in the noise. A 10-point one is unlikely.
- One app and one set of rules, drawn at random.
- Changed before any recording or model call: 6 pages instead of 8, and judging at 5 instead of 10.
  Both were meant to make a real advantage easier to see.
- The runs stopped twice, once at the account's spending limit and once on a dropped connection.
  They carried on from the last saved step. No finished step was rerun or changed.
- The practice run looked great (98% against 65% at 5). It was one lucky run and never counted.
- Model: Claude Opus 5.6 at medium effort. Total cost $13.30, including the practice run.
- Every score was recalculated separately from the saved rule maps, with no differences.
