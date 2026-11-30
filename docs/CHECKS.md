# How a lead gets checked

`python3 leads.py check <run>` runs [tools/check.py](../tools/check.py) over the list Claude wrote. No model takes part.

**Dropped:**

- no company name or website, or the website is a news or social site
- the website doesn't exist, or can't be tied to the company: the domain has to spell the name, or the homepage has to say it
- the seller, a company on the exclude list, or a repeat
- outside your countries, or far outside your size (less than half the minimum, more than twice the maximum)
- the source page doesn't exist
- the source opens and the quote isn't on it word for word, or the company isn't named on it
- an event with no date, a date in the future, or a date the source page doesn't show
- an event older than its signal's window. The window is set per signal and never more than 180 days

**Kept and graded `?`:** the source refused us, sat behind a paywall, or robots.txt said no. You have to read it.

**Grades.** Two questions: is the event about the thing you sell, and is it 30 days old or less? Two yeses make an A, one makes a B, none makes a C. `fit` means it matches your profile and nothing dated has happened.

**What it can't tell you:**

- whether the event matters. The quote being real doesn't make Claude's reading of it right.
- whether the date on the page belongs to that event. A page shows other dates too.
- whether the country and the size are right. Claude states those, and the check compares them with your profile.
- whether the buyer still works there. It checks that the name is on the page given, and removes it when it isn't.
