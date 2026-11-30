#!/usr/bin/env bash
# Rebuild examples/sample from the demo, so the sample is always what the checker really produces.
set -euo pipefail
cd "$(dirname "$0")/.."
python3 leads.py demo >/dev/null
cp output/final/leads/demo.csv examples/sample/leads.csv
cp output/final/docs/demo.html examples/sample/report.html
