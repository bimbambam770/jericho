#!/usr/bin/env python3
"""One publisher: HTML pages and DOCX from numbered story chapter files."""

def build_html():

    import os
    import glob
    import re
    import json
    import base64

    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
    SEED_DIR = os.path.join(PROJECT_DIR, "seed")
    STORY_DIR = os.path.join(PROJECT_DIR, "story")
    IMAGE_DIR = os.path.join(PROJECT_DIR, "images")
    STORY_PATH = os.path.join(SEED_DIR, "OLD", "99-story-rahav-ritual.md")
    INDEX_OUT = os.path.join(PROJECT_DIR, "index.html")
    MANIFEST_OUT = os.path.join(IMAGE_DIR, "manifest.json")

    # Max bytes per HTML page (leave headroom under QuickEdit browser limit)
    MAX_PAGE_BYTES = 85_000

    os.makedirs(IMAGE_DIR, exist_ok=True)

    # --- Images ---
    valid_exts = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.svg'}
    adult_keywords = [
        "adult-audience",
        "mature-themes",
        "18-plus",
        "adult-fiction",
        "reader-discretion",
    ]
    adult_keywords_attr = ",".join(adult_keywords)
    found_images = []
    if os.path.exists(IMAGE_DIR):
        # Publish only images stored directly in images/, ignoring subfolders.
        for file in os.listdir(IMAGE_DIR):
            path = os.path.join(IMAGE_DIR, file)
            ext = os.path.splitext(file)[1].lower()
            if os.path.isfile(path) and ext in valid_exts:
                found_images.append(path)

    def img_sort_key(p):
        rel_name = os.path.relpath(p, IMAGE_DIR).replace(os.sep, '/')
        base = os.path.basename(p)
        m = re.match(r'^(?:ch)?(\d{2})', base, re.IGNORECASE)
        if m:
            ch_num = int(m.group(1))
            nums = re.findall(r'\d+', base)
            sec_num = int(nums[1]) if len(nums) > 1 else 0
            return (0, ch_num, sec_num, rel_name.lower())
        return (1, 0, 0, rel_name.lower())

    discovered_images = sorted(list(set(found_images)), key=img_sort_key)

    def get_img_path(relative_name):
        return "images/" + relative_name.replace(os.sep, "/").lstrip("/")

    image_paths = {}
    image_basenames = {}
    for path in discovered_images:
        relative_name = os.path.relpath(path, IMAGE_DIR).replace(os.sep, "/")
        image_paths[relative_name] = relative_name
        image_basenames.setdefault(os.path.basename(relative_name), relative_name)

    def resolve_image_reference(reference):
        """Resolve a Markdown image reference against top-level images only."""
        cleaned = reference.split("#", 1)[0].split("?", 1)[0].replace("\\", "/")
        candidates = [
            cleaned,
            cleaned.removeprefix("images/"),
            os.path.basename(cleaned),
        ]
        for candidate in candidates:
            candidate = candidate.lstrip("./")
            if candidate in image_paths:
                return image_paths[candidate]
            if candidate in image_basenames:
                return image_basenames[candidate]
        # Preserve the reference when the asset is not in the current tree;
        # this keeps the generated HTML useful while making missing assets
        # visible instead of silently changing their name.
        return cleaned.removeprefix("images/")

    images_data = []
    manifest_list = []
    for path in discovered_images:
        fname = os.path.relpath(path, IMAGE_DIR).replace(os.sep, '/')
        display_name = os.path.basename(fname)
        clean_name = re.sub(r'^(?:ch\d{2}[-_])?(?:\d+[-_]?)?', '', display_name).replace('_', ' ').replace('-', ' ')
        clean_name = os.path.splitext(clean_name)[0]
        label = f"סצנה - {clean_name}"
        images_data.append((fname, label, adult_keywords_attr))
        manifest_list.append({
            "file": fname,
            "title": label,
            "keywords": adult_keywords,
            "contentRating": "adult",
        })

    with open(MANIFEST_OUT, "w", encoding="utf-8") as mf:
        json.dump(manifest_list, mf, ensure_ascii=False, indent=2)
    print(f"Generated manifest for {len(manifest_list)} images: {MANIFEST_OUT}")

    # --- Load chapters ---
    chapter_files = sorted(glob.glob(os.path.join(STORY_DIR, "*.md")))
    main_title = "סודות כנען ונפילת יריחו"
    chapters = []

    # --- Track and report changed chapter files by file size ---
    cache_file = os.path.join(PROJECT_DIR, ".chapter_cache.json")
    old_cache = {}
    if os.path.exists(cache_file):
        try:
            with open(cache_file, "r", encoding="utf-8") as f:
                old_cache = json.load(f)
        except Exception:
            old_cache = {}

    current_cache = {}
    changed_chapters = []
    unchanged_chapters = []
    new_chapters = []

    if chapter_files:
        for cf in chapter_files:
            bname = os.path.basename(cf)
            size = os.path.getsize(cf)
            current_cache[bname] = size
            if bname not in old_cache:
                new_chapters.append((bname, size))
            elif old_cache[bname] != size:
                diff = size - old_cache[bname]
                changed_chapters.append((bname, old_cache[bname], size, diff))
            else:
                unchanged_chapters.append(bname)

        print(f"Reading {len(chapter_files)} chapter files from {STORY_DIR}:")
        if old_cache:
            if changed_chapters or new_chapters:
                print("Changes detected since last publish:")
                for bname, old_sz, new_sz, diff in changed_chapters:
                    sign = "+" if diff > 0 else ""
                    print(f"  * [CHANGED] {bname}: {old_sz} B -> {new_sz} B ({sign}{diff} B)")
                for bname, sz in new_chapters:
                    print(f"  * [NEW] {bname}: {sz} B")
            else:
                print("  (No chapter file size changes detected since last publish)")
        else:
            print("  (Initial publish baseline established)")

        for cf in chapter_files:
            bname = os.path.basename(cf)
            status_tag = ""
            if any(c[0] == bname for c in changed_chapters):
                status_tag = " [MODIFIED]"
            elif any(n[0] == bname for n in new_chapters):
                status_tag = " [NEW]"
            print(f"  - {bname} ({os.path.getsize(cf)} bytes){status_tag}")
            with open(cf, "r", encoding="utf-8") as f:
                content = f.read()

            in_inspection = False
            current_title = ""
            current_elements = []
            for line in content.splitlines():
                s = line.strip()
                if not s:
                    continue
                if "<inspection>" in s:
                    in_inspection = True
                    continue
                if "</inspection>" in s:
                    in_inspection = False
                    continue
                if in_inspection:
                    continue
                if s.startswith("# ") and not s.startswith("## "):
                    main_title = s[2:].strip()
                elif s.startswith("## "):
                    if current_title or current_elements:
                        if current_title:
                            chapters.append((current_title, current_elements))
                    current_title = s[3:].strip()
                    current_elements = []
                elif s == "---":
                    current_elements.append(s)
                else:
                    current_elements.append(s)
            if current_title:
                chapters.append((current_title, current_elements))

        try:
            with open(cache_file, "w", encoding="utf-8") as f:
                json.dump(current_cache, f, indent=2)
        except Exception:
            pass

    else:
        print(f"No separate chapter files found. Falling back to archived story at {STORY_PATH}")
        with open(STORY_PATH, "r", encoding="utf-8") as f:
            raw_md = f.read()
        lines = raw_md.split("\n")
        current_title = ""
        current_elements = []
        for line in lines:
            s = line.strip()
            if not s:
                continue
            if s.startswith("# ") and not main_title:
                main_title = s[2:].strip()
            elif s.startswith("## "):
                if current_title or current_elements:
                    chapters.append((current_title, current_elements))
                current_title = s[3:].strip()
                current_elements = []
            elif s == "---":
                current_elements.append(s)
            else:
                current_elements.append(s)
        if current_title or current_elements:
            chapters.append((current_title, current_elements))

    # --- Render chapter HTML block ---
    def render_chapter(ch_idx, ch_title, elements):
        from datetime import datetime
        md_files = sorted(glob.glob(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "story", "*.md")))
        last_updated = ""
        if ch_idx < len(md_files):
            last_updated = datetime.fromtimestamp(os.path.getmtime(md_files[ch_idx])).strftime("%d.%m.%Y %H:%M")
        out = f'\n  <div class="chapter" id="ch{ch_idx}">\n'
        out += f'    <h2 class="chapter-title">{ch_title}</h2>\n'
        if last_updated:
            out += f'    <p class="chapter-updated" dir="rtl" style="text-align: center; font-size: 0.85rem; color: #B6A0A8; margin: -0.5rem 0 1.5rem;">עדכון אחרון: {last_updated}</p>\n'
        for el in elements:
            if el == "---":
                out += '    <hr class="scene-break" aria-label="Scene break">\n'
                continue
            img_match = re.match(r'^!\[(.*?)\]\((.*?)\)$', el)
            if img_match:
                alt_text = img_match.group(1) or "סצנה"
                img_src = resolve_image_reference(img_match.group(2))
                out += f'    <div class="story-image-card"><img src="{get_img_path(img_src)}" alt="{alt_text}" loading="lazy"><div>{alt_text}</div></div>\n'
            elif el.startswith("### "):
                sub = el[4:].strip()
                out += f'    <h3 class="sub-title">{sub}</h3>\n'
            elif el.startswith("*") and el.endswith("*") and el.count("*") == 2:
                sound = el.strip("* ")
                out += f'    <p class="sound-effect">{sound}</p>\n'
            else:
                formatted = re.sub(r'«([^»]+)»', r"<span class='thought'>«\1»</span>", el)
                formatted = re.sub(r'\*([^*]+)\*', r"<span class='sound'>\1</span>", formatted)
                formatted = re.sub(r'["\u201c\u201d]([^"\u201c\u201d\n]+)["\u201c\u201d]', "<span class='speech'>\u201c\\1\u201d</span>", formatted)
                formatted = re.sub(
                    r'!\[(.*?)\]\((.*?)\)',
                    lambda m: f'<img src="{get_img_path(resolve_image_reference(m.group(2)))}" alt="{m.group(1)}" class="inline-img" loading="lazy">',
                    formatted
                )
                out += f'    <p>{formatted}</p>\n'
        out += '  </div>\n'
        return out

    # --- Shared chapter list; script.js renders the drawer from it on every page ---
    def build_chapters_js(all_chapters, chapter_page_map):
        entries = [
            {"id": f"ch{ch_idx}", "title": ch_title, "page": chapter_page_map[ch_idx]}
            for ch_idx, (ch_title, _) in enumerate(all_chapters)
        ]
        return "window.BIOBEE_CHAPTERS = " + json.dumps(entries, ensure_ascii=False, indent=2) + ";\n"

    # --- Page nav bar ---
    def build_page_nav(page_files, current_page_idx, next_chapter_title=""):
        return ""

    # --- HTML page template ---
    def build_page(title, carousel_html, story_html, page_nav_html, total_images, is_last_page=False):
        end_badge_html = '<div class="story-end-badge">✦ תם ונשלם ✦</div>' if is_last_page else ''
        title_b64 = base64.b64encode(title.encode('utf-8')).decode('ascii')
        desc_text = "סודות כנען ונפילת יריחו - הסיפור המלא, בעמודים ובתמונות"
        desc_b64 = base64.b64encode(desc_text.encode('utf-8')).decode('ascii')
        return f"""<!DOCTYPE html>
    <html lang="he" dir="rtl">
    <head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=3.0, user-scalable=yes">
    <title data-b64="{title_b64}"></title>
    <meta name="description" data-b64="{desc_b64}" content="">
    <script>
    (function() {{
      function _d(b) {{
        try {{
          return new TextDecoder().decode(Uint8Array.from(atob(b), function(c) {{ return c.charCodeAt(0); }}));
        }} catch (e) {{
          return decodeURIComponent(escape(atob(b)));
        }}
      }}
      try {{
        var t = document.querySelector('title[data-b64]');
        if (t) document.title = _d(t.getAttribute('data-b64'));
        var m = document.querySelector('meta[name="description"][data-b64]');
        if (m) m.setAttribute('content', _d(m.getAttribute('data-b64')));
      }} catch (e) {{}}
    }})();
    </script>
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Sans+Hebrew:wght@400;700&display=swap">
    <link rel="stylesheet" href="style.css">
    </head>
    <body>

    <!-- Floating Control Bar -->
    <div class="top-controls-bar">
      <button class="material-fab" data-action="toggle-drawer" title="תוכן עניינים — פרקים" aria-label="תפריט">
        <svg viewBox="0 0 24 24"><path d="M3 18h18v-2H3v2zm0-5h18v-2H3v2zm0-7v2h18V6H3z"/></svg>
      </button>
      <button class="material-fab" id="toggleImagesBtn" data-action="toggle-images" title="הסתר/הצג תמונות" aria-label="תמונות">
        <svg viewBox="0 0 24 24"><path d="M22 16V4c0-1.1-.9-2-2-2H8c-1.1 0-2 .9-2 2v12c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2zm-11-4 2.03 2.71L16 11l4 5H8l3-4zM2 6v14c0 1.1.9 2 2 2h14v-2H4V6H2z"/></svg>
      </button>
    </div>

    <!-- Slide-Out Chapter Drawer -->
    <div class="drawer-overlay" id="drawerOverlay" data-action="close-drawer"></div>
    <div class="side-drawer" id="sideDrawer">
      <div class="drawer-header">
        <div class="drawer-title">
          <svg viewBox="0 0 24 24"><path d="M18 2H6c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h12c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zM6 4h5v8l-2.5-1.5L6 12V4z"/></svg>
          תוכן עניינים
        </div>
        <button class="drawer-close-btn" data-action="close-drawer" aria-label="סגור">
          <svg viewBox="0 0 24 24"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>
        </button>
      </div>
      <div class="drawer-body">
  </div>
    </div>

    <!-- Image Carousel -->
    <div class="carousel-sticky-header" id="carouselHeader">
      <div class="carousel-viewport" id="carouselViewport">
        <div class="carousel-track" id="carouselTrack">
    {carousel_html}    </div>
      </div>
      <div class="carousel-bottom-bar">
        <span class="carousel-counter" id="carouselCounter">01 / {total_images:02d}</span>
        <div class="carousel-nav-track" id="carouselDots"></div>
      </div>
    </div>

    <!-- Story Content -->
    <div class="scroll-content">
      <div id="resumeBar" class="resume-bar" style="display:none;"></div>
      <div class="story-badge">מקדש עשתורת — יריחו הקדומה</div>
      <h1 class="main-title">{title}</h1>
    {story_html}
    {end_badge_html}
    {page_nav_html}
    </div>

    <script src="chapters.js"></script>
    <script src="script.js"></script>
    <script src="bin/scroll-reader.js"></script>
    </body>
    </html>
    """

    # --- Build chapter -> page map ---
    rendered_chapters = []
    for ch_idx, (ch_title, elements) in enumerate(chapters):
        rendered_chapters.append((ch_idx, ch_title, render_chapter(ch_idx, ch_title, elements)))

    # Clean up any existing page*.html files
    for old_page in glob.glob(os.path.join(PROJECT_DIR, "page*.html")):
        try:
            os.remove(old_page)
        except OSError:
            pass

    # Group chapters: Chapter 0 (Introduction) on index.html, then pairs of 2: 1+2, 3+4, 5+6, 7+8, 9+10
    pages = []      # list of lists of (ch_idx, ch_title, html)
    current_page = []

    for ch_idx, ch_title, ch_html in rendered_chapters:
        if ch_idx == 0:
            pages.append([(ch_idx, ch_title, ch_html)])
        else:
            current_page.append((ch_idx, ch_title, ch_html))
            if len(current_page) == 2:
                pages.append(current_page)
                current_page = []

    if current_page:
        pages.append(current_page)

    # Build page filenames
    page_files = []
    for i in range(len(pages)):
        page_files.append("index.html" if i == 0 else f"page{i + 1}.html")

    chapter_page_map = {}
    for page_idx, page_chapters in enumerate(pages):
        for ch_idx, ch_title, _ in page_chapters:
            chapter_page_map[ch_idx] = page_files[page_idx]

    # Write the shared chapter list used by every page's drawer
    with open(os.path.join(PROJECT_DIR, "chapters.js"), "w", encoding="utf-8") as f:
        f.write(build_chapters_js(chapters, chapter_page_map))
    print("Written chapters.js")

    # Map chXX filenames to chapter indices; retain legacy numeric support.
    chapter_images_map = {}
    for item in images_data:
        fname = item[0]
        base = os.path.basename(fname)
        m = re.match(r'^(?:ch)?(\d{2})', base)
        if m:
            ch_num = int(m.group(1))
        else:
            ch_num = 0
        chapter_images_map.setdefault(ch_num, []).append(item)

    # Write each page
    for page_idx, page_chapters in enumerate(pages):
        story_html = ""
        page_ch_indices = [c[0] for c in page_chapters]
        for ch_idx, ch_title, ch_html in page_chapters:
            story_html += ch_html

        # Collect images belonging to this page's chapters
        page_images = []
        for ch_idx in page_ch_indices:
            for item in chapter_images_map.get(ch_idx, []):
                page_images.append((ch_idx, item))

        # Fallback if no images found for page
        if not page_images:
            page_images = [(page_ch_indices[0], item) for item in images_data[:3]]

        page_carousel_html = ""
        for s_idx, (ch_idx, (fname, label, keywords)) in enumerate(page_images, 1):
            alt = f"תמונה {s_idx} מתוך {len(page_images)}: {chapters[ch_idx][0]}".replace('"', "&quot;")
            page_carousel_html += f'      <div class="carousel-slide" id="slide-{s_idx}" data-idx="{s_idx - 1}" data-ch="ch{ch_idx}">\n'
            page_carousel_html += f'        <img data-src="{get_img_path(fname)}" alt="{alt}" id="img-{s_idx}" decoding="async" data-content-rating="adult" data-keywords="{keywords}">\n'
            page_carousel_html += f'      </div>\n'

        next_ch_title = pages[page_idx + 1][0][1] if page_idx < len(pages) - 1 else ""
        page_nav_html = build_page_nav(page_files, page_idx, next_ch_title)
        is_last_page = (page_idx == len(pages) - 1)
        page_content = build_page(
            title=main_title,
            carousel_html=page_carousel_html,
            story_html=story_html,
            page_nav_html=page_nav_html,
            total_images=len(page_images),
            is_last_page=is_last_page,
        )

        out_path = os.path.join(PROJECT_DIR, page_files[page_idx])
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(page_content)
        size_kb = len(page_content.encode('utf-8')) // 1024
        ch_nums = [str(c[0]) for c in page_chapters]
        print(f"  {page_files[page_idx]}: {size_kb}K — chapters {', '.join(ch_nums)} ({len(page_images)} images)")

    print(f"\nGenerated {len(pages)} page(s). Entry: index.html")

    # --- Write style.css ---
    with open(os.path.join(BASE_DIR, "site", "style.css"), "r", encoding="utf-8", newline="") as f:
        css_content = f.read()

    with open(os.path.join(PROJECT_DIR, "style.css"), "w", encoding="utf-8") as f:
        f.write(css_content)
    print(f"Written style.css")

    # --- Write script.js ---
    with open(os.path.join(BASE_DIR, "site", "script.js"), "r", encoding="utf-8", newline="") as f:
        js_content = f.read()

    with open(os.path.join(PROJECT_DIR, "script.js"), "w", encoding="utf-8") as f:
        f.write(js_content)
    print(f"Written script.js")
    print("Build completed successfully!")

