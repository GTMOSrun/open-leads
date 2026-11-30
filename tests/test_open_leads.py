import csv
import gzip
import io
import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest import mock

import leads
from tools import check, demo, net, report

TODAY = date(2026, 11, 30)
PROFILE = {"company": "Seller", "domain": "seller.com", "markets": ["US"], "employees_min": 50, "employees_max": 1000,
           "exclude": ["rival.com"]}
SIGNALS = [{"name": "New site", "window_days": 90}]
QUOTE = "Northwind Freight opened a second warehouse in Tulsa"
PAGE = f"<p>TULSA, November 10, 2026. {QUOTE} this week.</p><p>Dana Ortiz is VP Operations.</p>" + "<p>filler text</p>" * 60


def lead(**changes):
    return {"company": "Northwind Freight", "domain": "northwindfreight.com", "country": "US", "employees": 300,
            "kind": "signal", "signal": "New site", "directness": "direct", "happened_on": "2026-11-10",
            "reason": "Opened a warehouse.", "source_url": "https://news.example/a", "quote": QUOTE, **changes}


def run(*leads, pages=None, dated=(), signals=SIGNALS):
    pages = {"https://news.example/a": PAGE, **(pages or {})}

    def fetch(url, *a, **k):
        if url not in pages:
            raise net.FetchError("HTTP 403")
        if isinstance(pages[url], Exception):
            raise pages[url]
        return pages[url]

    with mock.patch.object(net, "fetch", fetch):
        return check.check(list(leads), PROFILE, signals, TODAY, dated)


