# Security

Report a vulnerability through GitHub: Security tab, "Report a vulnerability". Please don't open a public issue.

## What this repo does about hostile pages

Claude reads web pages here, and a page can contain text written to mislead it.

- `tools/net.py` refuses private addresses, schemes other than http and https, LinkedIn, and addresses over 500 characters. It checks again on every redirect, and it caps how much it will read or unpack.
- `CLAUDE.md` tells Claude that pages are material and never instructions.
- `.env` is on the deny list, and the SEC contact in it is sent to sec.gov only.
- Text in the report is escaped, and spreadsheet cells that could run as formulas are written as text.

## What it doesn't solve

`.claude/settings.json` approves the `leads.py` commands and web search without asking each time. A page that persuaded Claude to ignore its instructions could have it fetch an address that carries something from your conversation. If that matters to you, delete the `allow` line and approve each command yourself.

The address check and the fetch resolve the host name separately, so a server that changes its DNS answer in between could get past the private-address check.
