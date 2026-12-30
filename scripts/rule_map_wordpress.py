"""The rule map for the WordPress round: its format, and how plain code applies it.

No answers in here, and nothing from sealed/. rule_map.py hands over to this file when
the round is WordPress.

How a map is read:
- A rule applies when all its conditions hold. An empty list means "any".
- When several rules apply, refused beats sent for review, which beats worked.
- If no rule applies, the map has no answer.
"""
import re

import jsonschema

ACTIONS = ["edit", "trash", "publish"]
TEAMS = ["Amber", "Blue", "Coral", "Green", "Indigo", "Lilac", "Olive", "Teal"]
WHOSE = ["their own", "someone else's"]
STATUS = ["draft", "published"]
# Weakest first: the last one that applies wins.
RESULTS = {
    "worked": "they did what they tried to do",
    "sent for review": "their change was saved, but the post is now waiting for review and isn't published",
    "refused": "nothing changed",
}


def _obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _list(values):
    return {"type": "array", "items": {"type": "string", "enum": values}}


SCHEMA = _obj(
    rules={"type": "array", "items": _obj(
        in_words={"type": "string"},
        teams=_list(TEAMS), actions=_list(ACTIONS), whose=_list(WHOSE), status=_list(STATUS),
        outcome={"type": "string", "enum": list(RESULTS)},
        confidence={"type": "number"},
    )},
    not_seen_yet={"type": "array", "items": {"type": "string"}},
)


def problems(rule_map):
    """Everything wrong with a map's form. Empty = usable."""
    found = [f"{'/'.join(map(str, e.absolute_path)) or 'map'}: {e.message}"
             for e in jsonschema.Draft202012Validator(SCHEMA).iter_errors(rule_map)]
    return found or [f"rules/{i}: confidence must be from 0 to 1"
                     for i, r in enumerate(rule_map["rules"]) if not 0 <= r["confidence"] <= 1]


def facts(scenario):
    """Read who, what and which post from the scenario's sentence, as the learner does."""
    m = re.fullmatch(r"\w+ from the (\w+) team tries to (edit|trash|publish) "
                     r"(?:their own (draft|published post) \w+|the (draft|published post) \w+, which \w+ wrote)\.", scenario["description"])
    return {"team": m[1], "action": m[2], "whose": WHOSE[0 if m[3] else 1], "status": STATUS[(m[3] or m[4]) != "draft"]}


def applies(rule, f):
    return all(not rule[field] or f[fact] in rule[field]
               for field, fact in (("teams", "team"), ("actions", "action"), ("whose", "whose"), ("status", "status")))


def predict(rule_map, scenario):
    """One of RESULTS, or None = no answer."""
    f = facts(scenario)
    hits = [r["outcome"] for r in rule_map["rules"] if applies(r, f)]
    return max(hits, key=list(RESULTS).index) if hits else None
