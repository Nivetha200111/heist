# I built an AI agent that works out an app's hidden rules by watching. The first version failed.

*What it took to make an agent choose what to watch next, and how I tested whether choosing helps at all.*

Every app has rules nobody wrote down. Who can approve this expense? Who can edit that page? Who can publish? The answers sit in settings someone chose years ago, and most teams only find out when something goes wrong.

New people learn those rules by watching others work, then asking the right question. I wanted to know if an AI agent could learn the same way. So I built one. It's called Heist.

This is the full write-up: how it works, how I tested it, the test it failed, what I changed, and what the results do and don't show.

- Watch a real run, replayed: https://replay-production-67a922b1.up.railway.app
- Code: https://github.com/Nivetha200111/heist

## What Heist does

Heist runs a loop with four parts.

**1. Record.** A Playwright script signs in to the app as one person, tries one thing, and saves a screenshot at each step plus a plain log of what was clicked. The log never says how it turned out. The screenshots show that, the way they would to a person watching.

**2. Learn.** Claude Opus 5.6 reads the recordings and returns a rulebook as structured JSON. Every rule carries a confidence, and the agent also lists what it hasn't seen. Here is one real rule it wrote, about a new hire in an expense app:

```json
{
  "in_words": "Nina may have no approver set yet, so her claims are approved as soon as she submits them.",
  "actions": ["submit"],
  "claimants": ["Nina (New hire)"],
  "outcome": "approved",
  "confidence": 0.5
}
```

**3. Ask.** A second prompt gets the recordings, the current rulebook and a numbered list of recordings it could watch next. It has to name its biggest unknown, compare at least four options by how many open questions each might settle, pick one, and say what it expects to see.

**4. Check.** The agent never marks its own work. Plain Python applies the rulebook to situations the agent has never seen and compares each prediction with what the real app did. A prediction only counts if the reason matches too: "refused because the page is protected" is a different answer from "refused because the account is too new".

Then it goes round again.

## The question I was testing

Learning rules from recordings is the easy half. The half I cared about is the asking. With the same number of recordings, do the ones the agent asks for give a more accurate rulebook than random ones?

That gives a clean experiment:

- Two agents use the same model and the same prompts for learning.
- Both start from the same three recordings.
- Each gets five more. One is dealt them at random. The other chooses.
- Both are scored on a hidden exam of unseen situations.

I'll call them the random agent and the choosing agent.

## How I kept the test fair

I knew I'd be tempted to tune things until the numbers looked good, so I set rules for myself before running anything.

- **The pass mark came first.** It was written into the plan and pushed before each study. For the first two studies: the choosing agent had to beat random by 10 points on average and be ahead in at least 4 of 5 runs.
- **Code drew the hidden rules.** A script picked each app's settings at random, so I couldn't choose ones that favoured the agent.
- **The answer key was sealed.** The app's source and the true rules live in a folder the agent's code never reads. Exam recordings never enter the pool the agent picks from.
- **No AI judge.** Scoring is deterministic Python. After each study I rescored every saved rulebook with separately written code and got the same numbers.
- **Spending had a hard stop in code.** Each study had a dollar cap that the runner enforced.

I also ran a simulation before each study to estimate how often a near-perfect agent would pass by skill and how often a useless one would pass by luck. That changed two design choices before any real run: six pages instead of eight, and judging after five extra recordings instead of ten. Both changes are recorded in the plan.

## Study 1: the software behind Wikipedia. It failed.

I ran my own private copy of MediaWiki, the software behind Wikipedia, with settings drawn by code: which pages are locked and for whom, how old an account must be, how many edits it needs. Ten kinds of user, six pages, two actions. That gives 120 situations. 72 went into the pool and 48 were held back as the exam.

The result after five extra recordings:

- Choosing agent: **84.6%**
- Random agent: **83.8%**
- Lead: 0.8 points, where 10 were needed
- Ahead in 2 of 5 runs, with 1 tie and 2 behind

It failed. The original rule, judged at ten recordings, would have failed too.

The learning worked. From eight recordings, either agent predicted about 84% of 48 unseen situations exactly, with the reason. What made no difference was who picked the recordings.

When I went through the saved runs, one rule explained most of it. Anyone could edit a page called Volcano, but only trusted editors could move it. In all five runs, the choosing agent got the same four Volcano questions wrong. That was 20 of its 37 mistakes. In none of those runs had it asked to see anyone move Volcano. It assumed an ordinary page and was 70% to 90% sure. In three runs its own notes said it was unsure about Volcano, and it asked about something else anyway.

I worked this out after seeing the results, so it's a lead and not a finding. But one design choice of mine stood out. The part that chose what to watch only saw the rulebook as text. It never saw the screenshots.

## What I changed

Four things, all in the asking step:

1. It now sees the screenshots it has already watched.
2. It has to compare at least four options and estimate how many open questions each would settle.
3. It's told that some people reach screens that spell a rule out, and to think about what each screen would show.
4. It plans all its remaining picks as a set, leaving room both for unknowns that belong to one page and for limits that apply everywhere.

Then I locked the code, drew **new** hidden rules, recorded everything again, and reran the study. The first set of rules was known by then, so reusing it would have proved nothing. Study 1 stays failed.

## Study 2: same app, fresh rules. It passed.

