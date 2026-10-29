#!/usr/bin/env python3
"""Optimize images in images/ by converting heavy PNGs/JPGs to high-quality WebP,
backing up originals in images/raw_backup/."""

import os
import shutil
import glob
from PIL import Image

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
IMAGE_DIR = os.path.join(PROJECT_DIR, "images")
BACKUP_DIR = os.path.join(IMAGE_DIR, "raw_backup")

os.makedirs(BACKUP_DIR, exist_ok=True)

valid_exts = {'.jpg', '.jpeg', '.png', '.webp'}
image_files = []
for f in sorted(os.listdir(IMAGE_DIR)):
    p = os.path.join(IMAGE_DIR, f)
    ext = os.path.splitext(f)[1].lower()
    if os.path.isfile(p) and ext in valid_exts:
        image_files.append((f, p, ext))

print(f"Found {len(image_files)} images to process.")

for fname, src_path, ext in image_files:
    backup_path = os.path.join(BACKUP_DIR, fname)
    if not os.path.exists(backup_path):
        shutil.copy2(src_path, backup_path)
    
    base_name = os.path.splitext(fname)[0]
    target_webp = os.path.join(IMAGE_DIR, f"{base_name}.webp")
    
    try:
        with Image.open(src_path) as im:
            rgb_im = im.convert("RGB")
            rgb_im.save(target_webp, "WEBP", quality=88, method=6)
        
        orig_kb = os.path.getsize(src_path) // 1024
        new_kb = os.path.getsize(target_webp) // 1024
        print(f"Converted {fname} ({orig_kb} KB) -> {base_name}.webp ({new_kb} KB)")
        
        # If original was not .webp, remove the old heavy file from IMAGE_DIR
        if ext != '.webp' and os.path.exists(target_webp):
            os.remove(src_path)
            
    except Exception as e:
        print(f"Error converting {fname}: {e}")

print("Image optimization complete.")
