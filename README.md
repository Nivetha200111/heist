# Heist

**Result: it failed.** The recordings Heist asked for gave a lead of 0.8 points over random ones. It needed 10.
See [RESULT.md](RESULT.md).

Heist watches recordings of an app, works out the app's hidden rules, and asks
for the exact recording that would clear up what it is least sure about.

## Status: kill test

Right now this repo exists to answer one question:

> With the same number of recordings, do the ones Heist asks for give a more
> accurate rule map than random ones?

If the answer is no, the idea stops here.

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
python scripts/build_site.py         # pack the replay page into dist/
node dist/server.js                  # http://localhost:4100
```
