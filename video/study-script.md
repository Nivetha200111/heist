# The eval study video (3D)

About 83 seconds, 1920×1080. Voice: Mia Moore (AI, ElevenLabs), one take, sped up 1.18×. Drawn in 3D with three.js and rendered frame by frame.

Build it:

```
HEIST_CUT=study python video/make_walkthrough.py --time words.json voice.mp3 1.18   # once per voice take
HEIST_CUT=study HEIST_GL=gpu HEIST_WORKERS=10 python video/make_walkthrough.py
```

Every number on screen is read from the saved runs by `data()` in `make_walkthrough.py`.

| Screen | What is said | What is shown |
|---|---|---|
| The question | Can an AI agent work out what it needs to learn next? I ran an eval to find out. | The agent among floating recordings |
| The task | The agent watches recordings of an app, and writes down its hidden rules. Who can approve what. Who can edit what. | Recordings fly to the agent; one real rule it wrote, as JSON |
| The setup | Two agents. Same model, Claude Opus. Same three recordings to start. Then five more each. One gets them at random. The other chooses its own. | Two robots, three cards each, then dice against chosen picks |
| The exam | Then an exam. Situations neither agent has seen. Plain code marks every answer. And the pass mark is set before each study. | Two walls of 48 tiles marked right or wrong (study 2, run 1), and two lines of `score.py` |
| Study 1 | Study one, on the software behind Wikipedia. The choosing agent got eighty-five percent right. The random one, eighty-four. No real difference. It failed. Why? It was choosing blind. It never saw the screenshots. | Score against recordings watched, for both agents |
| Study 2 | Study two. I rebuilt how it chooses, and drew fresh rules. Ninety-eight percent right. Random, eighty-three. And in all five runs, its first request was the same. Show me the administrator. | The same chart on fresh rules; five agents all asking for the administrator |
| Study 3 | Study three. A different app, WordPress. Ten runs. Eighty-one percent right. Random, seventy-one. | One pair of points per run |
| All 20 runs | Across all twenty runs, choosing won sixteen, tied two, and lost two. | All 20 pairs, coloured by won, tied, lost |
| Case study | One more test. In a test company's expense software, I hid a gap. A new hire who could approve their own claims. The agent was fifty percent sure. It asked to watch the new hire. Ninety-three percent. | The staff, the stamped claim, the real Odoo screen, the agent's confidence |
| The end | An agent that knows what it doesn't know could learn your software's rules from a few recordings. It's called Heist. I built it. | Name, tools, GitHub |

The older cuts are still buildable: the 2D animated one (`HEIST_CUT=fast`) and the long walkthrough (no `HEIST_CUT`).
