"""pages.py — generate static /episodes/<slug>/index.html pages & full sitemap.xml."""

from __future__ import annotations

import html
import json
import re
import shutil
from pathlib import Path

from .render import fmt_date, fmt_duration
from .sanitize import plain_excerpt, sanitize_description

RSS_FEED = "https://anchor.fm/s/4431c4ac/podcast/rss"
SITE_URL = "https://bumtrips.com"
DEFAULT_OG_IMG = f"{SITE_URL}/assets/og-card.png"


def iso_duration(dur: str) -> str | None:
    parts = (dur or "").strip().split(":")
    try:
        if len(parts) == 3:
            h, m, s = (int(p) for p in parts)
            return f"PT{h}H{m}M{s}S" if h else f"PT{m}M{s}S"
        if len(parts) == 2:
            m, s = (int(p) for p in parts)
            return f"PT{m}M{s}S"
    except ValueError:
        pass
    return None


def _json_ld(ep: dict, ep_num: int, slug: str, desc_plain: str, date_str: str, img_url: str) -> str:
    data: dict = {
        "@context": "https://schema.org",
        "@type": "PodcastEpisode",
        "name": ep.get("title") or "",
        "episodeNumber": ep_num,
        "datePublished": date_str if date_str != "—" else "",
        "description": desc_plain,
        "url": f"{SITE_URL}/episodes/{slug}/",
        "image": img_url,
        "partOfSeries": {"@type": "PodcastSeries", "name": "Beatniks, Bumtrips, Bullshit", "url": f"{SITE_URL}/"},
    }
    dur_iso = iso_duration(ep.get("duration") or "")
    if dur_iso:
        data["timeRequired"] = dur_iso
    if ep.get("audio"):
        data["associatedMedia"] = {
            "@type": "MediaObject",
            "contentUrl": ep["audio"],
            "encodingFormat": ep.get("audio_type") or "audio/mpeg",
        }
    return json.dumps(data, ensure_ascii=False).replace("</", "<\\/")


