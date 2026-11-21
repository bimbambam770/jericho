#!/usr/bin/env python3
"""
Validation script for Jericho project rules:
1. No consecutive markup characters (**, __, ***, ””, ««, "").
2. No trailing punctuation before closing speech (”...“) or thoughts («...»).
3. No em dashes.
4. No banned AI clichés / calques.
5. No Bronze Age anachronisms.

Prose-metric checks (6-11) run in OBSERVE mode by default: they print
[WARN] lines but do not fail the build. Set VALIDATE_ENFORCE=1 to make
them fail the build.
6. Scene breaks (---) are standalone lines.
7. First sentence after a scene break names a known POV character.
8. Burstiness: sentence-length variation (Gary Provost principle).
9. "בבת אחת" appears at most once per chapter.
10. A sensory verb is not repeated within five sentences.
11. No two stacked intensifying adjectives before one noun.
"""

import glob
import os
import re
import statistics
import sys

STORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "story")
ENFORCE = os.environ.get("VALIDATE_ENFORCE", "0") == "1"

# Known POV character names (vocalized and plain forms).
POV_NAMES = [
    "ידידת", "יְדִידַת", "מילכו", "מִילְכּוּ",
    "רחבת", "רַחַבַּת", "תרצת", "תִּרְצַת",
    "נעמת", "נַעֲמַת", "לואיסה", "קלובר", "קמרו", "קָמָארוּ",
    "שפרה", "מיכלאלת", "מי-כ-אלת", "שדמת", "פנינת", "אביית",
    "אמת-שלם", "חבצלת", "מירבת", "נורה", "נקת", "נקאת",
]

# Surface forms of sensory verbs; matched as whole tokens only.
SENSORY_VERB_FORMS = {
    "ליטף": ["ליטף", "ליטפה", "ליטפו", "מלטף", "מלטפת", "מלטפים"],
    "נישק": ["נישק", "נישקה", "נישקו", "מנשק", "מנשקת", "מנשקים"],
    "זעק": ["זעק", "זעקה", "זעקו", "זועק", "זועקת"],
    "גנח": ["גנח", "גנחה", "גנחו", "גונח", "גונחת"],
    "נשף": ["נשף", "נשפה", "נשפו", "נושף", "נושפת"],
    "התנשם": ["התנשם", "התנשמה", "התנשמו", "מתנשם", "מתנשמת"],
    "אחז": ["אחז", "אחזה", "אחזו", "אוחז", "אוחזת", "אוחזים"],
    "ראה": ["ראה", "ראתה", "ראו", "רואה", "רואים"],
    "שמע": ["שמע", "שמעה", "שמעו", "שומע", "שומעת"],
    "לחש": ["לחש", "לחשה", "לחשו", "לוחש", "לוחשת"],
    "הרגיש": ["הרגיש", "הרגישה", "הרגישו", "מרגיש", "מרגישה"],
}

# Intensifying adjectives that must not stack on one noun.
INTENSIFIERS = {
    "לוהט", "לוהטת", "פראי", "פראית", "עצום", "עצומה", "אדיר", "אדירה",
    "עמוק", "עמוקה", "מוחלט", "מוחלטת", "עוצמתי", "עוצמתית",
    "חזק", "חזקה", "כבד", "כבדה", "חם", "חמה", "קר", "קרה",
    "אלים", "אלימה", "חייתי", "חייתית", "מסחרר", "מסחררת",
}

TOKEN_RE = re.compile(r"[\u0590-\u05fe]+(?:[\"'\u05f3\u05f4-][\u0590-\u05fe]+)*")
SENTENCE_SPLIT_RE = re.compile(r"[.!?\u2026]+[\s\"\u201d\u00bb)]*")
NIQQUD_RE = re.compile(r"[\u0591-\u05c7]")


def _norm(text):
    """Strip Hebrew diacritics so vocalized and plain forms compare equal."""
    return NIQQUD_RE.sub("", text)


NORM_POV_NAMES = sorted({_norm(n) for n in POV_NAMES}, key=len, reverse=True)


def _tokens(text):
    return [m.group(0) for m in TOKEN_RE.finditer(text)]


def _strip_prefix(token):
    """Remove a leading Hebrew conjunction/preposition for comparison."""
    if len(token) > 2 and token[0] in "והתיומלכבש":
        return token[1:]
    return token


def _sentence_lengths(content):
    parts = [p for p in SENTENCE_SPLIT_RE.split(content) if p.strip()]
    return [len(_tokens(p)) for p in parts if len(_tokens(p)) > 0]


