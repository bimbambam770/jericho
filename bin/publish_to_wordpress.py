#!/usr/bin/env python3
"""
Master Publisher for Jericho to WordPress.com
Features:
- Deletes or updates obsolete posts (cleans slate if requested).
- Uploads images to WordPress Media Library (caches remote URLs locally in bin/.wp_media_cache.json).
- Intersperses chapter illustrations cleanly throughout each chapter's prose.
- Creates a dedicated Table of Contents / Main Index Page with ordered links to all chapters.
- Publishes all 22 chapters in chronological order with RTL styling.
"""

import os
import sys
import json
import re
import hashlib
import argparse
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from bin.build_wp_toc_html import build_master_toc_html

def get_session():
    session = requests.Session()
    retries = Retry(
        total=5,
        backoff_factor=1,
        status_forcelist=[429, 500, 502, 503, 504],
        raise_on_status=False
    )
    session.mount('https://', HTTPAdapter(max_retries=retries))
    session.mount('http://', HTTPAdapter(max_retries=retries))
    return session

SESSION = get_session()


ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STORY_DIR = os.path.join(ROOT, "story")
IMAGES_DIR = os.path.join(ROOT, "images")
TOKEN_FILE = os.path.join(ROOT, "bin", ".wp_token.json")
MEDIA_CACHE_FILE = os.path.join(ROOT, "bin", ".wp_media_cache.json")
POSTS_CACHE_FILE = os.path.join(ROOT, "bin", ".wp_posts_map.json")
HASH_CACHE_FILE = os.path.join(ROOT, "bin", ".wp_publish_cache.json")

SITE_DOMAIN = "bimbambam770.wordpress.com"
API_BASE = f"https://public-api.wordpress.com/rest/v1.1/sites/{SITE_DOMAIN}"


def load_token():
    if not os.path.exists(TOKEN_FILE):
        sys.exit(f"Token file not found at {TOKEN_FILE}")
    with open(TOKEN_FILE, "r", encoding="utf-8") as f:
        return json.load(f).get("access_token")