"""
Generate a clean, high-standard .docx file formatted for online literary journals.
Features:
- Pure Python (zero external dependencies, uses zipfile & standard XML)
- Correct Hebrew OpenType nikud order: Consonant -> Shin/Sin dot -> Dagesh -> Vowel
- David, the Hebrew serif Word actually carries, in the role Frank-Ruehl holds in print
- Dedicated Verse & Liturgical styles (no justification distortion on vocalized text)
- Preservation of poem stanzas (soft line breaks between verse lines)
- Right-to-Left (RTL / Bidi / cs) support throughout
- Every chapter starts on a fresh page (Page Break)
- 100% text-only (zero images)
"""

import os
import glob
import re
import zipfile
import xml.sax.saxutils as saxutils

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.abspath(os.path.join(BASE_DIR, ".."))
SEED_DIR = os.path.join(PROJECT_DIR, "seed")
STORY_DIR = os.path.join(PROJECT_DIR, "story")
OUTPUT_DOCX = os.path.join(PROJECT_DIR, "rahav_ritual_story.docx")

def fix_hebrew_nikud_order(text):
    """
    Reorders Hebrew diacritical marks according to OpenType Hebrew layout specifications:
    1. Base Consonant (U+05D0 - U+05EA)
    2. Shin/Sin dot (U+05C1, U+05C2)
    3. Dagesh / Mapiq (U+05BC)
    4. Rafe (U+05BF)
    5. Vowel points (U+05B0 - U+05BB, U+05C7)
    6. Cantillation / Accents (U+0591 - U+05AF)
    """
    def reorder_cluster(match):
        base = match.group(1)
        marks = match.group(2)
        shin_sin = ''
        dagesh = ''
        rafe = ''
        vowels = []
        accents = []
        for m in marks:
            if m in ('\u05C1', '\u05C2'):
                shin_sin += m
            elif m == '\u05BC':
                dagesh += m
            elif m == '\u05BF':
                rafe += m
            elif '\u05B0' <= m <= '\u05BB' or m == '\u05C7':
                vowels.append(m)
            elif '\u0591' <= m <= '\u05AF':
                accents.append(m)
            else:
                vowels.append(m)
        return base + shin_sin + dagesh + rafe + ''.join(vowels) + ''.join(accents)

    pattern = re.compile(r'([\u05D0-\u05EA])([\u0591-\u05C7]+)')
    return pattern.sub(reorder_cluster, text)

