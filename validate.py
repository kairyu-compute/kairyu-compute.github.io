#!/usr/bin/env python3
"""Automated HTML, link, asset, accessibility, registry parity, and privacy validator for website/dist."""

from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path

WEBSITE_ROOT = Path(__file__).resolve().parent
DIST_ROOT = WEBSITE_ROOT / "dist"
PARENT_REGISTRY_ROOT = WEBSITE_ROOT.parent / "registry"
REGISTRY_ROOT = (
    PARENT_REGISTRY_ROOT
    if (PARENT_REGISTRY_ROOT / "projects").is_dir()
    else WEBSITE_ROOT / "registry_snapshot"
)

FORBIDDEN_REGEXES = [
    ("em_dash", re.compile(r"\u2014")),
    ("macos_home_path", re.compile(r"/Users/[A-Za-z0-9._-]+")),
    ("linux_home_path", re.compile(r"/home/(?!conda\b)[A-Za-z0-9._-]+")),
    ("external_volume_path", re.compile(r"/Volumes/")),
    ("github_oauth_token", re.compile(r"\bgho_")),
    ("github_pat_token", re.compile(r"\bghp_")),
]


class PageAuditor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.titles: list[str] = []
        self.in_title = False
        self.title_buf: list[str] = []
        self.html_lang: str | None = None
        self.h1_count = 0
        self.main_count = 0
        self.nav_count = 0
        self.has_color_scheme_meta = False
        self.links: list[str] = []
        self.assets: list[str] = []
        self.ids: set[str] = set()
        self.current_page_links = 0
        self.errors: list[str] = []
        self.in_table = False
        self.table_has_caption = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        amap = dict(attrs)
        if "id" in amap and amap["id"]:
            self.ids.add(amap["id"])
        if tag == "html":
            self.html_lang = amap.get("lang")
        elif tag == "meta" and amap.get("name") == "color-scheme":
            self.has_color_scheme_meta = True
        elif tag == "title":
            self.in_title = True
            self.title_buf = []
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "main":
            self.main_count += 1
        elif tag == "nav":
            self.nav_count += 1
            if "aria-label" not in amap:
                self.errors.append("<nav> missing aria-label")
        elif tag == "a":
            href = amap.get("href")
            if href:
                self.links.append(href)
            if amap.get("aria-current") == "page":
                self.current_page_links += 1
        elif tag == "img":
            if "alt" not in amap:
                self.errors.append(f"<img> missing alt attribute: {amap.get('src')}")
            src = amap.get("src")
            if src:
                self.assets.append(src)
        elif tag == "link":
            href = amap.get("href")
            if href:
                self.assets.append(href)
        elif tag == "script":
            src = amap.get("src")
            if src:
                self.assets.append(src)
        elif tag == "table":
            self.in_table = True
            self.table_has_caption = False
        elif tag == "caption" and self.in_table:
            self.table_has_caption = True
        elif tag == "th" and self.in_table:
            if amap.get("scope") not in ("col", "row"):
                self.errors.append("<th> missing scope='col' or scope='row'")

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
            self.titles.append("".join(self.title_buf).strip())
        elif tag == "table":
            if not self.table_has_caption:
                self.errors.append("<table> missing <caption>")
            self.in_table = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_buf.append(data)


def resolve_dist_target(url: str) -> Path | None:
    if url.startswith(("http://", "https://", "mailto:")):
        return None
    clean = url.split("#", 1)[0].split("?", 1)[0]
    if not clean or clean == "/":
        return DIST_ROOT / "index.html"
    rel = clean.lstrip("/")
    cand = DIST_ROOT / rel
    if cand.is_dir():
        return cand / "index.html"
    return cand