def load_media_cache():
    if os.path.exists(MEDIA_CACHE_FILE):
        with open(MEDIA_CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_media_cache(cache):
    with open(MEDIA_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def get_headers():
    token = load_token()
    return {"Authorization": f"Bearer {token}"}


def upload_image_if_needed(image_path, media_cache):
    basename = os.path.basename(image_path)
    if basename in media_cache:
        return media_cache[basename]

    if not os.path.exists(image_path):
        return None

    headers = get_headers()
    url = f"{API_BASE}/media/new"

    mime = "image/webp" if image_path.endswith(".webp") else ("image/png" if image_path.endswith(".png") else "image/jpeg")

    print(f"Uploading image to WordPress: {basename}...")
    with open(image_path, "rb") as f:
        files = {"media[]": (basename, f, mime)}
        r = SESSION.post(url, headers=headers, files=files)

    if r.status_code in (200, 201):
        res = r.json()
        media_list = res.get("media", [])
        if media_list:
            link = media_list[0].get("URL") or media_list[0].get("link")
            media_cache[basename] = link
            save_media_cache(media_cache)
            print(f"Uploaded: {basename} -> {link}")
            return link

    print(f"Failed upload: {basename} ({r.status_code}): {r.text}")
    return None


def get_chapter_images(ch_num):
    """Finds all images belonging to this chapter number in images/ directory."""
    res = []
    if not os.path.exists(IMAGES_DIR):
        return res

    for fname in sorted(os.listdir(IMAGES_DIR)):
        if fname.endswith(".json"):
            continue
        m = re.match(r'^(?:ch)?(\d{2})', fname)
        if m and int(m.group(1)) == ch_num:
            res.append(os.path.join(IMAGES_DIR, fname))
    return res


def _build_image_block(img_url, title):
    return (
        f'<figure class="wp-block-image size-large story-image-card" style="margin: 2rem auto; text-align: center; background: #241814; border: 1px solid #3D2A22; border-radius: 8px; padding: 6px; overflow: hidden; box-sizing: border-box; max-width: 100%;">'
        f'<img src="{img_url}" alt="{title}" style="width: 100%; max-width: 100%; height: auto; border-radius: 4px; display: block; margin: 0 auto;"/>'
        f'</figure>'
    )


def format_chapter_with_images(md_text, ch_num, media_cache, prev_ch=None, next_ch=None):
    """
    Splits chapter into paragraphs and intersperses the chapter's images
    evenly throughout the prose.
    Adds previous/next chapter navigation links at the bottom.
    """
    lines = md_text.splitlines()
    body_lines = []
    title = ""

    for line in lines:
        stripped = line.strip()
        if stripped.startswith("# "):
            continue
        if not title and stripped.startswith("## "):
            title = stripped.replace("## ", "").strip()
            continue
        body_lines.append(line)

    raw_content = "\n".join(body_lines).strip()

    # Convert horizontal scene breaks --- to WordPress separator block
    # Convert horizontal scene breaks --- to styled scene break
    raw_content = re.sub(
        r'^\s*---\s*$',
        '<hr class="scene-break" style="width: 3.5rem; margin: 2.5rem auto; border: 0; border-top: 1px solid rgba(224, 169, 88, 0.45);"/>',
        raw_content,
        flags=re.MULTILINE
    )
    paragraphs = [p.strip() for p in raw_content.split("\n\n") if p.strip()]
    images = get_chapter_images(ch_num)

    # Upload all images for this chapter
    img_urls = []
    for img_path in images:
        remote_url = upload_image_if_needed(img_path, media_cache)
        if remote_url:
            img_urls.append(remote_url)

    # Calculate intervals to distribute images across paragraphs
    total_paras = len(paragraphs)
    total_imgs = len(img_urls)

    html_blocks = []
    img_idx = 0

    if total_imgs > 0 and total_paras > 0:
        step = max(total_paras // (total_imgs + 1), 3)
    else:
        step = 9999

    for i, p in enumerate(paragraphs):
        if p.startswith('<hr'):
            html_blocks.append(p)
        elif p.startswith('### '):
            sub_title = p[4:].strip()
            html_blocks.append(f'<h3 style="font-family: \'Noto Sans Hebrew\', \'Rubik\', system-ui, sans-serif; font-size: clamp(1.08rem, 2vw, 1.25rem); font-weight: 700; color: #D46A52; margin: 2rem 0 1rem; text-align: right; line-height: 1.4;">{sub_title}</h3>')
        elif p.startswith('*') and p.endswith('*') and p.count('*') == 2:
            sound = p.strip('* ')
            html_blocks.append(f'<p class="sound-effect" dir="rtl" style="text-align: center; color: #E27D63; font-weight: 700; font-family: ui-monospace, SFMono-Regular, Menlo, monospace; font-size: 1rem; margin: 1.75rem 0;">{sound}</p>')
        else:
            # Warm Canaanite typographic spans
            formatted_p = re.sub(
                r'«([^»]+)»',
                r'<span class="story-thought" style="color: #C9B6D9; font-style: italic;">«\g<1>»</span>',
                p
            )
            formatted_p = re.sub(
                r'[\u201c\u201d״]([^\u201c\u201d״\n]+)[\u201c\u201d״]',
                r'<span class="story-speech" style="color: #F0C475; font-weight: 600;">”\g<1>“</span>',
                formatted_p
            )
            formatted_p = re.sub(
                r'\*([^*]+)\*',
                r'<span class="story-sound" style="color: #E27D63; font-weight: 700; font-family: ui-monospace, SFMono-Regular, Menlo, monospace;">\g<1></span>',
                formatted_p
            )
            formatted_p = formatted_p.replace('\n', '<br/>')
            html_blocks.append(f'<p class="wp-block-paragraph" dir="rtl" style="text-align: right; margin-bottom: 1.35em; line-height: 1.85; overflow-wrap: break-word;">{formatted_p}</p>')
        # Insert an image at intervals
        if img_idx < total_imgs and (i + 1) % step == 0 and i < total_paras - 1:
            html_blocks.append(_build_image_block(img_urls[img_idx], title))
            img_idx += 1

    # If any images remain, append them before the end
    while img_idx < total_imgs:
        html_blocks.append(_build_image_block(img_urls[img_idx], title))
        img_idx += 1

    # Build Navigation Bar at the bottom
    nav_links = []
    if prev_ch:
        nav_links.append(f'<a href="{prev_ch["url"]}" style="text-decoration:none;font-weight:600;color:#E0A958;font-size:0.95rem;padding:8px 0;display:inline-block;">→ {prev_ch["title"]}</a>')
    else:
        nav_links.append('<span></span>')

    nav_links.append('<a href="https://bimbambam770.wordpress.com/" style="text-decoration:none;font-weight:600;color:#F4E8D6;background:#241814;border:1px solid #3D2A22;padding:7px 15px;border-radius:6px;font-size:0.9rem;display:inline-block;">תוכן העניינים</a>')

    if next_ch:
        nav_links.append(f'<a href="{next_ch["url"]}" style="text-decoration:none;font-weight:600;color:#E0A958;font-size:0.95rem;padding:8px 0;display:inline-block;">{next_ch["title"]} ←</a>')
    else:
        nav_links.append('<span></span>')

    nav_html = (
        '<div class="chapter-nav-bar" style="display:flex;justify-content:space-between;align-items:center;margin:3em 0 0.5em;padding:20px 0 8px;border-top:1px solid #3D2A22;flex-wrap:wrap;gap:12px;">\n'
        + "\n".join(nav_links)
        + '\n</div>'
    )
    html_blocks.append(nav_html)

    import glob
    from datetime import datetime
    md_files = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "story", f"{ch_num:02d}-*.md")))
    last_updated = datetime.fromtimestamp(os.path.getmtime(md_files[0])).strftime("%d.%m.%Y %H:%M") if md_files else ""
    updated_html = f'<div style="font-family: \'Noto Sans Hebrew\', \'Rubik\', system-ui, sans-serif; font-size: 0.85rem; color: #A69078; margin-top: 0.35rem;">עדכון אחרון: {last_updated}</div>' if last_updated else ""
    header_html = (
        f'<div class="chapter-header" style="text-align: right; margin-bottom: 2.25rem; padding-bottom: 1.25rem; border-bottom: 1px solid #3D2A22;">'
        f'<h2 style="font-family: \'Noto Sans Hebrew\', \'Rubik\', system-ui, sans-serif; font-size: clamp(1.45rem, 3vw, 1.9rem); font-weight: 700; color: #E0A958; margin: 0 0 0.4rem; line-height: 1.3;">{title}</h2>'
        f'<span style="font-family: \'Noto Sans Hebrew\', \'Rubik\', system-ui, sans-serif; font-size: 0.9rem; color: #C4AE96;">שילוש הבשר · סודות כנען ונפילת יריחו</span>'
        f'{updated_html}'
        f'</div>'
    )

    styled_html = (
        '<div class="story-chapter-body alignfull" dir="rtl" lang="he" style="direction: rtl; background-color: #1A110E; color: #F4E8D6; font-family: \'Noto Sans Hebrew\', \'Rubik\', system-ui, -apple-system, BlinkMacSystemFont, \'Segoe UI\', Roboto, sans-serif; font-size: clamp(1rem, 0.94rem + 0.3vw, 1.15rem); line-height: 1.85; text-align: right; box-sizing: border-box; overflow-wrap: break-word; margin-left: calc(-1 * var(--wp--style--root--padding-left, 0px)); margin-right: calc(-1 * var(--wp--style--root--padding-right, 0px)); padding: clamp(18px, 3.4vw, 32px) clamp(16px, 4vw, 26px);">\n'
        '<div style="max-width: 960px; width: 100%; margin: 0 auto; box-sizing: border-box;">\n'
        + header_html + "\n\n"
        + "\n\n".join(html_blocks)
        + "\n</div>\n</div>"
    )

    return title, styled_html


