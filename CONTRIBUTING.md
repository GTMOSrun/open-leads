# Contributing

The easiest useful change is one table row: a public source in `docs/SOURCES.md`, or a signal in `docs/SIGNALS.md`. You don't need to write code for that. Say what you used it for.

For code:

1. `python3 leads.py demo` and `python3 -m unittest` both run with nothing installed and no network.
2. Standard library only. A new dependency needs a very good reason.
3. Change a rule in `tools/check.py`, add a test for it. A lead the old rule let through, or wrongly dropped, makes the best test.
4. Found a lead that beat the checker? Open an issue with the source URL and the quote. Leave people's names out.

What won't be merged: LinkedIn scraping, email guessing, sending messages, anything that gets around a login, a paywall or robots.txt, and any source whose terms don't allow the use.

Use invented companies on `.example` domains in tests, demos and screenshots. Never real ones.
