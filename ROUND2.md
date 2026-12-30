# Round 2: a better asker, on new hidden rules

**Finished on 2026-12-30. It passed the rule below. See [RESULT2.md](RESULT2.md).** Everything below was written before the result.

Round 1 failed and stays failed ([RESULT.md](RESULT.md)). This is a separate, second test of a
changed asker. You approved up to $15 more for it on 2026-12-30.

**Question:** the same as before. With the same number of recordings, do the ones Heist asks for
give a more accurate rule map than random ones?

## What went wrong in round 1

- The asker never saw a screenshot, only the rule map. It couldn't know that the app spells out a
  page's locks to anyone allowed in. In 30 requests it never picked the administrator.
- Its instructions told it not to pick anything whose result was already clear, which steered it
  away from exactly those recordings.

## What changes

Only the asker. The learner, the rule map format, the scorer, the model and the effort level are
the same as in round 1.

1. It sees the recordings already watched, as the learner does.
2. It gets a table, counted by plain code, of who has been watched on which page and action.
3. It is told what it asked for before, and how many picks are left.
4. It has to compare at least four options, and weigh what each screen would show, not only
   whether the action works.
5. Options are numbered 1, 2, 3..., so gaps in the numbering no longer hint at the exam.

**How I arrived at it:** by studying round 1 and trying versions on round 1's rules, which are
already known. So the asker's instructions are shaped by this one app, though they don't name any
of its rules. A pass would not show that it works on other apps.

**The two try-outs on round 1's rules** (scores after 5 extra recordings; none of this counts):

| Round 1 run | Random | Old asker | Try-out 1 | Try-out 2 (locked) |
|---|---|---|---|---|
| 1 | 75.0 | 77.1 | 91.7 | not run, to save money |
| 2 | 81.2 | 91.7 | 97.9 | 100.0 |
| 3 | 83.3 | 79.2 | 89.6 | 97.9 |
| 4 | 87.5 | 83.3 | 91.7 | 91.7 |
| 5 | 91.7 | 91.7 | 79.2 | 91.7 |

Try-out 1 had items 1, 2, 4 and 5. Try-out 2 added item 3, a reminder that a screen's silence proves
nothing, and planning the picks as a set. On runs 2 to 5 it averaged 95.3 against 85.9 for random, a
lead of 9.4 points, so a pass on the new rules is far from certain. The asker was locked after this,
as I had said it would be before seeing the scores.

## What stays fair

- **New hidden rules**, drawn once by code from a new fixed seed, after the asker is locked. They
  are not redrawn. The ranges are wider than in round 1, because round 1's six pairs of page locks
  are now known: any 6 different pairs where moving is at least as strict as editing (10 are
  possible), and 5 possible values each for the minimum age and edit count.
- All 120 situations are recorded again, with a new random split: 72 in the pool, 48 in the exam.
- Both arms share the same 3 starting recordings in each run. Random picks come from a fixed seed.
- 5 new runs, numbered 11 to 15. No practice run on the new rules.
- A finished step is never rerun. If the runs are interrupted, they carry on from the last step.

## Pass rule (the same as round 1, fixed before the new rules are drawn)

After 5 extra recordings, Heist passes only if both are true:

1. It beats random by **10 points or more** on average over the 5 runs.
2. It is ahead in **at least 4 of the 5 runs**. A tie is not a win.

Anything else is a fail. The runs stop at 5 extra recordings, where they are judged, because
going on to 10 would not fit the budget.

**One shot.** There is no third round without your say, and the result is reported either way.

## Cost

The code stops at $15 for everything in round 2, including the try-outs.