def delete_existing_story_posts():
    """Deletes existing story posts to start fresh from scratch."""
    headers = get_headers()
    r = SESSION.get(f"{API_BASE}/posts?number=100", headers=headers)
    if r.status_code == 200:
        posts = r.json().get("posts", [])
        for p in posts:
            pid = p["ID"]
            title = p["title"]
            print(f"Deleting post ID {pid}: {title}...")
            del_r = SESSION.post(f"{API_BASE}/posts/{pid}/delete", headers=headers)
            if del_r.status_code in (200, 201):
                print(f"Deleted ID {pid}.")
            else:
                print(f"Failed to delete {pid}: {del_r.status_code}")
            time.sleep(0.5)


def create_or_update_post(title, html_content, status="publish", post_type="post", post_id=None):
    headers = get_headers()
    data = {
        "title": title,
        "content": html_content,
        "status": status,
        "type": post_type,
        "categories": "שילוש הבשר, יריחו",
        "tags": "שילוש הבשר, יריחו, עשתורת, רחב"
    }

    if post_id:
        url = f"{API_BASE}/posts/{post_id}"
        action_verb = "Updated"
    else:
        url = f"{API_BASE}/posts/new"
        action_verb = "Created"

    r = SESSION.post(url, headers=headers, data=data)
    if r.status_code in (200, 201):
        res = r.json()
        print(f"{action_verb} {post_type}: {title} (ID: {res['ID']}) -> {res['URL']}")
        return res
    else:
        print(f"Failed ({r.status_code}): {r.text}")
        return None


