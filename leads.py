#!/usr/bin/env python3
"""open-leads: free public sources, and the checks a lead has to pass. Python 3.9+, nothing to install."""
import argparse
import json
import os
import re
import sys
from datetime import date
from pathlib import Path

from tools import check, demo, net, report, sources

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "output"


def environment():
    """Settings from .env, when there is one. A value already in the environment wins."""
    path = ROOT / ".env"
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        key, eq, value = line.partition("=")
        if eq and not key.strip().startswith("#"):
            os.environ.setdefault(key.strip(), value.strip().strip("'\""))


def folder(run, make=True):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,60}", run):
        sys.exit("a run name is lower case letters, digits and dashes, like acme-2026-11-30")
    path = OUT / "components" / run
    if make:
        path.mkdir(parents=True, exist_ok=True)
    elif not path.is_dir():
        sys.exit(f"there is no run called {run} in {OUT / 'components'}")
    return path


def load(path, default):
    if not path.exists():
        return default
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except ValueError as e:
        sys.exit(f"{path.name} is not valid JSON: {e}")


def log(run, signal, source, query, found, rows=()):
    with open(folder(run) / "searches.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps({"signal": signal, "source": source, "query": query, "found": found, "rows": list(rows)}) + "\n")


def searches(run):
    path = folder(run) / "searches.jsonl"
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def write(run, profile, signals, kept, dropped, sources_, day, sample=False):
    """The spreadsheet and the page."""
    paths = OUT / "final" / "leads" / f"{run}.csv", OUT / "final" / "docs" / f"{run}.html"
    for path in paths:
        path.parent.mkdir(parents=True, exist_ok=True)
    report.write_csv(paths[0], kept)
    report.write_html(paths[1], profile, signals, kept, dropped, sources_, day, sample)
    return paths


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)
    for name, f in sources.ALL.items():
        s = sub.add_parser(name, help=f.__doc__.splitlines()[0])
        optional = name in ("raises", "recalls")
        s.add_argument("query", **({"nargs": "?", "default": ""} if optional else {}))
        s.add_argument("--days", type=int, default=30 if name == "raises" else 90)
        s.add_argument("--limit", type=int, default=20)
        s.add_argument("--run", help="log this search under a run")
        s.add_argument("--signal", help="the signal this search looks for, as named in signals.json")
        if name == "filings":
            s.add_argument("--forms", default="8-K")
            s.add_argument("--item", default="")
        if name == "jobs":
            s.add_argument("--match", default="")
        if name == "recalls":
            s.add_argument("--kind", default="food", choices=("food", "drug", "device"))
        if name == "records":
            s.add_argument("--where", default="")
            s.add_argument("--date-column", default="")
    s = sub.add_parser("read", help="a web page as plain text")
    s.add_argument("url")
    s.add_argument("--chars", type=int, default=8000)
    s = sub.add_parser("log", help="record a web search, so the report's counts are real")
    s.add_argument("--run", required=True)
    s.add_argument("--signal", required=True)
    s.add_argument("--query", required=True)
    s.add_argument("--found", type=int, required=True)
    s = sub.add_parser("check", help="check leads.json against its sources")
    s.add_argument("run")
    s = sub.add_parser("report", help="write the spreadsheet and the page")
    s.add_argument("run")
    sub.add_parser("demo", help="the checker at work on invented companies: no keys, no network, a second to run")
    a = p.parse_args(argv)
    environment()

    if a.cmd in sources.ALL:
        if a.cmd == "datasets" and a.run:
            sys.exit("a dataset listing is not an event, so it is not logged. Log the `records` read instead")
        if bool(a.run) != bool(a.signal):
            sys.exit("--run and --signal go together")
        skip = ("cmd", "query", "run", "signal")
        total, rows = sources.ALL[a.cmd](a.query, **{k: v for k, v in vars(a).items() if k not in skip})
        if a.run:
            log(a.run, a.signal, a.cmd, a.query, total, rows)
        print(json.dumps({"total": total, "shown": len(rows), "rows": rows}, indent=1, ensure_ascii=False))
    elif a.cmd == "demo":
        demo.run(write)
    elif a.cmd == "read":
        text = net.text_of(net.fetch(a.url if "//" in a.url else "https://" + a.url))
        print(f"<page url={json.dumps(a.url)}>\n{text[:a.chars].replace('</page>', '')}\n</page>")
    elif a.cmd == "log":
        log(a.run, a.signal, "web search", a.query, a.found)
    elif a.cmd == "check":
        here = folder(a.run, make=False)
        if not (here / "leads.json").exists():
            sys.exit(f"{a.run} has no leads.json yet")
        done = searches(a.run)
        dated = {(r["url"], r["date"]) for s in done for r in s["rows"]}
        kept, dropped = check.check(load(here / "leads.json", {}).get("leads", []), load(here / "profile.json", {}),
                                    load(here / "signals.json", []), dated=dated)
        (here / "checked.json").write_text(json.dumps({"day": date.today().isoformat(), "kept": kept, "dropped": dropped},
                                                      indent=1, ensure_ascii=False), encoding="utf-8")
        for l in kept:
            print(f"keep  {l['grade']:<4}{l['company']}" + "".join(f"\n          {n}" for n in l["notes"]))
        for d in dropped:
            print(f"drop  {d['company']}: {d['why']}")
        print(f"{len(kept)} kept, {len(dropped)} dropped")
    elif a.cmd == "report":
        here = folder(a.run, make=False)
        done = load(here / "checked.json", None)
        if done is None:
            sys.exit(f"run `python3 leads.py check {a.run}` first")
        kept, dropped = done["kept"], done["dropped"]
        signals = report.signal_rows(load(here / "signals.json", []), searches(a.run), kept, dropped)
        print(*write(a.run, load(here / "profile.json", {}), signals, kept, dropped, load(here / "sources.json", []), done["day"]),
              sep="\n")


if __name__ == "__main__":
    try:
        main()
    except net.FetchError as e:
        sys.exit(f"could not fetch: {e}")
