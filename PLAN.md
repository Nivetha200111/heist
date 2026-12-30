# Heist kill test: plan

**Status: waiting for approval. Nothing is built and no results exist yet.**

Question: with the same number of recordings, do the ones Heist asks for give a
more accurate rule map than random ones?

## 1. Which app to test on

All three are MIT licensed, small, and use a local database file, so none should
need Docker. I read their source. **I have not started any of them yet.**

| App | What it does | Hidden rules | Main drawback |
|---|---|---|---|
| **[GearLoan](https://github.com/sinan-can-demir/gearloan)** (recommended) | A college lends out music gear | Who may borrow what, instant or staff approval, loan limits, overdue blocks, extension limits | Some staff steps have no button (see below) |
| [BookIt](https://github.com/Varshini-arsh/bookit-lab-equipment-booking) | A lab books out equipment | Safety certificates, maximum hours, opening hours, clashes, approval | Rules depend on the clock, so replays are harder to keep identical |
| [Placement Portal](https://github.com/guruizm-IITM/Placement-Portal-Application) | Students apply to approved job drives | Company approval, drive approval, blacklists | Few rules, and simple ones, so random may learn them all |

I ruled out TimeOff.Management, the best-known app of this kind. It was last
updated in January 2024 and relies on old packages I expect to fail on this
machine. It is also well known, so the model may already know its rules.

**Why GearLoan:** its rules combine (who you are, which item, what you already
have on loan), and most of them stay invisible until you try something. Its last
change was in October 2026 and it is little known. Most outcomes also depend on test
data I would create, so the model can't already know the answers.

**What I found in GearLoan's source:**

- Borrowers have buttons to request, cancel and extend. Staff can approve and
  mark items overdue. Check-out and return have no button, so scenarios that need
  an item already on loan will be set up before the recording starts.
- The README says students are limited to 3 loans, but the default setup sets no
  limit. The answer key will come from the code and our test data, not the README.
- It ships with no users or gear. I would create them, and that choice affects how
  hard the test is.

**First check after approval:** start the app and click through each step. If
request or extend doesn't work, I stop and come back to you.

## 2. How the test works

**Scenario:** one short situation, such as "a student with two loans requests the
cello". It ends in one outcome: approved instantly, waits for staff, extended,
extension refused, or a request refused for one of four reasons (wrong role,
already taken, overdue item, too many loans).

**Pool and exam:** about 95 scenarios from 5 kinds of gear, listed by code to
cover every combination. They are split once at random: about 57 for the pool both
arms pick from, and about 38 for the exam. The exam scenarios are never shown to
the learner or the asker.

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

- The app's source and the answer key live in `sealed/`. The learner is an API call
  with no file access, and is handed only the recordings.
- I have read the rules, so I could leak hints by accident. The prompts and the
  rule-map format will use only what is visible on screen, and will be committed
  before the first counted run.
- The report will also show the score from always guessing the commonest outcome.

## 3. Pass rule (fixed before any results)

Accuracy is the share of exam scenarios predicted exactly right. **Heist passes
only if both are true after 10 extra recordings:**

1. Arm B's accuracy beats arm A's by **10 points or more**, averaged over 5 seeds.
2. Arm B wins in **at least 4 of 5 seeds**. A tie is not a win.

Anything else is a fail. This rule does not change after results are seen.

### Is a 10-point gap possible?

I ran a small simulation to check, using my own copy of the rules, no app and no
model calls. It assumed a near-perfect learner and asker, so these are best cases.

| Kinds of gear | Must the refusal reason be right? | Random | Asked | Gap | Chance of passing | Simulated seeds |
|---|---|---|---|---|---|---|
| 8 | No | 71% | 76% | 5 points | about 6% | 16 |
| 5 | No | 74% | 86% | 12 points | about 71% | 16 |
| **5 (chosen)** | **Yes** | 71% | 85% | 14 points | about 82% | 16 |
| 8 | Yes | 60% | 78% | 18 points | about 98% | 5 |

With the first design Heist would fail almost regardless of how good it is. **I chose
a design that gives Heist room to win**, so you should know that choice was made. It was
made before any real results, it is not the most generous option, and the pool is not
tilted towards the asker. With so few simulated seeds, these figures are rough.

## 4. Cost of model calls

105 learner calls and 50 asker calls. Each recording is about 4 screenshots at
1000 x 700, or roughly 4,000 tokens.

| Model | 5 seeds | With practice seed | If the model thinks twice as long |
|---|---|---|---|
| **Claude Opus 5.6** (recommended) | $36 | **$44** | $64 |
| Claude Sonnet 5.6 | $18 | $22 | $32 |
| Claude Haiku 5.5 | $1 | $1 | $2 |

- The thinking length is a guess. The practice seed will show the real cost, and I
  will report it before the counted seeds.
- The code will stop at a **$60 total**.
- Reusing repeated input (caching) should lower this. I have not counted on it.
- I recommend Opus because a weak learner could sink the test even if asking works.
- Opus 5.6 requires 30-day data retention. The screenshots contain only made-up data.

**Needed from you before any model call:** Claude API access, which this machine
doesn't have. It is billed separately from a claude.ai plan and needs a Claude
Console account with credits. Either:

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
| **The app doesn't start or a step is broken.** | Check this first, before building anything else. |
| **The app explains itself.** Refusal messages state the reason, and item pages show some rules. Random may then do nearly as well. | Accept it, since real apps do this too. A small gap is a fail. |
| **5 seeds is few.** A good asker could still fail by luck, about 1 time in 5 even in the best case. | Report every seed, not just the average. 10 seeds would cost about twice as much. |
| **The learner is too weak to generalise.** In one simulation, a learner that only copied the closest example did worse with asked recordings than random ones. | Look at the rule maps from the practice seed before spending on the counted seeds. |
| **The rule-map format gives hints.** Plain code can only apply rules written in a fixed format, and that format decides what a rule can mention. | Use only things visible on screen, the same for both arms, and commit it before the practice seed. |
| **I made the test data and know the rules.** | Generate scenarios by code, and commit the data and prompts before the counted seeds. |
| **One app proves little.** | A pass means "worth a second app", not "Heist works". |

## 6. Order of work after approval

1. Download script (fixed version `0dd8519`), start the app, click through every step.
2. Test data, answer key, scenario list, and the pool/exam split.
3. Recorder, then record every scenario once.
4. Scorer, tested with the answer key (should score 100%) and an empty map (0%).
5. Learner and asker, then the practice seed. Report its cost.
6. Commit the prompts, run 5 seeds, plot accuracy against number of recordings.
7. Write up the result. If it fails, the first line says so.
