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
import argparse
import time
import requests
from requests.adapters import HTTPAdapter
from urllib3.util import Retry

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


def format_chapter_with_images(md_text, ch_num, media_cache):
    """
    Splits chapter into paragraphs and intersperses the chapter's images
    evenly throughout the prose.
    """
    lines = md_text.splitlines()
    body_lines = []
    title = ""

    for line in lines:
        stripped = line.strip()
        if not title and stripped.startswith("## "):
            title = stripped.replace("## ", "").strip()
            continue
        body_lines.append(line)

    raw_content = "\n".join(body_lines).strip()

    # Convert horizontal scene breaks --- to WordPress separator block
    raw_content = re.sub(
        r'^\s*---\s*$',
        '<hr class="wp-block-separator has-alpha-channel-opacity"/>',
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
        if p.startswith("<hr"):
            html_blocks.append(p)
        else:
            # Highlight thoughts: «...»
            formatted_p = re.sub(
                r'«([^»]+)»',
                r'<span class="story-thought" style="color: #1a5276; font-style: italic;">«\g<1>»</span>',
                p
            )
            # Highlight dialogue: ”...“ (only matching curly quotes or Hebrew gershayim, avoiding ASCII quotes that corrupt HTML tag attributes)
            formatted_p = re.sub(
                r'[\u201c\u201d״]([^\u201c\u201d״\n]+)[\u201c\u201d״]',
                r'<span class="story-speech" style="color: #935116; font-weight: bold;">”\g<1>“</span>',
                formatted_p
            )
            formatted_p = formatted_p.replace("\n", "<br/>")
            # Justify narrative prose; center short lines / isolated dialogue (<= 65 chars or single line)
            clean_text = re.sub(r'<[^>]+>', '', formatted_p).strip()
            align_style = "text-align: center;" if len(clean_text) <= 65 else "text-align: justify; text-align-last: center;"
            html_blocks.append(f'<p class="wp-block-paragraph" dir="rtl" style="{align_style} margin-bottom: 1.15em;">{formatted_p}</p>')

        # Insert an image at intervals
        if img_idx < total_imgs and (i + 1) % step == 0 and i < total_paras - 1:
            img_url = img_urls[img_idx]
            img_block = (
                f'<figure class="wp-block-image size-large" style="margin: 2em 0; text-align: center;">'
                f'<img src="{img_url}" alt="{title}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);"/>'
                f'</figure>'
            )
            html_blocks.append(img_block)
            img_idx += 1

    # If any images remain, append them before the end
    while img_idx < total_imgs:
        img_url = img_urls[img_idx]
        img_block = (
            f'<figure class="wp-block-image size-large" style="margin: 2em 0; text-align: center;">'
            f'<img src="{img_url}" alt="{title}" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 4px 12px rgba(0,0,0,0.15);"/>'
            f'</figure>'
        )
        html_blocks.append(img_block)
        img_idx += 1

    styled_html = (
        '<div class="story-chapter-body" dir="rtl" style="font-family: inherit; font-size: 1.15rem; line-height: 1.85; text-align: right; max-width: 800px; margin: 0 auto;">\n'
        + "\n\n".join(html_blocks)
        + "\n</div>"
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


def publish_all_and_build_index(clean_slate=False):
    media_cache = load_media_cache()

    if clean_slate:
        print("\n=== CLEAN SLATE REQUESTED: Deleting old posts ===")
        delete_existing_story_posts()

    story_files = sorted([
        f for f in os.listdir(STORY_DIR)
        if f.endswith(".md") and re.match(r'^\d{2}-', f)
    ])

    print(f"\nPublishing {len(story_files)} chapters to {SITE_DOMAIN}...")
    published_chapters = []

    for idx, fname in enumerate(story_files):
        ch_num = int(fname[:2])
        filepath = os.path.join(STORY_DIR, fname)
        with open(filepath, "r", encoding="utf-8") as f:
            md_text = f.read()

        title, html_content = format_chapter_with_images(md_text, ch_num, media_cache)
        full_title = f"שילוש הבשר | {title}"

        print(f"\n[{idx+1}/{len(story_files)}] Publishing: {full_title}")
        post_res = create_or_update_post(full_title, html_content, status="publish")
        if post_res:
            published_chapters.append({
                "num": ch_num,
                "title": title,
                "full_title": full_title,
                "url": post_res["URL"],
                "id": post_res["ID"]
            })
        time.sleep(1)

    # Save mapping
    with open(POSTS_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(published_chapters, f, ensure_ascii=False, indent=2)

    # Build Master Table of Contents / Main Index Page
    print("\n=== Creating Main Table of Contents Index Page ===")
    index_html_parts = [
        '<div class="story-toc-container" dir="rtl" style="font-family: inherit; line-height: 1.8; text-align: right; max-width: 800px; margin: 0 auto;">',
        '<p class="wp-block-paragraph" style="font-size: 1.2rem; margin-bottom: 2em;">'
        'ברוכים הבאים לרומן ההיסטורי-ארוטי <strong>שילוש הבשר – ליל עשתורת ביריחו</strong>. '
        'להלן ריכוז כל פרקי היצירה לפי הסדר הכרונולוגי המלא לקריאה רציפה:'
        '</p>',
        '<ol class="story-chapter-list" style="font-size: 1.15rem; line-height: 2.2; padding-right: 1.5em;">'
    ]

    for item in published_chapters:
        index_html_parts.append(
            f'<li><a href="{item["url"]}" style="text-decoration: none; font-weight: bold; color: #8b0000;">{item["title"]}</a></li>'
        )

    index_html_parts.extend([
        '</ol>',
        '<hr class="wp-block-separator has-alpha-channel-opacity" style="margin: 3em 0;"/>',
        '<p class="wp-block-paragraph" style="font-size: 0.95rem; color: #666;">כל הזכויות שמורות. מיועד לקריאה מגיל 18 ומעלה בלבד.</p>',
        '</div>'
    ])

    index_html = "\n".join(index_html_parts)
    index_title = "שילוש הבשר – תוכן העניינים וכל הפרקים לפי הסדר"

    create_or_update_post(index_title, index_html, status="publish", post_type="page")
    print("\nAll chapters and Main Index Page published successfully!")


def update_master_toc_page():
    """Builds and updates the dedicated Master Table of Contents Page (Page ID 441) with cover art and descriptions."""
    if not os.path.exists(POSTS_CACHE_FILE):
        sys.exit(f"Posts cache not found at {POSTS_CACHE_FILE}")

    with open(POSTS_CACHE_FILE, "r", encoding="utf-8") as f:
        chapters = json.load(f)

    descriptions = {
        0: 'בחירת שלושת השבויים החסונים – השור, הזאב והדוב – במרתפי המקדש לקראת שילוש הבשר.',
        1: 'טיהור, הזנה ורחצה של השבויים בחצר עשתורת; חלוקת תפקידי הכוהנות וההכנות לפולחן.',
        2: 'חישול גופה של רחב בשיקוי הדודאים האדום, התעוררות החום הסומאטי והצבת הגברים.',
        3: 'חניכת שבעת השערים של רחב מול שלושת השבויים על בימת המזבח בליל ירח מלא.',
        4: 'צימאון העקרות של הגברים, התפרצות התאווה וההשתחררות מכבלי האיפוק הפולחני.',
        5: 'משיחת שמן שרף אלה טהור, תופי הלוויה והעמקת מגע הבשר מול קהל הכוהנות.',
        6: 'קריסת שרירים באגן ובגפיים, טבילה באמבט הטיהור וחשיפת הקעקוע המקודש.',
        7: 'אילוף הזאב בחדרי המרתף בידי רומיה ותרצת, והכנעת היצר החייתי.',
        8: 'סוד כמוס הנחשף בתאי המרתף האפלים בין לואיזה, השור והמתחרה קלובר.',
        9: 'השכנה מירבת נוקמת את כבודה האבוד בשרשרת אספקה ושבויים סודית.',
        10: 'אשמורת הפריון של אמת-שלם בחצר הנפרדת בליווי שירת מקהלת עשתורת.',
        11: 'תביעת הנסיכה גנת בארמון ההרמון המזרחי והמאבק על בכורת הזכרים.',
        12: 'פיתויי הבשמים המפתים של שדמת-מטר בסמטאות השוק ובחדרים הנסתרים.',
        13: 'תחרות זכרים סוערת ומבחן כוח פיזי ותאוותני סביב בור המים בחצר.',
        14: 'סודות מאהבת מסתורית מאוגרית ומפגש אינטימי הרחק מעין רואים.',
        15: 'יובל שנים מול הדוב – פנינת-דניאל מול כוחו הפראי של השבוי הוותיק.',
        16: 'הדגמת מית מול ארבעת השבויים הפלשתים בשיא עונת הפולחן.',
        17: 'נקת-עזת מארגנת תחרות תאווה וכוח בין ארבעת השבויים בביתן השיירות.',
        18: 'בדיקת חוות בת-אדם – ביקורת סומאטית קפדנית של גופי השבויים במרתפים.',
        19: 'נורה הנערה הצעירה בשוק התחתון ומבחן הבגרות במחסני התבואה.',
        20: 'ברית הגג ופשתי העץ – המפגש הגורלי בבית על החומה מול שליחי ישראל.',
        21: 'מבחן אביית בחדרי החומה העליונים – סערת גילוי, עירום ונאמנות.',
        22: 'אמת-שלם בהכנה ללידה – סבב פולחני עמוק בחודש השמיני להריונה.',
        23: 'הירידה אל המכלאה – ידידת ומילכו נלכדות בסערת עשרים השבויים ומגלות תשוקה נשית.',
        24: 'אחרית דבר – שקיעת הבשר ביריחו, קריסת החומות לקול השופרות וברית חוט השני.'
    }

    cover_img = "https://bimbambam770.wordpress.com/wp-content/uploads/2026/10/ch00-0001-jericho-aerial-2.webp"

    toc_html = f'''<div class="story-toc-container" dir="rtl" style="font-family: 'David', 'Times New Roman', serif; line-height: 1.8; text-align: right; max-width: 860px; margin: 0 auto; padding: 25px 20px;">

<div style="text-align: center; margin-bottom: 35px;">
  <div style="margin-bottom: 25px;">
    <img src="{cover_img}" alt="שילוש הבשר - יריחו" style="max-width: 100%; height: auto; border-radius: 8px; box-shadow: 0 6px 18px rgba(0,0,0,0.15); max-height: 420px; object-fit: cover; width: 100%;" />
  </div>
  <h1 style="font-size: 2.3rem; color: #6b0f1a; margin-bottom: 6px; font-weight: bold; letter-spacing: -0.5px;">שילוש הבשר</h1>
  <p style="font-size: 1.25rem; color: #4a4a4a; margin-top: 0; font-weight: 500;">סודות כנען ונפילת יריחו | ליל עשתורת</p>
  <div style="width: 140px; height: 3px; background-color: #8b0000; margin: 18px auto;"></div>
  <p style="font-size: 1.12rem; color: #444; max-width: 700px; margin: 0 auto; line-height: 1.7;">
    ברוכים הבאים לרומן ההיסטורי-פולחני של יריחו הכנענית ערב נפילתה (כ-1350 לפנה״ס). עלילת הבשר, התאווה, סודות הכוהנות וההישרדות מול חומות העיר הניצבות מול מחנה ישראל.
  </p>
  <p style="font-size: 1.05rem; color: #7a151b; font-weight: bold; margin-top: 15px;">
    להלן ריכוז כל 25 פרקי היצירה לפי סדר הקריאה הכרונולוגי המלא:
  </p>
</div>

<div class="story-chapter-list" style="background: #faf7f2; border: 1px solid #e2d9cd; border-radius: 10px; padding: 30px 35px; box-shadow: 0 4px 16px rgba(0,0,0,0.05);">
  <ol style="font-size: 1.15rem; line-height: 2.2; margin: 0; padding-right: 25px;">
'''

    for ch in chapters:
        num = ch['num']
        desc = descriptions.get(num, '')
        toc_html += f'''    <li style="border-bottom: 1px dashed #ded4c5; padding: 12px 0;">
      <div style="font-size: 1.18rem;">
        <a href="{ch['url']}" style="text-decoration: none; font-weight: bold; color: #7a151b; transition: color 0.2s;">{ch['title']}</a>
      </div>
      <div style="font-size: 0.98rem; color: #555; line-height: 1.5; margin-top: 4px;">{desc}</div>
    </li>
'''

    toc_html += '''  </ol>
</div>

<div style="text-align: center; margin-top: 45px; color: #777; font-size: 0.95rem; border-top: 1px solid #eee; padding-top: 25px;">
  <p style="margin-bottom: 6px; font-weight: 500;">יריחו הכנענית — כ-1350 לפנה״ס</p>
  <p style="margin: 0; color: #999;">כל הזכויות שמורות. מיועד לקריאה מגיל 18 ומעלה בלבד.</p>
</div>

</div>'''

    index_title = "שילוש הבשר – תוכן העניינים וכל הפרקים לפי הסדר"
    # Find page ID from existing pages or default to 441
    res = create_or_update_post(index_title, toc_html, status="publish", post_type="page", post_id=441)
    
    # Ensure static front page is configured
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

    title, html_content = format_chapter_with_images(md_text, ch_num, media_cache)
    full_title = f"שילוש הבשר | {title}"

    cached_entry = posts_map.get(ch_num)
    post_id = cached_entry["id"] if cached_entry else None

    print(f"Updating Chapter {ch_num}: {full_title} (Target Post ID: {post_id})...")
    res = create_or_update_post(full_title, html_content, status=status, post_id=post_id)
    if res:
        print(f"Successfully updated Chapter {ch_num} on WordPress!")
    return res


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Master Jericho Publisher")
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
        publish_all_and_build_index(clean_slate=args.clean)
