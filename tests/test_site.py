from __future__ import annotations

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEMO_URL = "/demo/"
HUB_DOCS = "https://polyglav.github.io/polyglav-hub/"
HUB_GITHUB = "https://github.com/polyglav/polyglav-hub"
CLI_DOCS = "https://polyglav.github.io/polyglav/"
CLI_GITHUB = "https://github.com/polyglav/polyglav"
RAW_INSTALL = "https://raw.githubusercontent.com/polyglav/polyglav/refs/heads/main/install.sh"
PAGES = {
    "index.html": ("https://polyglav.com/", "hub.png"),
    "cli/index.html": ("https://polyglav.com/cli/", "cli.png"),
}
ALL_HTML = [*PAGES, "404.html"]
BANNED_COPY = (
    "both projects",
    "flask",
    "jinja",
    "sqlite",
    "es modules",
    "product tour",
    "hub demo",
    "gunicorn",
)
ANCHOR_RE = re.compile(r"<a\b[^>]*>", re.I)
ANCHOR_FULL_RE = re.compile(r"<a\b[^>]*>.*?</a>", re.I | re.S)
ATTR_RE = re.compile(r'(\w[\w-]*)="([^"]*)"')
IMG_RE = re.compile(r"<img\b[^>]*>", re.I)
LINK_RE = re.compile(r"<link\b[^>]*>", re.I)
SCRIPT_RE = re.compile(r"<script\b[^>]*>", re.I)


def attrs(tag: str) -> dict[str, str]:
    return {key.lower(): value for key, value in ATTR_RE.findall(tag)}


