"""render.py — HTML block + marquee string rendering for episodes."""

from __future__ import annotations

import html
import re
from datetime import timezone
from email.utils import parsedate_to_datetime

from .slugs import slugify


def fmt_date(pub: str) -> str:
    if not pub:
        return "—"
    try:
        dt = parsedate_to_datetime(pub).astimezone(timezone.utc)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return pub[:10] or "—"


def fmt_duration(dur: str) -> str:
    if not dur:
        return "—"
    parts = dur.split(":")
    try:
        if len(parts) == 3:
            h, m, _ = (int(p) for p in parts)
            return f"{h}h {m:02d}m"
        if len(parts) == 2:
            m, s = (int(p) for p in parts)
            return f"{m}:{s:02d}"
    except ValueError:
        pass
    return dur


def render_episodes_block(eps: list[dict], total: int, apple_map: dict[str, dict]) -> str:
    rows = []
    for i, ep in enumerate(eps, start=1):
        ep_num = total - i + 1
        num_str = f"{ep_num:03d}"
        slug = ep.get("slug") or slugify(ep.get("title") or "")
        ep_url = f"episodes/{slug}/"
        apple = apple_map.get(ep.get("guid") or "")
        spotify_url = ep.get("link") or ""
        audio_url = ep.get("audio") or ""
        title_esc = html.escape(ep.get("title") or "(untitled)")
        excerpt = (ep.get("excerpt") or "").strip()
        excerpt_html = f'<p class="ep-excerpt">{html.escape(excerpt)}</p>' if excerpt else ""

        platforms = []
        if audio_url:
            platforms.append(
                f'<li><button type="button" class="ep-play-btn" '
                f'data-play-src="{html.escape(audio_url, quote=True)}" '
                f'data-play-title="{title_esc}" data-play-num="{num_str}" '
                f'data-play-url="{ep_url}" data-play-slug="{html.escape(slug, quote=True)}" '
                f'aria-label="Play &ldquo;{title_esc}&rdquo; inline">▶ Play</button></li>'
            )
        if spotify_url:
            platforms.append(
                f'<li><a href="{html.escape(spotify_url, quote=True)}" '
                f'aria-label="Listen to &ldquo;{title_esc}&rdquo; on Spotify" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Spotify</a></li>'
            )
        if apple and apple.get("apple_id") and apple.get("slug"):
            apple_url = (
                f"https://podcasts.apple.com/us/podcast/{apple['slug']}/id1663479533"
                f"?i={apple['apple_id']}&uo=4"
            )
            platforms.append(
                f'<li><a href="{html.escape(apple_url, quote=True)}" '
                f'aria-label="Listen to &ldquo;{title_esc}&rdquo; on Apple Podcasts" rel="noopener">'
                f'<span class="ep-plat-dot" aria-hidden="true"></span>Apple Podcasts</a></li>'
            )
        platforms_html = f'<ul class="ep-platforms" aria-label="Listen on">{"".join(platforms)}</ul>' if platforms else ""

        rows.append(
            f'          <li class="episode">'
            f'<span class="ep-no">№&nbsp;{num_str}</span>'
            f'<div class="ep-body">'
            f'<h3 class="ep-title"><a href="{ep_url}">{title_esc}</a></h3>'
            f'<p class="ep-meta">{html.escape(fmt_date(ep["pub"]))} · {html.escape(fmt_duration(ep["duration"]))}</p>'
            f'{excerpt_html}{platforms_html}</div></li>'
        )
    items = "\n".join(rows)
    return (
        f'        <ol class="episode-list" role="list" data-ep-count="{total}">\n'
        f'{items}\n'
        f'        </ol>\n\n'
        f'        <p class="ep-more">\n'
        f'          {total} episodes and counting. <a href="episodes/">Browse the full {total}-episode index</a>, <a href="https://anchor.fm/s/4431c4ac/podcast/rss">subscribe via RSS</a>, or open the <a href="https://open.spotify.com/show/43GiaQy9E5rkp6LfzXrvAM">Spotify archive</a>.\n'
        f'        </p>'
    )


def render_marquee_items(eps: list[dict]) -> str:
    joined = " · ".join(html.escape(ep["title"]) for ep in eps)
    return (
        f'<span class="marquee-text">{joined}</span>'
        f'<span class="marquee-text" aria-hidden="true">{joined}</span>'
    )
