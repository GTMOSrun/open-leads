# Changelog

## 1.0.0

First tagged release. Compared with the first public commits:

- `python3 leads.py demo` runs the real checker on invented companies, with no keys and no network.
- A lead whose source page doesn't exist is dropped. It used to be kept as unchecked.
- A lead whose date isn't on its source page is dropped. It used to be kept with a note.
- A source that refuses the checker gives the lead a `?`. It used to keep its letter grade.
- How old an event may be comes from the signal, never from the lead, and is capped at 180 days.
- Leads on fit alone need a source and a quote as well.
- A company whose website doesn't exist is dropped.
- Federal awards, trials and open-data rows are checked against the record itself.
- Pages are read under robots.txt, with a pause between requests to one host. LinkedIn is refused in code.
- The SEC contact no longer follows a redirect. Unpacking is capped.
- `check` and `report` fail on a run that doesn't exist.
