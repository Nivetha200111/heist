"""The rule map: what the learner must return, and how plain code applies it.

No answers in here. It uses only what a scenario's sentence says and what the app
shows on screen, and it imports nothing from sealed/.

How a map is read:
- A rule applies when all its conditions hold. An empty list or null means "any".
- The refusal reasons of every rule that applies are added together.
- Any refusal beats "allowed".
- If no rule applies, the map has no answer.
- Someone who isn't logged in has no account age or edit count, so a rule with a
  condition on either never applies to them.
"""
import re

import jsonschema

from rounds import ODOO, WORDPRESS

ACTIONS = ["edit", "move"]
PAGES = ["Volcano", "Comet", "Glacier", "Harbour", "Lantern", "Orchid"]
PEOPLE = ["not logged in", "ordinary user", "trusted editor", "administrator", "blocked user"]
# Our short name -> what the screen says.
REASONS = {
    "login": "you must be logged in",
    "no_move_right": "you do not have permission to move pages",
    "protected": "this page has been protected",
    "blocked": "your username or IP address has been blocked",
}


def _obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _list(values):
    return {"type": "array", "items": {"type": "string", "enum": values}}


_NUMBER = {"type": ["integer", "null"]}
SCHEMA = _obj(
    rules={"type": "array", "items": _obj(
        in_words={"type": "string"},
        actions=_list(ACTIONS), pages=_list(PAGES), people=_list(PEOPLE),
        days_at_least=_NUMBER, days_below=_NUMBER, edits_at_least=_NUMBER, edits_below=_NUMBER,
        outcome={**_list(["allowed", *REASONS]), "minItems": 1},
        confidence={"type": "number"},
    )},
    not_seen_yet={"type": "array", "items": {"type": "string"}},
)


def problems(rule_map):
    """Everything wrong with a map's form. Empty = usable."""
    found = [f"{'/'.join(map(str, e.absolute_path)) or 'map'}: {e.message}"
             for e in jsonschema.Draft202012Validator(SCHEMA).iter_errors(rule_map)]
    if found:
        return found
    for i, r in enumerate(rule_map["rules"]):
        if "allowed" in r["outcome"] and set(r["outcome"]) != {"allowed"}:
            found.append(f"rules/{i}: can't be both allowed and refused")
        if not 0 <= r["confidence"] <= 1:
            found.append(f"rules/{i}: confidence must be from 0 to 1")
    return found


def facts(scenario):
    """Read who, what and where from the scenario's sentence, as the learner does."""
    text = scenario["description"]
    action, page = re.search(r"tries to (edit|move) the page (\w+)\.$", text).groups()
    if text.startswith("Someone who is not logged in"):
        return {"action": action, "page": page, "person": PEOPLE[0], "days": None, "edits": None}
    who = re.search(r"an? (.+) whose account was made (?:(today)|(\d+) days ago) and has (\d+) edits", text)
    return {"action": action, "page": page, "person": who[1], "days": int(who[3] or 0), "edits": int(who[4])}


def applies(rule, f):
    def within(value, low, high):
        if low is None and high is None:
            return True
        return value is not None and (low is None or value >= low) and (high is None or value < high)

    return ((not rule["actions"] or f["action"] in rule["actions"])
            and (not rule["pages"] or f["page"] in rule["pages"])
            and (not rule["people"] or f["person"] in rule["people"])
            and within(f["days"], rule["days_at_least"], rule["days_below"])
            and within(f["edits"], rule["edits_at_least"], rule["edits_below"]))


def predict(rule_map, scenario):
    """[] = allowed, a sorted list of reasons = refused, None = no answer."""
    f = facts(scenario)
    hits = [r["outcome"] for r in rule_map["rules"] if applies(r, f)]
    if not hits:
        return None
    return sorted({reason for outcome in hits for reason in outcome} - {"allowed"})


if WORDPRESS:  # its own format and its own way of reading a scenario
    from rule_map_wordpress import SCHEMA, applies, facts, predict, problems  # noqa: E402, F401
if ODOO:
    from rule_map_odoo import SCHEMA, applies, facts, predict, problems  # noqa: E402, F401
