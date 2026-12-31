# Heist

**It passed on a second app, WordPress.** After 5 extra recordings: 81% right against 71% for random,
ahead in 9 of 10 tests. Most of that came from one simple habit. See [RESULT-WORDPRESS.md](RESULT-WORDPRESS.md).

**Round 2 passed, on the software behind Wikipedia.** After 5 extra recordings, the ones Heist asked for gave a rule map that
was 98% right, against 83% for random ones, and it was ahead in all 5 runs. See [RESULT2.md](RESULT2.md).

**Round 1 failed.** The first version led by 0.8 points. It needed 10. See [RESULT.md](RESULT.md).

Heist watches recordings of an app, works out the app's hidden rules, and asks
for the exact recording that would clear up what it is least sure about.

**A demo on business software, Odoo:** it suspected a new hire's expenses were approving themselves, asked to
see one, and confirmed it. It already knew how Odoo works, so this isn't a test. See [RESULT-ODOO.md](RESULT-ODOO.md).

## Status: kill test

Right now this repo exists to answer one question:

> With the same number of recordings, do the ones Heist asks for give a more
> accurate rule map than random ones?

The first answer was no. Round 2 tested a better asker once, on new hidden rules ([ROUND2.md](ROUND2.md)).
Both rounds used the same app, so I then tested a second one, WordPress ([PLAN-WORDPRESS.md](PLAN-WORDPRESS.md)).

The plan and the pass rule, both written before any results, are in PLAN.md.

## Run it

```
pip install -r requirements.txt
python -m playwright install chromium
python scripts/get_app.py            # download the test app
python scripts/setup_app.py          # install it
python scripts/setup_app.py load     # load the test's settings, accounts and pages
python scripts/record.py             # record all 120 scenarios, about 3 minutes
python sealed/dry_run.py <folder>    # check everything without paying for a model
python scripts/run.py practice       # needs Claude API access: ant auth login, or ANTHROPIC_API_KEY
python scripts/run.py counted        # (ant CLI: https://platform.claude.com/docs/en/cli-sdks-libraries/cli/quickstart)
python scripts/run.py report
# These run round 2. Set HEIST_ROUND=1 for round 1. The practice seed is round 1 only.
python scripts/build_site.py         # pack the replay page into dist/
node dist/server.js                  # http://localhost:4100
```

The WordPress test. `HEIST_ROUND=3` is the real one and `HEIST_ROUND=30` is practice, with its own made-up rules:

```
python scripts/get_wordpress.py                          # download and check WordPress
python scripts/setup_wordpress.py                        # install it
HEIST_ROUND=3 python scripts/setup_wordpress.py load     # load the hidden rules, people and posts
HEIST_ROUND=3 python scripts/record_wordpress.py         # record all 80 situations, about 4 minutes
HEIST_ROUND=3 python sealed/check_wordpress.py           # check every recording against the answer key
HEIST_ROUND=30 python sealed/dry_run_wordpress.py <folder>   # the whole test with a stand-in, free
HEIST_ROUND=30 python scripts/run.py practice            # costs API credits
HEIST_ROUND=3 python scripts/run.py counted              # costs API credits
```