def html_text(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def header_html(path: str) -> str:
    html = html_text(path)
    return html[html.index("<header") : html.index("</header>")]


def strip_tags(fragment: str) -> str:
    return re.sub(r"<[^>]+>", "", fragment).strip()


class SiteTests(unittest.TestCase):
    def test_required_pages_and_assets_exist(self) -> None:
        for path in ALL_HTML:
            self.assertTrue((ROOT / path).is_file(), path)
        for name in ("site.css", "site.js", "logo.svg", "polyglav-hub.svg", "polyglav.svg"):
            self.assertTrue((ROOT / "assets" / name).is_file(), name)
        for name in ("hub.png", "cli.png"):
            self.assertTrue((ROOT / "assets" / "og" / name).is_file(), name)
        for name in ("hub-home", "hub-pages", "hub-databases", "hub-polyglav"):
            self.assertTrue((ROOT / "assets" / "shots" / f"{name}.webp").is_file(), name)
        for name in ("sync-demo.sh", "sync-installers.sh", "sync-assets.sh", "capture-demo-shots.sh"):
            script = ROOT / "scripts" / name
            self.assertTrue(script.is_file(), name)
            self.assertTrue(script.stat().st_mode & 0o111, name)
        for path in ("CHANGELOG.md", "README.md", "robots.txt", "sitemap.xml", "deploy/nginx.conf", "cli/install.sh", "hub/install.sh"):
            self.assertTrue((ROOT / path).is_file(), path)
        for removed in ("polyglav", "docs", "hub/index.html"):
            self.assertFalse((ROOT / removed).exists(), removed)
        for removed in ("home.png", "docs.png", "polyglav.png"):
            self.assertFalse((ROOT / "assets" / "og" / removed).exists(), removed)

    def test_demo_is_self_contained_and_matches_hub_source(self) -> None:
        path = ROOT / "demo" / "index.html"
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
        self.assertIn("demo/index.html", (ROOT / "scripts" / "sync-demo.sh").read_text(encoding="utf-8"))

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
                self.assertIn('href="/cli/"', html)
                self.assertIn('id="icon-box-arrow-up-right"', html)

        for path, (url, og) in PAGES.items():
            html = html_text(path)
            with self.subTest(path=path):
                self.assertIn('name="description"', html)
                self.assertIn(f'<link rel="canonical" href="{url}">', html)
                self.assertIn(f'<meta property="og:url" content="{url}">', html)
                self.assertIn(f'<meta property="og:image" content="https://polyglav.com/assets/og/{og}">', html)
                self.assertIn('name="twitter:card" content="summary_large_image"', html)
                self.assertIn(DEMO_URL, html)

        self.assertIn("<title>Polyglav Hub - one hub, many apps</title>", html_text("index.html"))
        self.assertIn("<title>Polyglav CLI - one agent, many heads</title>", html_text("cli/index.html"))

    def test_images_have_alt_and_dimensions(self) -> None:
        for path in ALL_HTML:
            html = html_text(path)
            for tag in IMG_RE.findall(html):
                attrs_map = attrs(tag)
                with self.subTest(path=path, tag=tag[:80]):
                    self.assertIn("alt", attrs_map)
                    self.assertIn("width", attrs_map)
                    self.assertIn("height", attrs_map)

    def test_demo_links_use_short_label_new_tab_and_canonical_url(self) -> None:
        for path in ALL_HTML:
            html = html_text(path)
            for full in ANCHOR_FULL_RE.findall(html):
                opening = full[: full.index(">") + 1]
                attrs_map = attrs(opening)
                href = attrs_map.get("href", "")
                with self.subTest(path=path, href=href):
                    if href == DEMO_URL:
                        self.assertEqual(strip_tags(full), "Demo")
                        self.assertEqual(attrs_map.get("target"), "_blank")
                        self.assertIn("noopener", attrs_map.get("rel", ""))
                    if href.startswith(("http://", "https://")):
                        self.assertEqual(attrs_map.get("target"), "_blank")
                        self.assertIn("noopener", attrs_map.get("rel", ""))
            self.assertNotIn("hub.polyglav.com", html)
            self.assertNotIn("/hub/demo/", html)
            self.assertNotIn("Hub demo", html)

        root_html = html_text("index.html")
        demo_links = re.findall(rf'<a[^>]+href="{re.escape(DEMO_URL)}"[^>]*>', root_html)
        self.assertGreaterEqual(len(demo_links), 5)

    def test_header_links_follow_the_selected_context(self) -> None:
        root_header = header_html("index.html")
        self.assertIn(f'href="{HUB_DOCS}"', root_header)
        self.assertIn(f'href="{HUB_GITHUB}"', root_header)
        self.assertNotIn(f'href="{CLI_DOCS}"', root_header)
        self.assertNotIn(f'href="{CLI_GITHUB}"', root_header)
        self.assertRegex(
            root_header,
            rf'<a href="{re.escape(HUB_DOCS)}"[^>]*>Docs <svg[^>]*><use href="#icon-box-arrow-up-right">',
        )
        self.assertIn('<a href="/" aria-current="page">Hub</a>', root_header)
        self.assertIn(DEMO_URL, root_header)
        self.assertIn(">Demo <svg", root_header)
        self.assertIn('<a href="/cli/">CLI</a>', root_header)

        cli_header = header_html("cli/index.html")
        self.assertIn(f'href="{CLI_DOCS}"', cli_header)
        self.assertIn(f'href="{CLI_GITHUB}"', cli_header)
        self.assertNotIn(f'href="{HUB_DOCS}"', cli_header)
        self.assertNotIn(f'href="{HUB_GITHUB}"', cli_header)
        self.assertRegex(
            cli_header,
            rf'<a href="{re.escape(CLI_DOCS)}"[^>]*>Docs <svg[^>]*><use href="#icon-box-arrow-up-right">',
        )
        self.assertIn('<a href="/">Hub</a>', cli_header)
        self.assertIn('<a href="/cli/" aria-current="page">CLI</a>', cli_header)
        self.assertNotIn(DEMO_URL, cli_header)
        self.assertNotIn("Demo", cli_header)

        error_header = header_html("404.html")
        self.assertIn(f'href="{HUB_DOCS}"', error_header)
        self.assertIn(f'href="{HUB_GITHUB}"', error_header)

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
        root = html_text("index.html")
        for marker in (
            "One hub,<br>many apps.",
            "Your apps do the work now.<br>Polyglav Hub gathers it all in one place.",
            "Lightweight apps hub",
            "Bring your apps<br>under one roof.",
            "polyglav-hub.svg",
            "polyglav.svg",
            "https://polyglav.com/hub/install.sh",
            "hub-pages.webp",
            "hub-home.webp",
            "data-install=\"hub\"",
            "data-key=\"curl\"",
            "side-shot",
            "View on GitHub",
            "Read the docs",
        ):
            self.assertIn(marker, root, marker)
        for absent in (
            "The UI for the dependency-free CLI",
            "Dependency-free engine",
            "dependency-free",
            "class=\"hero-copy\"",
            "class=\"demo-note\"",
            "id=\"engine\"",
            "id=\"tour\"",
            "tour-btn",
            "data-copy=\"#engine-cli\"",
            "All four are installed",
            "SELF-HOSTED",
            "After the first start",
            "Configuration and docs",
        ):
            self.assertNotIn(absent, root, absent)

        cli = html_text("cli/index.html")
        for marker in (
            "One agent,<br>many heads.",
            "Lightweight agent core",
            "Polyglav CLI is the engine you own and leave running.",
            "Zero dependencies",
            "https://polyglav.com/cli/install.sh",
            "One agent, many heads.<br>Dependency-free engine you own.",
            "Explore Polyglav Hub",
            "View on GitHub",
            "Read the docs",
            "data-player=\"polyglav\"",
            "data-scene=\"team\"",
            "data-scene=\"fleet\"",
            "polyglav-hub.svg",
            "side-shot",
        ):
            self.assertIn(marker, cli, marker)
        for absent in (
            "Dependency-free CLI",
            "Full install guide",
            f'href="{RAW_INSTALL}"',
            "class=\"hero-copy\"",
            "install.sh <svg",
            RAW_INSTALL,
        ):
            self.assertNotIn(absent, cli, absent)
        cta = cli[cli.index('<section class="cta">'):cli.index('</section>', cli.index('<section class="cta">'))]
        self.assertIn("View on GitHub", cta)
        self.assertIn("Read the docs", cta)
        self.assertNotIn("Explore Polyglav Hub", cta)
        self.assertNotIn(">GitHub</a>", cta)
        self.assertNotIn(">Docs <", cta)

        js = html_text("assets/site.js")
        for marker in ("db upgrade", "packages sync", "polyglav-hub serve", "POLYGLAV_HUB_SECRET_KEY"):
            self.assertIn(marker, root + "\n" + js, marker)
        self.assertIn("curl -fsSL https://polyglav.com/hub/install.sh | sh", js)
        self.assertIn("curl -fsSL https://polyglav.com/cli/install.sh | sh", js)

    def test_public_copy_avoids_removed_terms(self) -> None:
        for path in ALL_HTML:
            lower = html_text(path).lower()
            for term in BANNED_COPY:
                with self.subTest(path=path, term=term):
                    self.assertNotIn(term, lower)
        css = (ROOT / "assets" / "site.css").read_text(encoding="utf-8").lower()
        js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8").lower()
        for term in ("tour", "flask", "jinja", "sqlite"):
            self.assertNotIn(term, css)
            self.assertNotIn(term, js)
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8").lower()
        self.assertNotIn("both projects", changelog)
        readme = (ROOT / "README.md").read_text(encoding="utf-8").lower()
        self.assertNotIn("both projects", readme)
        self.assertIn("cli/index.html", readme)
        self.assertIn("demo/index.html", readme)

    def test_sitemap_and_robots(self) -> None:
        sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
        for url, _ in PAGES.values():
            self.assertIn(f"<loc>{url}</loc>", sitemap)
        self.assertEqual(sitemap.count("<loc>"), len(PAGES))
        robots = (ROOT / "robots.txt").read_text(encoding="utf-8")
        self.assertIn("Sitemap: https://polyglav.com/sitemap.xml", robots)
        self.assertIn("User-agent: *", robots)

    def test_svg_assets_match_source_repositories(self) -> None:
        hub_asset = ROOT / "assets" / "polyglav-hub.svg"
        hub_source = ROOT.parent / "hub" / "polyglav-hub.svg"
        cli_asset = ROOT / "assets" / "polyglav.svg"
        cli_source = ROOT.parent / "replio" / "polyglav.svg"
        if hub_source.is_file():
            self.assertEqual(hub_asset.read_bytes(), hub_source.read_bytes())
        if cli_source.is_file():
            self.assertEqual(cli_asset.read_bytes(), cli_source.read_bytes())
        script = (ROOT / "scripts" / "sync-assets.sh").read_text(encoding="utf-8")
        for marker in (
            "../hub/polyglav-hub.svg",
            "../replio/polyglav.svg",
            "https://raw.githubusercontent.com/polyglav/polyglav-hub/main/polyglav-hub.svg",
            "https://raw.githubusercontent.com/polyglav/polyglav/main/polyglav.svg",
        ):
            self.assertIn(marker, script, marker)

    def test_installers_are_valid_and_synced(self) -> None:
        cli_installer = ROOT / "cli" / "install.sh"
        hub_installer = ROOT / "hub" / "install.sh"
        self.assertTrue(cli_installer.stat().st_mode & 0o111)
        self.assertTrue(hub_installer.stat().st_mode & 0o111)
        for script in (cli_installer, hub_installer):
            subprocess.run(["sh", "-n", str(script)], check=True)
        cli_text = cli_installer.read_text(encoding="utf-8")
        self.assertIn("pipx install --force polyglav", cli_text)
        self.assertIn("Installing polyglav", cli_text)
        hub_text = hub_installer.read_text(encoding="utf-8")
        for marker in (
            "Python 3.11 or newer is required.",
            'polyglav-hub[server,agent]',
            "polyglav-hub db upgrade",
            "polyglav-hub packages sync",
            "polyglav-hub serve --host 127.0.0.1 --port 8080",
            "https://polyglav.github.io/polyglav-hub/",
        ):
            self.assertIn(marker, hub_text, marker)
        source = ROOT.parent / "replio" / "install.sh"
        if source.is_file():
            self.assertEqual(cli_installer.read_bytes(), source.read_bytes())
        sync = (ROOT / "scripts" / "sync-installers.sh").read_text(encoding="utf-8")
        self.assertIn("../replio/install.sh", sync)
        self.assertIn("cli/install.sh", sync)
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        self.assertIn("https://polyglav.com/cli/install.sh", readme)
        self.assertIn("https://polyglav.com/hub/install.sh", readme)
        self.assertIn("https://raw.githubusercontent.com/polyglav/polyglav/refs/heads/main/install.sh", readme)

    def test_changelog_documents_releases(self) -> None:
        changelog = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
        self.assertIn("## v0.1.0 - 2026-12-27", changelog)
        self.assertIn("## v0.2.0 - 2026-12-27", changelog)
        self.assertIn("## v0.3.0 - 2026-12-27", changelog)
        self.assertLess(changelog.index("## v0.3.0 - 2026-12-27"), changelog.index("## v0.2.0 - 2026-12-27"))
        self.assertLess(changelog.index("## v0.2.0 - 2026-12-27"), changelog.index("## v0.1.0 - 2026-12-27"))

    def test_css_and_js_have_accessible_motion_and_copy_support(self) -> None:
        css = (ROOT / "assets" / "site.css").read_text(encoding="utf-8")
        js = (ROOT / "assets" / "site.js").read_text(encoding="utf-8")
        self.assertIn(":focus-visible", css)
        self.assertIn("prefers-reduced-motion", css)
        self.assertIn("skip", css)
        self.assertIn("data-install", js)
        self.assertIn("scene-btn", js)
        self.assertNotIn("xmlhttprequest", js.lower())
        self.assertNotIn("fetch(", js)

    def test_nginx_config_covers_redirects_404_and_demo(self) -> None:
        conf = (ROOT / "deploy" / "nginx.conf").read_text(encoding="utf-8")
        for marker in (
            "root /var/www/polyglav-website;",
            "server_name polyglav.com;",
            "server_name www.polyglav.com;",
            "return 301 https://polyglav.com$request_uri;",
            "location = /hub {",
            "location = /hub/ {",
            "location = /polyglav {",
            "location = /polyglav/ {",
            "location = /hub/demo {",
            "location = /hub/demo/ {",
            "location = /demo {",
            "location = /docs {",
            "location = /docs/ {",
            "return 301 https://polyglav.com/;",
            "return 301 https://polyglav.com/cli/;",
            "return 301 https://polyglav.com/demo/;",
            "return 301 https://polyglav.github.io/polyglav-hub/;",
            "error_page 404 /404.html;",
            "try_files $uri $uri/ =404;",
            "location ~ ^/(cli|hub)/install\\.sh$ {",
            "types { text/plain sh; }",
            "try_files $uri =404;",
        ):
            self.assertIn(marker, conf, marker)
        self.assertNotIn("max-age=604800", conf)


if __name__ == "__main__":
    unittest.main()