def check_prose_metrics(filepath):
    """Checks 6-11. Returns a list of warning strings."""
    warnings = []
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()
    lines = content.split("\n")

    # Check 6 + 7: scene breaks and POV-establishing first sentence.
    # Only flag a break when the POV actually switches and the new segment's
    # opening sentence does not name the new POV character.
    scene_break_lines = [i for i, line in enumerate(lines) if line.strip() == "---"]
    if scene_break_lines:
        segments = []
        start = 0
        for sb in scene_break_lines:
            segments.append((start, sb))
            start = sb + 1
        segments.append((start, len(lines)))

        def seg_pov(a, b):
            text = _norm("\n".join(lines[a:b]))
            best = None
            best_pos = None
            for name in NORM_POV_NAMES:
                pos = text.find(name)
                if pos != -1 and (best_pos is None or pos < best_pos):
                    best, best_pos = name, pos
            return best

        def first_sentence(a, b):
            for j in range(a, b):
                if lines[j].strip() and not lines[j].strip().startswith("#"):
                    return _norm(lines[j].strip()), j + 1
            return None, None

        prev_pov = None
        missing = []
        for a, b in segments:
            pov = seg_pov(a, b)
            opener, opener_line = first_sentence(a, b)
            if pov is not None and prev_pov is not None and pov != prev_pov:
                if opener and pov not in opener:
                    missing.append(opener_line)
            if pov is not None:
                prev_pov = pov

        if missing:
            warnings.append(
                f"{len(missing)} POV switch(es) not established in the opening "
                f"sentence (lines: {', '.join(map(str, missing[:12]))}"
                + ("..." if len(missing) > 12 else "")
                + ")"
            )

    # Check 8: burstiness.
    lengths = _sentence_lengths(content)
    if len(lengths) >= 10:
        std = statistics.pstdev(lengths)
        if std < 3.0:
            warnings.append(
                f"Low burstiness: sentence-length std dev = {std:.2f} "
                f"(target >= 3.0; Gary Provost principle)"
            )
        run = 0
        for n in lengths:
            if 18 <= n <= 22:
                run += 1
                if run >= 3:
                    warnings.append(
                        "Uniform sentence length: 3+ consecutive sentences of "
                        "18-22 words"
                    )
                    break
            else:
                run = 0

    # Check 9: "בבת אחת" limit.
    bat_achat = content.count("בבת אחת")
    if bat_achat > 1:
        warnings.append(f"'בבת אחת' used {bat_achat} times (max 1 per chapter)")

    # Check 10: sensory verb repetition within 5 sentences.
    sentences = [p for p in SENTENCE_SPLIT_RE.split(content) if p.strip()]
    token_sets = [set(_tokens(s)) for s in sentences]
    for verb, forms in SENSORY_VERB_FORMS.items():
        form_set = set(forms)
        hits = [i for i, toks in enumerate(token_sets) if toks & form_set]
        for a, b in zip(hits, hits[1:]):
            if b - a <= 5:
                warnings.append(
                    f"Sensory verb repetition: '{verb}' in sentences {a + 1} and "
                    f"{b + 1} (within 5 sentences)"
                )
                break

    # Check 11: stacked intensifiers (e.g. "לוהט ופראי").
    tokens = _tokens(content)
    for i in range(len(tokens) - 1):
        a = _strip_prefix(tokens[i])
        b = _strip_prefix(tokens[i + 1])
        if a in INTENSIFIERS and b in INTENSIFIERS:
            warnings.append(
                f"Superlative stacking: '{tokens[i]} {tokens[i + 1]}' "
                f"(two intensifiers in a row)"
            )
            break

    return warnings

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
    warn_count = 0
    print(f"Checking {len(story_files)} story files...")
    for sf in story_files:
        errs = check_file(sf)
        warns = check_prose_metrics(sf)
        fname = os.path.basename(sf)
        if errs:
            has_errors = True
            print(f"[FAIL] {fname}:")
            for e in errs:
                print(f"  - {e}")
        else:
            print(f"[PASS] {fname}")
        for w in warns:
            warn_count += 1
            print(f"  [WARN] {fname}: {w}")

    mode = "ENFORCE" if ENFORCE else "OBSERVE"
    if warn_count:
        print(f"\n{warn_count} prose-metric warning(s) ({mode} mode).")
        if ENFORCE:
            has_errors = True

    if has_errors:
        sys.exit(1)
    else:
        print("All story files passed rule validation!")

if __name__ == "__main__":
    main()
