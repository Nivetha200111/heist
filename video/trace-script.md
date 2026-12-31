# The replay video: one real run of the agent

About 1 min 55 s, 1920×1080. Voice: Mia Moore (AI, ElevenLabs), one take, sped up 1.12×.

It replays `runs/round-2/seed-11.json` (Study 2, run 1, on the software behind Wikipedia). The left pane shows the recordings the agent was given: real screenshots and the click log. The right pane shows what Claude Opus 5.6 wrote at each step, word for word: its notes, its rules and how sure it is, its biggest unknown, the options it compared, its pick and what it expected to see. Under both are the two agents' exam scores as counts. Only pool recordings appear, never exam ones. People are titled by their job; where the agent's own words use a name, the job is added beside it.

## The look

`video/trace.html` has three looks, picked by `HEIST_THEME`: `title` (a film title card: flat red, black letterbox bars, cream paper for what the agent writes; the default), `control` and `white`. An earlier bright look is kept for reference only: `trace-bright.html` with `heist-trace-bright.mp4`.

## The voice

Pauses are added so each step can be read. A pause only ever goes in the middle of a silence measured in the voice file (`silencedetect`), never at a transcript word time, and none is longer than 0.7 s. Where the voice does not stop, no pause is added. `--check` fails if any cut point is louder than -38 dB, and every piece fades over 12 ms at both ends.

```
python video/make_trace.py --time words.json voice.mp3 1.12   # once per voice take; runs --check
python video/make_trace.py --check
HEIST_WORKERS=10 python video/make_trace.py
```

| Screen | What is said |
|---|---|
| Cold open | Nobody told this AI the rules of this app. It worked them out by watching. Forty-eight out of forty-eight. |
| What it's for | Every app has rules nobody wrote down. Who can approve this? Who can edit that? Heist is an AI agent that finds them, by watching people use the app. |
| A real run | Here's a real run, replayed. It starts with three recordings. Screenshots, and a log of every click. |
| It reads | Claude reads them. Then it writes a rulebook: six rules, each with a confidence. And a list of what it hasn't seen. |
| A hidden exam | Then, a hidden exam. Forty-eight situations it has never seen, marked by plain code. Twenty-five right. |
| It chooses | Now it chooses what to watch next. Its biggest gap: four pages nobody has opened. It weighs its options, and asks for one. The administrator, moving a page. It expects a notice there to say who's allowed. |
| It watches | And there it is. It rewrites its rulebook. Twenty-nine. |
| Steps 2 to 4 | Three more picks, one page each. Thirty-one. Thirty-five. Forty-two. |
| Its last pick | Its last pick tests one open question: how new an account can be. Forty-eight out of forty-eight. |
| The random agent | The same model, with random recordings: forty-one. |
| All 20 scored runs | One run proves nothing. So I ran twenty, on two apps. Choosing won sixteen, tied two, lost two. And the first version failed. |
| Another app | On expense software, it asked to watch the new hire, and found she could approve her own claims. |
| Who it's for | So, who is it for? Finance teams, checking who can really approve what. Tech teams, replacing an old system. And security teams, before an AI agent gets an account. It's called Heist. I built it. |

Older cuts are still buildable: the 3D eval study (`HEIST_CUT=study`), the 2D animated cut (`HEIST_CUT=fast`) and the long walkthrough, all through `make_walkthrough.py`.