def render_episode_page(
    ep: dict,
    ep_num: int,
    total: int,
    slug: str,
    raw_desc: str,
    apple_entry: dict | None,
    prev_ep: tuple[str, str, int] | None,
    next_ep: tuple[str, str, int] | None,
    related: list[tuple[str, str, int]] | None = None,
) -> str:
    title = ep.get("title") or "(untitled)"
    t_esc = html.escape(title)
    date_str = fmt_date(ep.get("pub") or "")
    dur_str = fmt_duration(ep.get("duration") or "")
    canonical = f"{SITE_URL}/episodes/{slug}/"
    desc_plain = plain_excerpt(raw_desc, 155) or f"Episode № {ep_num} of Beatniks, Bumtrips, Bullshit."
    d_esc = html.escape(desc_plain, quote=True)
    img_url = (ep.get("image") or "").strip() or DEFAULT_OG_IMG
    img_esc = html.escape(img_url, quote=True)
    notes_html = sanitize_description(raw_desc)
    ld_json = _json_ld(ep, ep_num, slug, desc_plain, date_str, img_url)

    pills = []
    if ep.get("link"):
        pills.append(
            f'<li><a href="{html.escape(ep["link"], quote=True)}" rel="noopener">'
            f'<span class="ep-plat-dot" aria-hidden="true"></span>Spotify</a></li>'
        )
    if apple_entry and apple_entry.get("apple_id") and apple_entry.get("slug"):
        a_url = f'https://podcasts.apple.com/us/podcast/{apple_entry["slug"]}/id1663479533?i={apple_entry["apple_id"]}&uo=4'
        pills.append(
            f'<li><a href="{html.escape(a_url, quote=True)}" rel="noopener">'
            f'<span class="ep-plat-dot" aria-hidden="true"></span>Apple Podcasts</a></li>'
        )
    pills.append(f'<li><a href="{RSS_FEED}" rel="noopener"><span class="ep-plat-dot" aria-hidden="true"></span>RSS</a></li>')

    cover_html = ""
    if ep.get("image"):
        cover_html = f'<img class="ep-cover" src="{img_esc}" alt="Cover art for {t_esc}" loading="lazy" decoding="async" width="240" height="240" />'

    audio_html = ""
    if ep.get("audio"):
        audio_html = f'<audio class="ep-audio" controls preload="metadata" data-ep-audio aria-label="Play {t_esc}" src="{html.escape(ep["audio"], quote=True)}"></audio>'

    related_html = ""
    if related:
        rel_cards = "".join(
            f'<a class="ep-pager-link" href="../{r_slug}/">'
            f'<span class="ep-pager-dir">№&nbsp;{r_num:03d}</span>'
            f'<span class="ep-pager-title">{html.escape(r_title)}</span></a>'
            for r_slug, r_title, r_num in related
        )
        related_html = f'<section class="ep-related" aria-labelledby="related-title"><h2 id="related-title" class="eyebrow">Related transmissions</h2><div class="ep-related-grid">{rel_cards}</div></section>'

    pager_items = []
    if prev_ep:
        p_slug, p_title, p_num = prev_ep
        pager_items.append(
            f'<a class="ep-pager-link" href="../{p_slug}/">'
            f'<span class="ep-pager-dir">← Previous · №&nbsp;{p_num:03d}</span>'
            f'<span class="ep-pager-title">{html.escape(p_title)}</span></a>'
        )
    if next_ep:
        n_slug, n_title, n_num = next_ep
        pager_items.append(
            f'<a class="ep-pager-link ep-pager-next" href="../{n_slug}/">'
            f'<span class="ep-pager-dir">Next · №&nbsp;{n_num:03d} →</span>'
            f'<span class="ep-pager-title">{html.escape(n_title)}</span></a>'
        )
    pager_html = f'<nav class="ep-pager" aria-label="Episode navigation">{"".join(pager_items)}</nav>' if pager_items else ""

    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8" /><meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover" /><title>{t_esc} — № {ep_num} · Beatniks, Bumtrips, Bullshit</title><meta name="description" content="{d_esc}" /><meta name="theme-color" content="#0b0b0b" media="(prefers-color-scheme: dark)" /><meta name="theme-color" content="#f3eee2" media="(prefers-color-scheme: light)" /><meta name="color-scheme" content="dark light" /><meta property="og:type" content="article" /><meta property="og:title" content="{t_esc} — Beatniks, Bumtrips, Bullshit" /><meta property="og:description" content="{d_esc}" /><meta property="og:image" content="{img_esc}" /><meta property="og:url" content="{canonical}" /><meta property="og:site_name" content="Beatniks, Bumtrips, Bullshit" /><meta name="twitter:card" content="summary_large_image" /><meta name="twitter:title" content="{t_esc}" /><meta name="twitter:description" content="{d_esc}" /><meta name="twitter:image" content="{img_esc}" /><link rel="icon" type="image/svg+xml" href="../../assets/favicon.svg" /><link rel="icon" type="image/png" sizes="32x32" href="../../assets/favicon-32.png" /><link rel="apple-touch-icon" sizes="180x180" href="../../assets/apple-touch-icon.png" /><link rel="canonical" href="{canonical}" /><link rel="preconnect" href="https://fonts.googleapis.com" /><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin /><link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Big+Shoulders+Display:wght@700;900&family=Inter:wght@400&family=Space+Mono:wght@400;700&display=swap" /><link rel="alternate" type="application/rss+xml" title="Beatniks, Bumtrips, Bullshit" href="{RSS_FEED}" /><script type="application/ld+json">{ld_json}</script><link rel="stylesheet" href="../../styles.min.css" /></head><body>
