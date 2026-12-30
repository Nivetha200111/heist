# Heist kill test: plan

**Status: waiting for approval. Nothing is built and no results exist yet.**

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

**What I found in the source** (I have read it, but **have not started the app**)

- The "this page is protected" message is the same at every lock level. A refusal
  shows that a page is locked, but not who could get in.
- Someone who is allowed to edit a locked page sees a notice about the lock. So
  successful edits can teach more than refusals.
- Locking a page against edits also stops people moving it, even if its move setting
  is open.
- One refusal can list two reasons at once.

**First check after approval:** start the app and click through an edit, a move and
each kind of refusal. MediaWiki needs PHP 8.3 or newer, which isn't on this machine.
I would download a portable copy of PHP. Docker is the fallback, and it wasn't
running when I checked. If neither works, I stop and come back to you.

## 2. How the test works

**Scenario:** one account tries one action on one page, such as "an account made 5
days ago with 20 edits tries to move the page Volcano". There are 160: 10 kinds of
account, 8 pages and 2 actions.

**Accounts:** not logged in, six ordinary accounts of different ages and edit counts,
a trusted editor, an administrator, and a blocked user. The age and edit count are
written in the scenario, so both arms see them.

**Outcomes:** allowed; blocked; must log in; not allowed to move pages; page
protected; must log in and page protected; not allowed to move and page protected.
The reason has to be right, not just "refused".

**Pool and exam:** code lists every combination and splits them once at random: 96
for the pool both arms pick from, and 64 for the exam. The exam scenarios are never
shown to the learner or the asker.

1. **Recorder:** resets the app, runs a scenario with Playwright, and saves
   screenshots and actions. Each scenario is recorded once and reused by both arms.
2. **Learner:** a model call that sees recordings only. It returns a JSON rule map
   with a confidence for each rule and a list of what it hasn't seen.
3. **Asker:** a model call that sees the rule map and the pool's descriptions,
   without outcomes. It picks the next scenario.
4. **Scorer:** plain code applies the rule map to each exam scenario and compares
   the answer with what the real app did. No model is involved. If the map has no
   answer, that counts as wrong.

**Each seed:** both arms share the same 3 starting recordings and the same first
rule map, then get 10 more each, one at a time. Arm A's are random; arm B's are
chosen by the asker. There are 5 seeds, plus one practice seed that is never counted.

**Keeping it honest**

- The app's source, its settings and the answer key live in `sealed/`. The learner is
  an API call with no file access, and is handed only the recordings.
- I have read the rules, so I could leak hints by accident. The prompts and the
  rule-map format will use only what is visible on screen or in the scenario.
- The report will also show the score from always guessing the commonest outcome,
  which was 36% in the simulation.

## 3. Pass rule (fixed before any results)

Accuracy is the share of exam scenarios predicted exactly right. **Heist passes
only if both are true after 10 extra recordings:**

1. Arm B's accuracy beats arm A's by **10 points or more**, averaged over 5 seeds.
2. Arm B wins in **at least 4 of 5 seeds**. A tie is not a win.

Anything else is a fail. This rule does not change after results are seen.

### Is a 10-point gap possible?

I simulated the test using rules copied from MediaWiki's source, with made-up settings,
no app and no model calls. The learner is near perfect, so these are best cases. The
"simple" asker picks whatever it is least sure about. The "smart" one works out which
recording would clear up the most.

| Pages | Reason must be right? | Asker | Random | Asked | Gap | Chance of passing | Simulated seeds |
|---|---|---|---|---|---|---|---|
| 8 | No | Simple | 87% | 92% | 4 points | about 0% | 15 |
| **8 (this plan)** | **Yes** | Simple | 76% | 84% | 8 points | **about 30%** | 30 |
| **8 (this plan)** | **Yes** | Smart | 75% | 87% | 12 points | **about 74%** | 20 |
| 6 | Yes | Simple | 75% | 89% | 14 points | about 92% | 20 |
| 5 | Yes | Simple | 85% | 99% | 14 points | about 89% | 15 |

- **8 pages is a hard test.** Heist could be useful and still fail, because 13
  recordings can't cover 8 pages well.
- **6 pages has more room**, with the same pass rule and the same number of model calls.
- **A lucky pass is unlikely.** If asking were no better than random, Heist would pass
  about 1 time in 100.

These figures are rough. An earlier simulation gave 8 pages a gap of about 18 points,
but it wrongly assumed that refusals reveal the lock level. This table replaces it.

## 4. Cost of model calls

105 learner calls and 50 asker calls. Each recording is about 4 screenshots at
1000 x 700, or roughly 4,100 tokens.

| Model | 5 seeds | With practice seed | If the model thinks twice as long |
|---|---|---|---|
| **Claude Opus 5.6** (recommended) | $37 | **$45** | $65 |
| Claude Sonnet 5.6 | $19 | $22 | $32 |
| Claude Haiku 5.5 | $1 | $1 | $2 |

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
| **The app doesn't start.** It is bigger than a small demo app and needs PHP. | Check this first, before building anything else. |
| **The real screens differ from the source I read.** | Compare every recorded outcome with the answer key. If they disagree, the real app wins. |
| **The model already knows Wikipedia's usual rules.** | Use settings that differ from the real site. Both arms get the same benefit. |
| **8 pages may be too hard to pass.** See section 3. | Settle the number of pages before anything is built, then don't change it. |
| **5 seeds is few.** | Report every seed, not just the average. 10 seeds would cost about twice as much. |
| **The learner is too weak to generalise.** | Look at the rule maps from the practice seed before spending on the counted seeds. |
| **The rule-map format gives hints.** Plain code can only apply rules written in a fixed format, and that format decides what a rule can mention. | Keep it the same for both arms, and commit it before the practice seed. |
| **I choose the settings and know the rules.** | Commit the scenario list, settings and prompts before the counted seeds. |
| **One app proves little.** | A pass means "worth a second app", not "Heist works". |

**What we can say if it passes:** "it worked out edit rules in the software behind
Wikipedia". Not "it cracked Wikipedia".

## 6. Order of work after approval

1. Download script (fixed version 1.47.2), start the app, click through every step.
2. Settings, accounts, pages, answer key, scenario list, and the pool/exam split.
3. Recorder, then record every scenario once.
4. Scorer, tested with the answer key (should score 100%) and an empty map (0%).
5. Learner and asker, then the practice seed. Report its cost.
6. Commit the final prompts, run 5 seeds, plot accuracy against number of recordings.
7. Write up the result. If it fails, the first line says so.
