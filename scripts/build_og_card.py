#!/usr/bin/env python3
"""Build the Open Graph preview card for bumtrips.com (assets/og-card.png, 1200x630)."""

from __future__ import annotations

import argparse
import io
import os
import sys
import urllib.request
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_ARTWORK = ROOT / "assets" / "artwork.jpg"
DEFAULT_ARTWORK_URL = (
    "https://d3t3ozftmdmh3i.cloudfront.net/staging/"
    "podcast_uploaded_nologo/11341123/11341123-1760427162342-5380602ccd3b7.jpg"
)
OUTPUT = ROOT / "assets" / "og-card.png"

W, H = 1200, 630

BG = (11, 11, 11, 255)
FG = (245, 245, 240, 255)
FG_MUTE = (182, 182, 172, 255)
ACID = (200, 255, 0, 255)
MAGENTA = (255, 62, 165, 255)
LINE = (68, 68, 68, 255)

FONT_CANDIDATES = {
    "display": [
        "/usr/share/fonts/abattis-cantarell-vf-fonts/Cantarell-VF.ttf",
        "/usr/share/fonts/google-carlito-fonts/Carlito-Bold.ttf",
        "/usr/share/fonts/abattis-cantarell-fonts/Cantarell-Bold.otf",
        "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
        "/usr/share/fonts/adwaita-sans-fonts/AdwaitaSans-Bold.ttf",
    ],
    "mono": [
        "/usr/share/fonts/dejavu-sans-mono-fonts/DejaVuSansMono-Bold.ttf",
        "/usr/share/fonts/liberation-mono-fonts/LiberationMono-Bold.ttf",
        "/usr/share/fonts/adwaita-mono-fonts/AdwaitaMono-Bold.ttf",
    ],
}


def load_font(kind: str, size: int) -> ImageFont.FreeTypeFont:
    for path in FONT_CANDIDATES[kind]:
        if os.path.exists(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def load_artwork(artwork_path: Path | None) -> Image.Image:
    if artwork_path and artwork_path.exists():
        return Image.open(artwork_path).convert("RGBA")
    if DEFAULT_ARTWORK.exists():
        return Image.open(DEFAULT_ARTWORK).convert("RGBA")
    req = urllib.request.Request(DEFAULT_ARTWORK_URL, headers={"User-Agent": "bbb-marketing/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        data = resp.read()
    return Image.open(io.BytesIO(data)).convert("RGBA")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artwork", type=Path, default=None, help="Optional local artwork image")
    args = parser.parse_args()

    try:
        artwork = load_artwork(args.artwork)
    except Exception as e:
        print(f"error: could not load artwork ({e})", file=sys.stderr)
        return 2

    base = Image.new("RGBA", (W, H), BG)

    # Subtle ambient radial glow composited cleanly in RGBA.
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse((W - 560, -220, W + 260, 440), fill=(200, 255, 0, 32))
    gd.ellipse((-220, H - 300, 520, H + 260), fill=(255, 62, 165, 32))
    glow = glow.filter(ImageFilter.GaussianBlur(120))
    base = Image.alpha_composite(base, glow)

    # Subtle CRT scanlines on dedicated RGBA layer (~4% white).
    scan = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(scan)
    for y in range(0, H, 3):
        sd.line([(0, y), (W, y)], fill=(255, 255, 255, 10), width=1)
    base = Image.alpha_composite(base, scan)

    draw = ImageDraw.Draw(base)

    # Top acid bar.
    draw.rectangle([(0, 0), (W, 6)], fill=ACID)

    # Right: clean square cover artwork with acid-green frame.
    left_pad = 64
    right_inset = 72
    art_size = 468
    art_x = W - right_inset - art_size
    art_y = (H - art_size) // 2

    side = min(artwork.width, artwork.height)
    cx = (artwork.width - side) // 2
    cy = (artwork.height - side) // 2
    art_sq = artwork.crop((cx, cy, cx + side, cy + side)).resize((art_size, art_size), Image.LANCZOS)
    base.paste(art_sq, (art_x, art_y), art_sq)
    draw.rectangle(
        [(art_x - 3, art_y - 3), (art_x + art_size + 2, art_y + art_size + 2)],
        outline=ACID,
        width=3,
    )

    # Left: dynamically sized BBB mark so text never clips.
    brand_font = load_font("mono", 28)
    mark_text = "BBB"
    mb = draw.textbbox((0, 0), mark_text, font=brand_font)
    mw, mh = mb[2] - mb[0], mb[3] - mb[1]
    pad_x, pad_y = 16, 12
    mark_w, mark_h = mw + pad_x * 2, max(52, mh + pad_y * 2)
    mark_x, mark_y = left_pad, 68
    draw.rounded_rectangle(
        [(mark_x, mark_y), (mark_x + mark_w, mark_y + mark_h)],
        radius=10,
        outline=ACID,
        width=3,
    )
    draw.text(
        (mark_x + (mark_w - mw) // 2 - mb[0], mark_y + (mark_h - mh) // 2 - mb[1]),
        mark_text,
        fill=ACID,
        font=brand_font,
    )

    brand_name_font = load_font("mono", 20)
    nb = draw.textbbox((0, 0), "BEATNIKS · BUMTRIPS · BULLSHIT", font=brand_name_font)
    nh = nb[3] - nb[1]
    draw.text(
        (mark_x + mark_w + 18, mark_y + (mark_h - nh) // 2 - nb[1]),
        "BEATNIKS · BUMTRIPS · BULLSHIT",
        fill=FG,
        font=brand_name_font,
    )

    eyebrow_font = load_font("mono", 19)
    draw.text((left_pad, 174), "A FIELD-RECORDED JOURNEY", fill=FG_MUTE, font=eyebrow_font)

    title_font = load_font("display", 94)
    line_y = 216
    for line, color in [
        ("BEATNIKS,", FG),
        ("BUMTRIPS,", ACID),
        ("BULLSHIT.", MAGENTA),
    ]:
        draw.text((left_pad, line_y), line, fill=color, font=title_font)
        tb = draw.textbbox((0, 0), line, font=title_font)
        line_y += (tb[3] - tb[1]) + 18

    tagline_font = load_font("mono", 23)
    draw.text((left_pad, line_y + 18), "your secret audio dose of acid.", fill=ACID, font=tagline_font)

    src_font = load_font("mono", 22)
    draw.text((left_pad, H - 72), "bumtrips.com", fill=FG_MUTE, font=src_font)
    draw.line([(0, H - 24), (W, H - 24)], fill=LINE, width=1)

    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    base.convert("RGB").save(OUTPUT, format="PNG", optimize=True)
    print(f"wrote {OUTPUT} ({OUTPUT.stat().st_size // 1024} KB, {W}x{H})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