def escape_xml(text):
    return saxutils.escape(text, entities={'"': '&quot;', "'": '&apos;'})

def has_nikud(text):
    return any('\u0591' <= c <= '\u05C7' for c in text)

def build_docx(password="siv8r936saBBBB"):
    chapter_files = sorted(glob.glob(os.path.join(STORY_DIR, "*.md")))
    if not chapter_files:
        print("Error: No chapter files found!")
        return

    main_title = "סודות כנען ונפילת יריחו"
    subtitle = "נובלה היסטורית־פולחנית | יריחו הקדומה"
    author_text = "מאת bimbambam770@gmail.com"
    creation_text = "נכתב בתשוקה יצירתית בהשראת אתר הידית, בידיי ובסבבי AI"

    # Parse chapters using double-newline block separation
    chapters = []
    for cf in chapter_files:
        with open(cf, "r", encoding="utf-8") as f:
            raw_content = f.read()

        # Replace long dashes with standard hyphen
        raw_content = raw_content.replace("—", "-").replace("–", "-")

        # Normalize diacritics
        content = fix_hebrew_nikud_order(raw_content)

        content = re.sub(r'<inspection>.*?</inspection>', '', content, flags=re.DOTALL)

        # Split into blocks by blank lines
        blocks = re.split(r'\n\s*\n', content)
        
        current_ch_title = ""
        current_elements = []
        
        for block in blocks:
            b = block.strip()
            if not b:
                continue
            if b == "---":
                current_elements.append(("scene_break", ""))
                continue
            
            # Check for header
            if b.startswith("# ") and not b.startswith("## "):
                main_title = b[2:].strip()
            elif b.startswith("## "):
                # If there was a previous chapter in this file
                if current_ch_title or current_elements:
                    if current_ch_title:
                        chapters.append((current_ch_title, current_elements))
                current_ch_title = b[3:].strip()
                current_elements = []
            elif b.startswith("### "):
                current_elements.append(("h2", b[4:].strip()))
            else:
                # Regular paragraph or multi-line poem block
                # Check if multi-line verse
                lines = [l.strip() for l in b.splitlines() if l.strip()]
                is_poem = ('קוֹל בַּעַל' in b) or ('הָבוּ לָאֵלָה' in b)
                is_liturgy = has_nikud(b)
                
                if is_poem:
                    current_elements.append(("verse_block", lines))
                elif is_liturgy:
                    current_elements.append(("liturgy_p", " ".join(lines)))
                else:
                    current_elements.append(("p", " ".join(lines)))
                    
        if current_ch_title:
            chapters.append((current_ch_title, current_elements))

    print(f"Loaded {len(chapters)} chapters:")
    for ch_title, els in chapters:
        print(f"  - {ch_title} ({len(els)} elements)")

    # Open Packaging Conventions XML files
    content_types_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
  <Override PartName="/word/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.styles+xml"/>
  <Override PartName="/word/settings.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.settings+xml"/>
  <Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/>
  <Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>
