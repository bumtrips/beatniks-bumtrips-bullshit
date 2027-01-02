#!/usr/bin/env python3
"""Minify styles.css -> styles.min.css, js/*.js -> js/app.min.js,
and index.src.html -> index.html.

index.src.html is the source of truth — edit that file, never index.html.
AUTO-* marker comments are preserved in the output so
scripts/refresh_episodes.py can locate its managed regions in either file.
"""
import hashlib
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from episodes.chrome import CSP_META, THEME_INIT_SCRIPT
CSS_IN = ROOT / "styles.css"
CSS_OUT = ROOT / "styles.min.css"
JS_OUT = ROOT / "js" / "app.min.js"
HTML_IN = ROOT / "index.src.html"
HTML_OUT = ROOT / "index.html"

INCLUDE_PAT = re.compile(r"<!--\s*INCLUDE:\s*(\S+)\s*-->")
IMPORT_PAT = re.compile(r"""@import\s+url\(\s*["']([^"']+)["']\s*\)\s*;?""")
SCRIPT_TAG_PAT = re.compile(r"""(?:\s*<script\s+src="js/[^"]+"\s*></script>)+""")
AUTO_COMMIT_PAT = re.compile(r"<!--\s*AUTO-COMMIT\s*-->.*?<!--\s*/AUTO-COMMIT\s*-->", re.DOTALL)
AUTO_CSP_PAT = re.compile(r"<!--\s*AUTO-CSP\s*-->")

KEEP_PATTERNS = [
    re.compile(r"<!--\[if[\s\S]*?\]!>-->", re.I),
    re.compile(r"<!--\[endif\]-->", re.I),
    re.compile(r"<!---->", re.I),
    re.compile(r"<!--\s*/?AUTO-[\w-]*\s*-->", re.I),
]


def resolve_includes(html: str, base: Path) -> str:
    return INCLUDE_PAT.sub(lambda m: (base / m.group(1)).read_text(encoding="utf-8"), html)


def resolve_css_imports(css: str, base: Path, seen: set[Path] | None = None) -> str:
    if seen is None:
        seen = set()

    def sub(m: re.Match) -> str:
        rel = m.group(1)
        if rel.startswith(("http://", "https://", "//")):
            return m.group(0)
        target = (base / rel).resolve()
        if target in seen:
            return ""
        seen.add(target)
        return resolve_css_imports(target.read_text(encoding="utf-8"), target.parent, seen)

    return IMPORT_PAT.sub(sub, css)


def minify_css(src: str) -> str:
    out = re.sub(r"/\*[\s\S]*?\*/", "", src)
    out = re.sub(r"\s+", " ", out)
    out = re.sub(r"\s*([{};,:>])\s*", r"\1", out)
    out = out.replace("{", " {").replace("}", "} ")
    out = re.sub(r" *\{ *", "{", out)
    out = re.sub(r" *\} *", "}", out)
    out = re.sub(r";\}", "}", out)
    out = re.sub(r" {2,}", " ", out)
    return out.strip()


def bundle_js(root: Path, paths: list[str]) -> str:
    chunks = []
    for rel in paths:
        lines = []
        for line in (root / rel).read_text(encoding="utf-8").splitlines():
            stripped = line.strip()
            if not stripped or stripped.startswith("//"):
                continue
            lines.append(line.rstrip())
        chunks.append("\n".join(lines))
    return "\n".join(chunks) + "\n"


def strip_html_comments(html: str) -> tuple[str, int]:
    removed = 0
    out_chunks = []
    cursor = 0
    pat = re.compile(r"<!--(?!\[if)[\s\S]*?-->", re.I)
    for m in pat.finditer(html):
        chunk = html[cursor:m.start()]
        if any(kp.match(m.group(0)) for kp in KEEP_PATTERNS):
            out_chunks.append(chunk + m.group(0))
        else:
            out_chunks.append(chunk)
            removed += 1
        cursor = m.end()
    out_chunks.append(html[cursor:])
    return "".join(out_chunks), removed


def collapse_tag_whitespace(html: str) -> str:
    out = []
    i = 0
    n = len(html)
    verbatim_open = re.compile(r"<\s*(pre|code|textarea|script|style)[^>]*>", re.I)
    verbatim_close = re.compile(r"</\s*(pre|code|textarea|script|style)\s*>", re.I)
    in_verbatim = False
    while i < n:
        if not in_verbatim:
            m = verbatim_open.match(html, i)
            if m:
                in_verbatim = True
                out.append(html[i:m.end()])
                i = m.end()
                continue
        else:
            m = verbatim_close.match(html, i)
            if m:
                in_verbatim = False
                out.append(html[i:m.end()])
                i = m.end()
                continue
        if not in_verbatim and html[i] == ">":
            out.append(">")
            j = i + 1
            while j < n and html[j] in " \t\r\n":
                j += 1
            if j < n and html[j] == "<":
                i = j
            else:
                if j > i + 1:
                    out.append(" ")
                i = j
            continue
        out.append(html[i])
        i += 1
    return "".join(out)


def asset_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8] if path.exists() else ""


def stamp_changelog_link(html: str) -> str:
    link = '<a href="https://github.com/bumtrips/beatniks-bumtrips-bullshit/commits/master">changelog</a>'
    return AUTO_COMMIT_PAT.sub(lambda _: link, html, count=1)


def main() -> int:
    css_src = resolve_css_imports(CSS_IN.read_text(encoding="utf-8"), ROOT)
    css_min = minify_css(css_src)
    CSS_OUT.write_text(css_min, encoding="utf-8")
    css_v = asset_hash(CSS_OUT)
    print(f"css: {len(css_src)} -> {len(css_min)} bytes ({100*len(css_min)/len(css_src):.1f}%) v={css_v}")

    js_files = re.findall(r'<script\s+src="(js/[^"]+)"', HTML_IN.read_text(encoding="utf-8"))
    js_files = [p for p in js_files if p != "js/app.min.js"]
    js_v = ""
    if js_files:
        js_bundle = bundle_js(ROOT, js_files)
        JS_OUT.write_text(js_bundle, encoding="utf-8")
        js_v = asset_hash(JS_OUT)
        print(f"js: {len(js_files)} files -> {len(js_bundle)} bytes ({JS_OUT.name}) v={js_v}")

    html_src = resolve_includes(HTML_IN.read_text(encoding="utf-8"), ROOT)
    html_no_comments, n = strip_html_comments(html_src)
    print(f"html comments stripped: {n}")
    html_out = collapse_tag_whitespace(html_no_comments)
    css_href = f'styles.min.css?v={css_v}' if css_v else 'styles.min.css'
    html_out = html_out.replace('href="styles.css"', f'href="{css_href}"')
    if js_files:
        js_href = f'js/app.min.js?v={js_v}' if js_v else 'js/app.min.js'
        html_out = SCRIPT_TAG_PAT.sub(f'<script defer src="{js_href}"></script>', html_out, count=1)
    html_out = stamp_changelog_link(html_out)
    html_out = AUTO_CSP_PAT.sub(lambda _: CSP_META, html_out, count=1)
    if THEME_INIT_SCRIPT not in html_out:
        print("error: index.src.html inline theme-init script drifted from chrome.THEME_INIT_SCRIPT", file=sys.stderr)
        return 1
    HTML_OUT.write_text(html_out, encoding="utf-8")
    print(f"html: {len(html_src)} -> {len(html_out)} bytes ({100*len(html_out)/len(html_src):.1f}%)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