<a class="skip-link" href="#main">Skip to content</a>
<div class="scanlines" aria-hidden="true"></div><div class="transmission-glitch" aria-hidden="true"></div><div class="acid-invert" aria-hidden="true"></div>
<header class="site-header" role="banner"><div class="wrap header-wrap"><a class="brand" href="../../" aria-label="Beatniks, Bumtrips, Bullshit — home"><span class="brand-mark" aria-hidden="true">BBB</span><span class="brand-name">Beatniks · Bumtrips · Bullshit</span></a><span class="dial"><span class="rec-dot" aria-hidden="true"></span><span class="dial-proof" id="dial-proof">SPOTIFY ★5.0 · 9 RATINGS</span></span><div class="header-controls"><button type="button" id="theme-auto" class="theme-auto-btn" aria-pressed="true" aria-label="Auto theme rotation and flashes: on — click to lock">AUTO</button><button type="button" id="theme-cycle" class="theme-cycle-btn" aria-label="Theme: cyber — cycle to next theme" title="Theme: cyber — cycle to next theme">↻</button></div></div></header>
<main id="main" class="ep-page"><div class="wrap narrow">
<nav class="ep-breadcrumb" aria-label="Breadcrumb"><a href="../">← All {total} episodes</a> · <a href="../../">Home</a></nav>
<header class="ep-hero-grid"><div class="ep-hero-head"><p class="eyebrow">Transmission №&nbsp;{ep_num:03d} · {html.escape(date_str)} · {html.escape(dur_str)}</p><h1 class="display sm">{t_esc}</h1></div>{cover_html}</header>
<section class="ep-player-card" aria-label="Listen and share">{audio_html}<div class="ep-actions"><button type="button" class="btn btn-ghost ep-copy-btn" data-copy-link>Copy link</button><button type="button" class="btn btn-ghost ep-copy-btn" data-copy-time disabled>Copy at time</button><span class="ep-copy-status" role="status" aria-live="polite"></span></div><ul class="ep-platforms" aria-label="Listen on">{"".join(pills)}</ul></section>
<section class="ep-notes" aria-labelledby="notes-title"><h2 id="notes-title" class="eyebrow">Show notes</h2><div class="prose">{notes_html}</div></section>
{related_html}
{pager_html}
</div></main>
<footer class="site-footer" role="contentinfo"><div class="wrap footer-wrap"><p class="credit"><a href="../../">Beatniks, Bumtrips, Bullshit</a> · <a href="../">All episodes</a> · Built &amp; managed by <a href="https://studio2201.com" rel="noopener">studio2201</a> · <a href="https://github.com/bumtrips/beatniks-bumtrips-bullshit">source</a></p></div></footer>
<script defer src="../../js/app.min.js"></script></body></html>
"""


def generate_all(
    repo_root: Path,
    eps: list[dict],
    desc_map: dict[str, str],
    apple_map: dict[str, dict],
    related_map: dict[str, list[tuple[str, str, int]]] | None = None,
) -> tuple[int, int, int]:
    ep_root = repo_root / "episodes"
    ep_root.mkdir(exist_ok=True)
    total = len(eps)
    written = unchanged = pruned = 0
    keep_dirs: set[str] = set()

    for idx, ep in enumerate(eps):
        ep_num = total - idx
        slug = ep["slug"]
        keep_dirs.add(slug)
        prev_ep = (eps[idx + 1]["slug"], eps[idx + 1].get("title") or "", total - (idx + 1)) if idx + 1 < total else None
        next_ep = (eps[idx - 1]["slug"], eps[idx - 1].get("title") or "", total - (idx - 1)) if idx > 0 else None
        guid = ep.get("guid") or ""
        raw_desc = desc_map.get(guid) or ep.get("excerpt") or ""
        apple_entry = apple_map.get(guid)
        related = (related_map or {}).get(guid or slug)
        page_html = render_episode_page(ep, ep_num, total, slug, raw_desc, apple_entry, prev_ep, next_ep, related)

        out_dir = ep_root / slug
        out_dir.mkdir(parents=True, exist_ok=True)
        out_file = out_dir / "index.html"
        if out_file.exists() and out_file.read_text(encoding="utf-8") == page_html:
            unchanged += 1
        else:
            out_file.write_text(page_html, encoding="utf-8")
            written += 1

    for child in ep_root.iterdir():
        if child.is_dir() and child.name not in keep_dirs:
            shutil.rmtree(child)
            pruned += 1
    return written, unchanged, pruned


def write_sitemap(repo_root: Path, eps: list[dict]) -> bool:
    latest_date = fmt_date(eps[0].get("pub") or "") if eps else ""
    home_mod = f"\n    <lastmod>{latest_date}</lastmod>" if re.match(r"^\d{4}-\d{2}-\d{2}$", latest_date) else ""
    urls = [
        f"  <url>\n    <loc>{SITE_URL}/</loc>{home_mod}\n    <changefreq>daily</changefreq>\n    <priority>1.0</priority>\n  </url>",
        f"  <url>\n    <loc>{SITE_URL}/episodes/</loc>{home_mod}\n    <changefreq>daily</changefreq>\n    <priority>0.9</priority>\n  </url>",
    ]
    for ep in eps:
        d = fmt_date(ep.get("pub") or "")
        lastmod = f"\n    <lastmod>{d}</lastmod>" if re.match(r"^\d{4}-\d{2}-\d{2}$", d) else ""
        urls.append(
            f"  <url>\n    <loc>{SITE_URL}/episodes/{ep['slug']}/</loc>{lastmod}\n"
            f"    <changefreq>monthly</changefreq>\n    <priority>0.8</priority>\n  </url>"
        )
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    sm_path = repo_root / "sitemap.xml"
    if sm_path.exists() and sm_path.read_text(encoding="utf-8") == xml:
        return False
    sm_path.write_text(xml, encoding="utf-8")
    return True