- Choosing agent: **98.3%**
- Random agent: **83.3%**
- Lead: 15 points, where 10 were needed
- Ahead in 5 of 5 runs

Here is one run, which is the one the video replays.

The agent starts with three recordings and writes six rules. On the hidden exam it gets 25 of 48. Its biggest unknown, in its own words: "Nobody has opened Volcano, Comet, Harbour or Orchid, so their protection against edits and moves is unknown."

It compares its options and asks to watch the administrator move Volcano. It predicts that a notice there will say who is allowed. The notice is there. The rulebook goes from 6 rules to 11 and the score to 29.

Three more picks, one page each: 31, 35, 42. It saves its last pick for one open question, how new an account can be, and finishes on 48 of 48.

The random agent, with the same model and the same start, finishes on 41.

Across the five runs, 17 of its 25 requests were to watch the administrator, including the first request every time. When someone who is allowed in opens a locked page's move form, MediaWiki shows a notice naming who may edit and who may move it. People who are refused only learn that the page is locked. One recording of the right person can settle a whole page. I never told it to pick the administrator. I did tell it, after Study 1, that some people reach screens that spell a rule out.

## Study 3: WordPress. It passed, with a caveat.

WordPress is a harder test because no screen explains its rules. It only says you're not allowed. A simulation suggested there was less to win, so I set a lower bar before running anything, 5 points and ahead in 8 of 10, and doubled the runs to ten.

80 situations: 48 in the pool, 32 in the exam.

- Choosing agent: **80.6%**
- Random agent: **70.6%**
- Lead: 10 points
- Ahead in 9 of 10 runs, with 1 tie

The caveat matters. 49 of its 50 requests were for a team it hadn't watched yet. A fixed habit of "watch whoever you've seen least" would probably do about as well. So this study shows that choosing beats random. It doesn't show that the agent chooses better than a simple rule would.

It also still got about one answer in five wrong. In all ten runs it missed that one team could trash other people's posts without being able to edit them. WordPress never explains that, and the agent assumed the rules would be sensible.

## A case study: the new hire who approves her own expenses

Wiki pages are a hard sell, so I set up something closer to work. I installed Odoo, real business software, built a made-up company of seven people, and left one setting empty on purpose: the new hire has no approver.

In Odoo, that means her expense claims approve themselves the moment she submits them.

The agent watched three ordinary claims. Its rulebook already suspected the gap, at 0.5 confidence. Over five picks it asked to watch the new hire submit a $40 meal claim, and its confidence went to 0.93. It then flagged this, word for word:

> "Nina's $40 claim was approved the moment she submitted it, with herself recorded as approver, apparently because she has no approver set."

This run is a demonstration and I don't count it as a score. Claude already knows how Odoo usually works. After the first three recordings its rulebook got all 21 held-back situations right, before it had asked for anything. What it couldn't know from memory was who at this company was slipping through. It had a suspicion, asked for the recording that would settle it, and came back with the evidence.

## All 20 scored runs

- Study 1, Wikipedia's software: 84.6% against 83.8%. Failed.
- Study 2, same app, fresh rules: 98.3% against 83.3%. Passed.
- Study 3, WordPress: 80.6% against 70.6%. Passed.

Across all 20 runs the choosing agent won 16, tied 2 and lost 2. Every Claude API call in the project, including practice runs and try-outs, cost $43.12.

## Limits

- Two apps, both private copies with settings I drew at random. Twenty scored runs is a small sample.
- Several things changed between the failed version and the passing one, so I can't say which change mattered most.
- I improved the asking step on the same app, using its old rules. Fresh rules guard against memorising answers, but the app's habits were familiar by then.
- On WordPress, a simple habit may explain most of the win.
- The model knows these apps in general. The secret was always the settings, never the software.

## Where this could be useful

- **Finance and audit teams:** check who can really approve what, and find gaps like the one above.
- **Teams replacing an old system:** write down what the old system really lets people do before it's switched off.
- **Security teams:** see what an account can really do before an AI agent is given one.

## What I'd tell another engineer building agents

- **Write the pass mark before you run anything.** It's the only thing that stopped me from explaining away the first result.
- **Let the failure stand.** Study 1 is still on the page as failed. The fix only counts because it had to pass a new test.
- **Always run a baseline with the same model.** Without the random agent, 98% would have looked like the agent's doing. Random recordings alone reached 83%.
- **Don't let the model mark itself.** Deterministic scoring took an afternoon and removed a whole class of doubt.
- **Give the deciding step the same evidence as the learning step.** In my failed version, the part that chose what to watch couldn't see the screenshots.
- **Read the saved runs.** The reason for the failure was sitting in the agent's own notes.

## How it's built

- **Python** for the runner, the scorer and the checks
- **Playwright** to drive each app and take the recordings
- **Claude Opus 5.6** at medium effort, with structured outputs for the rulebook and the choice
- **MediaWiki 1.47, WordPress and Odoo 20**, all running locally
- A static results page on Railway, with a replay video rendered from the saved runs

The run you see in the video is replayed from saved files: the screens the agent was shown, and what it wrote at each step.

- Results and the replay: https://replay-production-67a922b1.up.railway.app
- Code: https://github.com/Nivetha200111/heist

It's a personal project and I'm still testing it. Next I want to try an app the model doesn't already know, and run the simple-habit baseline on the real apps. If you work on agents or evals, I'd like to hear what you would test next.