</Types>"""

    rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
  <Relationship Id="rId2" Type="http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties" Target="docProps/core.xml"/>
</Relationships>"""

    document_rels_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rIdStyles" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>
  <Relationship Id="rIdSettings" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/settings" Target="settings.xml"/>
  <Relationship Id="rIdFooter1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/footer" Target="footer1.xml"/>
</Relationships>"""

    settings_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:settings xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:themeFontLang w:val="he-IL" w:eastAsia="he-IL" w:bidi="he-IL"/>
  <w:view w:val="print"/>
  <w:evenAndOddHeaders/>
  <w:compat>
    <w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/>
  </w:compat>
</w:settings>"""

    # Styles XML with David as primary font for complete OpenType GPOS Hebrew nikud positioning
    styles_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:styles xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:docDefaults>
    <w:rPrDefault>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:rtl w:val="1"/>
        <w:cs/>
        <w:lang w:val="he-IL" w:bidi="he-IL"/>
      </w:rPr>
    </w:rPrDefault>
    <w:pPrDefault>
      <w:pPr>
        <w:bidi w:val="1"/>
        <w:jc w:val="left"/>
        <w:spacing w:line="336" w:lineRule="auto" w:after="0"/>
      </w:pPr>
    </w:pPrDefault>
  </w:docDefaults>

  <w:style w:type="paragraph" w:default="1" w:styleId="Normal">
    <w:name w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:line="336" w:lineRule="auto" w:after="0"/>
      <w:ind w:firstLine="425"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="LiturgyParagraph">
    <w:name w:val="Liturgy Paragraph"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:line="336" w:lineRule="auto" w:after="0"/>
      <w:ind w:firstLine="425"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Title">
    <w:name w:val="Title"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:before="720" w:after="360" w:line="480" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:b/>
      <w:bCs/>
      <w:sz w:val="36"/>
      <w:szCs w:val="36"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Subtitle">
    <w:name w:val="Subtitle"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:before="0" w:after="720" w:line="360" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:i/>
      <w:iCs/>
      <w:sz w:val="28"/>
      <w:szCs w:val="28"/>
      <w:color w:val="555555"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading1">
    <w:name w:val="heading 1"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:keepNext/>
      <w:spacing w:before="480" w:after="360" w:line="360" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:b/>
      <w:bCs/>
      <w:sz w:val="36"/>
      <w:szCs w:val="36"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Heading2">
    <w:name w:val="heading 2"/>
    <w:basedOn w:val="Normal"/>
    <w:next w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:keepNext/>
      <w:spacing w:before="360" w:after="180" w:line="360" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:b/>
      <w:bCs/>
      <w:sz w:val="28"/>
      <w:szCs w:val="28"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>

  <w:style w:type="paragraph" w:styleId="Verse">
    <w:name w:val="Verse"/>
    <w:basedOn w:val="Normal"/>
    <w:qFormat/>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:line="320" w:lineRule="auto" w:before="160" w:after="200"/>
      <w:ind w:firstLine="0" w:left="720" w:right="720"/>
    </w:pPr>
    <w:rPr>
      <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
      <w:sz w:val="22"/>
      <w:szCs w:val="22"/>
      <w:rtl w:val="1"/>
      <w:cs/>
    </w:rPr>
  </w:style>
