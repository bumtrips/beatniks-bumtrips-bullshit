"""related.py — TF-IDF topic matcher for Related Transmissions links."""

from __future__ import annotations

import math
import re
from collections import Counter

STOPWORDS = {
    "about", "after", "again", "against", "almost", "along", "also", "always",
    "anchor", "another", "around", "because", "been", "before", "being",
    "between", "both", "bullshit", "bumtrips", "beatniks", "could", "episode",
    "episodes", "every", "first", "from", "have", "here", "http", "https",
    "into", "jedidiah", "just", "like", "listen", "more", "most", "much",
    "notes", "only", "open", "other", "over", "podcast", "podcasts", "really",
    "said", "same", "sean", "show", "some", "spotify", "such", "than", "that",
    "their", "them", "then", "there", "these", "they", "thing", "things",
    "this", "those", "through", "time", "very", "want", "what", "when",
    "where", "which", "while", "with", "would", "your",
}

TOK_PAT = re.compile(r"[a-z]{4,}")


def _tokens(text: str) -> list[str]:
    return [t for t in TOK_PAT.findall((text or "").lower()) if t not in STOPWORDS]


def compute_related(
    eps: list[dict],
    desc_map: dict[str, str],
    k: int = 3,
) -> dict[str, list[tuple[str, str, int]]]:
    """Return { guid_or_slug -> [(slug, title, ep_num), ...] } of top k matches."""
    n = len(eps)
    if n <= 3:
        return {}

    docs: list[Counter[str]] = []
    df: Counter[str] = Counter()
    for ep in eps:
        weights: Counter[str] = Counter()
        for t in _tokens(ep.get("title") or ""):
            weights[t] += 2.5
        body = desc_map.get(ep.get("guid") or "") or ep.get("excerpt") or ""
        body_clean = re.sub(r"<[^>]+>", " ", body)
        for t in _tokens(body_clean):
            weights[t] += 1.0
        for t in weights:
            df[t] += 1
        docs.append(weights)

    idf = {t: math.log((n + 1.0) / (c + 1.0)) + 1.0 for t, c in df.items()}
    vecs: list[dict[str, float]] = []
    norms: list[float] = []
    for w in docs:
        v = {t: wt * idf[t] for t, wt in w.items()}
        norm = math.sqrt(sum(x * x for x in v.values())) or 1.0
        vecs.append(v)
        norms.append(norm)

    out: dict[str, list[tuple[str, str, int]]] = {}
    for i, ep in enumerate(eps):
        vi, ni = vecs[i], norms[i]
        scored: list[tuple[float, int]] = []
        for j in range(n):
            if j == i or j == i - 1 or j == i + 1:
                continue
            vj = vecs[j]
            dot = sum(val * vj[t] for t, val in vi.items() if t in vj)
            if dot > 0.0:
                scored.append((dot / (ni * norms[j]), j))
        scored.sort(key=lambda x: (-x[0], x[1]))
        chosen = [j for _, j in scored[:k]]
        excluded = {i, (i - 1) % n, (i + 1) % n, *chosen}
        step = 2
        while len(chosen) < k and len(excluded) < n:
            cand = (i + step) % n
            if cand not in excluded:
                chosen.append(cand)
                excluded.add(cand)
            step += 1
        picks = [
            (eps[j]["slug"], eps[j].get("title") or "", n - j)
            for j in chosen[:k]
        ]
        key = ep.get("guid") or ep["slug"]
        out[key] = picks
    return out
