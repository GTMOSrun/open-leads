#!/usr/bin/env bash
# The run that gets recorded. Invented companies, the real checker, no keys and no network.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 leads.py demo
