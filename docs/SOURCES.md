# Data sources

## Built in: free, no key

Run from this folder. Every command takes `--days`, `--limit`, and `--run <run> --signal "<name>"` to log the search
(`datasets` only finds places to look, so it isn't logged).

| Command | Reads | Use it for | Blind spot |
|---|---|---|---|
| `filings '"exact phrase"' [--forms 8-K,10-Q,10-K] [--item 5.02]` | SEC full-text search | executive changes, deals, breaches, material weaknesses, named systems | public companies. `--item` filters the first 100 hits |
| `raises ["words"]` | SEC Form D | private raises, often with no press | US issuers only. Property vehicles and funds get in: read the form |
| `awards "keyword"` | USAspending | who just won federal work | some agencies report late |
| `trials "condition"` | ClinicalTrials.gov | Phase 3 completions by companies | some dates are only a month |
| `recalls ["words"] [--kind food, drug or device]` | openFDA | recalls | meat and poultry are at USDA FSIS |
| `jobs name,name [--match "regex"]` | Greenhouse, Lever, Ashby boards | who is hiring for a role | you bring the company names. Check the board is the company you mean |
| `datasets "topic place"` | Socrata open data catalogue | finding permits, licences, inspections, violations | cities on other portals |
| `records host/id --date-column col [--where "..."]` | one open dataset | new rows since a date | company names can be messy |
| `read <url>` | any public page | confirming what a page says | pages that need a browser, or whose robots.txt says no. Never LinkedIn |

Filings need your contact in `.env`, because the SEC asks for one. See `.env.example`.

8-K items worth knowing: 1.01 a material agreement, 1.05 a cyber incident, 2.01 an acquisition or sale completed,
2.05 exit costs or layoffs, 4.02 past statements can't be relied on, 5.02 an executive or director change.

## Free, through web search or a browser

| Source | Use it for |
|---|---|
| SAM.gov Contract Opportunities | open federal bids. Its API key is free |
| State and city procurement portals | open local bids |
| State WARN notice pages | layoffs, usually before the news |
| OSHA establishment search | inspections and citations |
| EPA ECHO | environmental violations and permits |
| FMCSA SAFER | carriers: fleet size, inspections, out-of-service orders |
| USDA FSIS recalls | meat, poultry and egg recalls |
| Federal Register | new rules and their dates |
| IRS Form 990 search (ProPublica Nonprofit Explorer) | charity budgets, officers, grants |
| Companies House (UK), other national registers | new companies, directors, accounts |
| TED (EU) and Contracts Finder (UK) | public tenders |
| State economic development press pages | new plants and expansions |
| State attorney general breach lists | data breaches |
| Trade press for the buyer's industry | nearly always better than national news |
| Trade show exhibitor and sponsor lists | a full list of a niche, with a date |
| Reviews and community threads | problems in the buyer's words. Read, don't scrape |
| Customer pages and case studies of competitors | who already buys the category |

## Paid, and when it's worth it

Prices and terms change, so check before you buy. Try the free sources first and pay for the gap you can name.

| Kind | Examples | Pay when |
|---|---|---|
| Emails and phones | Apollo, Hunter, Prospeo, ZoomInfo | you have the company and the person and need to reach them |
| Job changes | UserGems, LinkedIn Sales Navigator | past buyers moving is your best signal |
| Technology in use | BuiltWith, TheirStack, HG Insights | you replace or plug into a named tool |
| Job posts across all employers | TheirStack, Adzuna, PredictLeads | hiring is your signal and you have no company list |
| Company lists by description | Ocean.io, Apollo | your niche isn't an industry code |
| Website visitors | RB2B, Warmly | you already have traffic. Check privacy law where your visitors are |
| Review-site intent | G2, TrustRadius | your category is active there |
| Construction projects | Dodge, ConstructConnect | permits arrive too late for you |
| Workflows across sources | Clay | someone on the team will look after it |

## Rules that apply to you

You're responsible for how you use what you find. Follow each site's terms. Contacting people falls under laws like
CAN-SPAM, TCPA, CASL and GDPR, depending on where they are.
