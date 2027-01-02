"""chrome.py — shared <head>, <header>, mini-player, footer & 404.html builder."""

from __future__ import annotations

import base64
import hashlib
import html
from pathlib import Path

SITE_URL = "https://bumtrips.com"
RSS_FEED = "https://anchor.fm/s/4431c4ac/podcast/rss"
DEFAULT_OG_IMG = f"{SITE_URL}/assets/og-card.png"
VALID_THEMES = (
    "cyber", "zine", "radio", "desert", "temple", "brutalist",
    "berlin", "cassette", "noir", "acidpaper", "astral",
)

THEME_INIT_CODE = (
    "(function(){try{var t=localStorage.getItem('bbb.theme');"
    "if(t&&/^(cyber|zine|radio|desert|temple|brutalist|berlin|cassette|noir|acidpaper|astral)$/.test(t))"
    "{document.documentElement.setAttribute('data-theme',t);}}catch(e){}})();"
)
THEME_INIT_SCRIPT = f"<script>{THEME_INIT_CODE}</script>"
THEME_INIT_HASH = base64.b64encode(hashlib.sha256(THEME_INIT_CODE.encode("utf-8")).digest()).decode("ascii")
CSP_CONTENT = (
    "default-src 'self'; "
    f"script-src 'self' 'sha256-{THEME_INIT_HASH}'; "
    "style-src 'self' https://fonts.googleapis.com; "
    "font-src 'self' https://fonts.gstatic.com; "
    "img-src 'self' https://d3t3ozftmdmh3i.cloudfront.net data:; "
    "media-src 'self' https://anchor.fm https://*.cloudfront.net https://*.spotifycdn.com; "
    "connect-src 'self'; "
    "object-src 'none'; "
    "base-uri 'self'; "
    "form-action 'self'; "
    "upgrade-insecure-requests"
)
CSP_META = f'<meta http-equiv="Content-Security-Policy" content="{CSP_CONTENT}" />'

FONTS_HTML = (
    '<link rel="preconnect" href="https://fonts.googleapis.com" />'
    '<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />'
    '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?'
    'family=Big+Shoulders+Display:wght@700;900&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap" />'
)


def asset_version(path: Path) -> str:
    """Return 8-char SHA-256 hex digest for cache-busting, or empty string."""
    if not path.exists():
        return ""
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def versioned_href(rel: str, target: Path) -> str:
    v = asset_version(target)
    return f"{rel}?v={v}" if v else rel


def render_head_common(rel_prefix: str, repo_root: Path) -> str:
    """Emit shared meta, icons, fonts, RSS discovery, theme-init & stylesheet."""
    css_href = versioned_href(f"{rel_prefix}styles.min.css", repo_root / "styles.min.css")
    return (
        f'{CSP_META}'
        '<meta name="theme-color" content="#0b0b0b" media="(prefers-color-scheme: dark)" />'
        '<meta name="theme-color" content="#f3eee2" media="(prefers-color-scheme: light)" />'
        '<meta name="color-scheme" content="dark light" />'
        '<meta name="referrer" content="strict-origin-when-cross-origin" />'
        f'<link rel="icon" type="image/svg+xml" href="{rel_prefix}assets/favicon.svg" />'
        f'<link rel="icon" type="image/png" sizes="32x32" href="{rel_prefix}assets/favicon-32.png" />'
        f'<link rel="apple-touch-icon" sizes="180x180" href="{rel_prefix}assets/apple-touch-icon.png" />'
        f'{FONTS_HTML}'
        f'<link rel="alternate" type="application/rss+xml" title="Beatniks, Bumtrips, Bullshit" href="{RSS_FEED}" />'
        f'{THEME_INIT_SCRIPT}'
        f'<link rel="stylesheet" href="{css_href}" />'
    )


def render_script_tag(rel_prefix: str, repo_root: Path) -> str:
    js_href = versioned_href(f"{rel_prefix}js/app.min.js", repo_root / "js" / "app.min.js")
    return f'<script defer src="{js_href}"></script>'


