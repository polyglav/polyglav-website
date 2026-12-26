from __future__ import annotations

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_URL = "https://polyglav.com/hub/demo/"
PAGES = {
    "index.html": "https://polyglav.com/",
    "polyglav/index.html": "https://polyglav.com/polyglav/",
    "hub/index.html": "https://polyglav.com/hub/",
    "docs/index.html": "https://polyglav.com/docs/",
}
ALL_HTML = [*PAGES, "404.html"]
ANCHOR_RE = re.compile(r"<a\b[^>]*>", re.I)
ATTR_RE = re.compile(r'(\w[\w-]*)="([^"]*)"')
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
LINK_RE = re.compile(r"<link\b[^>]*>", re.I)
SCRIPT_RE = re.compile(r"<script\b[^>]*>", re.I)


def attrs(tag: str) -> dict[str, str]:
    return {key.lower(): value for key, value in ATTR_RE.findall(tag)}


def html_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class SiteTests(unittest.TestCase):
    def test_required_pages_and_assets_exist(self) -> None:
        for path in ALL_HTML:
            self.assertTrue((ROOT / path).is_file(), path)
        for name in ("site.css", "site.js", "logo.svg", "polyglav-hub.svg"):
            self.assertTrue((ROOT / "assets" / name).is_file(), name)
        for name in ("home", "polyglav", "hub", "docs"):
            self.assertTrue((ROOT / "assets" / "og" / f"{name}.png").is_file(), name)
        for name in ("hub-home", "hub-pages", "hub-databases", "hub-polyglav"):
            self.assertTrue((ROOT / "assets" / "shots" / f"{name}.webp").is_file(), name)
        for name in ("sync-demo.sh", "capture-demo-shots.sh"):
            script = ROOT / "scripts" / name
            self.assertTrue(script.is_file(), name)
            self.assertTrue(script.stat().st_mode & 0o111, name)

    def test_demo_is_self_contained_and_matches_hub_source(self) -> None:
        path = ROOT / "hub" / "demo" / "index.html"
        html = path.read_text(encoding="utf-8")
        self.assertIn("<title>Polyglav Hub demo</title>", html)
        self.assertIn("Polyglav Hub", html)
        self.assertIn("Demo", html)
        self.assertNotRegex(html, r"<script[^>]+src=")
        self.assertNotRegex(html, r"<link[^>]+rel=[\"']stylesheet")
        self.assertNotIn("@import", html)
        self.assertNotRegex(html, r"https?://")
        source = ROOT.parent / "hub" / "demo" / "index.html"
        if source.is_file():
            self.assertEqual(path.read_bytes(), source.read_bytes())

    def test_pages_have_required_metadata_and_structure(self) -> None:
        for path in ALL_HTML:
            html = html_text(path)
            with self.subTest(path=path):
                self.assertIn('<html lang="en">', html)
                self.assertEqual(len(re.findall(r"<h1\b", html)), 1)
                self.assertRegex(html, r"<title>[^<]+</title>")
                self.assertIn('name="viewport"', html)
                self.assertIn('href="/assets/logo.svg"', html)
                self.assertIn('href="/assets/site.css"', html)
                self.assertIn('src="/assets/site.js"', html)
                self.assertNotRegex(html, r"<script[^>]+src=[\"']https?://")
                self.assertNotRegex(html, r"<link[^>]+href=[\"']https?://[^\"']+\.css")
                self.assertNotIn("@import", html)
                self.assertIn('href="/"', html)
                self.assertIn('href="/polyglav/"', html)
                self.assertIn('href="/hub/"', html)
                self.assertIn('href="/docs/"', html)

        for path, url in PAGES.items():
            html = html_text(path)
            with self.subTest(path=path):
                self.assertIn('name="description"', html)
                self.assertIn(f'<link rel="canonical" href="{url}">', html)
                self.assertIn(f'<meta property="og:url" content="{url}">', html)
                self.assertRegex(html, r'<meta property="og:image" content="https://polyglav\.com/assets/og/[a-z]+\.png">')
                self.assertIn('name="twitter:card" content="summary_large_image"', html)
                self.assertIn(DEMO_URL, html)

    def test_images_have_alt_and_dimensions(self) -> None:
        for path in ALL_HTML:
            html = html_text(path)
            for tag in IMG_RE.findall(html):
                attrs_map = attrs(tag)
                with self.subTest(path=path, tag=tag[:80]):
                    self.assertIn("alt", attrs_map)
                    self.assertIn("width", attrs_map)
                    self.assertIn("height", attrs_map)

    def test_demo_links_are_external_and_open_in_new_tab(self) -> None:
        for path in ALL_HTML:
            html = html_text(path)
            for tag in ANCHOR_RE.findall(html):
                attrs_map = attrs(tag)
                href = attrs_map.get("href", "")
                with self.subTest(path=path, href=href):
                    if href == DEMO_URL:
                        self.assertEqual(attrs_map.get("target"), "_blank")
                        self.assertIn("noopener", attrs_map.get("rel", ""))
                    if href.startswith(("http://", "https://")):
                        self.assertEqual(attrs_map.get("target"), "_blank")
                        self.assertIn("noopener", attrs_map.get("rel", ""))
            self.assertNotIn("hub.polyglav.com", html)
            self.assertNotIn('href="../demo', html)
            self.assertNotIn('href="demo/index.html"', html)

        hub_html = html_text("hub/index.html")
        demo_links = re.findall(rf'<a[^>]+href="{re.escape(DEMO_URL)}"[^>]*>', hub_html)
        self.assertGreaterEqual(len(demo_links), 4)

    def test_internal_links_and_assets_resolve(self) -> None:
        checked: set[str] = set()
        for path in ALL_HTML:
            html = html_text(path)
            refs = []
            for tag in ANCHOR_RE.findall(html):
                refs.append(attrs(tag).get("href", ""))
            for tag in IMG_RE.findall(html):
                refs.append(attrs(tag).get("src", ""))
            for tag in LINK_RE.findall(html):
                refs.append(attrs(tag).get("href", ""))
            for tag in SCRIPT_RE.findall(html):
                refs.append(attrs(tag).get("src", ""))
            for ref in refs:
                if not ref or not ref.startswith("/") or ref.startswith("//"):
                    continue
                clean = ref.split("#", 1)[0].split("?", 1)[0]
                target = ROOT / clean.lstrip("/")
                if clean.endswith("/"):
                    target = target / "index.html"
                with self.subTest(path=path, ref=ref):
                    self.assertTrue(target.exists(), f"{path}: {ref} -> {target}")
                checked.add(ref)
        self.assertTrue(checked)

    def test_required_copy_and_sections(self) -> None:
        home = html_text("index.html")
        for marker in (
            "One agent,<br>many heads.",
            "Polyglav Hub",
            "Open the Hub demo",
            "hub-pages.webp",
            "hub-home.webp",
            "What they share".lower(),
            "All install options",
        ):
            self.assertIn(marker.lower(), home.lower(), marker)
        self.assertGreaterEqual(home.lower().count("polyglav hub"), 4)

        polyglav = html_text("polyglav/index.html")
        for marker in (
            "One agent,<br>many heads.",
            "Zero dependencies",
            "curl -fsSL https://raw.githubusercontent.com/polyglav/polyglav/refs/heads/main/install.sh",
            "Explore Polyglav Hub",
            "data-player=\"polyglav\"",
        ):
            self.assertIn(marker, polyglav, marker)

        hub = html_text("hub/index.html")
        js = html_text("assets/site.js")
        hub_with_js = hub + "\n" + js
        for marker in (
            "Your apps.<br>Your agent.<br>Your hub.",
            "Open the live demo",
            "Pages",
            "Databases",
            "Polyglav",
            "CONTEXT ASSISTANT",
            "db upgrade",
            "packages sync",
            "polyglav-hub serve",
            "POLYGLAV_HUB_SECRET_KEY",
            "polyglav.github.io/polyglav-hub/",
            "data-install=\"hub\"",
            "data-scene=\"assistant\"",
        ):
            self.assertIn(marker, hub_with_js, marker)
        self.assertNotIn("module contracts", hub.split('id="apps"')[0])

        docs = html_text("docs/index.html")
        self.assertIn("https://polyglav.github.io/polyglav/", docs)
        self.assertIn("https://polyglav.github.io/polyglav-hub/", docs)

    def test_sitemap_and_robots(self) -> None:
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for url in PAGES.values():
            self.assertIn(f"<loc>{url}</loc>", sitemap)
        self.assertEqual(sitemap.count("<loc>"), len(PAGES))
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://polyglav.com/sitemap.xml", robots)
        self.assertIn("User-agent: *", robots)

    def test_css_and_js_have_accessible_motion_and_copy_support(self) -> None:
        css = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("skip", css)
        self.assertIn("data-install", js)
        self.assertIn("scene-btn", js)
        self.assertIn("tour-btn", js)
        self.assertNotIn("xmlhttprequest", js.lower())
        self.assertNotIn("fetch(", js)

    def test_nginx_config_covers_redirects_404_and_demo(self) -> None:
        conf = (ROOT / "deploy" / "nginx.conf").read_text(encoding="utf-8")
        self.assertIn("location = /demo", conf)
        self.assertIn("/hub/demo/", conf)
        self.assertIn("error_page 404 /404.html;", conf)
        self.assertIn("try_files $uri $uri/ =404", conf)
        self.assertIn("server_name polyglav.com;", conf)
        self.assertIn("server_name www.polyglav.com;", conf)
        self.assertIn("return 301 https://polyglav.com$request_uri;", conf)


if __name__ == "__main__":
    unittest.main()
