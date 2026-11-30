"""The real checker, run on invented companies whose web pages are in examples/demo. Nothing here touches the network."""
import json
import os
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from unittest import mock

from tools import check, net, report

HERE = Path(__file__).resolve().parent.parent / "examples" / "demo"


def _filled(text, today):
    """{18 days ago} becomes that date, so the demo never goes stale."""
    return re.sub(r"\{(\d+) days ago\}", lambda m: (today - timedelta(days=int(m[1]))).isoformat(), text)


def check_all(today=None):
    today = today or date.today()
    d = json.loads(_filled((HERE / "demo.json").read_text(encoding="utf-8"), today))

    def fetch(url, *a, **k):
        page = d["pages"].get(url)
        if page is None:
            raise net.FetchError("HTTP 404", gone=True)
        if page == "refused":
            raise net.FetchError("HTTP 403")
        return f"<p>{page}</p>" + "<p>This page is part of the open-leads demo and describes no real company.</p>" * 8

    with mock.patch.object(net, "fetch", fetch):
        kept, dropped = check.check(d["leads"], d["profile"], d["signals"], today)
    return d, kept, dropped


def run(write):
    today = date.today()
    d, kept, dropped = check_all(today)
    signals = report.signal_rows(d["signals"], d["searches"], kept, dropped)
    paths = write("demo", d["profile"], signals, kept, dropped, d["sources"], today.isoformat(), True)

    color = (sys.stdout.isatty() or os.environ.get("FORCE_COLOR")) and not os.environ.get("NO_COLOR")
    paint = lambda code, text: f"\033[{code}m{text}\033[0m" if color else text
    print(paint("2", "Demo. Every company here is invented. The checker is the real one."))
    print(f"\nYou sell: {d['profile']['sell']}\n")
    for l in kept:
        tag = {"A": "32;1", "B": "32", "C": "33", "?": "33", "fit": "36"}[l["grade"]]
        day = l.get("happened_on") or "no event"
        print(f"  {paint(tag, 'keep ' + l['grade'].ljust(4))} {l['company']:<22} {day:<11} {l['reason']}")
    print()
    for x in dropped:
        print(f"  {paint('31', 'drop')}      {x['company']:<22} {paint('2', x['why'])}")
    checked = sum(bool(l["checked"]) for l in kept)
    print(paint("1", f"\n{len(d['leads'])} candidates: {checked} confirmed on their source, {len(kept) - checked} marked unchecked, "
                     f"{len(dropped)} thrown out."))
    print("\nOpen the list:", *(os.path.relpath(p) for p in paths), sep="\n  ")
    print('\nNow your market:\n  claude "Find me leads. We\'re yourcompany.com."')
