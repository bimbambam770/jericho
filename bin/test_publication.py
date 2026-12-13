"""Read-only checks for artifacts produced by bin/publish.py."""
from collections import Counter
from html.parser import HTMLParser
import io
from pathlib import Path
import re
import unittest
from urllib.parse import unquote, urlsplit
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = []
        self.chapters = []
        self.links = []
        self.assets = []
        self.breaks = 0
        self.feed(path.read_text(encoding='utf-8'))

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        classes = attrs.get('class', '').split()
        if 'id' in attrs:
            self.ids.append(attrs['id'])
        if 'chapter' in classes:
            self.chapters.append(attrs.get('id'))
        if tag == 'hr' and 'scene-break' in classes:
            self.breaks += 1
        if tag == 'a' and 'href' in attrs:
            self.links.append(attrs['href'])
        for key in ('src', 'data-src'):
            if attrs.get(key):
                self.assets.append(attrs[key])


class PublicationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pages = {p.name: Page(p) for p in [ROOT / 'index.html', *ROOT.glob('page*.html')]}
        cls.sources = sorted((ROOT / 'story').glob('[0-9][0-9]-*.md'))
        cls.break_count = sum(sum(line.strip() == '---' for line in p.read_text().splitlines()) for p in cls.sources)

    def test_chapters_once_and_ids_unique(self):
        actual = Counter(ch for page in self.pages.values() for ch in page.chapters)
        self.assertEqual(actual, Counter(f'ch{i}' for i in range(len(self.sources))))
        for name, page in self.pages.items():
            self.assertEqual(len(page.ids), len(set(page.ids)), name)

    def test_navigation_and_local_assets(self):
        for name, page in self.pages.items():
            for href in page.links:
                url = urlsplit(href)
                if url.scheme or url.netloc:
                    continue
                target = unquote(url.path) or name
                self.assertTrue((ROOT / target).exists(), (name, href))
                if url.fragment and target in self.pages:
                    self.assertIn(unquote(url.fragment), self.pages[target].ids, (name, href))
            for asset in page.assets:
                url = urlsplit(asset)
                if not url.scheme and not url.netloc:
                    self.assertTrue((ROOT / unquote(url.path)).is_file(), (name, asset))

    def test_scene_breaks_and_sticky_header(self):
        self.assertGreater(self.break_count, 0)
        self.assertEqual(sum(p.breaks for p in self.pages.values()), self.break_count)
        css = (ROOT / 'style.css').read_text()
        block = re.search(r'\.carousel-sticky-header\s*\{([^}]+)', css).group(1)
        self.assertRegex(block, r'position:\s*sticky')
        self.assertRegex(block, r'top:\s*0')

    def test_wordpress_layout_avoids_viewport_widths(self):
        for name in ('publish_to_wordpress.py', 'build_wp_toc_html.py'):
            source = (ROOT / 'bin' / name).read_text(encoding='utf-8')
            self.assertNotIn('100vw', source, name)
            self.assertIn('alignfull', source, name)
            self.assertIn('var(--wp--style--root--padding-left', source, name)

    def test_docx_chapters_and_scene_breaks(self):
        docx_path = ROOT / 'rahav_ritual_story.docx'
        raw_stream = io.BytesIO(docx_path.read_bytes())
        try:
            import msoffcrypto
            office_file = msoffcrypto.OfficeFile(raw_stream)
            if office_file.is_encrypted():
                decrypted_stream = io.BytesIO()
                office_file.load_key(password="siv8r936saBBBB")
                office_file.decrypt(decrypted_stream)
                raw_stream = decrypted_stream
        except ImportError:
            pass

        with ZipFile(raw_stream) as archive:
            self.assertIsNone(archive.testzip())
            document = ET.fromstring(archive.read('word/document.xml'))
        ns = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
        headings = document.findall('.//w:pStyle[@w:val="Heading1"]', ns)
        self.assertEqual(len(headings), len(self.sources))
        self.assertEqual(len(document.findall('.//w:pBdr/w:bottom', ns)), self.break_count)


if __name__ == '__main__':
    unittest.main()
