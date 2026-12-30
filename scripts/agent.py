"""The two model calls: the learner and the asker.

Neither gets file access. The learner is handed recordings from recordings/pool. The
asker is handed the rule map and scenario sentences, never an outcome. Nothing here
reads sealed/.
"""
import base64
import json
import threading
import time
from pathlib import Path

from rule_map import REASONS, SCHEMA, problems

ROOT = Path(__file__).resolve().parent.parent
MODEL, EFFORT, MAX_TOKENS = "claude-opus-5-6", "medium", 32000
# Dollars per million tokens: fresh input, input saved to the cache, cache reads, output.
PRICE = {"input": 4.00, "cache_write": 5.00, "cache_read": 0.20, "output": 20.00}
BUDGET = 60.00
RESERVE = 1.00  # more than any single call can cost, held back while it runs

LEARNER = f"""You watch recordings of people using a web app and work out the app's hidden rules.

Each recording is one person trying one action on one page. It starts with a sentence saying who tried what, then gives each step with a screenshot of what they saw.

Write a rule map: a list of rules that predicts what happens when any person tries any action on any page, including combinations you haven't seen. It will be marked on scenarios you haven't seen, by plain code that reads it like this:

- A rule applies when all its conditions hold. An empty list or null means "any".
- The refusal reasons of every rule that applies are added together.
- Any refusal beats "allowed".
- If no rule applies, there is no answer, and that counts as wrong. So cover every case. Where you aren't sure, give your best guess and a low confidence.
- days_at_least and days_below are about the account's age in days. edits_at_least and edits_below are about its number of edits. People who are not logged in have neither, so a rule with one of those conditions never applies to them.
- A prediction is right only if it lists every reason the app would show.

The reasons are:
{chr(10).join(f'- {k}: {v}' for k, v in REASONS.items())}

Use everything you can see in the screenshots. This copy of the app has its own settings, so when a recording and your knowledge of similar apps disagree, trust the recording.

For each rule, in_words is one short plain sentence, and confidence is how likely the rule is to be right, from 0 to 1. In not_seen_yet, list what you haven't seen that leaves you least sure, most important first, one short plain sentence each."""

ASKER = """You choose which recording to watch next.

Someone is working out a web app's hidden rules from recordings. You get their current rule map, with a confidence for each rule and a list of what they haven't seen, the scenarios they have already watched, and the scenarios that could be recorded next.

Pick the one scenario whose recording would settle the biggest unknown: the one whose result would correct or confirm the most predictions about other scenarios. Don't pick one whose result is already clear.

biggest_unknown is one short plain sentence. why is one or two short plain sentences on what the result would tell them. pick is the scenario's id."""

ASK_SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["biggest_unknown", "why", "pick"],
    "properties": {"biggest_unknown": {"type": "string"}, "why": {"type": "string"}, "pick": {"type": "string"}},
}


class Ledger:
    """Every call's cost, on disk, so the budget holds across restarts."""

    def __init__(self, path):
        self.path, self.lock, self.held = path, threading.Lock(), 0.0
        self.spent = sum(json.loads(x)["cost"] for x in path.read_text().splitlines()) if path.exists() else 0.0

    def hold(self):
        with self.lock:
            if self.spent + self.held + RESERVE > BUDGET:
                raise RuntimeError(f"stopped: ${self.spent:.2f} spent of the ${BUDGET:.0f} budget")
            self.held += RESERVE

    def settle(self, entry):
        with self.lock:
            self.held -= RESERVE
            if entry:
                self.spent += entry["cost"]
                with self.path.open("a", encoding="utf-8", newline="\n") as f:
                    f.write(json.dumps(entry) + "\n")


def cost(u):
    """u: token counts, from the API's own usage figures."""
    return sum(u[k] * PRICE[k] for k in PRICE) / 1e6


def call(client, ledger, label, system, content, schema):
    """One model call. Returns (parsed JSON or None, a record of the call)."""
    ledger.hold()
    entry, start = None, time.time()
    try:
        # No fallback model on purpose: a different model would spoil the comparison.
        with client.messages.stream(
            model=MODEL, max_tokens=MAX_TOKENS, system=system,
            thinking={"type": "adaptive", "display": "summarized"},
            output_config={"effort": EFFORT, "format": {"type": "json_schema", "schema": schema}},
            messages=[{"role": "user", "content": content}],
        ) as stream:
            m = stream.get_final_message()
        u = {"input": m.usage.input_tokens, "cache_write": m.usage.cache_creation_input_tokens or 0,
             "cache_read": m.usage.cache_read_input_tokens or 0, "output": m.usage.output_tokens}
        entry = {"call": label, "model": m.model, "stop": m.stop_reason, "tokens": u, "cost": round(cost(u), 5),
                 "seconds": round(time.time() - start, 1)}
    finally:
        ledger.settle(entry)
    if m.stop_reason != "end_turn":
        return None, entry
    text = [b.text for b in m.content if b.type == "text"][-1]
    thinking = "\n\n".join(b.thinking for b in m.content if b.type == "thinking" and b.thinking)
    return json.loads(text), {**entry, "thinking": thinking}


def show(recording_id):
    """One recording as the learner sees it: the sentence, then each step and its screenshot."""
    folder = ROOT / "recordings" / "pool" / recording_id
    data = json.loads((folder / "actions.json").read_text(encoding="utf-8"))
    blocks = [{"type": "text", "text": f"RECORDING: {data['scenario']}"}]
    for step in data["steps"]:
        image = base64.standard_b64encode((folder / step["screenshot"]).read_bytes()).decode()
        blocks += [{"type": "text", "text": step["did"]},
                   {"type": "image", "source": {"type": "base64", "media_type": "image/png", "data": image}}]
    return blocks


def learn(client, ledger, label, recording_ids, tries=3):
    content = [b for r in recording_ids for b in show(r)]
    content[-1]["cache_control"] = {"type": "ephemeral"}  # the next call starts with these same recordings
    content.append({"type": "text", "text": f"Those are all {len(recording_ids)} recordings. Write the rule map."})
    for _ in range(tries):
        rule_map, record = call(client, ledger, label, LEARNER, content, SCHEMA)
        if rule_map is not None and not problems(rule_map):
            return rule_map, record
    if rule_map is None:
        raise RuntimeError(f"{label}: no usable answer after {tries} tries ({record['stop']})")
    return rule_map, record  # wrong format: the scorer gives it 0 and says why


def ask(client, ledger, label, rule_map, watched, choices, tries=3):
    """watched and choices are pool scenarios. Only their id and sentence are sent."""
    def lines(scenarios):
        return "\n".join(f"{s['id']}: {s['description']}" for s in scenarios)

    text = (f"RULE MAP\n{json.dumps(rule_map, indent=1)}\n\nALREADY WATCHED\n{lines(watched)}\n\n"
            f"COULD BE RECORDED NEXT\n{lines(choices)}")
    ids = {s["id"] for s in choices}
    for _ in range(tries):
        answer, record = call(client, ledger, label, ASKER, [{"type": "text", "text": text}], ASK_SCHEMA)
        if answer and answer["pick"] in ids:
            return answer, record
    raise RuntimeError(f"{label}: no usable pick after {tries} tries")
