"""index_page.py — generate /episodes/index.html crawlable archive hub."""

from __future__ import annotations

import html
import json
from pathlib import Path

from .render import fmt_date, fmt_duration
from .slugs import slugify

SITE_URL = "https://bumtrips.com"
RSS_FEED = "https://anchor.fm/s/4431c4ac/podcast/rss"


def write_episodes_index(repo_root: Path, eps: list[dict], apple_map: dict[str, dict]) -> bool:
    total = len(eps)
    rows = []
    for idx, ep in enumerate(eps):
        ep_num = total - idx
        num_str = f"{ep_num:03d}"
        title = ep.get("title") or "(untitled)"
        t_esc = html.escape(title)
        slug = ep.get("slug") or slugify(title)
        ep_url = f"{slug}/"
        date_str = fmt_date(ep.get("pub") or "")
        dur_str = fmt_duration(ep.get("duration") or "")
        excerpt = (ep.get("excerpt") or "").strip()
        excerpt_html = f'<p class="ep-excerpt">{html.escape(excerpt)}</p>' if excerpt else ""
        audio = ep.get("audio") or ""
        link = ep.get("link") or ""
        apple = apple_map.get(ep.get("guid") or "")

        pills = []
        if audio:
            pills.append(
                f'<li><button type="button" class="ep-play-btn" '
                f'data-play-src="{html.escape(audio, quote=True)}" '
                f'data-play-title="{t_esc}" data-play-num="{num_str}" '
                f'data-play-url="{ep_url}" aria-label="Play &ldquo;{t_esc}&rdquo; inline">▶ Play</button></li>'
            )
        if link:
            pills.append(
                f'<li><a href="{html.escape(link, quote=True)}" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Spotify</a></li>'
            )
        if apple and apple.get("apple_id") and apple.get("slug"):
            a_url = f'https://podcasts.apple.com/us/podcast/{apple["slug"]}/id1663479533?i={apple["apple_id"]}&uo=4'
            pills.append(
                f'<li><a href="{html.escape(a_url, quote=True)}" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Apple Podcasts</a></li>'
            )
        pills_html = f'<ul class="ep-platforms" aria-label="Listen on">{"".join(pills)}</ul>' if pills else ""
        search_txt = html.escape(f"{num_str} {ep_num} {title} {excerpt} {date_str}".lower(), quote=True)
        rows.append(
            f'<li class="episode" data-ep-search="{search_txt}">'
            f'<span class="ep-no">№&nbsp;{num_str}</span>'
            f'<div class="ep-body"><h2 class="ep-title"><a href="{ep_url}">{t_esc}</a></h2>'
            f'<p class="ep-meta">{html.escape(date_str)} · {html.escape(dur_str)}</p>'
            f'{excerpt_html}{pills_html}</div></li>'
        )

    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": f"All {total} Episodes — Beatniks, Bumtrips, Bullshit",
        "description": f"Complete searchable archive of all {total} episodes of the Beatniks, Bumtrips, Bullshit podcast.",
        "url": f"{SITE_URL}/episodes/",
        "numberOfItems": total,
        "isPartOf": {"@type": "PodcastSeries", "name": "Beatniks, Bumtrips, Bullshit", "url": f"{SITE_URL}/"},
    }, ensure_ascii=False).replace("</", "<\\/")

    page = f"""<!doctype html><html lang="en"><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" /><title>All {total} Episodes — Beatniks, Bumtrips, Bullshit</title><meta name="description" content="Complete archive of all {total} transmissions from Beatniks, Bumtrips, Bullshit — field-recorded in Berlin and Santa Cruz." /><meta name="theme-color" content="#0b0b0b" media="(prefers-color-scheme: dark)" /><meta name="theme-color" content="#f3eee2" media="(prefers-color-scheme: light)" /><meta name="color-scheme" content="dark light" /><link rel="icon" type="image/svg+xml" href="../assets/favicon.svg" /><link rel="icon" type="image/png" sizes="32x32" href="../assets/favicon-32.png" /><link rel="apple-touch-icon" sizes="180x180" href="../assets/apple-touch-icon.png" /><link rel="canonical" href="{SITE_URL}/episodes/" /><link rel="preconnect" href="https://fonts.googleapis.com" /><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin /><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;900&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap" /><link rel="alternate" type="application/rss+xml" title="Beatniks, Bumtrips, Bullshit" href="{RSS_FEED}" /><script type="application/ld+json">{ld}</script><link rel="stylesheet" href="../styles.min.css" /></head><body>
<a class="skip-link" href="#main">Skip to content</a>
<div class="scanlines" aria-hidden="true"></div><div class="transmission-glitch" aria-hidden="true"></div><div class="acid-invert" aria-hidden="true"></div>
<header class="site-header" role="banner"><div class="wrap header-wrap"><a class="brand" href="../" aria-label="Beatniks, Bumtrips, Bullshit — home"><span class="brand-mark" aria-hidden="true">BBB</span><span class="brand-name">Beatniks · Bumtrips · Bullshit</span></a><span class="dial"><span class="rec-dot" aria-hidden="true"></span><span class="dial-proof" id="dial-proof">SPOTIFY ★5.0 · 9 RATINGS</span></span><div class="header-controls"><button type="button" id="theme-auto" class="theme-auto-btn" aria-pressed="true" aria-label="Auto theme rotation and flashes: on — click to lock">AUTO</button><button type="button" id="theme-cycle" class="theme-cycle-btn" aria-label="Theme: cyber — cycle to next theme" title="Theme: cyber — cycle to next theme">↻</button></div></div></header>
<main id="main" class="ep-page"><div class="wrap"><nav class="ep-breadcrumb" aria-label="Breadcrumb"><a href="../">← Back to bumtrips.com</a></nav>
<p class="eyebrow">Full archive</p><h1 class="display sm">All {total} transmissions.</h1>
<label class="sr-only" for="episodes-filter">Filter all {total} episodes</label>
<input type="search" id="episodes-filter" class="archive-search" data-static-filter="#episodes-hub-list" placeholder="Filter {total} episodes by title, topic, date, or number…" autocomplete="off" />
<p id="episodes-filter-status" class="archive-status" role="status" aria-live="polite">Showing all {total} episodes.</p>
<ol id="episodes-hub-list" class="episode-list" role="list" data-ep-count="{total}">
{"".join(rows)}
</ol></div></main>
<div id="mini-player" class="mini-player" role="region" aria-label="Audio player" hidden><div class="mini-player-inner"><div class="mini-player-meta"><a id="mini-player-title" href="./">Episode</a></div><audio id="mini-player-audio" class="mini-player-audio" controls preload="none"></audio><button type="button" id="mini-player-close" class="mini-player-close" aria-label="Close audio player">✕</button></div></div>
<footer class="site-footer" role="contentinfo"><div class="wrap footer-wrap"><p class="credit"><a href="../">Beatniks, Bumtrips, Bullshit</a> · Built &amp; managed by <a href="https://studio2201.com" rel="noopener">studio2201</a> · <a href="{RSS_FEED}">RSS</a> · <a href="https://github.com/bumtrips/beatniks-bumtrips-bullshit">source</a></p></div></footer>
<script defer src="../js/app.min.js"></script></body></html>
"""
    out = repo_root / "episodes" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.read_text(encoding="utf-8") == page:
        return False
    out.write_text(page, encoding="utf-8")
    return True
