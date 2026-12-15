#!/usr/bin/env python3
"""
apply_first_mention_nikud.py
Enforces the first-mention-per-book nikud rule across story/*.md:
- In chapter headings (#, ##, ###): NO character name nikud.
- In story body (prose/dialogue): The FIRST mention of each character gets canonical nikud.
- All subsequent mentions of that character in the book are unvocalized (plain).
- Other vocalized text (e.g. poetry, ritual words) is strictly preserved.
"""

import os
import re
import glob
import argparse
from pathlib import Path

def strip_nikud(text):
    return re.sub(r"[\u0591-\u05C7]", "", text)

# Canonical list of character definitions
# (Base unvocalized form, Canonical vocalized form, Family group)
# Order matters: longer compound forms must come before short single forms!
CANONICAL_ENTRIES = [
    # Compound names
    ("חוות בת-אדם", "חַוַּת בַּת-אָדָם", "havatu"),
    ("שדמת-מטר", "שַׁדְמַת-מָטָר", "shadmat"),
    ("פנינת-דניאל", "פְּנִינַת-דָּנִאֵל", "paninat"),
    ("פנינת-דנאל", "פְּנִינַת-דָּנִאֵל", "paninat"),
    ("נקת-עזת", "נִקַּת-עַזַּת", "niqqat"),
    ("לבנת-נוה", "לִבְנַת-נָוֶה", "libnat"),
    ("אמת-שלם", "אַמַת-שָׁלֵם", "amat-shalam"),
    ("מי-כ-אלת", "מִי-כָּ-אִלַת", "mi-ka-ilatu"),
    ("מי-כ-לתו", "מִי-כָּ-לַתוּ", "michaltu"),
    
    # Single names
    ("שדמת", "שַׁדְמַת", "shadmat"),
    ("פנינת", "פְּנִינַת", "paninat"),
    ("נקת", "נִקַּת", "niqqat"),
    ("לבנת", "לִבְנַת", "libnat"),
    ("חוות", "חַוַּת", "havatu"),
    ("מיכלתו", "מִי-כָּ-לַתוּ", "michaltu"),
    ("רחבת", "רַחַבַּת", "rahabatu"),
    ("תרצת", "תִּרְצַת", "tirsatu"),
    ("נעמת", "נַעֲמַת", "naamatu"),
    ("קמארו", "קָמָארוּ", "kamaru"),
    ("שפרה", "שִׁפְרָה", "shipra"),
    ("ידידת", "יַדִידַת", "yadidatu"),
    ("לואיסה", "לוּאִיסָה", "luisa"),
    ("קלובר", "קְלוֹבֶר", "clover"),
    ("אסמה", "אַסְמָה", "asma"),
    ("לאתו", "לְאַתוּ", "leatu"),
    ("אל-קנא", "אֶל-קַנָּא", "el-qanna"),
    ("מית", "מַיַּת", "mayyatu"),
    ("תמרת", "תַּמְרַת", "tamrat"),
    ("לבאת", "לַבְאַת", "labatu"),
    ("רמיה", "רֻמַיָה", "rumaya"),
    ("מירבת", "מִרְבַּת", "mirbatu"),
    ("מרבת", "מִרְבַּת", "mirbatu"),
    ("נתנבעל", "נְתַנְבַּעַל", "netanbaal"),
    ("גנת", "גִּנַּת", "ginnat"),
    ("שולמית", "שׁוּלַמִּית", "shulamit"),
    ("חגית", "חַגִּית", "haggit"),
    ("אשבעל", "אֶשְׁבַּעַל", "ashbaal"),
    ("זלפה", "זִלְפָּה", "zilpa")
]

CANONICAL_UNVOCALIZED = {
    "אסמה": "אסמה",
    "לאתו": "לאתו",
    "אל-קנא": "אל-קנא",
    "מית": "מית",
    "חוות בת-אדם": "חוות בת-אדם",
    "חוות": "חוות",
    "שדמת-מטר": "שדמת-מטר",
    "שדמת": "שדמת",
    "פנינת-דניאל": "פנינת-דניאל",
    "פנינת-דנאל": "פנינת-דניאל",
    "פנינת": "פנינת",
    "נקת-עזת": "נקת-עזת",
    "נקת": "נקת",
    "לבנת-נוה": "לבנת-נוה",
    "לבנת": "לבנת",
    "אמת-שלם": "אמת-שלם",
    "מי-כ-אלת": "מי-כ-אלת",
    "מי-כ-לתו": "מיכלתו",
    "מיכלתו": "מיכלתו",
    "רחבת": "רחבת",
    "תרצת": "תרצת",
    "נעמת": "נעמת",
    "קמארו": "קמארו",
    "שפרה": "שפרה",
    "ידידת": "ידידת",
    "לואיסה": "לואיסה",
    "קלובר": "קלובר",
    "תמרת": "תמרת",
    "לבאת": "לבאת",
    "רמיה": "רמיה",
    "מירבת": "מירבת",
    "מרבת": "מירבת",
    "נתנבעל": "נתנבעל",
    "גנת": "גנת",
    "שולמית": "שולמית",
    "חגית": "חגית",
    "אשבעל": "אשבעל",
    "זלפה": "זלפה"
}