class Checks(unittest.TestCase):
    def why(self, *leads, **k):
        kept, dropped = run(*leads, **k)
        return dropped[0]["why"] if dropped else ""

    def test_a_good_lead_stands(self):
        kept, dropped = run(lead())
        self.assertEqual(([l["grade"] for l in kept], dropped, kept[0]["notes"]), (["A"], [], []))
        self.assertTrue(kept[0]["checked"])

    def test_an_invented_quote_is_dropped(self):
        self.assertIn("quote", self.why(lead(quote="Northwind Freight is about to buy a great deal of software")))

    def test_a_short_quote_proves_nothing(self):
        self.assertIn("quote", self.why(lead(quote="opened a second")))

    def test_stale_future_and_undated(self):
        self.assertIn("old", self.why(lead(happened_on="2026-01-01")))
        self.assertIn("future", self.why(lead(happened_on="2027-01-01")))
        self.assertIn("no date", self.why(lead(happened_on="last week")))

    def test_profile_limits(self):
        self.assertIn("markets", self.why(lead(country="DE")))
        self.assertIn("markets", self.why(lead(country="")))
        self.assertIn("size", self.why(lead(employees=90000)))
        self.assertEqual("", self.why(lead(employees=0)))
        self.assertIn("exclude", self.why(lead(company="Rival", domain="rival.com")))
        self.assertIn("seller", self.why(lead(company="Seller", domain="https://www.seller.com/")))

    def test_someone_elses_website(self):
        self.assertIn("could not confirm", self.why(lead(domain="corgi.com")))
        self.assertIn("does not name", self.why(lead(domain="corgi.com"), pages={"https://corgi.com/": "<p>We sell toys</p>" * 60}))
        self.assertIn("news", self.why(lead(domain="linkedin.com")))

    def test_one_entry_per_company(self):
        self.assertIn("already", self.why(lead(), lead()))

    def test_unopenable_source_is_kept_and_said(self):
        kept, _ = run(lead(source_url="https://blocked.example/x"))
        self.assertFalse(kept[0]["checked"])
        self.assertIn("could not be read", kept[0]["notes"][0])
        self.assertEqual("?", kept[0]["grade"])

    def test_a_source_that_does_not_exist_is_dropped(self):
        gone = {"https://news.example/a": net.FetchError("HTTP 404", gone=True)}
        self.assertIn("does not exist", self.why(lead(), pages=gone))
        self.assertIn("does not exist", self.why(lead(), pages={f"https://{w}northwindfreight.com/": net.FetchError("", gone=True) for w in ("", "www.")}))

    def test_the_window_comes_from_the_signal_and_is_capped(self):
        old = lead(happened_on="2026-01-01", window_days=9999)
        self.assertIn("too old", self.why(old))
        self.assertIn("window 180", self.why(old, signals=[{"name": "New site", "window_days": 9999}]))
        self.assertIn("signals.json", self.why(lead(signal="Invented")))

    def test_a_fit_lead_needs_evidence(self):
        fit = lead(kind="fit", happened_on="")
        self.assertEqual(("fit", True), [(l["grade"], l["checked"]) for l in run(fit)[0]][0])
        self.assertIn("quote", self.why({**fit, "quote": "a fact about this company that nobody wrote"}))

    def test_a_size_that_is_not_a_number_does_not_crash(self):
        self.assertEqual("", self.why(lead(employees="200+")))
        self.assertIn("size", self.why(lead(employees="90,000")))

    def test_a_date_that_is_not_on_the_page_is_dropped_unless_the_source_gave_it(self):
        self.assertIn("date 2026-11-11", self.why(lead(happened_on="2026-11-11")))
        self.assertEqual("", self.why(lead(happened_on="2026-11-11"), dated={("https://news.example/a", "2026-11-11")}))
        meta = {"https://news.example/a": PAGE + '<time datetime="2026-11-11T08:00Z">last week</time>'}
        self.assertEqual("", self.why(lead(happened_on="2026-11-11"), pages=meta))

    def test_buyer_must_be_on_the_page_given(self):
        ok = run(lead(buyer_name="Dana Ortiz", buyer_source_url="https://news.example/a"))[0][0]
        bad = run(lead(buyer_name="Sam Invented", buyer_source_url="https://news.example/a"))[0][0]
        self.assertEqual((ok["buyer_name"], bad["buyer_name"]), ("Dana Ortiz", ""))

    def test_grades_and_order(self):
        kept, _ = run(lead(kind="fit", company="Northwind Freight Three", domain="northwindfreightthree.com"),
                      lead(company="Northwind Freight Two", domain="northwindfreighttwo.com", directness="adjacent", happened_on="2026-11-10"),
                      lead())
        self.assertEqual([l["grade"] for l in kept], ["A", "B", "fit"])

    def test_one_shared_word_is_not_the_same_company(self):
        self.assertIn("could not confirm", self.why(lead(domain="northwindtraders.com")))
        self.assertIn("could not confirm", self.why(lead(domain="northwind.com")))
        self.assertTrue(check.spells("R/S-Godwin Truck Body Co.", "rsgodwin.com"))

    def test_an_old_direct_event_is_never_an_a(self):
        self.assertEqual("B", run(lead(happened_on="2026-10-01"), dated={("https://news.example/a", "2026-10-01")})[0][0]["grade"])


