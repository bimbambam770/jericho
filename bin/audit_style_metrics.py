#!/usr/bin/env python3
"""
Advanced Stylometrics & Narrative Texture Audit:
Measures:
1. Stacked Modifiers (תארים כפולים, שלשות תארים, וצירופי תארים נצמדים)
2. Decorative & Clichéd Similes (דימויים שבלוניים כגון כגחלת, כחרב, כגרזנים, נפרץ הסכר)
3. Metaphor/Simile Density & Clustering (צפיפות דימויים עודפת פר 1,000 מילים)
4. Abstract Emotional Tells & Filter Verbs (דיווח תחושתי מתווך כגון 'חשה ב-', 'תחושה ש-', 'גל עונג')
5. Absolutist Superlatives & Amplifiers (במלוא, עד אפס מקום, באבחה אחת, ללא רחמים, עילאי)
6. Throttled Idioms (בבת אחת - מקסימום פעם אחת לפרק)
7. Gary Provost Cadence & Burstiness (סטיית תקן ומקצב אורכי משפטים)
8. Calibrated Human Naturalness Score (0 - 100)
"""

import argparse
import glob
import math
import os
import re
import sys

STORY_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "story")

# 1. Banned / Absolutist superlatives and rhetorical amplifiers
SUPERLATIVES = [
    r"במלוא\s+(?:עוצמתו|עוצמתה|עוצמתם|כוחו|כוחה|כוחם|תפארתו|תפארתה|קומתו|קומו|רוחבו)",
    r"עד\s+אפס\s+מקום",
    r"ללא\s+שמץ",
    r"ללא\s+רחמים",
    r"באבחה\s+אחת",
    r"\bעילאי\b",
    r"\bעילאית\b",
]

# 2. Throttled idioms (Max 1 per chapter)
THROTTLED_IDIOMS = [
    r"בבת\s+אחת",
]

# 3. Clichéd / Machine-tell decorative tropes & stock similes
STOCK_CLICHES = [
    (r"נפרץ\s+הסכר", "Stock cliché: 'נפרץ הסכר'"),
    (r"גל\s+(?:אש|עונג|אורגזמה|חום\s+לוהט)", "Abstract emotional tell: 'גל אש/עונג'"),
    (r"לפיתת\s+(?:נחושת|ברזל)", "Melodramatic grip cliché: 'לפיתת נחושת/ברזל'"),
    (r"כחרב\s+מסנוורת", "Decorative cliché: 'כחרב מסנוורת'"),
    (r"כגרזנים\s+על\s+אבן", "Strained simile: 'כגרזנים על אבן'"),
    (r"כענף\s+סוף\s+בסערה", "Decorative cliché: 'כענף סוף בסערה'"),
    (r"כבגד\s+פשתן\s+רטוב", "Stock simile: 'כבגד פשתן רטוב'"),
    (r"כקליפת\s+פרי", "Stock decorative comparison: 'כקליפת פרי'"),
    (r"כחנית\s+דקה", "Stock weapon simile: 'כחנית דקה'"),
    (r"כגחלת", "Stock temperature simile: 'כגחלת'"),
]

# 4. Abstract sensory filters (De-filtering violations)
FILTER_TELLS = [
    (r"חשה\s+ב(?:חסרונו|התרוקנות|כאב|קור|חום)", "Filter verb: 'חשה ב-' (show mechanical stimulus directly)"),
    (r"תחושה\s+ש(?:טרפה|הציפה|פילחה)", "Abstract tell: 'תחושה ש-'"),
    (r"פקע\s+כוחה", "Formulaic threshold tell: 'פקע כוחה'"),
]

# 5. Hebrew Adjectives and Intensifiers
INTENSIFIERS = {
    "לוהט", "לוהטת", "לוהטים", "לוהטות",
    "פראי", "פראית", "פראיים", "פראיות",
    "עצום", "עצומה", "עצומים", "עצומות",
    "אדיר", "אדירה", "אדירים", "אדירות",
    "מוחלט", "מוחלטת", "מוחלטים", "מוחלטות",
    "עמוק", "עמוקה", "עמוקים", "עמוקות",
    "נורא", "נוראה", "נוראים", "נוראות",
    "אפל", "אפלה", "אפלים", "אפלות",
    "קודר", "קודרת", "קודרים", "קודרות",
    "אכזרי", "אכזרית", "אכזריים", "אכזריות",
    "טוטאלי", "טוטאלית", "טוטאליים", "טוטאליות",
    "כבד", "כבדה", "כבדים", "כבדות",
    "רעב", "רעבה", "רעבים", "רעבות",
    "סוער", "סוערת", "סוערים", "סוערות",
    "מטורף", "מטורפת", "מטורפים", "מטורפות",
    "חד", "חדה", "חדים", "חדות",
    "חריף", "חריפה", "חריפים", "חריפות",
}

# Regex to detect stacked modifiers like: "חום לוהט ופראי" or "בקצב מהיר ופראי"
STACKED_MODIFIER_PATTERN = re.compile(
    r"\b([\u0590-\u05fe]+)\s+([\u0590-\u05fe]+)\s+ו([\u0590-\u05fe]+)\b"
)

