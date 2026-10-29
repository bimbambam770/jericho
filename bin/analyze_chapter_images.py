#!/usr/bin/env python3
"""
Deep narrative alignment analysis of images/ against story/ chapters.
"""

import os
import re
import json
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
IMAGES_DIR = BASE_DIR / "images"
STORY_DIR = BASE_DIR / "story"

# Map character aliases and keywords for narrative search
CHARACTER_KEYWORDS = {
    "rahav": ["רחב", "רחבת", "רחבתו"],
    "tirzah": ["תרצה", "תרצת", "תרצתו", "רומי"],
    "romi": ["רומי", "תרצה"],
    "shiphrah": ["שפרה", "שפרת"],
    "michaela": ["מיכאלה", "מיכאלת", "מיכאלתו"],
    "hagit": ["חגית", "חגיתה"],
    "bull": ["השור", "שור"],
    "wolf": ["הזאב", "זאב"],
    "bear": ["הדוב", "דוב"],
    "kamaru": ["קמרו", "כמרו"],
    "janine": ["גנת", "ג'נין"],
    "luisa": ["לואיזה", "לואיזה-בול"],
    "clover": ["תלתן", "קלבר"],
    "paninat": ["פנינת", "פנינת-דניאל"],
    "niqqat": ["נקת", "נקת-עזת"],
    "havat": ["חות", "חוה", "חות בת-אדם"],
    "michaltu": ["מיכלת"],
    "yedida": ["ידידה", "ידידת"],
    "el-qanna": ["אל-קנא"],
    "leatu": ["לאה", "לאת"]
}

LOCATION_KEYWORDS = {
    "cellar": ["מרתף", "כלה", "תא", "תאים", "גרם מדרגות"],
    "roof": ["גג", "גגות", "פשתים"],
    "courtyard": ["חצר", "מזבח", "רחבה"],
    "harem": ["הרמון", "ארמון", "מתחם הנשים"],
    "cistern": ["בור", "בור מים", "בריכה"],
    "bath": ["אמבט", "רחצה", "בריכת טהרה"],
    "pub": ["מסבאה", "פונדק", "שיכר"],
    "tavern": ["מסבאה", "פונדק", "שיכר"],
    "doorway": ["פתח", "דלת", "שער"]
}

def load_chapters():
    chapters = {}
    for story_file in sorted(STORY_DIR.glob("*.md")):
        match = re.match(r'^(\d{2})', story_file.name)
        if match:
            ch_num = int(match.group(1))
            with open(story_file, 'r', encoding='utf-8') as f:
                content = f.read()
                # Get first heading as title
                first_line = content.splitlines()[0] if content.splitlines() else ""
                chapters[ch_num] = {
                    'file': story_file.name,
                    'title': first_line,
                    'text': content
                }
    return chapters

def analyze_all():
    chapters = load_chapters()
    valid_exts = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg'}

    audit = []

    for img_path in sorted(IMAGES_DIR.iterdir()):
        if not img_path.is_file() or img_path.suffix.lower() not in valid_exts:
            continue

        filename = img_path.name

        # Parse assigned chapter
        ch_match = re.match(r'^(?:ch)?(\d{2})', filename)
        assigned_ch = int(ch_match.group(1)) if ch_match else None

        # Parse legacy scene number if present
        scene_match = re.search(r'[-_](\d{4})[-_]', filename)
        legacy_ch = int(scene_match.group(1)[:2]) if scene_match else None

        clean_slug = re.sub(r'^(?:ch\d{2}[-_])?(?:\d{4}[-_])?', '', img_path.stem)
        words = re.findall(r'[a-zA-Z0-9]+', clean_slug.lower())

        ch_data = chapters.get(assigned_ch)

        # Detect characters in slug
        detected_chars = [c for c in CHARACTER_KEYWORDS if c in words]
        detected_locs = [l for l in LOCATION_KEYWORDS if l in words]

        char_matches_in_ch = []
        char_missing_in_ch = []

        loc_matches_in_ch = []
        loc_missing_in_ch = []

        if ch_data:
            text = ch_data['text']
            for char_key in detected_chars:
                hebrew_terms = CHARACTER_KEYWORDS[char_key]
                if any(term in text for term in hebrew_terms):
                    char_matches_in_ch.append(char_key)
                else:
                    char_missing_in_ch.append(char_key)

            for loc_key in detected_locs:
                hebrew_terms = LOCATION_KEYWORDS[loc_key]
                if any(term in text for term in hebrew_terms):
                    loc_matches_in_ch.append(loc_key)
                else:
                    loc_missing_in_ch.append(loc_key)

        # Assess alignment quality
        classification = "CONFIRMED"
        review_reason = []

        if assigned_ch is None:
            classification = "UNCLEAR"
            review_reason.append("Missing chapter prefix in filename.")
        elif not ch_data:
            classification = "MISMATCH"
            review_reason.append(f"Chapter ch{assigned_ch:02d} does not exist.")
        elif img_path.stem == "ch11-file_00000000e5488209ae3e5f21963aecc5":
            classification = "UNCLEAR / NEEDS REVIEW"
            review_reason.append("Raw hash name. Subject matter needs manual image review to assign descriptive name.")
        else:
            if legacy_ch is not None and legacy_ch != assigned_ch:
                review_reason.append(f"Contains legacy scene tag {scene_match.group(1)} (from original outline ch{legacy_ch:02d}), migrated to ch{assigned_ch:02d}.")

            if char_missing_in_ch:
                classification = "NEEDS REVIEW"
                review_reason.append(f"Characters mentioned in filename ({', '.join(char_missing_in_ch)}) not explicitly found in Chapter {assigned_ch:02d} text.")

            if loc_missing_in_ch:
                review_reason.append(f"Location keywords ({', '.join(loc_missing_in_ch)}) not found in Chapter {assigned_ch:02d} text.")

        audit.append({
            "filename": filename,
            "assigned_ch": assigned_ch,
            "chapter_title": ch_data['title'] if ch_data else "N/A",
            "clean_slug": clean_slug,
            "detected_chars": detected_chars,
            "char_matches": char_matches_in_ch,
            "char_missing": char_missing_in_ch,
            "detected_locs": detected_locs,
            "classification": classification,
            "reasons": review_reason
        })

    return audit

if __name__ == "__main__":
    res = analyze_all()
    print(json.dumps(res, indent=2, ensure_ascii=False))
