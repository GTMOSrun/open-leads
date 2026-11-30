"""Check every lead against its own source. Nothing here asks a model for an opinion."""
import re
import unicodedata
from datetime import date, timedelta
from urllib.parse import urlsplit

from tools import net

NEWS_HOSTS = re.compile(r"(^|\.)(linkedin|facebook|twitter|x|crunchbase|wikipedia|bloomberg|reuters|businesswire|"
                        r"prnewswire|globenewswire|sec|medium|substack)\.(com|org|gov)$")
FILLER = {"inc", "llc", "ltd", "corp", "corporation", "company", "co", "the", "group", "holdings", "plc", "lp", "gmbh"}
LONGEST = 180  # days. No signal in docs/SIGNALS.md stays useful for longer
MONTHS = "January February March April May June July August September October November December".split()


def squash(text):
    text = unicodedata.normalize("NFKD", text or "")
    return " ".join(re.findall(r"[a-z0-9]+", text.lower()))


def host(value):
    value = (value or "").strip().lower()
    return (urlsplit(value if "//" in value else "//" + value).hostname or "").removeprefix("www.")


def words(company):
    return [w for w in squash(re.sub(r"\([^)]*\)", " ", company)).split() if w not in FILLER]


def spells(company, domain):
    """Whether the domain spells most of the company's name: omnicable.com for OmniCable. One shared word is not
    enough (two companies can both be called Northwind); then the homepage has to name the company."""
    name = words(company)
    labels = [re.sub(r"[^a-z0-9]", "", p) for p in domain.split(".")[:-1]]
    joined = "".join(name)
    starts = {"".join(name[:n]) for n in range(2, len(name)) if len("".join(name[:n])) >= 6}
    return bool(joined) and any(p == joined or p in starts or (len(p) >= 4 and len(p) >= 0.6 * len(joined) and joined.startswith(p))
                                for p in labels)


def names(company, text):
    joined = " ".join(words(company))
    return bool(joined) and f" {joined} " in f" {squash(text)} "


def shows_date(day, text):
    m = MONTHS[day.month - 1]
    forms = (day.isoformat(), f"{m} {day.day}, {day.year}", f"{m[:3]} {day.day}, {day.year}", f"{m[:3]}. {day.day}, {day.year}",
             f"{day.day} {m} {day.year}", f"{day.day} {m[:3]} {day.year}", f"{day.month}/{day.day}/{day.year}",
             f"{day.month:02}/{day.day:02}/{day.year}", day.strftime("%Y%m%d"))
    if re.search(rf"(?<!\d){day.isoformat()}(?!\d)", text):
        return True
    flat = squash(text)
    return any(f" {squash(f)} " in f" {flat} " for f in forms)


def grade(lead, today):
    """A to C from how direct the event is and how old. Only an event the checker read on its source gets a letter."""
    if lead["kind"] == "fit":
        return "fit"
    if not lead.get("checked"):
        return "?"
    fresh = (today - date.fromisoformat(lead["happened_on"])).days <= 30
    step = (0 if lead.get("directness") == "direct" else 1) + (0 if fresh else 1)
    return "ABC"[step]


def evidence_url(url):
    """Two public sources draw their pages with scripts, so the same record is read from their API."""
    m = re.fullmatch(r"https://www\.usaspending\.gov/award/([\w-]+)/?", url)
    if m:
        return f"https://api.usaspending.gov/api/v2/awards/{m[1]}/"
    m = re.fullmatch(r"https://clinicaltrials\.gov/study/(NCT\d+)/?", url)
    return f"https://clinicaltrials.gov/api/v2/studies/{m[1]}" if m else url


def _read(url, cache):
    if url not in cache:
        try:
            at = evidence_url(url)
            page = net.fetch(at, robots=at == url)
            cache[url] = net.text_of(page) + "\n" + net.dates_of(page)
        except net.FetchError as e:
            cache[url] = e
    return cache[url]


def _readable(page):
    return isinstance(page, str) and len(page) >= 400


def _quoted(quote, page):
    return len(squash(quote).split()) >= 5 and squash(quote) in squash(page)


def _whole(value):
    try:
        return int(str(value or 0).replace(",", ""))
    except ValueError:
        return 0