# Explicit simile pattern (כמו X, כאילו Y, כ[מילה])
EXPLICIT_SIMILE_PATTERN = re.compile(
    r"(?:כמו\s+[\u0590-\u05fe]+|כאילו\s+[\u0590-\u05fe]+|\bכ[\u0590-\u05fe]{3,}\b)"
)
NON_SIMILE_WORDS = {
    "כאשר", "ככל", "כבר", "כולם", "כולו", "כולה", "כדי", "כבכל",
    "כוסה", "כוסי", "כוס", "כוחו", "כוחה", "כפות", "כפותיה", "כפותיו",
    "כובד", "כפליים", "כמותו", "כלום", "כזו", "כזה", "כיצד", "כאן",
    "כהן", "כוהנת", "כוהן", "כאב", "כאבים", "כבד", "כבדה", "כסות", "כנף"
}

NON_SIMILE_PREFIXES = (
    "כש",      # Temporal subordinator ("when / as")
    "כרע",     # Roots related to kneeling / bending
    "כתפ",     # Shoulder / shoulders
    "כליל",    # Entirely / completely
    "כיוו",    # Direction / contraction
    "כוונ",    # Intention / direction
    "כיסו",    # Covering
    "כפול",    # Double / fold
    "כפל",     # Multiplication / fold
    "כלוא",    # Imprisoned / confined
    "כוכב",    # Star
    "כבוד",    # Honor / respect
    "כניס",    # Entry / entrance
    "כיפור",   # Atonement
    "כותנ",    # Tunic
    "כותל",    # Wall
    "כסא",     # Chair / seat
    "כיסא",    # Chair / seat
)

def calculate_burstiness(sentences):
    lengths = [len(s.split()) for s in sentences if len(s.strip()) > 0]
    if not lengths:
        return 0, 0
    mean = sum(lengths) / len(lengths)
    variance = sum((x - mean) ** 2 for x in lengths) / len(lengths)
    std_dev = math.sqrt(variance)
    return mean, std_dev

def split_sentences(text):
    raw = re.split(r"(?<=[.!?])\s+|\n+", text)
    sentences = [s.strip() for s in raw if s.strip() and not s.startswith("#")]
    return sentences

def count_similes(text):
    # Strip Hebrew vowels (nikud) before extracting similes so archaic poetry/vocalized words don't misfire
    text = re.sub(r'[֑-ֽֿ-ׂׄ-ׇ]', '', text)
    raw_matches = EXPLICIT_SIMILE_PATTERN.findall(text)
    similes = []
    for m in raw_matches:
        word = m.split()[-1]
        if (
            word not in NON_SIMILE_WORDS
            and not any(word.startswith(w) for w in NON_SIMILE_WORDS)
            and not any(word.startswith(p) for p in NON_SIMILE_PREFIXES)
        ):
            similes.append(m)
    return similes

def audit_file(filepath):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.splitlines()
    words = content.split()
    total_words = len(words)
    sentences = split_sentences(content)
    mean_len, std_dev = calculate_burstiness(sentences)
    similes = count_similes(content)
    simile_density_per_1k = round(len(similes) / (max(total_words, 1) / 1000), 1)

    issues = {
        "stacked_modifiers": [],
        "superlatives": [],
        "cliches": [],
        "filter_tells": [],
        "throttled_exceeded": [],
        "simile_overload": [],
    }

    # 1. Stacked Modifiers
    for idx, line in enumerate(lines, 1):
        clean_line = re.sub(r"[#*”„«»]", "", line)
        for match in STACKED_MODIFIER_PATTERN.finditer(clean_line):
            w1, w2, w3 = match.group(1), match.group(2), match.group(3)
            if w2 in INTENSIFIERS or w3 in INTENSIFIERS:
                issues["stacked_modifiers"].append((idx, f"{w1} {w2} ו{w3}"))

    # 2. Absolutist Superlatives
    for pattern in SUPERLATIVES:
        for idx, line in enumerate(lines, 1):
            for m in re.finditer(pattern, line):
                issues["superlatives"].append((idx, m.group(0)))

    # 3. Stock Clichés & Decorative Tropes
    for pattern, desc in STOCK_CLICHES:
        for idx, line in enumerate(lines, 1):
            for m in re.finditer(pattern, line):
                issues["cliches"].append((idx, f"{desc}: '{m.group(0)}'"))

    # 4. Filter Verbs & Tells
    for pattern, desc in FILTER_TELLS:
        for idx, line in enumerate(lines, 1):
            for m in re.finditer(pattern, line):
                issues["filter_tells"].append((idx, f"{desc}: '{m.group(0)}'"))

    # 5. Throttled Idioms
    for idiom_pat in THROTTLED_IDIOMS:
        matches = []
        for idx, line in enumerate(lines, 1):
            for m in re.finditer(idiom_pat, line):
                matches.append((idx, m.group(0)))
        if len(matches) > 1:
            issues["throttled_exceeded"].append(
                f"Idiom '{matches[0][1]}' appears {len(matches)} times (max 1 allowed): lines {[m[0] for m in matches]}"
            )

    # 6. Simile Density Threshold Check (> 15 per 1,000 words begins to feel decorative/purple)
    if simile_density_per_1k > 15.0:
        issues["simile_overload"].append(
            f"High Simile Density: {simile_density_per_1k} per 1k words ({len(similes)} total). Natural literary ceiling is ~12-14."
        )

    # SCORING ENGINE (Calibrated to human literary realism):
    # Perfect baseline: 100
    # Penalty:
    #   - Stacked modifiers: -6 pts each
    #   - Absolutist superlatives: -5 pts each
    #   - Stock clichés: -4 pts each
    #   - Filter verbs / tells: -3 pts each
    #   - Throttled violations: -8 pts each
    #   - Simile overload: -1.5 pts per unit above 15.0/1k
    score = 100.0
    score -= len(issues["stacked_modifiers"]) * 6
    score -= len(issues["superlatives"]) * 5
    score -= len(issues["cliches"]) * 4
    score -= len(issues["filter_tells"]) * 3
    score -= len(issues["throttled_exceeded"]) * 8

    if simile_density_per_1k > 15.0:
        score -= (simile_density_per_1k - 15.0) * 1.5

    # Burstiness modulation
    if std_dev < 4.5:
        score -= 8  # Monotonous machine rhythm
    elif std_dev >= 7.0:
        score += 2  # Good rhythmic variation

    score = max(0, min(100, round(score, 1)))

    return {
        "filepath": filepath,
        "filename": os.path.basename(filepath),
        "total_words": total_words,
        "mean_len": round(mean_len, 1),
        "std_dev": round(std_dev, 2),
        "similes_count": len(similes),
        "simile_density": simile_density_per_1k,
        "issues": issues,
        "score": score,
    }

