#!/usr/bin/env bash
# Validate story rules, publish HTML, DOCX, and WordPress, then run publication tests.
# Stops at the first failing step, so nothing is published from unvalidated text.
set -euo pipefail

cd "$(dirname "$0")/.."

echo "== 1/4 Validate story rules"
python3 bin/validate_rules.py

echo "== 2/4 Publish HTML and DOCX"
python3 bin/publish.py

echo "== 3/4 Test publication artifacts"
python3 -m unittest bin/test_publication.py

echo "== 4/4 Publish to WordPress"
python3 bin/publish_to_wordpress.py "$@"

echo "== 5/5 Backup to GitHub"
git add -A
git diff --cached --quiet || git commit -m "chore: release sync $(date -u +%Y-%m-%dT%H:%M:%SZ)"
git push origin main
