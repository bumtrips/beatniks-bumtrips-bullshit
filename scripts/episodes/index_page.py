"""index_page.py — generate /episodes/index.html crawlable archive hub."""

from __future__ import annotations

import html
import json
import re
from pathlib import Path

from .chrome import (
    DEFAULT_OG_IMG,
    RSS_FEED,
    SITE_URL,
    render_footer,
    render_head_common,
    render_header,
    render_mini_player,
    render_script_tag,
)
from .render import fmt_date, fmt_duration
from .slugs import slugify

VIBES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    ("berlin", "Berlin", re.compile(r"\b(berlin|autobahn|u-?bahn|germany|german|kreuzberg)\b", re.I)),
    ("santa-cruz", "Santa Cruz", re.compile(r"\b(santa cruz|redwood|california|creek|mountain|pacific|ridge)\b", re.I)),
    ("egypt", "Egypt & North Africa", re.compile(r"\b(egypt|egyptian|cairo|luxor|pyramid|nile|north africa|mummy|hieroglyph|sahara|morocco|arab)\b", re.I)),
    ("poetry", "Poetry", re.compile(r"\b(poem|poetry|poet|verse|beatnik|dictat|stanza|spoken word)\b", re.I)),
    ("mysticism", "Mysticism", re.compile(r"\b(mystic|mystical|spirit|cosmic|dimension|astral|god|soul|meditat|enlighten|guru|chakra|temple|vortex|karma|yog)\b", re.I)),
    ("music", "Music & Jazz", re.compile(r"\b(jazz|music|song|tape|mixtape|cassette|guitar|piano|drum|band|beat|melody|432\s*hz|freq|sound)\b", re.I)),
    ("dreams", "Dreams", re.compile(r"\b(dream|lucid|sleep|nightmare|subconscious|vision|trance|astral)\b", re.I)),
)


def classify_vibes(title: str, raw_desc: str) -> list[str]:
    text = f"{title} {re.sub(r'<[^>]+>', ' ', raw_desc or '')}"
    return [key for key, _, pat in VIBES if pat.search(text)]


