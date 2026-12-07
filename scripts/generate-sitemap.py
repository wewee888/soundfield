#!/usr/bin/env python3
"""Generate sitemap.xml for soundtest.pro.

Rules:
- Scan every .html file on disk; skip files inside test-results/, _temp/, scripts/, functions/, assets/, public/, a/, b/, c/.
- Map each .html to its canonical URL using _redirects rules (302 .html -> clean URL).
- Skip pages that 302 to another page (canonical page replaces them in the sitemap).
- Detect language code from path (en/, zh/, ...).
- Emit xhtml:link hreflang entries for every translated sibling of the same logical page.
- Use file mtime (ISO 8601 date) for <lastmod>.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path
from datetime import datetime, timezone
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).resolve().parent))
from public_urls import (  # noqa: E402
    LANGS,
    SKIP_DIRS,
    logical_sitemap_key,
    sibling_path,
)

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = "https://soundtest.pro"

# URL rules live in public_urls.py. Doc pages that Cloudflare Pages serves
# from foo.html use a slash-free path (/accuracy). Directory indexes keep
# the trailing slash (/ , /zh/ , /use-cases/). Login, billing, changelog,
# refund, and the fullscreen camera are omitted from the sitemap.


# Pages served with X-Robots-Tag: noindex by functions/_middleware.js.
# A sitemap must not list noindex URLs, so these files are excluded for
# every language variant. Keep in sync with NOINDEX_LEAVES in
# functions/_middleware.js. (public_urls.SITEMAP_EXCLUDE covers the same
# files; this guard keeps the rule explicit at the generator entry point.)
NOINDEX_FILES = {
    "auth.html",
    "launch-metrics.html",
    "monetization.html",
    "refund.html",
    "changelog.html",
    "camera.html",
}

def is_skipped_dir(path: Path) -> bool:
    parts = set(path.relative_to(ROOT).parts)
    return bool(parts & SKIP_DIRS)


def file_to_canonical(rel_path: str) -> tuple[str | None, str | None]:
    """Convert 'en/samples.html' to (logical_key, lang).

    logical_key is the language-agnostic path that returns HTTP 200,
    like '/samples' or '/use-cases/neighbor-noise-evidence'. Directory
    indexes keep their slash: '/' and '/use-cases/'.
    Returns (None, None) if the file should be skipped entirely.
    """
    if rel_path.rsplit("/", 1)[-1] in NOINDEX_FILES:
        return None, None
    return logical_sitemap_key(rel_path)


def gather_pages() -> dict[str, set[str]]:
    """Return {logical_page_key: {lang_code, ...}}.

    logical_page_key is the path WITHOUT the lang prefix, e.g. "/samples/".
    """
    pages: dict[str, set[str]] = {}

    for dirpath, dirnames, filenames in os.walk(ROOT):
        full = Path(dirpath)
        if is_skipped_dir(full):
            dirnames[:] = []
            continue

        for fn in filenames:
            if not fn.endswith(".html"):
                continue
            abs_path = full / fn
            rel = abs_path.relative_to(ROOT).as_posix()
            logical_key, lang = file_to_canonical(rel)
            if logical_key is None:
                continue

            # Pages without a language prefix belong to "x-default" bucket
            if lang is None:
                lang = "x-default"

            pages.setdefault(logical_key, set()).add(lang)

    return pages


def sibling_url(canonical_key: str, lang: str) -> str:
    """Given logical key '/samples' and lang='zh', return the 200 URL."""
    return f"{DOMAIN}{sibling_path(canonical_key, lang)}"


def file_mtime_iso(abs_path: Path) -> str:
    ts = abs_path.stat().st_mtime
    return datetime.fromtimestamp(ts, tz=timezone.utc).strftime("%Y-%m-%d")


def pick_lastmod(logical_key: str) -> str:
    """Pick the most-recent mtime across all language variants of the page.

    logical_key examples:
        "/"          -> root index.html
        "/samples"   -> <lang>/samples.html and /samples.html
        "/use-cases/" -> use-cases/<lang>/index.html and use-cases/index.html
        "/use-cases/neighbor-noise-evidence" -> use-cases/<lang>/foo.html
    """
    candidates: list[Path] = []

    if logical_key == "/":
        # root homepage
        for lang in LANGS + [None]:
            if lang:
                p = ROOT / lang / "index.html"
            else:
                p = ROOT / "index.html"
            if p.exists():
                candidates.append(p)
    elif logical_key.rstrip("/") == "/use-cases":
        for lang in LANGS + [None]:
            if lang:
                p = ROOT / "use-cases" / lang / "index.html"
            else:
                p = ROOT / "use-cases" / "index.html"
            if p.exists():
                candidates.append(p)
    elif logical_key.startswith("/use-cases/"):
        tail = logical_key[len("/use-cases/") :].strip("/")
        for lang in LANGS + [None]:
            if lang:
                p = ROOT / "use-cases" / lang / f"{tail}.html"
            else:
                p = ROOT / "use-cases" / f"{tail}.html"
            if p.exists():
                candidates.append(p)
    else:
        # /<doc>/ -> <lang>/<doc>.html and /<doc>.html
        doc = logical_key.strip("/").removesuffix(".html")
        # doc is a single segment here (e.g. "samples", "soundtest")
        for lang in LANGS + [None]:
            if lang:
                p = ROOT / lang / f"{doc}.html"
            else:
                p = ROOT / f"{doc}.html"
            if p.exists():
                candidates.append(p)

    if not candidates:
        return datetime.now(tz=timezone.utc).strftime("%Y-%m-%d")
    newest = max(p.stat().st_mtime for p in candidates)
    return datetime.fromtimestamp(newest, tz=timezone.utc).strftime("%Y-%m-%d")


def root_variant_exists(logical_key: str) -> bool:
    """True when an unprefixed file exists, so the sitemap loc is a real 200 URL."""
    if logical_key == "/":
        return (ROOT / "index.html").exists()
    if logical_key.rstrip("/") == "/use-cases":
        return (ROOT / "use-cases" / "index.html").exists()
    if logical_key.startswith("/use-cases/"):
        tail = logical_key[len("/use-cases/") :].strip("/")
        return (ROOT / "use-cases" / f"{tail}.html").exists()
    doc = logical_key.strip("/")
    return (ROOT / f"{doc}.html").exists()


def build_url_nodes(canonical_key: str, langs: set[str]) -> list[str]:
    """Build <url> entries for every canonical locale variant with reciprocal hreflang alternates.

    Per Google's hreflang sitemap specification, every localized URL (e.g. /de/noise-levels,
    /es/noise-levels, /zh/) should appear as its own <url><loc> entry so GSC discovers and
    tracks all localized pages rather than only the 30 x-default roots.
    """
    lastmod = pick_lastmod(canonical_key)

    if root_variant_exists(canonical_key) or "x-default" in langs:
        default_loc = sibling_url(canonical_key, "x-default")
    else:
        primary = sorted(langs)[0]
        default_loc = sibling_url(canonical_key, primary)

    sorted_langs = sorted(langs - {"x-default"})
    alternate_lines = [
        f'    <xhtml:link rel="alternate" hreflang="x-default" href="{escape(default_loc)}"/>'
    ]
    for lang in sorted_langs:
        alt_loc = sibling_url(canonical_key, lang)
        alternate_lines.append(
            f'    <xhtml:link rel="alternate" hreflang="{lang}" href="{escape(alt_loc)}"/>'
        )

    loc_list: list[str] = [default_loc]
    for lang in sorted_langs:
        alt_loc = sibling_url(canonical_key, lang)
        if alt_loc not in loc_list:
            loc_list.append(alt_loc)

    nodes: list[str] = []
    for loc in loc_list:
        lines = [
            "  <url>",
            f"    <loc>{escape(loc)}</loc>",
            f"    <lastmod>{lastmod}</lastmod>",
            *alternate_lines,
            "  </url>",
        ]
        nodes.append("\n".join(lines))
    return nodes


def main() -> int:
    pages = gather_pages()
    if not pages:
        print("No pages found — aborting.", file=sys.stderr)
        return 1

    # Sort for stable diffs
    urls: list[str] = []
    for k in sorted(pages.keys()):
        urls.extend(build_url_nodes(k, pages[k]))

    header = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
        '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
    )
    footer = "</urlset>\n"

    out_path = ROOT / "sitemap.xml"
    body = "\n".join(urls) + "\n"
    out_path.write_text(header + body + footer, encoding="utf-8")

    print(f"Wrote {out_path.relative_to(ROOT)} with {len(urls)} <url> entries.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