</w:styles>"""

    footer_xml = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:ftr xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:p>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:after="0" w:line="240" w:lineRule="auto"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:sz w:val="20"/>
        <w:szCs w:val="20"/>
        <w:color w:val="777777"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:fldSimple w:instr="PAGE"/>
    </w:r>
  </w:p>
</w:ftr>"""

    core_properties_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
                   xmlns:dc="http://purl.org/dc/elements/1.1/"
                   xmlns:dcterms="http://purl.org/dc/terms/"
                   xmlns:dcmitype="http://purl.org/dc/dcmitype/"
                   xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">
  <dc:title>{escape_xml(main_title)}</dc:title>
  <dc:creator>bimbambam770@gmail.com</dc:creator>
  <cp:lastModifiedBy>bimbambam770@gmail.com</cp:lastModifiedBy>
  <dc:description>{escape_xml(author_text)} | {escape_xml(creation_text)}</dc:description>
  <dcterms:created xsi:type="dcterms:W3CDTF">2026-09-20T09:12:00Z</dcterms:created>
  <dcterms:modified xsi:type="dcterms:W3CDTF">2026-09-20T09:12:00Z</dcterms:modified>
</cp:coreProperties>"""

    # Build document.xml body
    body_xml_parts = []

    # Title Block on First Page
    body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Title"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:b/>
        <w:bCs/>
        <w:sz w:val="36"/>
        <w:szCs w:val="36"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(main_title)}</w:t>
    </w:r>
  </w:p>""")

    body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Subtitle"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:i/>
        <w:iCs/>
        <w:sz w:val="28"/>
        <w:szCs w:val="28"/>
        <w:color w:val="555555"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(subtitle)}</w:t>
    </w:r>
  </w:p>""")

    body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:before="600" w:after="160" w:line="360" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:b/>
        <w:bCs/>
        <w:sz w:val="26"/>
        <w:szCs w:val="26"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(author_text)}</w:t>
    </w:r>
  </w:p>""")

    body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:spacing w:before="0" w:after="720" w:line="360" w:lineRule="auto"/>
      <w:ind w:firstLine="0"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:i/>
        <w:iCs/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:color w:val="555555"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(creation_text)}</w:t>
    </w:r>
  </w:p>""")

    # Iterate through chapters - Every chapter starts on a new page
    for ch_idx, (ch_title, elements) in enumerate(chapters):
        # Insert page break before chapter title (always, so every chapter is on a clean page)
        body_xml_parts.append("""  <w:p>
    <w:pPr>
      <w:spacing w:after="0" w:before="0" w:line="240" w:lineRule="auto"/>
    </w:pPr>
    <w:r>
      <w:br w:type="page"/>
    </w:r>
  </w:p>""")

        # Chapter Title Heading 1
        body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Heading1"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:keepNext/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:b/>
        <w:bCs/>
        <w:sz w:val="36"/>
        <w:szCs w:val="36"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(ch_title)}</w:t>
    </w:r>
  </w:p>""")

        # Paragraphs & Subheaders
        for el in elements:
            el_type = el[0]
            
            if el_type == "scene_break":
                body_xml_parts.append('''  <w:p>
    <w:pPr>
      <w:bidi w:val="1"/>
      <w:spacing w:before="240" w:after="240"/>
      <w:pBdr><w:bottom w:val="single" w:sz="4" w:space="1" w:color="888888"/></w:pBdr>
      <w:ind w:left="2880" w:right="2880"/>
    </w:pPr>
  </w:p>''')
            elif el_type == "h2":
                text = el[1]
                body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Heading2"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
      <w:keepNext/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:b/>
        <w:bCs/>
        <w:sz w:val="28"/>
        <w:szCs w:val="28"/>
        <w:rtl w:val="1"/>
        <w:cs/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(text)}</w:t>
    </w:r>
  </w:p>""")

            elif el_type == "verse_block":
                # Stanza with multiple verse lines connected by soft line breaks
                lines = el[1]
                body_xml_parts.append("""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Verse"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
    </w:pPr>""")
                for l_idx, line_text in enumerate(lines):
                    if l_idx > 0:
                        body_xml_parts.append("""    <w:r><w:br/></w:r>""")
                    body_xml_parts.append(f"""    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:rtl w:val="1"/>
        <w:cs/>
        <w:lang w:val="he-IL" w:bidi="he-IL"/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(line_text)}</w:t>
    </w:r>""")
                body_xml_parts.append("""  </w:p>""")

            elif el_type == "liturgy_p":
                # Paragraph containing liturgical quotes or nikud (right-aligned to avoid justification tear)
                text = el[1]
                body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="LiturgyParagraph"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:rtl w:val="1"/>
        <w:cs/>
        <w:lang w:val="he-IL" w:bidi="he-IL"/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(text)}</w:t>
    </w:r>
  </w:p>""")

            else:
                # Normal narrative paragraph
                text = el[1]
                body_xml_parts.append(f"""  <w:p>
    <w:pPr>
      <w:pStyle w:val="Normal"/>
      <w:bidi w:val="1"/>
      <w:jc w:val="left"/>
    </w:pPr>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="David" w:hAnsi="David" w:cs="David"/>
        <w:sz w:val="22"/>
        <w:szCs w:val="22"/>
        <w:rtl w:val="1"/>
        <w:cs/>
        <w:lang w:val="he-IL" w:bidi="he-IL"/>
      </w:rPr>
      <w:t xml:space="preserve">{escape_xml(text)}</w:t>
    </w:r>
  </w:p>""")

    # Final section properties (A4, 2.5cm margins, RTL, footer reference)
    sect_pr = """  <w:sectPr>
    <w:footerReference w:type="default" r:id="rIdFooter1"/>
    <w:pgSz w:w="11906" w:h="16838" w:code="9"/>
    <w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" w:header="720" w:footer="720" w:gutter="0"/>
    <w:bidi w:val="1"/>
    <w:docGrid w:linePitch="360"/>
  </w:sectPr>"""
    body_xml_parts.append(sect_pr)

    document_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"
            xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">
  <w:body>
{chr(10).join(body_xml_parts)}
  </w:body>