def write_episodes_index(
    repo_root: Path,
    eps: list[dict],
    apple_map: dict[str, dict],
    desc_map: dict[str, str] | None = None,
) -> bool:
    total = len(eps)
    desc_map = desc_map or {}
    vibe_counts = {key: 0 for key, _, _ in VIBES}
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
        raw_desc = desc_map.get(ep.get("guid") or "") or excerpt
        tags = classify_vibes(title, raw_desc)
        for tag in tags:
            vibe_counts[tag] += 1
        tags_attr = " ".join(tags)

        audio = ep.get("audio") or ""
        link = ep.get("link") or ""
        apple = apple_map.get(ep.get("guid") or "")

        pills = []
        if audio:
            pills.append(
                f'<li><button type="button" class="ep-play-btn" '
                f'data-play-src="{html.escape(audio, quote=True)}" '
                f'data-play-title="{t_esc}" data-play-num="{num_str}" '
                f'data-play-url="{ep_url}" data-play-slug="{html.escape(slug, quote=True)}" '
                f'aria-label="Play &ldquo;{t_esc}&rdquo; inline">▶ Play</button></li>'
            )
        if link:
            pills.append(
                f'<li><a href="{html.escape(link, quote=True)}" '
                f'aria-label="Listen to &ldquo;{t_esc}&rdquo; on Spotify" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Spotify</a></li>'
            )
        if apple and apple.get("apple_id") and apple.get("slug"):
            a_url = f'https://podcasts.apple.com/us/podcast/{apple["slug"]}/id1663479533?i={apple["apple_id"]}&uo=4'
            pills.append(
                f'<li><a href="{html.escape(a_url, quote=True)}" '
                f'aria-label="Listen to &ldquo;{t_esc}&rdquo; on Apple Podcasts" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Apple Podcasts</a></li>'
            )
        pills_html = f'<ul class="ep-platforms" aria-label="Listen on">{"".join(pills)}</ul>' if pills else ""
        search_txt = html.escape(f"{num_str} {ep_num} {title} {excerpt} {date_str}".lower(), quote=True)
        rows.append(
            f'<li class="episode" data-ep-search="{search_txt}" data-ep-tags="{tags_attr}">'
            f'<span class="ep-no">№&nbsp;{num_str}</span>'
            f'<div class="ep-body"><h2 class="ep-title"><a href="{ep_url}">{t_esc}</a></h2>'
            f'<p class="ep-meta">{html.escape(date_str)} · {html.escape(dur_str)}</p>'
            f'{excerpt_html}{pills_html}</div></li>'
        )

    chips = [
        f'<button type="button" class="vibe-chip" data-vibe="all" aria-pressed="true">All ({total})</button>'
    ]
    for key, label, _ in VIBES:
        chips.append(
            f'<button type="button" class="vibe-chip" data-vibe="{key}" aria-pressed="false">'
            f'{html.escape(label)} ({vibe_counts[key]})</button>'
        )

    desc_txt = f"Complete archive of all {total} transmissions from Beatniks, Bumtrips, Bullshit — field-recorded in Berlin and Santa Cruz."
    d_esc = html.escape(desc_txt, quote=True)
    og_img = html.escape(DEFAULT_OG_IMG, quote=True)
    ld = json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": f"All {total} Episodes — Beatniks, Bumtrips, Bullshit",
        "description": desc_txt,
        "url": f"{SITE_URL}/episodes/",
        "numberOfItems": total,
        "isPartOf": {"@type": "PodcastSeries", "name": "Beatniks, Bumtrips, Bullshit", "url": f"{SITE_URL}/"},
    }, ensure_ascii=False).replace("</", "<\\/")

    head_common = render_head_common("../", repo_root)
    header = render_header("../")
    mini = render_mini_player("./")
    footer = render_footer(
        '<a href="../">Beatniks, Bumtrips, Bullshit</a> · '
        'Built &amp; managed by <a href="https://studio2201.com" rel="noopener">studio2201</a> · '
        f'<a href="{RSS_FEED}">RSS</a> · '
        '<a href="https://github.com/bumtrips/beatniks-bumtrips-bullshit">source</a>'
    )
    script_tag = render_script_tag("../", repo_root)

    page = (
        f'<!doctype html><html lang="en"><head><meta charset="utf-8" />'
        f'<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" />'
        f'<title>All {total} Episodes — Beatniks, Bumtrips, Bullshit</title>'
        f'<meta name="description" content="{d_esc}" />'
        f'<meta property="og:type" content="website" />'
        f'<meta property="og:title" content="All {total} Episodes — Beatniks, Bumtrips, Bullshit" />'
        f'<meta property="og:description" content="{d_esc}" />'
        f'<meta property="og:image" content="{og_img}" />'
        f'<meta property="og:image:width" content="1200" />'
        f'<meta property="og:image:height" content="630" />'
        f'<meta property="og:url" content="{SITE_URL}/episodes/" />'
        f'<meta property="og:site_name" content="Beatniks, Bumtrips, Bullshit" />'
        f'<meta name="twitter:card" content="summary_large_image" />'
        f'<meta name="twitter:title" content="All {total} Episodes — Beatniks, Bumtrips, Bullshit" />'
        f'<meta name="twitter:description" content="{d_esc}" />'
        f'<meta name="twitter:image" content="{og_img}" />'
        f'<link rel="canonical" href="{SITE_URL}/episodes/" />'
        f'<script type="application/ld+json">{ld}</script>'
        f'{head_common}</head><body data-root="../" data-ep-count="{total}">\n'
        f'{header}'
        f'<main id="main" class="ep-page"><div class="wrap"><nav class="ep-breadcrumb" aria-label="Breadcrumb"><a href="../">← Back to bumtrips.com</a></nav>\n'
        f'<p class="eyebrow">Full archive</p><h1 class="display sm">All {total} transmissions.</h1>\n'
        f'<div class="hub-toolbar">'
        f'<label class="sr-only" for="episodes-filter">Filter all {total} episodes</label>'
        f'<input type="search" id="episodes-filter" class="archive-search" data-static-filter="#episodes-hub-list" placeholder="Filter {total} episodes by title, topic, date, or number…" autocomplete="off" />'
        f'<button type="button" class="btn btn-ghost hub-drift-btn" data-drift-btn>⚡ Drift (Random)</button>'
        f'</div>\n'
        f'<div class="vibe-chips" role="group" aria-label="Filter by vibe">{"".join(chips)}</div>\n'
        f'<p id="episodes-filter-status" class="archive-status" role="status" aria-live="polite">Showing all {total} episodes.</p>\n'
        f'<ol id="episodes-hub-list" class="episode-list" role="list" data-ep-count="{total}">\n'
        f'{"".join(rows)}\n</ol></div></main>\n'
        f'{mini}{footer}{script_tag}</body></html>\n'
    )
    out = repo_root / "episodes" / "index.html"
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.exists() and out.read_text(encoding="utf-8") == page:
        return False
    out.write_text(page, encoding="utf-8")
    return True
