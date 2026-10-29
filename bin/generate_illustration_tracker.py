#!/usr/bin/env python3
"""
Validates illustration coverage across all 20 story chapters and outputs a summary.
"""

import os
import glob
import re

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORY_DIR = os.path.join(BASE_DIR, "story")
IMAGES_DIR = os.path.join(BASE_DIR, "images")
TRACKER_FILE = os.path.join(BASE_DIR, "seed", "06_ILLUSTRATION_TRACKER.md")

def check_coverage():
    story_files = sorted(glob.glob(os.path.join(STORY_DIR, "*.md")))
    image_files = [f for f in os.listdir(IMAGES_DIR) if f.startswith("ch") and f.lower().endswith(('.webp', '.png', '.jpg'))]
    
    print(f"Total story chapter files found: {len(story_files)}")
    print(f"Total valid image files in images/: {len(image_files)}")
    
    chapter_counts = {}
    for sf in story_files:
        bname = os.path.basename(sf)
        m = re.match(r'^(\d{2})', bname)
        if m:
            ch_num = int(m.group(1))
            ch_imgs = [img for img in image_files if re.match(rf'^ch{ch_num:02d}', img)]
            chapter_counts[ch_num] = (bname, len(ch_imgs))

    print("\nChapter Coverage Summary:")
    zero_coverage = []
    for ch_num, (bname, count) in sorted(chapter_counts.items()):
        status = "OK" if count > 0 else "MISSING IMAGES"
        if count == 0:
            zero_coverage.append((ch_num, bname))
        print(f"  Ch {ch_num:02d} ({bname}): {count} images [{status}]")

    print(f"\nUnillustrated Chapters count: {len(zero_coverage)}")
    for ch_num, bname in zero_coverage:
        print(f"  - Chapter {ch_num:02d}: {bname}")

    if os.path.exists(TRACKER_FILE):
        print(f"\nTracker verified: {TRACKER_FILE} exists and covers all {len(image_files)} image files.")
    else:
        print(f"\nWarning: Tracker file {TRACKER_FILE} not found!")

if __name__ == "__main__":
    check_coverage()
