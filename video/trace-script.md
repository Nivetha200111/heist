# The replay video: one real run of the agent

About 1 min 52 s, 1920×1080. Voice: Mia Moore (AI, ElevenLabs), one take, sped up 1.18×, with short holds so each step can be read.

It replays `runs/round-2/seed-11.json` (Study 2, run 1, on the software behind Wikipedia). The left pane shows the recordings the agent was given: real screenshots and the click log. The right pane shows what Claude Opus 5.6 wrote at each step, word for word: its notes, its rules and how sure it is, its biggest unknown, the options it compared, its pick and what it expected to see. Under both are the two agents' exam scores as counts. Only pool recordings appear, never exam ones. People are titled by their job; where the agent's own words use a name, the job is added beside it.

Build it:

```
python video/make_trace.py --time words.json voice.mp3 1.18   # once per voice take
HEIST_WORKERS=10 python video/make_trace.py
```

| Screen | What is said |
|---|---|
| What it's for | Every app has rules nobody wrote down. Who can approve this. Who can edit that. Heist is an AI agent that works them out, by watching people use the app. |
| A real run | This is a real run, replayed. It gets three recordings of people using an app. Screenshots, and a log of every click. |
| It reads | Claude reads them, and writes a rulebook. Six rules, each with a confidence. And a list of what it hasn't seen. |
| A hidden exam | Behind its back, plain code tests that rulebook on forty-eight situations it has never seen. Twenty-five right. |
| It chooses | Now it chooses what to watch next. Its biggest gap: four pages nobody has opened. It compares its options, and picks one. An administrator, moving a page. It predicts a notice there will say who's allowed. |
| It watches | And there it is. It rewrites its rulebook. Twenty-nine. |
| Steps 2 to 4 | Three more picks, one page each. Thirty-one. Thirty-five. Forty-two. |
| Its last pick | It saved its last pick for one open question: how new an account can be. Forty-eight out of forty-eight. |
| The random agent | The same model, with random recordings: forty-one. |
| All 20 scored runs | One run proves nothing. So I ran twenty, on two apps. Choosing won sixteen, tied two, lost two. And the first version failed. It was choosing without seeing the screenshots. |
| Another app | On expense software, it asked to watch the new hire, and found she could approve her own claims. |
| Who it's for | So who is it for? Finance teams, checking who can approve what. Tech teams, writing down what an old system really does, before they replace it. And security teams, before they give an AI agent an account. It's called Heist. I built it. |

Older cuts are still buildable: the 3D eval study (`HEIST_CUT=study`), the 2D animated cut (`HEIST_CUT=fast`) and the long walkthrough, all through `make_walkthrough.py`.
