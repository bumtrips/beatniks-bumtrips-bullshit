"""sanitize.py — allowlist HTML sanitizer and excerpt helper for RSS show notes."""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser

ALLOWED_TAGS = {"p", "br", "ul", "ol", "li", "strong", "b", "em", "i", "blockquote", "a"}
VOID_TAGS = {"br"}
SKIP_CONTENT_TAGS = {"script", "style", "iframe", "object"}
URL_PAT = re.compile(r"(https?://[^\s<>\"')]+)")


def _linkify_text(text: str) -> str:
    parts = URL_PAT.split(text)
    out = []
    for i, part in enumerate(parts):
        if i % 2 == 1:
            url = part.rstrip(".,;:!?")
            trail = part[len(url):]
            esc = html.escape(url, quote=True)
            out.append(f'<a href="{esc}" rel="noopener noreferrer">{html.escape(url)}</a>{html.escape(trail)}')
        else:
            out.append(html.escape(part))
    return "".join(out)


class _ShowNotesParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.out: list[str] = []
        self.stack: list[str] = []
        self.skip_depth = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if t in SKIP_CONTENT_TAGS:
            self.skip_depth += 1
            return
        if self.skip_depth > 0 or t not in ALLOWED_TAGS:
            return
        if t == "a":
            href = ""
            for k, v in attrs:
                if k.lower() == "href" and v:
                    cand = v.strip()
                    if cand.startswith(("http://", "https://")):
                        href = cand
                    break
            if not href:
                return
            self.out.append(f'<a href="{html.escape(href, quote=True)}" rel="noopener noreferrer">')
            self.stack.append(t)
        elif t in VOID_TAGS:
            self.out.append(f"<{t} />")
        else:
            self.out.append(f"<{t}>")
            self.stack.append(t)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t in SKIP_CONTENT_TAGS:
            if self.skip_depth > 0:
                self.skip_depth -= 1
            return
        if self.skip_depth > 0 or t not in ALLOWED_TAGS or t in VOID_TAGS:
            return
        if t in self.stack:
            while self.stack:
                top = self.stack.pop()
                self.out.append(f"</{top}>")
                if top == t:
                    break

    def handle_data(self, data: str) -> None:
        if self.skip_depth > 0 or not data:
            return
        if "a" in self.stack:
            self.out.append(html.escape(data))
        else:
            self.out.append(_linkify_text(data))

    def finish(self) -> str:
        while self.stack:
            self.out.append(f"</{self.stack.pop()}>")
        return "".join(self.out)


def sanitize_description(raw: str) -> str:
    raw = (raw or "").strip()
    if not raw:
        return "<p>No show notes provided for this transmission.</p>"
    if "<" not in raw:
        paras = [f"<p>{_linkify_text(p.strip())}</p>" for p in re.split(r"\n\s*\n", raw) if p.strip()]
        return "\n".join(paras) if paras else "<p>No show notes provided for this transmission.</p>"

    parser = _ShowNotesParser()
    parser.feed(raw)
    parser.close()
    cleaned = parser.finish()
    # Strip Anchor's empty spacer paragraphs (<p><br /></p>, <p>&nbsp;</p>, etc.)
    cleaned = re.sub(r"<p>(?:\s|<br\s*/?>|&nbsp;|\xa0)*</p>", "", cleaned, flags=re.I)
    cleaned = re.sub(r"(?:<br\s*/?>\s*){3,}", "<br /><br />", cleaned, flags=re.I)
    cleaned = cleaned.strip()
    if not cleaned:
        return "<p>No show notes provided for this transmission.</p>"
    if not cleaned.startswith("<p>") and "<p>" not in cleaned:
        cleaned = f"<p>{cleaned}</p>"
    return cleaned


def plain_excerpt(raw: str, max_len: int = 160) -> str:
    text = re.sub(r"<[^>]+>", " ", raw or "")
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len]
    if " " in cut[max_len // 2:]:
        cut = cut.rsplit(" ", 1)[0]
    return cut.rstrip(".,;:") + "…"
