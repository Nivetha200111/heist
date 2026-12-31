"""The rule map for the Odoo demo: its format, and how plain code applies it.

No answers in here, and nothing from sealed/. Conditions come only from what a situation's
sentence says: who claims, who handles it, and the amount.

How a map is read:
- A rule applies when all its conditions hold. An empty list or null means "any".
- When several rules apply, the last one in the list wins.
- If no rule applies, the map has no answer.
"""
import re

import jsonschema

ACTIONS = ["submit", "approve"]
STAFF = ["Olivia (Owner)", "Frank (Finance)", "Sara (Sales manager)", "Tom (Support manager)",
         "Raj (Sales rep)", "Uma (Support agent)", "Nina (New hire)"]
RESULTS = {
    "waiting": "the claim was submitted and now waits for someone to approve it",
    "approved": "the claim is approved",
    "refused": "they could not do it, and the claim stayed as it was",
}


def _obj(**props):
    return {"type": "object", "properties": props, "required": list(props), "additionalProperties": False}


def _list(values):
    return {"type": "array", "items": {"type": "string", "enum": values}}


_NUMBER = {"type": ["number", "null"]}
SCHEMA = _obj(
    rules={"type": "array", "items": _obj(
        in_words={"type": "string"}, actions=_list(ACTIONS), claimants=_list(STAFF), approvers=_list(STAFF), own_claim={"type": ["boolean", "null"]},
        amount_over=_NUMBER, amount_up_to=_NUMBER,
        outcome={"type": "string", "enum": list(RESULTS)}, confidence={"type": "number"},
    )},
    not_seen_yet={"type": "array", "items": {"type": "string"}},
    worth_checking={"type": "array", "items": {"type": "string"}},
)


def problems(rule_map):
    """Everything wrong with a map's form. Empty = usable."""
    found = [f"{'/'.join(map(str, e.absolute_path)) or 'map'}: {e.message}"
             for e in jsonschema.Draft202012Validator(SCHEMA).iter_errors(rule_map)]
    return found or [f"rules/{i}: confidence must be from 0 to 1"
                     for i, r in enumerate(rule_map["rules"]) if not 0 <= r["confidence"] <= 1]


def facts(scenario):
    """Read who, what and how much from the sentence, as the learner does."""
    text, who = scenario["description"], r"(\w+ \([\w ]+\))"
    if m := re.fullmatch(who + r" submits a \$(\d+) meal claim\.", text):
        return {"action": "submit", "claimant": m[1], "approver": None, "amount": int(m[2])}
    m = re.fullmatch(who + r" tries to approve (?:their own \$(\d+) meal claim|a \$(\d+) meal claim from " + who + r")\.", text)
    return {"action": "approve", "claimant": m[4] or m[1], "approver": m[1], "amount": int(m[2] or m[3])}


def applies(r, f):
    return (not r["actions"] or f["action"] in r["actions"]) and (not r["claimants"] or f["claimant"] in r["claimants"]) \
        and (not r["approvers"] or f["approver"] in r["approvers"]) \
        and (r["own_claim"] is None or f["action"] == "approve" and r["own_claim"] == (f["approver"] == f["claimant"])) \
        and (r["amount_over"] is None or f["amount"] > r["amount_over"]) and (r["amount_up_to"] is None or f["amount"] <= r["amount_up_to"])


def predict(rule_map, scenario):
    """One of RESULTS, or None = no answer."""
    f = facts(scenario)
    hits = [r["outcome"] for r in rule_map["rules"] if applies(r, f)]
    return hits[-1] if hits else None