def main():
    parser = argparse.ArgumentParser(description="Advanced Stylometrics & Narrative Texture Audit")
    parser.add_argument("--chapter", type=str, help="Specific chapter filename or number to audit")
    parser.add_argument("--all", action="store_true", help="Audit all story files")
    args = parser.parse_args()

    files = []
    if args.chapter:
        ch = args.chapter.zfill(2)
        matches = glob.glob(os.path.join(STORY_DIR, f"{ch}-*.md"))
        if not matches:
            matches = glob.glob(os.path.join(STORY_DIR, f"*{args.chapter}*.md"))
        files = matches
    else:
        files = sorted(glob.glob(os.path.join(STORY_DIR, "*.md")))

    if not files:
        print("No story files found to audit.")
        sys.exit(1)

    print("=" * 80)
    print(" JERICHO NARRATIVE ENGINE: CALIBRATED STYLE & TEXTURE AUDIT")
    print("=" * 80)

    total_score = 0
    results = []

    for filepath in files:
        res = audit_file(filepath)
        results.append(res)
        total_score += res["score"]

        status = "EXCELLENT (90-100)" if res["score"] >= 90 else "GOOD (80-89)" if res["score"] >= 80 else "FAIR (70-79)" if res["score"] >= 70 else "PURPLE / OVERLOAD (<70)"
        print(f"\n[{status}] {res['filename']} — Score: {res['score']}/100")
        print(f"  Words: {res['total_words']} | Burstiness (σ): {res['std_dev']} | Similes: {res['similes_count']} ({res['simile_density']}/1k words)")

        has_issue = False
        if res["issues"]["cliches"]:
            has_issue = True
            print("  [!] Clichés & Stock Tropes:")
            for line_no, phrase in res["issues"]["cliches"]:
                print(f"      - Line {line_no}: {phrase}")

        if res["issues"]["filter_tells"]:
            has_issue = True
            print("  [!] Filter Verbs & Abstract Tells:")
            for line_no, phrase in res["issues"]["filter_tells"]:
                print(f"      - Line {line_no}: {phrase}")

        if res["issues"]["stacked_modifiers"]:
            has_issue = True
            print("  [!] Stacked Modifiers (תארים כפולים):")
            for line_no, phrase in res["issues"]["stacked_modifiers"]:
                print(f"      - Line {line_no}: \"{phrase}\"")

        if res["issues"]["superlatives"]:
            has_issue = True
            print("  [!] Superlatives & Rhetorical Amplifiers:")
            for line_no, phrase in res["issues"]["superlatives"]:
                print(f"      - Line {line_no}: \"{phrase}\"")

        if res["issues"]["throttled_exceeded"]:
            has_issue = True
            print("  [!] Throttled Idiom Violations:")
            for msg in res["issues"]["throttled_exceeded"]:
                print(f"      - {msg}")

        if res["issues"]["simile_overload"]:
            has_issue = True
            for msg in res["issues"]["simile_overload"]:
                print(f"  [!] {msg}")

        if not has_issue:
            print("  [✓] No style overload or clichés detected.")

    avg_score = round(total_score / len(results), 1)
    print("\n" + "=" * 80)
    print(f" AUDIT COMPLETE: {len(results)} chapters analyzed. Average Calibrated Score: {avg_score}/100")
    print("=" * 80)

if __name__ == "__main__":
    main()
