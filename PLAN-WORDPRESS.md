# WordPress test: plan

**Status: pass rule B chosen and locked on 30 December 2026, before any rules were drawn or anything was paid for. All 10 tests are finished, and Heist passed. See [RESULT-WORDPRESS.md](RESULT-WORDPRESS.md).**

**The question:** Heist beat random recordings on the software behind Wikipedia. Does it also do so on a second app that never explains its rules?

## 1. The app

WordPress 7.2, a private copy that only this machine can reach. It uses WordPress's official SQLite add-on, so there is no database server.

**Checked on 30 December 2026:** I tried 17 edits, publishes and trashes as five made-up users. All 17 did what WordPress's code says, on screen and in the database (`python scripts/smoke/try_wordpress.py`).

**The hidden rules.** Eight made-up teams, one person each. For each team, code decides seven permissions at random:

| Permission | Chance a team gets it |
|---|---|
| Edit their own drafts | 85% |
| Edit other people's posts | 50% |
| Edit published posts | 55% |
| Publish | 50% |
| Trash their own drafts | 60% |
| Trash other people's posts | 50% |
| Trash published posts | 50% |

A team that can't edit its own drafts can't open the Posts screen at all, so it gets none of the other permissions either.

The teams get neutral names, so what the model knows about WordPress's usual roles doesn't give it the answers.

**Three possible results:** it worked, it was sent for review, or it was refused. One is a real surprise: if someone may edit but not publish, saving a published post takes it offline. WordPress's yes-or-no permission check doesn't say so, so the answer key records what the app really did.

**Why it's harder than Wikipedia's software:** no screen explains a rule in words, or shows more than one team's rules. People are told "Sorry, you are not allowed to edit this item", or the button just isn't there.

**The screens do give clues about the team being watched.** Besides the list, the editor's main button says Publish or Submit for Review, and a Move to trash button appears only if that person may trash that post. The simulation in section 3 counts all of these.

## 2. How the test works

