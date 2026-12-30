# Heist kill test: plan

**Finished on 2026-12-30. Heist failed the pass rule below. See [RESULT.md](RESULT.md).** A second round with a changed asker is in [ROUND2.md](ROUND2.md). It passed: [RESULT2.md](RESULT2.md).

**Status: approved on 2026-12-30 with 6 pages, judged after 5 extra
recordings.** The scorer, learner, asker, runner and replay page are
built. The practice seed ran on 2026-12-30 and does not count.

Question: with the same number of recordings, do the ones Heist asks for give a
more accurate rule map than random ones?

## 1. The app: the software behind Wikipedia

We test on [MediaWiki](https://github.com/wikimedia/mediawiki), the open-source
software that runs Wikipedia (version 1.47.2, GPL licence). We run our own private
copy with our own settings and never touch the real site.

**The one workflow:** can this person edit or move this page, and if not, why not?

**Why this app:** everyone knows Wikipedia, and the rules that matter are settings we
choose. The model knows how Wikipedia works in general, but not our settings.

**Hidden rules the learner has to work out**

- Whether people who aren't logged in can edit.
- How old an account must be, and how many edits it needs, before it counts as
  established.
- Which pages are locked, and for whom. Editing and moving are locked separately.
- Who is allowed to move pages at all.

**What the app really does.** On 2026-12-30 I ran it here with throwaway settings and
4 test pages, and tried 17 edits and moves in a real browser. All 17 outcomes matched
the source, and the database confirmed which changes were saved.

- The "this page is protected" message is the same at every lock level. A refusal
  shows that a page is locked, but not who could get in.
- Someone who is allowed to edit or move a locked page sees a notice that spells out
  both of its locks. So successes can teach more than refusals.
- A refused move lists the groups that are allowed to move pages.
- The page tabs show whether this person can edit the page and whether they can move it.
- A page locked against edits shows a padlock. It looks the same at every lock level.
- Locking a page against edits also stops people moving it, even if its move setting
  is open.
- One refusal can list two reasons at once.
- On a page locked for trusted editors, the notice's first line wrongly says "only
  administrators can edit it". The line under it is right. Both arms see this.

**Setup:** `scripts/get_app.py` downloads MediaWiki and a portable PHP 8.3 and checks
both against fixed checksums. `scripts/setup_app.py` installs a private copy that only
this machine can reach. No Docker needed.

## 2. How the test works

**Scenario:** one account tries one action on one page, such as "an account made 5
days ago with 20 edits tries to move the page Volcano". There are 120: 10 kinds of
account, 6 pages and 2 actions.

**Accounts:** not logged in, six ordinary accounts of different ages and edit counts,
a trusted editor, an administrator, and a blocked user. The age and edit count are
written in the scenario, so both arms see them.

**Outcomes:** allowed, or refused with one or more of four reasons: must log in, not
allowed to move pages, page protected, blocked. The app lists every reason that applies,
and the prediction has to match the full set.

**Hidden settings:** drawn once by `sealed/build.py` from a fixed seed, using ranges
written down beforehand. One range was corrected straight after the draw, before any
recording: it had drawn a minimum edit count that no account fails on edits alone, so
that rule could not be tested. Nothing else was redrawn.

**Answer key:** `sealed/answer_key.json`, worked out from the source. MediaWiki's own
permission code agrees on all 120 scenarios, and a real browser agreed on 20, one of each
kind.

**Pool and exam:** code lists every combination and splits them once at random: 72
for the pool both arms pick from, and 48 for the exam. The exam scenarios are never
shown to the learner or the asker.

1. **Recorder:** resets the app, runs a scenario with Playwright, and saves
   screenshots and actions. Each scenario is recorded once and reused by both arms.
   All 120 were recorded on 2026-12-30 (283 screenshots). What the app did matched the
   answer key every time. Exam recordings are kept apart, in `sealed/recordings/`.
2. **Learner:** a model call that sees recordings only. It returns a JSON rule map
   with a confidence for each rule and a list of what it hasn't seen.
3. **Asker:** a model call that sees the rule map and the pool's descriptions,
   without outcomes. It picks the next scenario.
4. **Scorer:** plain code applies the rule map to each exam scenario and compares
   the answer with what the real app did. No model is involved. If the map has no
   answer, that counts as wrong. A map in the wrong format scores 0 and is flagged.

**The rule map format** is in `scripts/rule_map.py`, and is the same for both arms. A rule is
some conditions (action, page, kind of person, account age, edit count) and an outcome:
allowed, or some of the four reasons. All matching refusals are added together, and any
refusal beats "allowed". It has no "established account" idea and no slot for each page's
locks, because those are what the learner has to work out. It does name the four reasons
and the kinds of person, which is a small hint to both arms.

**If the model fails to answer,** the same call is made again, up to 3 times, for either
arm. No other model steps in, because that would spoil the comparison.

**Each seed:** both arms share the same 3 starting recordings and the same first
rule map, then get 10 more each, one at a time. Arm A's are random; arm B's are
chosen by the asker. There are 5 seeds, plus one practice seed that is never counted.

**Keeping it honest**

- The app's source, its settings and the answer key live in `sealed/`. The learner is
  an API call with no file access, and is handed only the recordings.
- I have read the rules, so I could leak hints by accident. The prompts and the
  rule-map format will use only what is visible on screen or in the scenario.
- The report will also show the score from always guessing the commonest outcome,
  which is 35% on this exam.

## 3. Pass rule (fixed before any results)

Accuracy is the share of exam scenarios predicted exactly right. **Heist passes
only if both are true after 5 extra recordings** (8 in total, counting the 3 shared ones):

1. Arm B's accuracy beats arm A's by **10 points or more**, averaged over 5 seeds.
2. Arm B wins in **at least 4 of 5 seeds**. A tie is not a win.

Anything else is a fail. This rule does not change after results are seen.

Every seed still runs to 10 extra recordings, and the plot shows all 10. Only the score
at 5 decides pass or fail.

**Changed on 2026-12-30, before any recording or model call:** the rule first judged at
10. The simulation below showed random recordings nearly catching up by then, so we moved
it to 5. That makes passing easier, for Heist and by luck, and the final report must say so.

### Is a 10-point gap possible?

I simulated the test using rules copied from MediaWiki's source, with made-up settings,
no app and no model calls. The learner is near perfect, so these are best cases. The
"simple" asker picks whatever it is least sure about. The "smart" one works out which
recording would clear up the most.

| Pages | Reason must be right? | Asker | Random | Asked | Gap | Chance of passing | Simulated seeds |
|---|---|---|---|---|---|---|---|
| 8 | No | Simple | 87% | 92% | 4 points | about 0% | 15 |
| 8 | Yes | Simple | 76% | 84% | 8 points | about 30% | 30 |
| 8 | Yes | Smart | 75% | 87% | 12 points | about 74% | 20 |
| 6 | Yes | Simple | 75% | 89% | 14 points | about 92% | 20 |
| 6, with the clues real screens show | Yes | Simple | 86% | 98% | 12 points | about 82% | 20 |
| 6, with the final rules, key and split | Yes | Simple | 90% | 99% | 9 points | about 34% | 20 |
| 5 | Yes | Simple | 85% | 99% | 14 points | about 89% | 15 |

This table is judged at 10 extra recordings. The next one shows the plan's final setup
judged at other points.

- **We chose 6 pages over 8 before any results.** With 8, Heist could be useful and
  still fail, because 13 recordings can't cover 8 pages well. Going down to 6 gives
  Heist more room to win, so the final report must say so.
- **Real screens give away more than I had assumed.** The row "with the clues
  real screens show" adds what I saw in the running app. Random recordings gain most, so the gap shrinks to 12 points.
- **The final setup is harder to pass than hoped.** With the rules that were drawn,
  random recordings nearly catch up by the 10th. I did not redraw to get better odds.
  More pages doesn't help: about 22% with 8 pages and 2% with 10.
- **The gap is wider earlier.** In the same simulation:

  | Extra recordings | Random | Asked | Gap | Chance of passing if judged here |
  |---|---|---|---|---|
  | 3 | 78% | 88% | 10 points | about 44% |
  | **5 (this plan)** | 81% | 95% | 14 points | **about 73%** |
  | 8 | 85% | 98% | 13 points | about 81% |
  | 10 (the first rule) | 90% | 99% | 9 points | about 34% |
- **We show the learner the whole screen.** Hiding the page tabs would not help
  when judged at 5: the chance of passing drops to about 57%.
- **The padlock was found after this table was made.** Adding it leaves the plan's setup
  about the same: 82% random, 96% asked, and about a 72% chance of passing.
- **A lucky pass is unlikely, but less so than at 10.** If asking were no better than
  random, Heist would pass about 4 times in 100 judged at 5, against about 1 in 100 at 10.

These figures are rough. An earlier simulation gave 8 pages a gap of about 18 points,
but it wrongly assumed that refusals reveal the lock level. This table replaces it.

## 4. Cost of model calls

105 learner calls and 50 asker calls. The real recordings average 2.4 screenshots at
1000 x 700, or roughly 2,500 tokens each with the actions (an
estimate, to be confirmed with a token count once there is API access). That is less than I first
assumed, so these estimates are lower than before.

| Model | 5 seeds | With practice seed | If the model thinks twice as long |
|---|---|---|---|
| **Claude Opus 5.6** (recommended) | $32 | **$38** | $58 |
| Claude Sonnet 5.6 | $16 | $19 | $29 |
| Claude Haiku 5.5 | $1 | $1 | $1 |

- **The practice seed really cost $2.17** (31 calls), so the 5 counted seeds should cost
  about $11. The table above was far too high, because the model thought much less than I
  guessed and caching saved more than I counted on.
- Practice scores, not counted: at 5 extra recordings, asked 98% and random 65%.
  At 10, asked 100% and random 79%. No prompt was changed after seeing them.
- The thinking length is a guess. The practice seed will show the real cost, and I
  will report it before the counted seeds.
- The code will stop at a **$60 total**.
- Reusing repeated input (caching) should lower this. I have not counted on it.
- I recommend Opus because a weak learner could sink the test even if asking works.
- Opus 5.6 requires 30-day data retention. The screenshots contain only made-up data.

**Needed from you before any model call:** Claude API access, which this machine
doesn't have. It needs a Claude Console account with credits. Either:

- Install Anthropic's `ant` tool from
  <https://github.com/anthropics/anthropic-cli/releases>, then run `ant auth login`.
  If Claude Code says its own `/login` is expiring or has ended, run `/login` before
  going on, or it can switch to this sign-in without asking, which sends this
  conversation to your Console organization and bills it.
- Or create an API key in the Console and set `ANTHROPIC_API_KEY` yourself. Don't
  paste it into chat. `.env` is already ignored by git.

## 5. Risks

| Risk | What I'll do |
|---|---|
| ~~The app doesn't start.~~ | Checked on 2026-12-30: it runs, and edits, moves and refusals all work. |
| ~~Slow recording.~~ | Fixed: all 120 took about 3 minutes. |
| **Menus push the message off the screenshot.** | Fixed by using the classic Wikipedia look. The recorder checks that every refusal message is inside the screenshot. |
| **The real screens differ from the source I read.** | Compare every recorded outcome with the answer key. If they disagree, the real app wins. |
| **The model already knows Wikipedia's usual rules.** | Use settings that differ from the real site. Both arms get the same benefit. |
| **The number of pages affects the odds.** See section 3. | Fixed at 6 before anything was built. It doesn't change again. |
| **5 seeds is few.** | Report every seed, not just the average. 10 seeds would cost about twice as much. |
| **The learner is too weak to generalise.** | Look at the rule maps from the practice seed before spending on the counted seeds. |
| **The rule-map format gives hints.** Plain code can only apply rules written in a fixed format, and that format decides what a rule can mention. | Keep it the same for both arms, and commit it before the practice seed. |
| **I choose the settings and know the rules.** | Commit the scenario list, settings and prompts before the counted seeds. |
| **One app proves little.** | A pass means "worth a second app", not "Heist works". |

**What we can say if it passes:** "it worked out edit rules in the software behind
Wikipedia". Not "it cracked Wikipedia".

## 6. Order of work after approval

1. ~~Download script (fixed version 1.47.2), start the app, click through every step.~~ Done.
2. ~~Settings, accounts, pages, answer key, scenario list, and the pool/exam split.~~ Done.
3. ~~Recorder, then record every scenario once.~~ Done.
4. ~~Scorer, tested with the true rules (48 of 48) and an empty map (0).~~ Done.
5. Learner and asker: ~~built, dry run passed, practice seed run and its cost reported.~~ Done.
6. Commit the final prompts, run 5 seeds, plot accuracy against number of recordings.
   **Interrupted on 2026-12-30** after 32 of 100 steps: the API account reached its spending limit.
   It was resumed the same day with the same model, settings and prompts, stopped once more on a
   dropped connection, and finished. No finished step was rerun.
   Also seen: the asker can tell from gaps in the scenario numbers which ones aren't on offer.
   It never sees those scenarios or what happened in them.
7. Write up the result. If it fails, the first line says so.
8. ~~Put the replay page on Railway~~ (practice run is up; update it after the counted seeds), behind a password at first. You made it public on 2026-12-30. Only
   `dist/` is uploaded, never the repo, because the repo has the answer key in it.

**What may change after the practice seed:** only fixes for crashes and badly formed
answers. The practice seed is marked on the same exam, so rewording the prompts to widen
the gap would be cheating. Any change goes in the report. A counted seed is never deleted
or run again, and `runs/` is committed straight after each run.

## 7. The replay page

The brief said no UI and no website. On 2026-12-30 you changed that and asked for a page on
Railway that shows the agent working. It plays back real saved runs and doesn't call the
model, so it needs no API key and visitors can't spend money. Nothing from `sealed/` goes in
it. It has no say in the test: it only reads what the runner saved.

The page also has a game: open 5 doors, then predict 10 that neither side has watched. It uses
pool scenarios only, so the exam stays sealed, and it isn't part of the test.