</w:document>"""

    # Package into .docx zip archive
    if password:
        import io
        try:
            import msoffcrypto
        except ImportError:
            msoffcrypto = None

        raw_buffer = io.BytesIO()
        with zipfile.ZipFile(raw_buffer, "w", compression=zipfile.ZIP_DEFLATED) as docx_zip:
            docx_zip.writestr("[Content_Types].xml", content_types_xml)
            docx_zip.writestr("_rels/.rels", rels_xml)
            docx_zip.writestr("word/_rels/document.xml.rels", document_rels_xml)
            docx_zip.writestr("word/settings.xml", settings_xml)
            docx_zip.writestr("word/styles.xml", styles_xml)
            docx_zip.writestr("word/footer1.xml", footer_xml)
            docx_zip.writestr("word/document.xml", document_xml)
            docx_zip.writestr("docProps/core.xml", core_properties_xml)

        if msoffcrypto:
            raw_buffer.seek(0)
            office_file = msoffcrypto.OfficeFile(raw_buffer)
            with open(OUTPUT_DOCX, "wb") as f_out:
                office_file.encrypt(password, f_out)
            size_kb = os.path.getsize(OUTPUT_DOCX) / 1024
            print(f"Successfully generated password-protected DOCX ({size_kb:.1f} KB): {OUTPUT_DOCX}")
        else:
            with open(OUTPUT_DOCX, "wb") as f_out:
                f_out.write(raw_buffer.getvalue())
            size_kb = os.path.getsize(OUTPUT_DOCX) / 1024
            print(f"Successfully generated DOCX ({size_kb:.1f} KB) (msoffcrypto unavailable, unencrypted): {OUTPUT_DOCX}")
    else:
        with zipfile.ZipFile(OUTPUT_DOCX, "w", compression=zipfile.ZIP_DEFLATED) as docx_zip:
            docx_zip.writestr("[Content_Types].xml", content_types_xml)
            docx_zip.writestr("_rels/.rels", rels_xml)
            docx_zip.writestr("word/_rels/document.xml.rels", document_rels_xml)
            docx_zip.writestr("word/settings.xml", settings_xml)
            docx_zip.writestr("word/styles.xml", styles_xml)
            docx_zip.writestr("word/footer1.xml", footer_xml)
            docx_zip.writestr("word/document.xml", document_xml)
            docx_zip.writestr("docProps/core.xml", core_properties_xml)

        size_kb = os.path.getsize(OUTPUT_DOCX) / 1024
        print(f"Successfully generated DOCX ({size_kb:.1f} KB): {OUTPUT_DOCX}")


def main():
    build_html()
    build_docx()


if __name__ == "__main__":
    main()