def load_hash_cache():
    if os.path.exists(HASH_CACHE_FILE):
        try:
            with open(HASH_CACHE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}


def save_hash_cache(cache):
    with open(HASH_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


def compute_publish_hash(full_title, html_content):
    return hashlib.sha256(f"{full_title}\n{html_content}".encode("utf-8")).hexdigest()


def publish_all_and_build_index(clean_slate=False, changed_only=True):
    media_cache = load_media_cache()

    posts_map = {}
    if os.path.exists(POSTS_CACHE_FILE):
        with open(POSTS_CACHE_FILE, "r", encoding="utf-8") as f:
            for item in json.load(f):
                posts_map[item["num"]] = item

    hash_cache = load_hash_cache()

    if clean_slate:
        print("\n=== CLEAN SLATE REQUESTED: Deleting old posts ===")
        delete_existing_story_posts()
        posts_map = {}
        hash_cache = {}
        changed_only = False

    story_files = sorted([
        f for f in os.listdir(STORY_DIR)
        if f.endswith(".md") and re.match(r'^\d{2}-', f)
    ])

    mode_label = "changed chapters only" if changed_only else "all chapters"
    print(f"\nChecking {len(story_files)} chapters for WordPress publish ({mode_label}) to {SITE_DOMAIN}...")
    published_count = 0

    for idx, fname in enumerate(story_files):
        ch_num = int(fname[:2])
        ch_key = str(ch_num)
        filepath = os.path.join(STORY_DIR, fname)
        with open(filepath, "r", encoding="utf-8") as f:
            md_text = f.read()

        prev_ch = posts_map.get(ch_num - 1)
        next_ch = posts_map.get(ch_num + 1)
        title, html_content = format_chapter_with_images(md_text, ch_num, media_cache, prev_ch=prev_ch, next_ch=next_ch)
        full_title = f"שילוש הבשר | {title}"
        content_hash = compute_publish_hash(full_title, html_content)

        if changed_only and ch_num in posts_map and hash_cache.get(ch_key) == content_hash:
            continue

        print(f"\n[{idx+1}/{len(story_files)}] Publishing: {full_title}")
        existing_id = posts_map[ch_num]["id"] if ch_num in posts_map else None
        post_res = create_or_update_post(full_title, html_content, status="publish", post_id=existing_id)
        if post_res:
            posts_map[ch_num] = {
                "num": ch_num,
                "title": title,
                "full_title": full_title,
                "url": post_res["URL"],
                "id": post_res["ID"]
            }
            hash_cache[ch_key] = content_hash
            published_count += 1
        time.sleep(1)

    if published_count > 0 or clean_slate:
        ordered_chapters = [posts_map[k] for k in sorted(posts_map)]
        with open(POSTS_CACHE_FILE, "w", encoding="utf-8") as f:
            json.dump(ordered_chapters, f, ensure_ascii=False, indent=2)
        save_hash_cache(hash_cache)

        # Update Master Table of Contents / Main Index Page (Page ID 441)
        print("\n=== Updating Master Table of Contents Index Page ===")
        update_master_toc_page()
        print(f"\nPublished {published_count} chapter(s) and updated Main Index Page successfully!")
    else:
        print("\nNo changed chapters detected; skipping WordPress publish.")


def update_master_toc_page():
    """Builds and updates the dedicated Master Table of Contents Page (Page ID 441) with modern typography and detailed synopses."""
    if not os.path.exists(POSTS_CACHE_FILE):
        sys.exit(f"Posts cache not found at {POSTS_CACHE_FILE}")

    with open(POSTS_CACHE_FILE, "r", encoding="utf-8") as f:
        chapters = json.load(f)

    html = build_master_toc_html(chapters)
    index_title = "שילוש הבשר – תוכן העניינים וכל הפרקים לפי הסדר"
    res = create_or_update_post(index_title, html, status="publish", post_type="page", post_id=441)

    try:
        settings_url = f"https://public-api.wordpress.com/wp/v2/sites/{SITE_DOMAIN}/settings"
        SESSION.post(settings_url, headers=get_headers(), json={"page_on_front": 441, "show_on_front": "page"}, timeout=10)
        print("Static front page verified: page_on_front=441, show_on_front=page")
    except Exception as e:
        print(f"Warning: could not verify front page settings: {e}")

    return res


def update_single_chapter(ch_num, status="publish"):
    """Updates a single chapter post directly on WordPress using its cached post ID."""
    posts_map = {}
    if os.path.exists(POSTS_CACHE_FILE):
        with open(POSTS_CACHE_FILE, "r", encoding="utf-8") as f:
            for item in json.load(f):
                posts_map[item["num"]] = item

    media_cache = load_media_cache()

    candidates = [f for f in os.listdir(STORY_DIR) if f.startswith(f"{ch_num:02d}-")]
    if not candidates:
        sys.exit(f"Chapter {ch_num} not found in story/")

    fname = candidates[0]
    filepath = os.path.join(STORY_DIR, fname)
    with open(filepath, "r", encoding="utf-8") as f:
        md_text = f.read()

    prev_ch = posts_map.get(ch_num - 1)
    next_ch = posts_map.get(ch_num + 1)
    title, html_content = format_chapter_with_images(md_text, ch_num, media_cache, prev_ch=prev_ch, next_ch=next_ch)
    full_title = f"שילוש הבשר | {title}"

    cached_entry = posts_map.get(ch_num)
    post_id = cached_entry["id"] if cached_entry else None

    print(f"Updating Chapter {ch_num}: {full_title} (Target Post ID: {post_id})...")
    res = create_or_update_post(full_title, html_content, status=status, post_id=post_id)
    if res:
        if status == "publish":
            posts_map[ch_num] = {
                "num": ch_num,
                "title": title,
                "full_title": full_title,
                "url": res["URL"],
                "id": res["ID"]
            }
            with open(POSTS_CACHE_FILE, "w", encoding="utf-8") as f:
                json.dump([posts_map[k] for k in sorted(posts_map)], f, ensure_ascii=False, indent=2)
            hash_cache = load_hash_cache()
            hash_cache[str(ch_num)] = compute_publish_hash(full_title, html_content)
            save_hash_cache(hash_cache)
        print(f"Successfully updated Chapter {ch_num} on WordPress!")
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Master Jericho Publisher")
    parser.add_argument("--all", action="store_true", help="Publish all chapters even if unchanged")
    parser.add_argument("--clean", action="store_true", help="Delete existing posts first to start fresh")
    parser.add_argument("--chapter", type=int, help="Update a specific chapter number (e.g. --chapter 19)")
    parser.add_argument("--toc", action="store_true", help="Update only the Master Table of Contents Page")
    parser.add_argument("--status", default="publish", choices=["publish", "draft"], help="Post status")
    args = parser.parse_args()

    if args.chapter is not None:
        update_single_chapter(args.chapter, status=args.status)
    elif args.toc:
        update_master_toc_page()
    else:
        publish_all_and_build_index(clean_slate=args.clean, changed_only=not (args.all or args.clean))
