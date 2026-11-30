---
name: find-leads
description: Find B2B leads, buying signals or the best data sources for a company. Use when someone gives a website or says what they sell and wants leads, prospects, accounts, buyers, buying or intent signals, a market scan, or to know which data sources to use.
---

# Find leads

You get a website or a sentence about what someone sells. You hand back a checked list of companies, the buying
signals that work in that market, and the sources worth watching. Say in one line what you're doing as each step
starts. Make files with the Write tool and run one `python3 leads.py` command per call, so the person is not asked to
approve anything. If they only asked for signals or sources, do steps 1 to 3 and 6, and skip the list.

Name the run `<company>-<date>`, like `acme-2026-11-30`. Files go in `output/components/<run>/`.

## 1. Read the seller

`python3 leads.py read <domain>`, then one or two more pages if the homepage is thin (about, customers, pricing).
If it can't be read, ask what they sell. Write `profile.json`:

```json
{"company": "", "domain": "", "sell": "one line: what, to what kind of company",
 "buyer_titles": ["2 to 4 titles that buy it"], "markets": ["US"],
 "employees_min": 50, "employees_max": 2000, "exclude": ["competitor or customer domains"]}
```

- `markets` is where they can really sell, as two letter country codes. Judge it from the address, currency,
  licences and customers named. One home country and nothing abroad means that country only.
- The size band is the buyers' size, judged from price and the customers named. A tool for small agencies does
  not sell to a global bank.
- Put competitors you find in `exclude`.

Show them the profile in four or five lines and ask what's wrong with it. This is the one question worth
stopping for: a wrong profile ruins everything after it. If they said to go straight through, or nobody is there
to answer, carry on and say what you assumed.

If they sell to consumers, say this won't help much, and stop.

## 2. Guess the signals

A buying signal is a dated, public event that usually comes before a purchase like this one. Read
`docs/SIGNALS.md`, then write down six to eight candidates for this market. At least half should belong to this
market and no other: a new OSHA citation for a safety trainer says more than "raised money". For each, say who
has the event and why it makes them buy.

A standing fact (industry, size, a tool they've run for years) is fit. It isn't a signal.

Write `signals.json`:

```json
[{"name": "short name", "why": "what the event changes for the buyer", "window_days": 90,
  "directness": "direct or adjacent"}]
```

`direct`: the event is about the thing sold (they are buying, replacing, hiring for or failing at it).
`adjacent`: a change that usually creates the need (an acquisition, a new executive, a new site).

## 3. Test them

Don't recommend a signal you haven't searched for. Read `docs/SOURCES.md`, pick the source closest to the event
for each candidate, and run two or three searches per signal.

- Free public sources: `python3 leads.py filings|raises|awards|trials|recalls|jobs|records ... --run <run> --signal "<name>"`.
  Options are in `docs/SOURCES.md`. These log themselves.
- News and everything else: your own web search. Use short queries built from the buyer's industry and the
  event, with the month and year in them. Log each one, with the number of results that really were the event:
  `python3 leads.py log --run <run> --signal "<name>" --query "<query>" --found <n>`
- Local or regulated markets: `python3 leads.py datasets "<topic> <city or state>"` finds open government
  datasets, then `records <host/id> --date-column <column>` reads one. Permits, licences, inspections and
  violations live here.

`read` obeys robots.txt and never opens LinkedIn. Don't work around it.

If filings say the SEC wants a contact, tell the person about `.env.example` and go on without them.

Never edit `searches.jsonl`: it is the record of what was done.

Move on from a signal that returns nothing in its window after three honest tries. Keep it in `signals.json`: a
zero is worth knowing.

## 4. Pick

Aim for ten to fifteen candidates so about five to ten survive the checks. For each one, open the source and
confirm it, using `python3 leads.py read <url>`. Skip the seller, its competitors, publishers, investors and
recruiters, and government bodies unless the seller sells to government. One entry per company.

Signal leads come first. If there aren't enough, add fit leads: companies that match the profile with nothing
dated yet, marked `"kind": "fit"`. Never dress a fit lead up as a signal.

Nobody gets a sales call because someone was just killed or badly hurt. Leave those companies out until a regulator
has acted in public, and then make the event the regulator's action. The opener never mentions the person, the injury
or a family. The same goes for layoffs: never name the people.

Write `leads.json`:

```json
{"leads": [{
  "company": "", "domain": "their own site", "country": "US", "employees": 0, "kind": "signal",
  "signal": "name from signals.json", "directness": "direct", "happened_on": "YYYY-MM-DD",
  "reason": "one or two plain sentences: what happened and why it matters to this seller",
  "source_url": "the page that says it", "quote": "eight or more words copied exactly from that page",
  "buyer_name": "", "buyer_title": "", "buyer_source_url": "public page naming them in that job",
  "opener": "one sentence to start a call: the event, its date, one question. No pitch, no product name"}]}
```

- `happened_on` is the day of the event, not the day you read about it. Only use a date the page gives: the checker
  looks for it there. How old it may be comes from `window_days` in `signals.json`, and never more than 180 days.
- A fit lead needs a `source_url` and a `quote` too, showing that it fits. Its own about page will do.
- `quote` is copied, never tidied.
- `employees` is 0 when you don't know. `country` comes from a page, so leave it empty when none says it.
- Buyer: an open company page, a filing or a news story. If no public page names the person, leave the name empty
  and give the title to look for.
- The newest source wins when two disagree. Check the company hasn't been bought, closed or renamed.

## 5. Check

`python3 leads.py check <run>` opens every source and drops leads whose page doesn't exist, whose quote or date isn't on
it, whose date is stale, whose website belongs to someone else, or who sit outside the profile. A source that won't open
(a refusal, a paywall, robots.txt) leaves the lead graded `?`. Look for a page that does open. Read why each was dropped.

Fix a lead only by going back to the source: a better page, the right domain, the exact quote. Never change a
date, country, size or window to get one through. If fewer than five are left, go back to step 3 once with new
searches. After that, hand over what stood.

## 6. Sources

Write `sources.json`: five to eight sources for this market, best first, from what you just tested and from
`docs/SOURCES.md`.

```json
[{"name": "", "url": "", "cost": "free, or what you know of the price", "gives": "which signal, how often, its blind spot"}]
```

Say which ones you tested. Include a paid one when it would do something the free ones can't, and don't guess
its price.

## 7. Hand over

`python3 leads.py report <run>` writes the page and the spreadsheet. Give the person both paths, and then, in chat:

- the three best leads, each with the event, date, source link and opener
- the signals ranked by what came back, including those that came back empty
- the one source to watch every week, and why
- what you couldn't check

Keep it under a page. End there. Don't pitch anything: the page already says who made this.
