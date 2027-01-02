#!/usr/bin/env python3
"""
Refresh the auto-managed episode list, static /episodes/<slug>/ pages,
and full sitemap.xml from the live Anchor.fm RSS + iTunes Lookup API.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from episodes import (
    EPCOUNT_CLOSE,
    EPCOUNT_OPEN,
    EPISODES_END,
    EPISODES_START,
    MARQUEE_CLOSE,
    MARQUEE_OPEN,
    N_EPISODES,
)
from episodes.chrome import write_404_page
from episodes.index_page import write_episodes_index
from episodes.pages import generate_all, write_sitemap
from episodes.regions import (
    _norm,
    extract_inline,
    extract_region,
    replace_inline,
    replace_region,
)
from episodes.related import compute_related
from episodes.render import render_episodes_block, render_marquee_items
from episodes.slugs import assign_slugs


REPO_ROOT = Path(__file__).resolve().parent.parent
FETCHER_DIR = REPO_ROOT / "scripts" / "episodes-fetcher"
FETCHER_BIN = FETCHER_DIR / "target" / "release" / "episodes-fetcher"
PARSED_PATH = REPO_ROOT / "data" / "parsed_episodes.json"
DESC_PATH = REPO_ROOT / "data" / "episode_descriptions.json"
APPLE_PATH = REPO_ROOT / "data" / "apple_episode_ids.json"


def run_fetcher() -> None:
    if FETCHER_BIN.exists() and os.access(FETCHER_BIN, os.X_OK):
        cmd = [str(FETCHER_BIN), str(REPO_ROOT)]
    else:
        cmd = [
            "cargo", "run", "--release", "--quiet",
            "--manifest-path", str(FETCHER_DIR / "Cargo.toml"),
            "--", str(REPO_ROOT),
        ]
    r = subprocess.run(cmd, check=False)
    if r.returncode != 0:
        sys.stderr.write("error: episodes-fetcher (Rust) failed\n")
        sys.exit(r.returncode or 1)


def load_json(path: Path) -> object:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def main() -> int:
    args = sys.argv[1:]
    no_fetch = False
    if "--no-fetch" in args:
        no_fetch = True
        args = [a for a in args if a != "--no-fetch"]
    index_path = args[0] if args else "index.src.html"
    if not os.path.exists(index_path):
        print(f"error: {index_path} not found", file=sys.stderr)
        return 2

    if not no_fetch:
        run_fetcher()

    if not PARSED_PATH.exists():
        print("error: data/parsed_episodes.json missing after fetch", file=sys.stderr)
        return 3

    parsed = load_json(PARSED_PATH)
    eps = parsed.get("episodes") or []
    if not eps:
        print("error: feed parsed but no episodes found", file=sys.stderr)
        return 3

    assign_slugs(eps)
    total = len(eps)
    latest = eps[:N_EPISODES]
    cached = load_json(APPLE_PATH) if APPLE_PATH.exists() else {}
    desc_map = load_json(DESC_PATH) if DESC_PATH.exists() else {}

    with open(index_path, "r", encoding="utf-8") as f:
        original = f.read()

    new_ep_block = render_episodes_block(latest, total, cached)
    new_marquee = render_marquee_items(eps[:12])
    new_epcount = str(total)

    cur_ep_block = _norm(extract_region(original, EPISODES_START, EPISODES_END)) if EPISODES_START in original else None
    cur_marquee = _norm(extract_inline(original, MARQUEE_OPEN, MARQUEE_CLOSE)) if MARQUEE_OPEN in original else None
    cur_epcount = _norm(extract_inline(original, EPCOUNT_OPEN, EPCOUNT_CLOSE)) if EPCOUNT_OPEN in original else None

    content_changed = (
        (cur_ep_block is not None and _norm(new_ep_block) != cur_ep_block) or
        (cur_marquee is not None and _norm(new_marquee) != cur_marquee) or
        (cur_epcount is not None and _norm(new_epcount) != cur_epcount)
    )

    if content_changed:
        new_text = replace_region(original, EPISODES_START, EPISODES_END, new_ep_block)
        new_text = replace_inline(new_text, EPCOUNT_OPEN, EPCOUNT_CLOSE, new_epcount)
        new_text = replace_inline(new_text, MARQUEE_OPEN, MARQUEE_CLOSE, new_marquee)
        if new_text != original:
            with open(index_path, "w", encoding="utf-8") as f:
                f.write(new_text)
            print(f"updated index: {total} episodes, {len(latest)} shown")
    else:
        print(f"index unchanged ({total} episodes)")

    related_map = compute_related(eps, desc_map, k=3)
    written, unchanged, pruned = generate_all(REPO_ROOT, eps, desc_map, cached, related_map)
    hub_changed = write_episodes_index(REPO_ROOT, eps, cached, desc_map)
    sm_changed = write_sitemap(REPO_ROOT, eps)
    err_changed = write_404_page(REPO_ROOT, eps[0]["slug"], total)
    print(f"pages: {written} written, {unchanged} unchanged, {pruned} pruned; hub={hub_changed}; sitemap={sm_changed}; 404={err_changed}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
