I built an AI agent that works out an app's hidden rules by watching people use it. The first version failed its own test.

Every app has rules nobody wrote down. Who can approve this expense? Who can edit that page? New people learn them by watching, then asking the right question. I wanted to know if an AI agent could do the same.

It's called Heist. It runs a loop:
1. Record: a Playwright script uses the app as one person and saves screenshots plus a log of every click.
2. Learn: Claude Opus 5.6 reads the recordings and writes a rulebook as JSON, with a confidence for each rule and a list of what it hasn't seen.
3. Ask: it names its biggest unknown, compares its options and picks the recording to watch next.
4. Check: plain Python marks its predictions on situations it has never seen. No AI judge.

The question: with the same number of recordings, does choosing beat random? Two agents, same model, same three starting recordings, five more each. I set the pass mark before every study.

Study 1, the software behind Wikipedia: 84.6% against 83.8%. It failed. The part that chose what to watch never saw the screenshots.

I fixed that, drew new hidden rules and ran it again.

Study 2, same app, fresh rules: 98.3% against 83.3%, ahead in 5 of 5 runs. In every run its first request was to watch the administrator, because that screen spells out who is allowed. I hadn't named the administrator. I had told it that some people reach screens that spell a rule out.

Study 3, WordPress: 80.6% against 70.6%, ahead in 9 of 10 runs.

Across all 20 scored runs, choosing won 16, tied 2 and lost 2. Total model cost: $43.12.

One more run, a demo on Odoo expense software. I left one setting empty on purpose, so a new hire's claims approved themselves. Claude already knows how Odoo works in general. It couldn't know who at this company was slipping through. It watched three ordinary claims, asked to see the new hire's, and flagged it: "Nina's $40 claim was approved the moment she submitted it, with herself recorded as approver..."

Where I think it helps: finance teams checking who can approve what, teams replacing an old system, and security teams checking an account before an AI agent gets it.

What I'd pass on to anyone building agents:
• Write the pass mark before you run anything.
• Always run a baseline on the same model. Random recordings alone reached 83%.
• Don't let the model mark its own work.
• Let the failure stand. The fix only counts because it passed a new test.

It's a personal project and I'm still testing it. The video replays one real run: what the agent was shown and what it wrote.

Full write-up: https://medium.com/@nyra2031/i-built-an-ai-agent-that-works-out-an-apps-hidden-rules-by-watching-the-first-version-failed-d1814766cc3d
Results and replay: https://replay-production-67a922b1.up.railway.app
Code: https://github.com/Nivetha200111/heist

Voice in the video: AI, from ElevenLabs.

#AIAgents #Evals #LLM