def render_header(home_href: str) -> str:
    return (
        '<a class="skip-link" href="#main">Skip to content</a>\n'
        '<div class="scanlines" aria-hidden="true"></div>'
        '<div class="transmission-glitch" aria-hidden="true"></div>'
        '<div class="acid-invert" aria-hidden="true"></div>\n'
        '<div class="konami-msg" id="konami-msg" role="status" aria-live="polite"></div>\n'
        '<header class="site-header" role="banner"><div class="wrap header-wrap">'
        f'<a class="brand" href="{home_href}" aria-label="Beatniks, Bumtrips, Bullshit — home">'
        '<span class="brand-mark" aria-hidden="true">BBB</span>'
        '<span class="brand-name">Beatniks · Bumtrips · Bullshit</span></a>'
        '<span class="dial"><span class="rec-dot" aria-hidden="true"></span>'
        '<span class="dial-proof" id="dial-proof">SPOTIFY ★5.0 · 9 RATINGS</span></span>'
        '<div class="header-controls">'
        '<button type="button" id="theme-auto" class="theme-auto-btn" aria-pressed="true" '
        'aria-label="Auto theme rotation and flashes: on — click to lock">AUTO</button>'
        '<button type="button" id="theme-cycle" class="theme-cycle-btn" '
        'aria-label="Theme: cyber — cycle to next theme" title="Theme: cyber — cycle to next theme">↻</button>'
        '</div></div></header>\n'
    )


def render_mini_player(default_href: str) -> str:
    return (
        '<div id="mini-player" class="mini-player" role="region" aria-label="Audio player" hidden>'
        '<div class="mini-player-inner">'
        f'<div class="mini-player-meta"><a id="mini-player-title" href="{default_href}">Episode</a></div>'
        '<audio id="mini-player-audio" class="mini-player-audio" controls preload="none"></audio>'
        '<div class="player-ctrl-group" aria-label="Playback controls">'
        '<button type="button" class="player-ctrl-btn" data-seek="-15" aria-label="Back 15 seconds">−15s</button>'
        '<button type="button" class="player-ctrl-btn" data-seek="15" aria-label="Forward 15 seconds">+15s</button>'
        '<button type="button" class="player-ctrl-btn" data-speed-btn aria-label="Playback speed 1x">1×</button>'
        '</div>'
        '<button type="button" id="mini-player-close" class="mini-player-close" aria-label="Close audio player">✕</button>'
        '</div></div>\n'
    )


def render_footer(links_html: str) -> str:
    return (
        '<footer class="site-footer" role="contentinfo"><div class="wrap footer-wrap">'
        f'<p class="credit">{links_html} · '
        '<button type="button" class="footer-shortcuts-btn" data-shortcuts-open>Keys (?)</button>'
        '</p></div></footer>\n'
    )


def write_404_page(repo_root: Path, latest_slug: str, total: int) -> bool:
    slug_esc = html.escape(latest_slug, quote=True)
    head_common = render_head_common("/", repo_root)
    header = render_header("/")
    footer = render_footer(
        '<a href="/">Beatniks, Bumtrips, Bullshit</a> · '
        '<a href="/episodes/">All episodes</a> · '
        'Built &amp; managed by <a href="https://studio2201.com" rel="noopener">studio2201</a>'
    )
    script_tag = render_script_tag("/", repo_root)
    page = (
        '<!doctype html><html lang="en"><head><meta charset="utf-8" />'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />'
        '<title>Signal Lost (404) — Beatniks, Bumtrips, Bullshit</title>'
        '<meta name="robots" content="noindex" />'
        f'{head_common}</head>'
        f'<body data-root="/" data-ep-count="{total}">\n'
        f'{header}'
        '<main id="main" class="not-found"><div class="wrap narrow">\n'
        '<p class="eyebrow">404 · Carrier lost</p>\n'
        '<h1 class="display sm">Nothing on this frequency.</h1>\n'
        '<p class="lede">That transmission moved, mistyped its coordinates, or dissolved into tape hiss.</p>\n'
        '<div class="cta-row center">\n'
        '  <a class="btn btn-primary" href="/episodes/">Browse all episodes</a>\n'
        f'  <a class="btn btn-ghost" href="/episodes/{slug_esc}/">Play latest episode</a>\n'
        '  <button type="button" class="btn btn-ghost" data-drift-btn data-drift-nav="true">⚡ Drift (Random)</button>\n'
        '  <a class="btn btn-ghost" href="/">Back to bumtrips.com</a>\n'
        '</div>\n</div></main>\n'
        f'{footer}{script_tag}</body></html>\n'
    )
    out = repo_root / "404.html"
    if out.exists() and out.read_text(encoding="utf-8") == page:
        return False
    out.write_text(page, encoding="utf-8")
    return True
