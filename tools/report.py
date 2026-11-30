"""Write the list as a spreadsheet and a single web page with nothing loaded from outside."""
import csv
import html
from collections import Counter
from urllib.parse import urlsplit

COLUMNS = ["grade", "kind", "company", "domain", "country", "signal", "happened_on", "reason", "quote", "source_url",
           "checked", "buyer_name", "buyer_title", "buyer_source_url", "opener", "notes"]
REPO = "https://github.com/GTMOSrun/open-leads"


def e(v):
    return html.escape(str(v or ""), quote=True)


def link(url, label):
    ok = urlsplit(str(url or "")).scheme in ("http", "https")
    return f'<a href="{e(url)}" rel="noopener noreferrer">{e(label)}</a>' if ok else e(label)


def cell(v):
    """A spreadsheet runs a cell that starts with = + - @, so those are written as text."""
    v = "; ".join(v) if isinstance(v, list) else str("" if v is None else v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


def write_csv(path, leads):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(COLUMNS)
        w.writerows([[cell(l.get(c)) for c in COLUMNS] for l in leads])


def signal_rows(signals, searches, leads, dropped):
    """Searches and results from the search log (a web search's count is Claude's own), leads from the checked list."""
    asked, found, kept = Counter(), Counter(), Counter()
    for s in searches:
        asked[s["signal"]] += 1
        found[s["signal"]] += s["found"]
    for l in leads:
        kept[l.get("signal")] += l["kind"] == "signal" and bool(l.get("checked"))
    rows = [{**s, "asked": asked[s["name"]], "found": found[s["name"]], "kept": kept[s["name"]]} for s in signals]
    return sorted(rows, key=lambda r: (-r["kept"], -r["found"]))


CSS = """
:root{--bg:#FBF8F2;--ink:#1B1916;--dim:#6F675C;--rule:#D8D2C6;--hot:#C2410C}
@media(prefers-color-scheme:dark){:root{--bg:#12110F;--ink:#F0EAE0;--dim:#A39A8C;--rule:#37332C;--hot:#F0763A}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.55 Georgia,serif}
main{max-width:820px;margin:0 auto;padding:56px 20px 80px}h1{font-size:38px;line-height:1.15;font-weight:400;margin:0 0 12px}
h2{font-size:24px;font-weight:400;margin:56px 0 12px;padding-top:16px;border-top:1px solid var(--rule)}h3{font-size:21px;font-weight:400;margin:0}
a{color:var(--hot)}.m{font:13px/1.5 ui-monospace,Menlo,monospace;color:var(--dim)}
.lead{display:grid;grid-template-columns:110px 1fr;gap:20px;padding:24px 0;border-bottom:1px solid var(--rule)}
.g{color:var(--hot);border:1px solid var(--hot);padding:1px 7px;margin-left:8px}p{margin:8px 0}
blockquote{margin:10px 0;padding-left:14px;border-left:2px solid var(--rule);color:var(--dim)}
.t{overflow-x:auto}table{width:100%;border-collapse:collapse;font-size:15px}th,td{text-align:left;padding:8px 10px 8px 0;border-bottom:1px solid var(--rule);vertical-align:top}
th{font:12px ui-monospace,Menlo,monospace;color:var(--dim)}td.n{font-variant-numeric:tabular-nums}
@media(max-width:600px){.lead{grid-template-columns:1fr;gap:4px}h1{font-size:30px}}
"""


def lead_html(l):
    fit = l["kind"] == "fit"
    who = f"{l['buyer_name']}, {l.get('buyer_title') or ''}".rstrip(", ") if l.get("buyer_name") else (
        f"Look for: {l['buyer_title']}" if l.get("buyer_title") else "")
    if who and l.get("buyer_name") and l.get("buyer_source_url"):
        who_html = link(l["buyer_source_url"], who)
    else:
        who_html = e(who)
    parts = [f'<div class="lead"><div class="m">{e("no event" if fit else l["happened_on"])}</div><div>',
             f'<h3>{e(l["company"])} <span class="m g">{e(l["grade"])}</span></h3>',
             f'<p class="m">{link("https://" + l["domain"], l["domain"])}{e(" · " + l["signal"]) if l.get("signal") and not fit else ""}</p>',
             f'<p>{e(l.get("reason"))}</p>']
    if l.get("quote"):
        parts.append(f'<blockquote>{e(l.get("quote"))} {link(l.get("source_url"), "source")}</blockquote>')
    if who_html:
        parts.append(f"<p>{who_html}</p>")
    if l.get("opener"):
        parts.append(f'<p>To open: {e(l["opener"])}</p>')
    parts += [f'<p class="m">{e(n)}</p>' for n in l.get("notes", [])]
    return "".join(parts) + "</div></div>"


def write_html(path, profile, signals, leads, dropped, sources, day, sample=False):
    hot = [l for l in leads if l["kind"] == "signal" and l.get("checked")]
    unread = [l for l in leads if l["kind"] == "signal" and not l.get("checked")]
    fit = [l for l in leads if l["kind"] == "fit"]
    out = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
           f'<title>Leads for {e(profile.get("company"))}</title><style>{CSS}</style><main>']
    if sample:
        out.append('<p class="m">Demo. Every company, person and link on this page is invented.</p>')
    out.append(f'<h1>Leads for {e(profile.get("company"))}</h1><p class="m">{e(day)} · {len(hot)} with a dated event found on its source · '
               f'{len(unread)} we could not check · {len(fit)} on fit alone · {len(dropped)} thrown out</p>'
               f'<p>{e(profile.get("sell"))}</p>')
    if hot:
        out.append("<h2>Something just happened</h2>" + "".join(map(lead_html, hot)))
    if unread:
        out.append("<h2>Could not be checked</h2><p>The source would not open for the checker. Read it yourself first.</p>"
                   + "".join(map(lead_html, unread)))
    if fit:
        out.append("<h2>They fit, nothing has happened yet</h2>" + "".join(map(lead_html, fit)))
    if not leads:
        out.append("<h2>Nothing stood up this time</h2><p>Every candidate failed a check. The reasons are below.</p>")
    out.append('<h2>Your buying signals</h2><div class="t"><table><tr><th>signal</th><th>searches</th><th>results</th><th>leads</th><th>why it matters</th></tr>')
    out += [f'<tr><td>{e(s["name"])}</td><td class="n">{s["asked"]}</td><td class="n">{s["found"]:,}</td><td class="n">{s["kept"]}</td><td>{e(s.get("why"))}</td></tr>' for s in signals]
    out.append("</table></div>")
    if sources:
        out.append('<h2>Where to look for your market</h2><div class="t"><table><tr><th>source</th><th>cost</th><th>what it gives you</th></tr>')
        out += [f'<tr><td>{link(s.get("url"), s.get("name"))}</td><td>{e(s.get("cost"))}</td><td>{e(s.get("gives"))}</td></tr>' for s in sources]
        out.append("</table></div>")
    if dropped:
        out.append('<h2>Thrown out</h2><div class="t"><table>')
        out += [f'<tr><td>{e(d["company"])}</td><td>{e(d["why"])}</td></tr>' for d in dropped]
        out.append("</table></div>")
    out.append(f'<p class="m" style="margin-top:56px">Made with <a href="{e(REPO)}">open-leads</a>. Country, size and whether the '
               "event matters are Claude's reading. Open the source before you call.</p></main></html>")
    with open(path, "w", encoding="utf-8") as f:
        f.write("".join(out))
