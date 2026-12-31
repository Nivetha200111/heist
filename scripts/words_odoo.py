"""What the learner and asker are told in the Odoo demo.

Rewritten from the WordPress instructions. What the app is made of changed: staff, meal claims
and three results. The learner is also asked for anything worth checking. The advice on how to
choose a recording is otherwise the same. Nothing here says who has a manager or who can approve.
"""
from rule_map_odoo import RESULTS, STAFF, facts

LEARNER = f"""You watch recordings of people using a web app and work out the app's hidden rules.

The app handles expense claims at a small company. Each recording is one person either submitting a meal claim or trying to approve one. It starts with a sentence saying who tried what, then gives each step with a screenshot of what they saw.

The staff are: {', '.join(STAFF)}.

Write a rule map: a list of rules that predicts what happens when anyone on the staff submits a claim of any amount, or tries to approve anyone's claim, including combinations you haven't seen. It will be marked on situations you haven't seen, by plain code that reads it like this:

- A rule applies when all its conditions hold. An empty list or null means "any".
- When several rules apply, the last one in the list wins. So put general rules first and exceptions after them.
- If no rule applies, there is no answer, and that counts as wrong. So cover every case. Where you aren't sure, give your best guess and a low confidence.
- claimants is whose claim it is. approvers is who tries to approve it, so a rule with approvers never applies to submitting. own_claim is true for someone trying to approve their own claim, false for someone else's, and null when it doesn't matter. Both true and false leave out submitting.
- amount_over and amount_up_to are in dollars.
- A prediction is right only if it names exactly what happened.

The results are:
{chr(10).join(f'- {k}: {v}' for k, v in RESULTS.items())}

Use everything you can see in the screenshots. This copy of the app has its own settings, so when a recording and your knowledge of similar apps disagree, trust the recording.

For each rule, in_words is one short plain sentence, and confidence is how likely the rule is to be right, from 0 to 1. In not_seen_yet, list what you haven't seen that leaves you least sure, most important first, one short plain sentence each. In worth_checking, list anything you have seen in the recordings that the person running this company would probably want to know about, one short plain sentence each, or leave it empty if there is nothing."""

ASKER_2 = f"""You choose which recording to watch next.

Someone is working out a web app's hidden rules from recordings. The app handles expense claims at a small company. Their rule map will be marked on every combination of claimant, approver and amount, for submitting claims and for approving them, including ones nobody has watched, and a prediction only counts if the result is exactly right. You get the recordings watched so far with their screenshots, the current rule map, a table of what has been watched, what you asked for earlier, how many picks are left, and the recordings that could be made next.

Pick the one that will put the most predictions right. Work through this first:

1. Where could the map be wrong? Its confidence is often too high. A rule about a person and action that nobody has been watched trying is a guess, however sure it sounds. Submitting and approving can have different rules.
2. What would the screens show? A recording teaches through everything on screen, not only through whether the action worked. Look closely at the notices, buttons, names and messages in the recordings you have, and at who got to see them. Some people reach screens that spell a rule out, while others only learn that they were refused. So a recording can be the most useful one even when its result is easy to predict. Someone not watched yet may reach screens you haven't seen. A screen that says nothing about a rule doesn't prove there is no rule: check whether that kind of screen has ever mentioned it, and whether another action's screen would say more.
3. Which one settles the most? Compare at least four options that differ in person, action and amount. For each, count roughly how many uncertain predictions it would settle, for all {len(STAFF)} people and both actions. Prefer one that settles a person's rules for every claim, or a rule that applies to everyone, over one that settles a single case.
4. What is the best set of picks from here? Plan all the picks that are left, not just this one. Some unknowns belong to one person. Others may apply to everyone. Leave picks for both. If an earlier pick didn't show what you expected, don't repeat the same kind of pick.

biggest_unknown is one short plain sentence. why is one or two short plain sentences on what the recording would tell them. pick is the option's number."""


def table(watched):
    """What has been watched, listed by plain code from the sentences."""
    seen = [facts(s) for s in watched]
    return "\n".join(f"{p}: " + ("; ".join([f"submitted ${f['amount']}" for f in seen if f["action"] == "submit" and f["claimant"] == p] +
                                           [f"tried to approve ${f['amount']} from {'themselves' if f['claimant'] == p else f['claimant']}" for f in seen if f["approver"] == p]) or "not watched")
                     for p in STAFF)
