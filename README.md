# open-leads: free, open-source alternative to Clay for buying-signal research

Say what you sell. Claude Code finds companies where something just happened, and plain code opens each source and throws out the ones where the quote or date isn't there. It covers the research part of Clay, and it doesn't find emails. No API keys, but you need a Claude plan that includes Claude Code.

[![Stars](https://img.shields.io/github/stars/GTMOSrun/open-leads)](https://github.com/GTMOSrun/open-leads)
[![License: MIT](https://img.shields.io/github/license/GTMOSrun/open-leads)](LICENSE)
[![Last commit](https://img.shields.io/github/last-commit/GTMOSrun/open-leads)](https://github.com/GTMOSrun/open-leads/commits/main)
[![Tests](https://github.com/GTMOSrun/open-leads/actions/workflows/test.yml/badge.svg)](https://github.com/GTMOSrun/open-leads/actions/workflows/test.yml)

![The checker keeps five of twelve invented companies and says why it threw out the other seven](assets/demo.gif)

## Quickstart

See the checker work, on invented companies. You need Python 3.9 or newer, and nothing to install or sign up for:

```
git clone https://github.com/GTMOSrun/open-leads && cd open-leads && python3 leads.py demo
```

Then your own market, with [Claude Code](https://code.claude.com/docs/en/overview):

```
claude "Find me leads. We're yourcompany.com."
```

Say yes when Claude Code asks whether you trust the folder. It shows you who it thinks you sell to and asks what's wrong. Fix it there, because everything after depends on it. Our last test run, on our own site, took nine minutes and kept ten leads.

## What you get

- Companies with a dated event that tends to come before buying what you sell, with the source, the quote and a line to open the call.
- Six to eight buying signals for your market, each one searched for, including the ones that came back empty.
- The best data sources for your market, free ones first.
- Every company that was thrown out, and why.
- A web page and a spreadsheet, on your own computer.

![A report made by the demo. Every company in it is invented.](assets/report.png)

## How it works

```mermaid
flowchart LR
  A[You say what you sell] --> B[Claude drafts your buyer, you correct it]
  B --> C[Claude guesses signals and searches for each]
  C --> D[Claude writes candidates with a source and a quote]
  D --> E{Plain code opens each source}
  E -->|page, quote and date found| F[Graded lead]
  E -->|page would not open| G[Kept, marked ?]
  E -->|anything missing| H[Thrown out, with the reason]
```

Language models invent things, so Claude's word isn't enough to get a company on the list. The whole checker is one file, [tools/check.py](tools/check.py). [docs/CHECKS.md](docs/CHECKS.md) lists every rule and what the rules can't tell you. The main one: the code proves the quote and the date are on the page. It can't prove the event matters, or that the country and size Claude gave are right. Read the source before you call.

Sources built in: SEC filings and private raises, federal contracts, clinical trials, FDA recalls, public job boards, and open government data such as permits and inspections. Claude's web search covers news and the rest. [docs/SOURCES.md](docs/SOURCES.md) has the full list, with the paid tools and when they're worth paying for. [docs/SIGNALS.md](docs/SIGNALS.md) is worth reading even if you never run this.

## Compared with Clay

| | open-leads | [Clay](https://www.clay.com/pricing) |
|---|---|---|
| Price | free, plus a Claude plan ([Pro is $20 a month](https://claude.com/pricing)) | free tier, paid plans listed from $167 a month |
| AI web research | Claude Code | Claygent, on every plan |
| Buying signals | searched when you ask | job change, company news and social listening on Launch and up, web intent on Growth and up |
| Contact data | none | enrichment from 150+ providers (no phone numbers on the free plan) |
| CRM sync | none, you get a CSV | Growth and up |
| Where it runs | your computer, code open | hosted |

From Clay's pricing page on November 30, 2026. Clay is a much bigger product, and this covers one job of it. Apollo is a contact database with email sending, and this replaces neither part.

## Use cases

> Find me leads. We train workers in OSHA compliance for US manufacturers.

Fresh citations, new plants, new safety managers.

> What are the best buying signals for a company that sells commercial roofing in Texas?

Signals and sources only, no list.

> Find me leads. We do validation for life sciences companies getting ready to launch.

Phase 3 trials that just completed, with the sponsor.

## Configuration

One optional setting. SEC filings need a contact because the SEC asks for one: copy `.env.example` to `.env` and fill it in. The rest is in [docs/CONFIGURATION.md](docs/CONFIGURATION.md).

## Responsible use

- It doesn't scrape LinkedIn (the code refuses to open it), get around logins or paywalls, or guess emails. Pages are read under robots.txt, with a pause between requests to one host.
- It sends nothing to anyone. There's no tracking in this repo.
- Search and page content go to Claude, under your own Claude account's terms.
- You're responsible for what you do with the list. CAN-SPAM, TCPA, CASL and GDPR apply depending on where the people are, and each source has its own terms.
- Nobody gets a sales call because someone was just hurt. The skill leaves those companies out until a regulator has acted.

[SECURITY.md](SECURITY.md) covers what happens when a web page tries to mislead Claude.

## Roadmap

- OSHA inspections, FMCSA carriers and the Federal Register as built-in sources
- Open federal bids from SAM.gov
- A Windows test run
- Trying the skill in other coding agents

## Contributing

Know a public source or a signal that works in your market? That's one table row. See [CONTRIBUTING.md](CONTRIBUTING.md).

## Don't want to run this yourself?

[GTM/os](https://gtmos.run/free-b2b-leads?utm_source=github&utm_medium=open-leads&utm_campaign=readme), who made this, watches your market, picks the companies that fit and just moved, adds the buyer's email and phone, and delivers each lead into your CRM. The first five are free, with no card.

---

MIT licensed. Claude is made by Anthropic, and Clay and Apollo belong to their owners. This project isn't affiliated with or endorsed by any of them.