def main() -> int:
    if not DIST_ROOT.exists():
        print("ERROR: website/dist does not exist. Run build.py first.", file=sys.stderr)
        return 1

    errors: list[str] = []
    seen_titles: set[str] = set()

    html_files = sorted(DIST_ROOT.rglob("*.html"))
    if len(html_files) != 10:
        errors.append(f"Expected 10 built HTML pages, found {len(html_files)}")

    for path in html_files:
        text = path.read_text(encoding="utf-8")
        if not text.lstrip().startswith("<!DOCTYPE html>"):
            errors.append(f"{path}: missing <!DOCTYPE html>")
        for label, pat in FORBIDDEN_REGEXES:
            if pat.search(text):
                errors.append(f"{path}: forbidden pattern found: {label}")

        auditor = PageAuditor()
        auditor.feed(text)
        errors.extend(f"{path}: {e}" for e in auditor.errors)
        if auditor.html_lang != "en":
            errors.append(f"{path}: html lang={auditor.html_lang!r} != 'en'")
        if not auditor.has_color_scheme_meta:
            errors.append(f"{path}: missing meta[name=color-scheme]")
        if len(auditor.titles) != 1 or not auditor.titles[0]:
            errors.append(f"{path}: invalid <title>")
        elif auditor.titles[0] in seen_titles:
            errors.append(f"{path}: duplicate <title> {auditor.titles[0]!r}")
        else:
            seen_titles.add(auditor.titles[0])
        if auditor.h1_count != 1:
            errors.append(f"{path}: h1_count={auditor.h1_count} (expected 1)")
        if auditor.main_count != 1:
            errors.append(f"{path}: main_count={auditor.main_count} (expected 1)")
        if auditor.current_page_links != 1:
            errors.append(f"{path}: aria-current='page' count={auditor.current_page_links} (expected 1)")

        for url in auditor.links + auditor.assets:
            if url.startswith("http://") or (url.startswith("https://") and not url.startswith("https://kairyu-compute.github.io")):
                errors.append(f"{path}: unexpected external request/link {url!r}")
                continue
            if url.startswith("#"):
                if url[1:] not in auditor.ids:
                    errors.append(f"{path}: broken in-page anchor {url!r}")
                continue
            target = resolve_dist_target(url)
            if target is not None and not target.exists():
                errors.append(f"{path}: broken internal target {url!r} -> {target}")

    for svg_path in sorted(DIST_ROOT.rglob("*.svg")):
        try:
            ET.fromstring(svg_path.read_text(encoding="utf-8"))
        except ET.ParseError as exc:
            errors.append(f"{svg_path}: invalid SVG XML: {exc}")

    for asset_text_file in list(DIST_ROOT.rglob("*.css")) + list(DIST_ROOT.rglob("*.js")) + list(DIST_ROOT.rglob("*.svg")):
        content = asset_text_file.read_text(encoding="utf-8")
        for label, pat in FORBIDDEN_REGEXES:
            if pat.search(content):
                errors.append(f"{asset_text_file}: forbidden pattern {label}")

    # Verify registry-to-HTML consistency
    projects = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((REGISTRY_ROOT / "projects").glob("*.json"))]
    patches = [json.loads(p.read_text(encoding="utf-8")) for p in sorted((REGISTRY_ROOT / "patches").glob("*.json"))]
    projects_html = (DIST_ROOT / "projects" / "index.html").read_text(encoding="utf-8")
    compat_html = (DIST_ROOT / "compatibility" / "index.html").read_text(encoding="utf-8")
    upstream_html = (DIST_ROOT / "upstream" / "index.html").read_text(encoding="utf-8")
    for proj in projects:
        if proj["display_name"] not in projects_html or proj["status"] not in projects_html:
            errors.append(f"Registry parity mismatch on /projects/ for {proj['project']}")
        for plat, pdata in proj["platforms"].items():
            if plat not in compat_html or pdata["build"] not in compat_html:
                errors.append(f"Compatibility parity mismatch for {proj['project']} {plat}")
    for patch in patches:
        if patch["patch_id"] not in upstream_html or patch["upstream_status"] not in upstream_html:
            errors.append(f"Upstream parity mismatch for {patch['patch_id']}")

    if errors:
        for e in errors:
            print(f"ERROR: {e}", file=sys.stderr)
        return 1

    print(f"Website validation passed: {len(html_files)} pages, {len(list(DIST_ROOT.rglob('*.svg')))} SVGs, 0 errors.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
