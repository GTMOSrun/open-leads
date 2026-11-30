"""Free public sources. Every function returns (total, rows); a row is company, title, date, url, detail.

`total` is the source's own count where it gives one, otherwise the number of rows matched.
"""
import re
import urllib.parse
from datetime import date, timedelta

from tools import net

SEC_SEARCH = "https://efts.sec.gov/LATEST/search-index"
Q = urllib.parse.urlencode


def since(days):
    return (date.today() - timedelta(days=days)).isoformat()


def row(company, title, day, url, detail=""):
    clean = lambda v, n: " ".join(str(v or "").split())[:n]
    return {"company": clean(company, 160), "title": clean(title, 240), "date": clean(day, 10),
            "url": url, "detail": clean(detail, 400)}


def _sec_hits(query, forms, days):
    found = net.fetch_json(SEC_SEARCH + "?" + Q({"q": query, "forms": forms, "dateRange": "custom",
                                                 "startdt": since(days), "enddt": date.today().isoformat()}))
    hits = found.get("hits", {})
    return hits.get("total", {}).get("value", 0), hits.get("hits", [])


def _sec_url(hit):
    adsh, _, name = hit["_id"].partition(":")
    cik = hit["_source"]["ciks"][0].lstrip("0")
    folder = f"https://www.sec.gov/Archives/edgar/data/{cik}/{adsh.replace('-', '')}/"
    return folder, name


def _sec_row(hit, title):
    s = hit["_source"]
    folder, name = _sec_url(hit)
    who = re.sub(r"\s*\(CIK.*", "", (s.get("display_names") or [""])[0])
    items = s.get("items") or []
    return row(who, title(s), s.get("file_date"), folder + name,
               f"{', '.join(s.get('biz_locations') or [])}; items {', '.join(items)}" if items
               else ", ".join(s.get("biz_locations") or []))


def filings(query, days=90, limit=20, forms="8-K", item=""):
    """SEC full-text search. Quote a phrase to match it exactly. `item` keeps one 8-K item, e.g. 5.02."""
    total, hits = _sec_hits(query, forms, days)
    rows = [_sec_row(h, lambda s: f"{s.get('form')} filing") for h in hits
            if not item or item in (h["_source"].get("items") or [])]
    return (len(rows) if item else total), rows[:limit]


def raises(query="", days=30, limit=20):
    """SEC Form D: a company reporting a private raise. Funds and single-deal vehicles are left out."""
    _, hits = _sec_hits(query, "D", days)
    rows = []
    for h in hits:
        if any(str(i).startswith("3C") for i in h["_source"].get("items") or []):
            continue
        r = _sec_row(h, lambda s: "Form D, private raise")
        if not re.search(r"\b(fund|ventures?|capital|partners|holdings? spv|lp|l\.p\.|series of)\b", r["company"], re.I):
            rows.append(r)
    return len(rows), rows[:limit]


def awards(query, days=90, limit=20):
    """USAspending: federal contracts newly won, by keyword."""
    body = {"filters": {"keywords": [query], "award_type_codes": ["A", "B", "C", "D"],
                        "time_period": [{"start_date": since(days), "end_date": date.today().isoformat(),
                                         "date_type": "new_awards_only"}]},
            "fields": ["Recipient Name", "Award Amount", "Start Date", "Base Obligation Date", "Description",
                       "Awarding Agency", "generated_internal_id"],
            "limit": min(limit, 100), "page": 1, "sort": "Award Amount", "order": "desc"}
    rows = []
    for a in net.fetch_json("https://api.usaspending.gov/api/v2/search/spending_by_award/", body).get("results", []):
        rows.append(row(a.get("Recipient Name"), f"Won ${a.get('Award Amount') or 0:,.0f} from {a.get('Awarding Agency')}",
                        a.get("Base Obligation Date") or a.get("Start Date"),
                        f"https://www.usaspending.gov/award/{a.get('generated_internal_id')}", a.get("Description")))
    count = net.fetch_json("https://api.usaspending.gov/api/v2/search/spending_by_award_count/", {"filters": body["filters"]})
    return count.get("results", {}).get("contracts", len(rows)), rows


def trials(query, days=90, limit=20):
    """ClinicalTrials.gov: industry Phase 3 studies whose primary completion fell inside the window."""
    term = (f"AREA[Phase]PHASE3 AND AREA[LeadSponsorClass]INDUSTRY AND "
            f"AREA[PrimaryCompletionDate]RANGE[{since(days)},{date.today().isoformat()}]")
    found = net.fetch_json("https://clinicaltrials.gov/api/v2/studies?" + Q(
        {"query.term": term, "query.cond": query, "pageSize": min(limit, 100), "countTotal": "true"}))
    rows = []
    for s in found.get("studies", []):
        p = s["protocolSection"]
        i = p["identificationModule"]
        done = p["statusModule"].get("primaryCompletionDateStruct", {})
        rows.append(row(p.get("sponsorCollaboratorsModule", {}).get("leadSponsor", {}).get("name"), i.get("briefTitle"),
                        done.get("date"), f"https://clinicaltrials.gov/study/{i['nctId']}",
                        f"Phase 3 primary completion, {done.get('type', '').lower()}"))
    return found.get("totalCount", len(rows)), rows