def check_lead(lead, profile, seen, today, cache, windows, dated=()):
    """(lead with notes, "") when it stands, or (lead, why it was dropped). `windows` is days by signal name."""
    lead = {k: (v.strip() if isinstance(v, str) else v) for k, v in lead.items()}
    lead["notes"] = []
    company, domain = lead.get("company") or "", host(lead.get("domain"))
    lead["domain"] = domain
    if not company or not domain:
        return lead, "no company name or website"
    if NEWS_HOSTS.search(domain):
        return lead, f"{domain} is where news is read, not the company"
    if domain == host(profile.get("domain")) or domain in {host(d) for d in profile.get("exclude", [])}:
        return lead, "the seller itself, or on the exclude list"
    if domain in seen:
        return lead, "already on the list"
    markets = [m.upper() for m in profile.get("markets", [])]
    if markets and (lead.get("country") or "").upper() not in markets:
        return lead, f"outside the markets ({lead.get('country') or 'country unknown'})"
    size, low, high = (_whole(v) for v in (lead.get("employees"), profile.get("employees_min"), profile.get("employees_max")))
    if size and ((high and size > high * 2) or (low and size * 2 < low)):
        return lead, f"wrong size (about {size:,} employees)"

    home = _read(f"https://{domain}/", cache)
    if isinstance(home, net.FetchError) and home.gone:
        home = _read(f"https://www.{domain}/", cache)
    if isinstance(home, net.FetchError) and home.gone:
        return lead, f"{domain} does not exist"
    if not spells(company, domain):
        if not _readable(home):
            return lead, f"could not confirm {domain} belongs to {company}"
        if not names(company, home):
            return lead, f"{domain} does not name {company}"

    signal = lead.get("kind") == "signal"
    if not signal:
        lead["kind"] = "fit"
        if not lead.get("reason"):
            return lead, "no reason it fits"
    else:
        if lead.get("signal") not in windows:
            return lead, "its signal is not in signals.json"
        try:
            day = date.fromisoformat(lead.get("happened_on") or "")
        except ValueError:
            return lead, "signal has no date"
        if day > today:
            return lead, f"dated in the future ({day})"
        window = min(windows[lead["signal"]] or 90, LONGEST)
        if day < today - timedelta(days=window):
            return lead, f"too old ({day}, window {window} days)"

    page = _read(lead.get("source_url") or "", cache)
    if isinstance(page, net.FetchError) and page.gone:
        return lead, "the source page does not exist"
    lead["checked"] = _readable(page)
    if not lead["checked"]:
        lead["notes"].append(f"Not checked: the source could not be read ({page if isinstance(page, net.FetchError) else 'almost no text'}). "
                             "Open it yourself before you use this one.")
    else:
        if not _quoted(lead.get("quote"), page):
            return lead, "the quote is not on the source page"
        if not names(company, page) and " ".join(words(company)[:1]) not in squash(page).split():
            return lead, "the source page does not name the company"
        if signal and not shows_date(day, page) and (lead.get("source_url"), day.isoformat()) not in dated:
            return lead, f"the date {day} is not on the source page"

    if lead.get("buyer_name"):
        buyer = _read(lead.get("buyer_source_url") or "", cache)
        if (_readable(buyer) and squash(lead["buyer_name"]) not in squash(buyer)) or getattr(buyer, "gone", False):
            lead["notes"].append("Buyer name removed: it is not on the page given for it.")
            lead["buyer_name"] = ""
        elif not _readable(buyer):
            lead["notes"].append("The page naming the buyer could not be read.")
    return lead, ""


def check(leads, profile, signals=(), today=None, dated=()):
    """`signals` sets how old an event may be. `dated` holds the (url, day) pairs a source's own data gave."""
    today, cache, seen, kept, dropped = today or date.today(), {}, set(), [], []
    windows = {s.get("name"): _whole(s.get("window_days")) for s in signals}
    for raw in leads:
        lead, why = check_lead(raw, profile, seen, today, cache, windows, dated)
        if why:
            dropped.append({"company": lead.get("company"), "domain": lead.get("domain"), "why": why})
            continue
        seen.add(lead["domain"])
        lead["grade"] = grade(lead, today)
        kept.append(lead)
    kept.sort(key=lambda l: ("ABC?".find(l["grade"]) if l["kind"] == "signal" else 4,
                             -date.fromisoformat(l["happened_on"]).toordinal() if l["kind"] == "signal" else 0))
    return kept, dropped
