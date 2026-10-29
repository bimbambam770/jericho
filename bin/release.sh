#!/usr/bin/env bash
# Validate story rules, publish HTML and DOCX, then run publication tests.
# Stops at the first failing step, so nothing is published from unvalidated text.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "== 1/3 Validate story rules"
python3 bin/validate_rules.py

echo "== 2/3 Publish HTML and DOCX"
python3 bin/publish.py

echo "== 3/3 Test publication artifacts"
python3 -m unittest bin/test_publication.py