PREFIX_STR = r"(?:כש|וכש|ו[כלבמש]|ש[כלבמש]|[וכלבמש])"

def clean_headings(line):
    if not line.startswith("#"):
        return line
    res = line
    for unvoc, voc, grp in CANONICAL_ENTRIES:
        if voc in res:
            res = res.replace(voc, CANONICAL_UNVOCALIZED[unvoc])
    return res

def process_file(filepath, seen_groups=None):
    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    lines = content.split("\n")
    processed_lines = []
    if seen_groups is None:
        seen_groups = set()
    
    for line in lines:
        if line.startswith("#"):
            processed_lines.append(clean_headings(line))
            continue

        # Correct legacy vocalization of the ordinary adjective, not the person.
        line = line.replace('רַחַבַּת אגן', 'רחבת אגן')
        
        candidates = []
        for unvoc, voc, grp in CANONICAL_ENTRIES:
            esc_unvoc = re.escape(unvoc)
            esc_voc = re.escape(voc)
            
            # Boundary rules:
            # Not preceded by Hebrew letter, nikud, or hyphen/maqaf
            # Not followed by Hebrew letter, nikud, or hyphen/maqaf
            p = rf"(?<![א-ת\u0591-\u05C7\-\־])(?P<prefix>{PREFIX_STR})?(?P<name>{esc_voc}|{esc_unvoc})(?![א-ת\u0591-\u05C7\-\־])"
            for m in re.finditer(p, line):
                prefix_val = m.group('prefix') or ''

                # These aliases are deliberately retained without vocalization.
                # Rahabatu is also an ordinary word for a courtyard or "broad".
                after_words = line[m.end():].strip().split()
                if grp == "rahabatu" and after_words and after_words[0].rstrip('.,:;') in {
                    "אגן", "המקדש", "המזבח", "החצר", "השירות", "הטרסה", "הכניסה"
                }:
                    continue
                
                # Context disambiguation:
                # 1. "נקת" preceded by 'מ' as "מנקת" meaning cleaner (e.g. "רק מנקת מקדש")
                if grp == "niqqat" and prefix_val == "מ":
                    # Check if next word is "מקדש"
                    after_txt = line[m.end():m.end()+15].strip()
                    if after_txt.startswith("מקדש"):
                        continue
                
                candidates.append((m.start(), m.end(), prefix_val, unvoc, voc, grp))
                
        if not candidates:
            processed_lines.append(line)
            continue
            
        # Sort candidates: start pos ascending, then match length descending
        candidates.sort(key=lambda x: (x[0], -(x[1] - x[0])))
        
        # Remove overlaps
        non_overlapping = []
        last_end = 0
        for start, end, prefix, unvoc, voc, grp in candidates:
            if start >= last_end:
                non_overlapping.append((start, end, prefix, unvoc, voc, grp))
                last_end = end
                
        out = []
        idx = 0
        for start, end, prefix, unvoc, voc, grp in non_overlapping:
            out.append(line[idx:start])
            clean_p = strip_nikud(prefix)
            
            if grp in {"luisa", "clover"}:
                seen_groups.add(grp)
                replacement = clean_p + CANONICAL_UNVOCALIZED[unvoc]
            elif grp not in seen_groups:
                seen_groups.add(grp)
                replacement = clean_p + voc
            else:
                replacement = clean_p + CANONICAL_UNVOCALIZED[unvoc]
                
            out.append(replacement)
            idx = end
            
        out.append(line[idx:])
        processed_lines.append("".join(out))
        
    return "\n".join(processed_lines)

def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Report changes without writing files.')
    args = parser.parse_args()
    modified = []
    seen_groups = set()
    root = Path(__file__).resolve().parent.parent
    for f in sorted(glob.glob(str(root / "story" / "*.md"))):
        new_content = process_file(f, seen_groups)
        with open(f, "r", encoding="utf-8") as fp:
            old_content = fp.read()
        if new_content != old_content:
            if not args.check:
                with open(f, "w", encoding="utf-8") as fp:
                    fp.write(new_content)
            modified.append(f)
            print(f"{'Needs normalization' if args.check else 'Updated'}: {Path(f).name}")
        else:
            print(f"No changes needed: {Path(f).name}")
    print(f"\n{'Pending' if args.check else 'Modified'}: {len(modified)} files.")
    if args.check and modified:
        raise SystemExit(1)

if __name__ == "__main__":
    run()
