#!/usr/bin/env python3
"""Capture desktop and mobile screenshots of a URL using headless Chromium."""

import argparse
from pathlib import Path
from playwright.sync_api import sync_playwright

DEFAULT_URL = (
    "https://bimbambam770.wordpress.com/"
    "%d7%a9%d7%99%d7%9c%d7%95%d7%a9-%d7%94%d7%91%d7%a9%d7%a8-%d7%aa%d7%95%d7%9b%d7%9f-%d7%94%d7%a2%d7%a0%d7%99%d7%99%d7%a0%d7%99%d7%9d-%d7%95%d7%9b%d7%9c-%d7%94%d7%a4%d7%a8%d7%a7%d7%99%d7%9d-5/"
)


def capture(url: str, out_dir: Path) -> None:
    """Capture desktop and mobile screenshots of the given URL."""
    out_dir.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)

        # Desktop viewport
        desktop_ctx = browser.new_context(viewport={"width": 1280, "height": 800})
        page = desktop_ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=45000)
        desktop_path = out_dir / "wp_desktop.png"
        page.screenshot(path=str(desktop_path), full_page=False)
        print(f"Saved desktop: {desktop_path}")
        desktop_ctx.close()

        # Mobile viewport
        mobile_ctx = browser.new_context(
            viewport={"width": 390, "height": 844},
            has_touch=True,
            is_mobile=True,
        )
        m_page = mobile_ctx.new_page()
        m_page.goto(url, wait_until="networkidle", timeout=45000)
        mobile_path = out_dir / "wp_mobile.png"
        m_page.screenshot(path=str(mobile_path), full_page=False)
        print(f"Saved mobile: {mobile_path}")
        mobile_ctx.close()

        browser.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Capture desktop and mobile screenshots.")
    parser.add_argument("url", nargs="?", default=DEFAULT_URL, help="Target URL")
    parser.add_argument(
        "--out-dir",
        default="/root/.gemini/antigravity-cli/brain/89f2e0d7-0a74-4689-b2ee-2273ffe1cf30/scratch",
        help="Output directory for screenshots",
    )
    args = parser.parse_args()
    capture(args.url, Path(args.out_dir))
