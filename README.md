# open-leads

Download this folder, open it in Claude Code, and say what you sell. Claude works out who buys it, tests which
buying signals turn up in your market, and hands you a list of companies with the event, the date, the source and
a line to open the call with.

It's free and MIT licensed. It's made by [GTM/os](https://gtmos.run/?utm_source=github&utm_medium=open-leads&utm_campaign=readme).

![A sample list. Every company in it is invented.](docs/sample.png)

## Use it

You need [Claude Code](https://claude.com/claude-code) and Python 3.9 or newer. There's nothing to install and no
API key to set up.

```
git clone https://github.com/GTMOSrun/open-leads
cd open-leads
claude
```

Then ask:

> Find me leads. We're yourcompany.com.

Or only part of it:

> What are the best buying signals for a company that sells commercial roofing in Texas?

> Which data sources should I watch if I sell to hospitals?

Claude shows you who it thinks you sell to before it searches. Fix what's wrong there, because everything after
depends on it. A run uses your own Claude plan.

No git? Use the green Code button, Download ZIP, and open the folder in Claude Code.

## What you get

- **Leads with a reason.** Companies where something dated just happened that tends to come before buying what you
  sell. When there aren't enough, companies that fit, marked as fit.
- **Your signals, tested.** Six to eight for your market, with how many searches were run, how many results came
  back and how many leads survived. For web searches the result count is Claude's own. Zeros stay in.
- **Where to look.** The best sources for your market, free ones first.
- A web page and a spreadsheet in `output/final/`.

## Why you can trust a row

Language models invent things, so a model's word isn't enough to get a company on the list. Before the report, plain
code opens each source and throws a lead out when:

- the quote isn't on the page
- the event is undated, in the future or too old
- the website can't be tied to the company
- it's outside your countries or your size
- it's you, a competitor you excluded, or a repeat

Some sites refuse automated visits. Those leads stay, marked as unchecked, so you can open the link yourself. What was
thrown out, and why, is at the bottom of every report. The code is [tools/check.py](tools/check.py).

Code can't tell you the event matters, or that the size Claude estimated is right. Read the source before you call.

## Where it looks

Built in: SEC filings and private raises, federal contracts, clinical trials, FDA recalls, public job boards, and
open government data such as permits, licences and inspections. Claude's web search covers news and the rest. The
full list, including the paid tools and when they're worth paying for, is in [docs/SOURCES.md](docs/SOURCES.md). The
signal list is [docs/SIGNALS.md](docs/SIGNALS.md), and it's worth reading without Claude.

SEC filings need your contact, because the SEC asks for one: copy `.env.example` to `.env` and fill it in.

## What it doesn't do

- Find emails or phone numbers.
- Send anything to anyone.
- Scrape LinkedIn or get around a login.
- Report back to us. There's no tracking in this repo. The links to gtmos.run carry a tag that says they came from here,
  and that's only seen if you click.

You're responsible for how you use what it finds, including the rules on contacting people where they live.

## What GTM/os does beyond this

[GTM/os](https://gtmos.run/free-b2b-leads?utm_source=github&utm_medium=open-leads&utm_campaign=readme) is the paid,
managed version of the idea. It runs every weekday, adds the buyer's email and phone, and delivers to your CRM. The
first five leads are free, with no card.

## Help make it better

Know a public source or a signal that works in your market? Add a row to `docs/SOURCES.md` or `docs/SIGNALS.md` and
open a pull request. Run `python3 -m unittest` before you send code.

Claude is made by Anthropic. This project isn't affiliated with or endorsed by them.
