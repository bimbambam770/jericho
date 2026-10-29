#!/usr/bin/env python3
"""
Validation script for Jericho project rules:
1. No consecutive markup characters (**, __, ***, ””, ««, "").
2. No trailing punctuation before closing speech (”...“) or thoughts («...»).
"""

import glob
import os
import re
import sys

STORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "story")

def check_file(filepath):
    errors = []
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Check 1: Consecutive markup characters
    consecutive_patterns = [
        (r"\*{2,}", "Consecutive asterisks"),
        (r"_{2,}", "Consecutive underscores"),
        (r"””", "Consecutive opening quotes"),
        (r"““", "Consecutive closing quotes"),
        (r"««", "Consecutive opening guillemets"),
        (r"»»", "Consecutive closing guillemets"),
        (r'""', "Consecutive ascii quotes"),
    ]
    for pattern, desc in consecutive_patterns:
        matches = re.findall(pattern, content)
        if matches:
            errors.append(f"{desc}: found {len(matches)} occurrences")

    # Check 2: Punctuation must be INSIDE closing delimiter (”...“ and «...»)
    # Punctuation placed outside delimiter (e.g. “., ”., ».) is invalid.
    outside_punct = re.findall(r"([”״“»«][.,!?:;])", content)
    if outside_punct:
        errors.append(f"Punctuation outside closing delimiter: {set(outside_punct)}")

    # Check 3: Em dashes (—)
    em_dashes = content.count("—")
    if em_dashes > 0:
        errors.append(f"Em dashes (—) found: {em_dashes} occurrences (must use regular dash '-')")

    # Check 4: Anti-Uncanny-Valley Hebrew AI markers and calques
    banned_ai_markers = [
        ("מארג", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?מארג)(?:[^\u0590-\u05fe]|$)"),
        ("אבן פינה", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?אבן[\s-]+פינה)(?:[^\u0590-\u05fe]|$)"),
        ("פסיפס", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?פסיפס)(?:[^\u0590-\u05fe]|$)"),
        ("קרשנדו", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?קרשנדו)(?:[^\u0590-\u05fe]|$)"),
        ("יתרה מזאת", r"(?:^|[^\u0590-\u05fe])(יתרה\s+מזאת)(?:[^\u0590-\u05fe]|$)"),
        ("יתרה מכך", r"(?:^|[^\u0590-\u05fe])(יתרה\s+מכך)(?:[^\u0590-\u05fe]|$)"),
        ("ראוי לציין", r"(?:^|[^\u0590-\u05fe])(ראוי\s+לציין)(?:[^\u0590-\u05fe]|$)"),
        ("בהקשר זה", r"(?:^|[^\u0590-\u05fe])(בהקשר\s+זה)(?:[^\u0590-\u05fe]|$)"),
        ("מספק בהירות", r"(?:^|[^\u0590-\u05fe])(מספק(?:ת)?\s+בהירות)(?:[^\u0590-\u05fe]|$)"),
        ("משחק תפקיד", r"(?:^|[^\u0590-\u05fe])(משחק(?:ת)?\s+תפקיד)(?:[^\u0590-\u05fe]|$)"),
        ("לנווט את", r"(?:^|[^\u0590-\u05fe])(לנווט\s+את)(?:[^\u0590-\u05fe]|$)"),
        ("לסיכום", r"(?:^|[^\u0590-\u05fe])(לסיכום)(?:[^\u0590-\u05fe]|$)"),
        ("בסופו של דבר", r"(?:^|[^\u0590-\u05fe])(בסופו\s+של\s+דבר)(?:[^\u0590-\u05fe]|$)"),
        ("הזמן קפא", r"(?:^|[^\u0590-\u05fe])(הזמן\s+קפא)(?:[^\u0590-\u05fe]|$)"),
        ("תהודה עמוקה", r"(?:^|[^\u0590-\u05fe])(תהודה\s+עמוקה)(?:[^\u0590-\u05fe]|$)"),
        ("צוהר לעולם", r"(?:^|[^\u0590-\u05fe])(צוהר\s+לעולם)(?:[^\u0590-\u05fe]|$)"),
        ("לחקור לעומק", r"(?:^|[^\u0590-\u05fe])(לחקור\s+לעומק)(?:[^\u0590-\u05fe]|$)"),
        ("ריקוד של תשוקה", r"(?:^|[^\u0590-\u05fe])(ריקוד\s+של\s+תשוקה)(?:[^\u0590-\u05fe]|$)"),
        ("גלוטיס", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?גלוטיס)(?:[^\u0590-\u05fe]|$)"),
        ("מערכת העצבים", r"(?:^|[^\u0590-\u05fe])(מערכת\s+העצבים)(?:[^\u0590-\u05fe]|$)"),
        ("סיבי העצבים", r"(?:^|[^\u0590-\u05fe])(סיבי\s+העצבים)(?:[^\u0590-\u05fe]|$)"),
        ("חלבון", r"(?:^|[^\u0590-\u05fe])([ובמלהכ]?חלבון)(?:[^\u0590-\u05fe]|$)"),
        ("קצות העצבים", r"(?:^|[^\u0590-\u05fe])(קצות\s+העצבים)(?:[^\u0590-\u05fe]|$)"),
    ]
    for label, pattern in banned_ai_markers:
        matches = re.findall(pattern, content)
        if matches:
            errors.append(f"AI cliché / calque '{label}' found: {len(matches)} occurrences ({matches})")

    # Check 5: Bronze Age anachronisms
    anachronisms = ['מטבע', 'ברזל', 'עגבניה', 'תפוח אדמה', 'תירס', 'מגף', 'מגפיים', 'קינמון', 'coin', 'iron', 'tomato', 'potato', 'corn', 'boots', 'cinnamon']
    for bad_word in anachronisms:
        pattern = r"(?:^|[^\u0590-\u05fe\w])(" + re.escape(bad_word) + r")(?:[^\u0590-\u05fe\w]|$)"
        matches = re.findall(pattern, content, flags=re.IGNORECASE)
        if matches:
            errors.append(f"Anachronism '{bad_word}' found: {len(matches)} occurrences")

    return errors

def main():
    story_files = sorted(glob.glob(os.path.join(STORY_DIR, "*.md")))
    has_errors = False
    print(f"Checking {len(story_files)} story files...")
    for sf in story_files:
        errs = check_file(sf)
        fname = os.path.basename(sf)
        if errs:
            has_errors = True
            print(f"[FAIL] {fname}:")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"[PASS] {fname}")

    if has_errors:
        sys.exit(1)
    else:
        print("All story files passed rule validation!")

if __name__ == "__main__":
    main()
