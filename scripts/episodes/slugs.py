"""slugs.py — deterministic, collision-safe episode URL slugs."""

from __future__ import annotations

import re


def slugify(title: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (title or "").lower()).strip("-")
    return slug or "episode"


def assign_slugs(eps: list[dict]) -> list[str]:
    """Assign unique URL slugs from oldest -> newest so URLs stay stable."""
    total = len(eps)
    out = [""] * total
    used: set[str] = set()
    for idx in range(total - 1, -1, -1):
        ep_num = total - idx
        base = slugify(eps[idx].get("title") or "")
        if base not in used:
            slug = base
        else:
            slug = f"{base}-{ep_num}"
        used.add(slug)
        out[idx] = slug
        eps[idx]["slug"] = slug
    return out
