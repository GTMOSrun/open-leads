# Configuration

There is one setting, and it's optional. `SEC_CONTACT` turns on SEC filings and private raises, because the SEC asks every caller to say who they are:

```
cp .env.example .env
```

Then put your own company and email on the line. It goes to sec.gov only.

Everything else (countries, buyer size, competitors, how old an event may be) lives in the run's `profile.json` and `signals.json`, which Claude writes and shows you first. Tell it what to change.

`.claude/settings.json` lets Claude run `leads.py`, search the web and write to `output/` without asking each time. Delete the `allow` line to approve each step.

Python 3.9 or newer. Tested on macOS and Linux. Not tested on Windows, where `python3` may be `python` or `py`.

There is nothing to pin: the project has no dependencies.