def recalls(query="", days=90, limit=20, kind="food"):
    """openFDA: food, drug or device recalls."""
    span = f"report_date:[{since(days).replace('-', '')} TO {date.today().strftime('%Y%m%d')}]"
    words = re.sub(r'[^\w\s-]', " ", query).strip()
    search = span + (f' AND "{words}"' if words else "")
    try:
        found = net.fetch_json(f"https://api.fda.gov/{kind}/enforcement.json?" + Q({"search": search, "limit": min(limit, 100),
                                                                                   "sort": "report_date:desc"}))
    except net.FetchError as e:
        if "HTTP 404" in str(e):  # openFDA says "no matches" with a 404
            return 0, []
        raise
    rows = []
    for r in found.get("results", []):
        d = str(r.get("report_date") or "")
        rows.append(row(r.get("recalling_firm"), r.get("reason_for_recall"), f"{d[:4]}-{d[4:6]}-{d[6:8]}",
                        f"https://api.fda.gov/{kind}/enforcement.json?" + Q({"search": f'recall_number:"{r.get("recall_number")}"'}),
                        f"{r.get('classification')}; {r.get('city')}, {r.get('state')}"))
    return found.get("meta", {}).get("results", {}).get("total", len(rows)), rows


def _boards(name):
    slug = urllib.parse.quote(name, safe="")
    return (
        ("Greenhouse", f"https://boards-api.greenhouse.io/v1/boards/{slug}/jobs",
         lambda d: [(j.get("company_name") or name, j["title"], (j.get("first_published") or j.get("updated_at") or "")[:10],
                     j["absolute_url"], (j.get("location") or {}).get("name")) for j in d["jobs"]]),
        ("Lever", f"https://api.lever.co/v0/postings/{slug}?mode=json",
         lambda d: [(name, j["text"], date.fromtimestamp(j["createdAt"] / 1000).isoformat(), j["hostedUrl"],
                     (j.get("categories") or {}).get("location")) for j in d]),
        ("Ashby", f"https://api.ashbyhq.com/posting-api/job-board/{slug}",
         lambda d: [(name, j["title"], (j.get("publishedAt") or "")[:10], j["jobUrl"], j.get("location"))
                    for j in d["jobs"] if j.get("isListed", True)]),
    )


def jobs(names, days=90, limit=20, match=""):
    """Open roles on a company's own Greenhouse, Lever or Ashby board. `names` is comma separated."""
    rows = []
    for name in filter(None, (n.strip() for n in names.split(","))):
        for board, url, read in _boards(name):
            try:
                found = read(net.fetch_json(url))
            except net.FetchError as e:
                if "HTTP 404" in str(e):
                    continue
                raise
            rows += [row(c, t, d, u, f"{board} board '{name}'; {where or ''}") for c, t, d, u, where in found
                     if d >= since(days) and (not match or re.search(match, t, re.I))]
            break
    rows.sort(key=lambda r: r["date"], reverse=True)
    return len(rows), rows[:limit]


def datasets(query, days=0, limit=20):
    """Open government datasets (Socrata portals): permits, licences, inspections, violations, bids."""
    found = net.fetch_json("https://api.us.socrata.com/api/catalog/v1?" + Q({"q": query, "only": "datasets", "limit": min(limit, 100)}))
    rows = []
    for d in found.get("results", []):
        r = d["resource"]
        columns = ", ".join((r.get("columns_field_name") or [])[:25])
        rows.append(row(d.get("metadata", {}).get("domain"), r.get("name"), r.get("data_updated_at"),
                        d.get("permalink"), f"columns: {columns}"))
    return found.get("resultSetSize", len(rows)), rows


def records(address, days=90, limit=20, where="", date_column=""):
    """Rows of one Socrata dataset. `address` is host/id, e.g. data.austintexas.gov/3syk-w9eu."""
    host, _, ident = address.partition("/")
    if not re.fullmatch(r"[a-z0-9]{4}-[a-z0-9]{4}", ident):
        raise net.FetchError("give a dataset as host/id, like data.cityofchicago.org/ydr8-5enu")
    clauses = [f"({where})"] if where else []
    ask = {"$limit": min(limit, 200)}
    if date_column:
        if not re.fullmatch(r"\w+", date_column):
            raise net.FetchError("date column must be one column name")
        clauses.append(f"{date_column} >= '{since(days)}'")
        ask["$order"] = f"{date_column} DESC"
    if clauses:
        ask["$where"] = " AND ".join(clauses)
    base = f"https://{host}/resource/{ident}.json"
    found = net.fetch_json(base + "?" + Q(ask))
    page = lambda r: (f"{base}?{Q({date_column: r[date_column]})}" if date_column and r.get(date_column)  # that day's rows
                      else f"https://{host}/d/{ident}")
    rows = [row("", "record", str(r.get(date_column, ""))[:10], page(r),
                "; ".join(f"{k}={v}" for k, v in r.items() if not isinstance(v, (dict, list)) and not k.startswith(":")))
            for r in found]
    total = net.fetch_json(base + "?" + Q({"$select": "count(*) as n", **{k: v for k, v in ask.items() if k == "$where"}}))
    return int(total[0]["n"]), rows


ALL = {f.__name__: f for f in (filings, raises, awards, trials, recalls, jobs, datasets, records)}