- **80 situations:** 8 people x 10 cases (edit, trash or publish; their own post or someone else's; draft or published). 48 go in the pool and 32 in the exam, split by code.
- **Every recording takes the same path:** log in, open Posts, choose All, then try the action. That is how someone would look for a particular post. The full list is saved as one tall screenshot. Posts the person can open are links; the others are plain text. So one recording says a lot about one team.
- **Same as before:** both arms start from the same 3 recordings, then get 5 more, one at a time. Same model and effort, plain-code marking, and the learner never sees the sealed folder.

**What has to change in the instructions.** The learner, the asker and the rule format were written for Wikipedia's software: edit and move, account age, number of edits, six pages. They will describe teams, whose post it is, draft or published, and the three results instead. The advice on how to choose a recording stays word for word, apart from those nouns. All of it is locked before the rules are drawn, along with the recorder and its checks, because they decide what the learner sees. I wrote it knowing which permissions WordPress has, though not which team gets what.

**Practice uses a separate set of made-up rules.** After it, only crashes and badly formed answers get fixed.

## 3. Pass rule (locked)

**Heist passes if, after 5 extra recordings, it beats random recordings by 5 points or more on average, and is ahead in at least 8 of 10 tests.** Every step is still plotted. This doesn't change after results are seen.

It is a lower bar than the Wikipedia test's 10 points. This is how it was chosen:

I simulated the test with a near-perfect learner and asker. After 5 extra recordings it gave about 80% when asking and 72% with random recordings. **The most Heist can be expected to win by here is about 8 points.** Wikipedia's software left more room, because one screen there settled a page's rules for everyone.

| | A: same bar as before | B: lower bar, twice the tests |
|---|---|---|
| Average lead needed | 10 points | 5 points |
| Must be ahead in | 4 of 5 tests | 8 of 10 tests |
| Chance a near-perfect Heist passes | about 35% | about 70% |
| Chance of passing by luck alone | about 1% | 1% to 2% |
| Expected cost, with practice | $8 to $10 | $14 to $18 |

**B was chosen.** With A, a fail would say little, because even a near-perfect Heist would fail about two times in three. B is a lower bar, and any write-up has to say so, but it is hardly easier to pass by luck.

**These numbers were corrected after the rule was chosen, and the rule didn't change.** When B was chosen, this section said 85% against 76%, a 74% chance of passing and 1% by luck. Building the test showed two mistakes in the simulation: a team without the first permission gets nothing at all, and WordPress checks each trash permission on its own. Both were fixed before any rules were drawn.

These are simulations of an ideal Heist. The real one will do worse, so its true chance is lower than the table says.

**A simple habit gets part of the way.** In the simulation, always watching the team seen least so far scored about 78%, roughly three quarters of the possible gain, and would pass about 1 time in 3. If Heist passes, that doesn't show it is cleverer than this habit. Testing that too would cost about $2.50 more and isn't in the costs above.

To rerun the simulation: `python scripts/size_wordpress.py 8 .03 120 7`

## 4. Cost

- Round 2's counted runs averaged $0.08 per model call, and one test takes 16 calls, so about $1.30 a test.
- The tall screenshots will push that up, to about $0.10 a call at my estimate. The practice test will show the real figure, and I'll stop there if the total would go past $20.
- The code will stop at $19 for this app: at most $3 for practice, and the tests that count get whatever is left.
- The Console's monthly spend limit has stopped two runs before. It needs about $20 of room before the start.

## 5. Risks

- **It may well fail.** That gets reported in the first line, next to the Wikipedia result.
- **One screen says a lot about one team,** which also helps random recordings.
- **Browser crashes.** The editor crashed twice when one browser opened it for a second person. A fresh browser each time fixed it.
- **Slow first start.** The first install stalled for a minute, then took 1 second. I don't know why; it hasn't come back.
- **Still made-up teams on a private copy.** A pass would mean "it worked on two apps", not "it works on any app".

## 6. Order of work after a yes

1. Free: change the instructions and rule format, test them without a model, and lock them.
2. Free: draw the rules, write the answer key, record all 80 situations and check each one against the app.
3. Paid: one practice test, then a check of the real cost.
4. Paid: the tests that count.
5. Free: rescore with separate code, write up pass or fail, and update the page.

**Not part of this test:** having Heist build a working copy of the app from its rulebook. That could come later, and could be marked the same way: do the copy and the real app do the same thing?

## 7. Log

- **30 December 2026, locked:** commit `5ae3e23` holds the instructions, rule format, marking, recorder and checks. It was pushed before the real rules were drawn.
- **Then drawn, once:** commit `cd99a7e` holds the rules, answer key and split.
- **One change after the draw, a crash fix:** Windows briefly locked a finished recording's folder, so the recorder stopped partway. It now tries the rename again. I deleted that partial set and recorded all 80 again. What gets recorded didn't change.
- **Recorded and checked:** all 80 situations. What the app really did matches the answer key in 80 of 80. No model has seen any of it, and nothing has been spent.
- **31 December 2026, practice test done. It doesn't count.** It used its own made-up rules. 16 calls, no retries, no badly formed answers, $1.32 in all, or $0.083 a call. After 5 extra recordings, Heist's picks gave 30 of 32 right and random ones 26 of 32. That is one test, so it says little about the real result. Nothing was changed because of it.
- **Expected cost of the 10 tests that count:** about $13, or $16 if every call costs as much as the dearest one here. $17.68 of the $19 is left, and the code won't start a call with less than $0.80 left, so both fit.
- **31 December 2026, the 10 tests that count: passed.** Lead 10.0 points, ahead in 9 of 10. 160 calls, no badly formed answers, $14.55. Nothing in the test changed after the practice run. See [RESULT-WORDPRESS.md](RESULT-WORDPRESS.md).
