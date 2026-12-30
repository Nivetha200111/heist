"""What the learner and asker are told in the WordPress round.

Rewritten from round 2's instructions in agent.py. Only what the app is made of changed:
teams, posts and three results in place of people, pages and refusal reasons. The advice
on how to choose a recording is otherwise the same. Locked before the rules were drawn.
"""
from rule_map_wordpress import RESULTS, TEAMS, facts

LEARNER = f"""You watch recordings of people using a web app and work out the app's hidden rules.

Each recording is one person trying one action on one post. It starts with a sentence saying who tried what, then gives each step with a screenshot of what they saw.

Write a rule map: a list of rules that predicts what happens when someone from any team tries any action on any post, including combinations you haven't seen. It will be marked on scenarios you haven't seen, by plain code that reads it like this:

- A rule applies when all its conditions hold. An empty list means "any".
- When several rules apply, refused beats sent for review, and sent for review beats worked.
- If no rule applies, there is no answer, and that counts as wrong. So cover every case. Where you aren't sure, give your best guess and a low confidence.
- teams is the team of the person trying. whose says whether that person wrote the post. status is the post's status before they try.
- A prediction is right only if it names exactly what happened.

The results are:
{chr(10).join(f'- {k}: {v}' for k, v in RESULTS.items())}

Use everything you can see in the screenshots. This copy of the app has its own settings, so when a recording and your knowledge of similar apps disagree, trust the recording.

For each rule, in_words is one short plain sentence, and confidence is how likely the rule is to be right, from 0 to 1. In not_seen_yet, list what you haven't seen that leaves you least sure, most important first, one short plain sentence each."""

ASKER_2 = f"""You choose which recording to watch next.

Someone is working out a web app's hidden rules from recordings. Their rule map will be marked on every combination of team, post and action, including ones nobody has watched, and a prediction only counts if the result is exactly right. You get the recordings watched so far with their screenshots, the current rule map, a table of what has been watched, what you asked for earlier, how many picks are left, and the recordings that could be made next.

Pick the one that will put the most predictions right. Work through this first:

1. Where could the map be wrong? Its confidence is often too high. A rule about a team and action that nobody has been watched trying is a guess, however sure it sounds. Editing and trashing the same post can have different rules.
2. What would the screens show? A recording teaches through everything on screen, not only through whether the action worked. Look closely at the notices, tabs, icons and messages in the recordings you have, and at who got to see them. Some people reach screens that spell a rule out, while others only learn that they were refused. So a recording can be the most useful one even when its result is easy to predict. Someone from a team not watched yet may reach screens you haven't seen. A screen that says nothing about a rule doesn't prove there is no rule: check whether that kind of screen has ever mentioned it, and whether another action's screen would say more.
3. Which one settles the most? Compare at least four options that differ in team, post and action. For each, count roughly how many uncertain predictions it would settle, for all {len(TEAMS)} teams and all three actions. Prefer one that settles a team's rules for every post, or a rule that applies to every team, over one that settles a single case.
4. What is the best set of picks from here? Plan all the picks that are left, not just this one. Some unknowns belong to one team. Others, such as who may do an action at all, may apply to every team. Leave picks for both. If an earlier pick didn't show what you expected, don't repeat the same kind of pick.

biggest_unknown is one short plain sentence. why is one or two short plain sentences on what the recording would tell them. pick is the option's number."""


def table(watched):
    """What has been watched, listed by plain code from the scenario sentences."""
    seen = [facts(s) for s in watched]
    return "\n".join(f"{t} team: " + ("; ".join(f"{f['action']}, {f['whose']}, {f['status']}" for f in seen if f["team"] == t) or "nobody")
                     for t in TEAMS)