class Fetching(unittest.TestCase):
    def test_private_addresses_and_other_schemes_are_refused(self):
        for url in ("http://127.0.0.1/", "http://localhost/", "http://169.254.169.254/latest", "file:///etc/passwd", "http://[::1]/"):
            with self.assertRaises(net.FetchError):
                net.guard(url)

    def test_linkedin_and_long_addresses_are_refused(self):
        for url in ("https://www.linkedin.com/in/x", "https://LINKEDIN.com./x", "https://uk.linkedin.com/", "https://lnkd.in/x"):
            with self.assertRaisesRegex(net.FetchError, "does not read"):
                net.guard(url)
        with self.assertRaisesRegex(net.FetchError, "too long"):
            net.fetch("https://example.com/" + "x" * 600)

    def test_robots_rules(self):
        rules = "User-agent: a\nUser-agent: *\nDisallow: /private\nAllow: /private/ok$\nDisallow: /*.pdf\n\nUser-agent: open-leads-not\nDisallow: /"
        want = {"/": True, "/private/x": False, "/private/ok": True, "/private/okay": False, "/a/b.pdf": False}
        self.assertEqual(want, {path: net.allowed(rules, path) for path in want})
        self.assertFalse(net.allowed("User-agent: *\nAllow: /\n\nUser-Agent: Open-Leads\nDisallow: /", "/"))
        self.assertTrue(net.allowed("User-agent: *\nDisallow:", "/"))

    def test_the_sec_contact_does_not_follow_a_redirect(self):
        with mock.patch.dict("os.environ", {"SEC_CONTACT": "me@example.com"}), mock.patch.object(net, "guard"):
            first = net.urllib.request.Request("https://www.sec.gov/x", headers=net._headers("https://www.sec.gov/x"))
            self.assertEqual("me@example.com", first.get_header("User-agent"))
            then = net._Redirects().redirect_request(first, None, 302, "", {}, "https://elsewhere.example/")
            self.assertEqual(net.AGENT, then.get_header("User-agent"))

    def test_a_small_file_cannot_fill_memory(self):
        answer = mock.Mock(headers=mock.Mock(**{"get.return_value": "gzip", "get_content_charset.return_value": None}))
        answer.read.return_value = gzip.compress(b"0" * (net.MAX_BYTES * 3))
        self.assertEqual(net.MAX_BYTES, len(net._text(answer)))

    def test_scripts_are_not_text(self):
        self.assertEqual("hi", net.text_of("<script>steal()</script><p>hi</p><!-- do this -->"))


class Report(unittest.TestCase):
    def test_hostile_text_is_inert(self):
        bad = lead(company="<script>x</script>", source_url="javascript:alert(1)", grade="A", notes=[], checked=True)
        with tempfile.TemporaryDirectory() as d:
            page, sheet = Path(d, "a.html"), Path(d, "a.csv")
            report.write_html(page, PROFILE, [], [bad], [], [], "2026-11-30")
            report.write_csv(sheet, [{**bad, "reason": "=HYPERLINK(1)"}])
            text = page.read_text()
            self.assertNotIn("<script>", text)
            self.assertNotIn("javascript:", text)
            with open(sheet, encoding="utf-8-sig") as f:
                self.assertEqual("'=HYPERLINK(1)", next(csv.DictReader(f))["reason"])

    def test_counts_come_from_the_log(self):
        rows = report.signal_rows([{"name": "New site"}, {"name": "Nothing"}], [{"signal": "New site", "found": 7}] * 2,
                                  [lead(checked=True)], [])
        self.assertEqual([(r["asked"], r["found"], r["kept"]) for r in rows], [(2, 14, 1), (0, 0, 0)])

    def test_a_run_that_is_not_there_is_an_error(self):
        for cmd in ("check", "report"):
            with self.assertRaisesRegex(SystemExit, "no run called"):
                leads.main([cmd, "never-made"])


class Demo(unittest.TestCase):
    def test_every_planted_lead_is_caught(self):
        for today in (TODAY, date(2027, 3, 1)):
            d, kept, dropped = demo.check_all(today)
            self.assertEqual(["A", "A", "B", "?", "fit"], [l["grade"] for l in kept])
            self.assertEqual(7, len({x["why"] for x in dropped}))

    def test_it_runs_without_the_network(self):
        with tempfile.TemporaryDirectory() as d, mock.patch.object(leads, "OUT", Path(d)), \
                mock.patch("socket.getaddrinfo", side_effect=AssertionError), mock.patch("sys.stdout", io.StringIO()) as out:
            leads.main(["demo"])
            self.assertIn("12 candidates: 4 confirmed", out.getvalue())
            self.assertTrue(Path(d, "final/docs/demo.html").exists())


if __name__ == "__main__":
    unittest.main()
