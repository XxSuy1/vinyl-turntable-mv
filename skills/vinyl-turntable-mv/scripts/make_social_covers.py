#!/usr/bin/env python3
"""Generate lossless 4:3 horizontal, 3:4 vertical profile & 9:16 vertical feed social covers.

Design principles distilled from short-video music publishing:
- Horizontal cover: strictly **4:3 (1920x1440)** — produces both a cinema-framed variant
  (preserving 100% uncropped 16:9 render width) and a full-bleed variant.
- Vertical profile grid cover: **3:4 (1242x1656)** with giant high-contrast artist stamp and
  2-line song title filling the lower block for instant 3-column mobile thumbnail recognition.
- Full-screen vertical cover: **9:16 (1080x1920)** with bottom UI safe margin.
- Clean covers by default: no creator watermark stamped onto song covers (creator mark stays
  subtly integrated inside the 3D scene instead).

Usage:
    python make_social_covers.py \
        --hero ./frames/f2220.png \
        --strip ./frames/f0870.png ./frames/f1560.png ./frames/f2640.png \
        --strip-labels "ACT I" "ACT II" "ACT III" \
        --artist "ARTIST" --song-line1 "MIDNIGHT" --song-line2 "MELODY" \
        --tagline "3D MINIATURE TURNTABLE MV" --badge "8-CAM CUT" \
        --out-dir ./social_covers
"""

from __future__ import annotations

import argparse
from pathlib import Path
from typing import List, Optional, Sequence, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

BG_OBSIDIAN = (11, 11, 13)
GOLD_BRIGHT = (234, 204, 138)
GOLD_LINE = (154, 127, 78)
GOLD_BRACKET = (218, 186, 118)
CRIMSON = (188, 38, 34)
CRIMSON_RIM = (224, 72, 62)
IVORY = (248, 242, 229)


def _resolve_font(custom_path: Optional[Path], size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates: List[Path] = []
    if custom_path is not None:
        candidates.append(custom_path)
    # Cross-platform system font fallbacks (Windows / macOS / Linux)
    if bold:
        candidates.extend([
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
            Path("/System/Library/Fonts/PingFang.ttc"),
            Path("C:/Windows/Fonts/msyhbd.ttc"),
            Path("C:/Windows/Fonts/arialbd.ttf"),
        ])
    else:
        candidates.extend([
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"),
            Path("/System/Library/Fonts/PingFang.ttc"),
            Path("C:/Windows/Fonts/msyh.ttc"),
            Path("C:/Windows/Fonts/arial.ttf"),
        ])
    for p in candidates:
        if p.is_file():
            try:
                return ImageFont.truetype(str(p), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _text_size(draw: ImageDraw.ImageDraw, text: str, font) -> Tuple[int, int]:
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    return r - l, b - t


def _draw_text(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[float, float],
    text: str,
    font,
    fill: Tuple[int, ...],
    anchor_x: str = "left",
    anchor_y: str = "top",
    shadow: Optional[Tuple[int, int, Tuple[int, ...]]] = None,
) -> None:
    l, t, r, b = draw.textbbox((0, 0), text, font=font)
    w, h = r - l, b - t
    x, y = xy
    if anchor_x == "center":
        x -= w / 2.0
    elif anchor_x == "right":
        x -= w
    if anchor_y == "center":
        y -= h / 2.0
    elif anchor_y == "bottom":
        y -= h
    px, py = int(round(x - l)), int(round(y - t))
    if shadow is not None:
        sx, sy, sf = shadow
        draw.text((px + sx, py + sy), text, font=font, fill=sf)
    draw.text((px, py), text, font=font, fill=fill)


def _fit_crop(img: Image.Image, tw: int, th: int) -> Image.Image:
    sw, sh = img.size
    src_ar, dst_ar = sw / float(sh), tw / float(th)
    if abs(src_ar - dst_ar) < 1e-3:
        return img.resize((tw, th), Image.Resampling.LANCZOS)
    if src_ar > dst_ar:
        nw = int(round(sh * dst_ar))
        x0 = (sw - nw) // 2
        img = img.crop((x0, 0, x0 + nw, sh))
    else:
        nh = int(round(sw / dst_ar))
        y0 = (sh - nh) // 2
        img = img.crop((0, y0, sw, y0 + nh))
    return img.resize((tw, th), Image.Resampling.LANCZOS)


def _make_canvas(w: int, h: int, glow_cy: float = 0.36) -> Image.Image:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dist2 = ((xx - w * 0.5) / (w * 0.62)) ** 2 + ((yy - h * glow_cy) / (h * 0.42)) ** 2
    glow = np.exp(-dist2 * 1.8)
    arr = np.zeros((h, w, 3), dtype=np.float32)
    arr[:, :, 0] = BG_OBSIDIAN[0] + glow * 20.0
    arr[:, :, 1] = BG_OBSIDIAN[1] + glow * 13.0
    arr[:, :, 2] = BG_OBSIDIAN[2] + glow * 7.0
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")


def _draw_deco_frame(canvas: Image.Image, margin: int, line_w: int = 2, bracket_len: int = 32, bracket_w: int = 3) -> None:
    w, h = canvas.size
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = margin, margin, w - margin, h - margin
    d.rectangle([x0, y0, x1, y1], outline=(*GOLD_LINE, 155), width=line_w)
    bc = (*GOLD_BRACKET, 240)
    for seg in (
        ((x0, y0), (x0 + bracket_len, y0)), ((x0, y0), (x0, y0 + bracket_len)),
        ((x1 - bracket_len, y0), (x1, y0)), ((x1, y0), (x1, y0 + bracket_len)),
        ((x0, y1), (x0 + bracket_len, y1)), ((x0, y1 - bracket_len), (x0, y1)),
        ((x1 - bracket_len, y1), (x1, y1)), ((x1, y1 - bracket_len), (x1, y1)),
    ):
        d.line(seg, fill=bc, width=bracket_w)
    canvas.alpha_composite(ov)


def _draw_pill(canvas: Image.Image, rect: Tuple[int, int, int, int], text: str, font, radius: int = 12) -> None:
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    x0, y0, x1, y1 = rect
    d.rounded_rectangle([x0 + 3, y0 + 4, x1 + 3, y1 + 4], radius=radius, fill=(0, 0, 0, 125))
    d.rounded_rectangle([x0, y0, x1, y1], radius=radius, fill=(*CRIMSON, 250), outline=(*CRIMSON_RIM, 185), width=1)
    _draw_text(d, ((x0 + x1) / 2.0, (y0 + y1) / 2.0), text, font, (*IVORY, 255), anchor_x="center", anchor_y="center")
    canvas.alpha_composite(ov)


def _apply_bottom_scrim(card: Image.Image, frac: float = 0.36, max_alpha: int = 215) -> Image.Image:
    w, h = card.size
    sc = np.zeros((h, w, 4), dtype=np.uint8)
    y0 = int(h * (1.0 - frac))
    ys = np.linspace(0.0, 1.0, h - y0, dtype=np.float32)
    sc[y0:, :, 0:3] = 8
    sc[y0:, :, 3] = (np.power(ys, 1.45) * max_alpha).astype(np.uint8)[:, None]
    out = card.convert("RGBA")
    out.alpha_composite(Image.fromarray(sc, mode="RGBA"))
    return out


def build_vertical_cover(
    *,
    hero_path: Path,
    strip_paths: Sequence[Path],
    strip_labels: Sequence[str],
    artist: str,
    song_line1: str,
    song_line2: str,
    tagline: str,
    badge: str,
    width: int = 1242,
    height: int = 1656,
    font_path: Optional[Path] = None,
) -> Image.Image:
    """Build 3:4 (1242x1656) or 9:16 (1080x1920) vertical cover maximizing artist + song visibility."""
    is_tall = (height / float(width)) > 1.5
    s = width / 1242.0
    canvas = _make_canvas(width, height, glow_cy=0.33 if not is_tall else 0.30)
    _draw_deco_frame(canvas, margin=int(round(38 * s)), line_w=1, bracket_len=int(round(28 * s)), bracket_w=max(2, int(round(3 * s))))

    inner_x = int(round(64 * s))
    inner_w = width - inner_x * 2
    header_y = int(round((72 if not is_tall else 94) * s))
    f_pill = _resolve_font(font_path, int(round(34 * s)), bold=True)
    d = ImageDraw.Draw(canvas)

    # Top header: clean badge only (no creator watermark stamped on song cover)
    pill_h = int(round(64 * s))
    if badge:
        pw, _ = _text_size(d, badge, f_pill)
        px1 = width - inner_x
        px0 = px1 - (pw + int(round(56 * s)))
        _draw_pill(canvas, (px0, header_y, px1, header_y + pill_h), badge, f_pill, radius=int(round(10 * s)))
        hero_y = header_y + pill_h + int(round((24 if not is_tall else 32) * s))
    else:
        hero_y = header_y

    # Hero 16:9 stage card
    hero_h = int(round(inner_w * 9.0 / 16.0))
    hero_im = _fit_crop(Image.open(hero_path).convert("RGB"), inner_w, hero_h).convert("RGBA")
    canvas.paste(hero_im, (inner_x, hero_y))
    d = ImageDraw.Draw(canvas)
    d.rectangle([inner_x, hero_y, inner_x + inner_w, hero_y + hero_h], outline=(*GOLD_LINE, 225), width=2)

    cur_y = hero_y + hero_h
    if strip_paths:
        strip_y = cur_y + int(round((20 if not is_tall else 28) * s))
        n_s = len(strip_paths)
        gap = int(round(16 * s))
        tw = (inner_w - gap * (n_s - 1)) // n_s
        th = int(round(tw * (9.0 if not is_tall else 11.2) / 16.0))
        f_lbl = _resolve_font(font_path, int(round(22 * s)), bold=True)
        cx = inner_x
        for i, sp in enumerate(strip_paths):
            w_i = tw if i < n_s - 1 else (inner_x + inner_w - cx)
            tile = _apply_bottom_scrim(_fit_crop(Image.open(sp).convert("RGB"), w_i, th))
            canvas.paste(tile, (cx, strip_y))
            dt = ImageDraw.Draw(canvas)
            dt.rectangle([cx, strip_y, cx + w_i, strip_y + th], outline=(*GOLD_LINE, 200), width=1)
            lbl = strip_labels[i] if i < len(strip_labels) else f"0{i + 1}"
            _draw_text(dt, (cx + int(round(12 * s)), strip_y + th - int(round(10 * s))), lbl, f_lbl, (*IVORY, 255), anchor_y="bottom")
            cx += w_i + gap
        cur_y = strip_y + th

    # Gold divider + crimson accent bar
    div_y = cur_y + int(round((36 if not is_tall else 56) * s))
    d = ImageDraw.Draw(canvas)
    d.line([(inner_x, div_y), (width - inner_x, div_y)], fill=(*GOLD_LINE, 220), width=2)
    dw, dh = int(round(68 * s)), int(round(9 * s))
    d.rectangle([width // 2 - dw // 2, div_y - dh // 2, width // 2 + dw // 2, div_y + dh // 2], fill=(*CRIMSON, 255))

    # Row 1: Giant Artist crimson stamp + gold tagline
    singer_cy = div_y + int(round((84 if not is_tall else 114) * s))
    f_artist = _resolve_font(font_path, int(round(78 * s)), bold=True)
    f_tag = _resolve_font(font_path, int(round(52 * s)), bold=True)
    sw, sh = _text_size(d, artist, f_artist)
    tw_tag, _ = _text_size(d, tagline, f_tag) if tagline else (0, 0)
    box_w, box_h = sw + int(round(68 * s)), sh + int(round(32 * s))
    gap_at = int(round(26 * s)) if tagline else 0
    total_w = box_w + gap_at + tw_tag
    x0 = (width - total_w) / 2.0
    _draw_pill(
        canvas,
        (int(round(x0)), int(round(singer_cy - box_h / 2.0)), int(round(x0 + box_w)), int(round(singer_cy + box_h / 2.0))),
        artist,
        f_artist,
        radius=int(round(13 * s)),
    )
    d = ImageDraw.Draw(canvas)
    if tagline:
        _draw_text(d, (x0 + box_w + gap_at, singer_cy), tagline, f_tag, (*GOLD_BRIGHT, 255), anchor_y="center")

    # Giant 1-line or 2-line Song Title filling mobile safe block
    f_song = _resolve_font(font_path, int(round(146 * s)), bold=True)
    l1_cy = singer_cy + int(round((148 if not is_tall else 176) * s))
    _draw_text(d, (width / 2.0, l1_cy), song_line1, f_song, (*IVORY, 255), anchor_x="center", anchor_y="center", shadow=(0, int(round(5 * s)), (0, 0, 0, 165)))
    if song_line2:
        l2_cy = l1_cy + int(round((166 if not is_tall else 182) * s))
        _draw_text(d, (width / 2.0, l2_cy), song_line2, f_song, (*IVORY, 255), anchor_x="center", anchor_y="center", shadow=(0, int(round(5 * s)), (0, 0, 0, 165)))

    return canvas.convert("RGB")


def build_horizontal_4x3_cover(
    *,
    hero_path: Path,
    artist: str,
    song_full: str,
    tagline: str,
    badge: str,
    framed: bool = True,
    font_path: Optional[Path] = None,
) -> Image.Image:
    """Build standard 4:3 (1920x1440) horizontal cover (framed uncropped 16:9 OR full-bleed)."""
    W, H = 1920, 1440
    f_pill = _resolve_font(font_path, 40, bold=True)
    f_artist = _resolve_font(font_path, 88, bold=True)
    f_song = _resolve_font(font_path, 108, bold=True)
    f_sub = _resolve_font(font_path, 40, bold=True)

    if framed:
        canvas = _make_canvas(W, H, glow_cy=0.40)
        _draw_deco_frame(canvas, margin=36, line_w=2, bracket_len=40, bracket_w=4)
        d = ImageDraw.Draw(canvas)
        if badge:
            pw, _ = _text_size(d, badge, f_pill)
            _draw_pill(canvas, (W - 68 - pw - 58, 56, W - 68, 126), badge, f_pill, radius=11)
        hero_w, hero_y = 1760, 142
        hero_h = int(round(hero_w * 9.0 / 16.0))
        hero_x = (W - hero_w) // 2
        hero_im = _fit_crop(Image.open(hero_path).convert("RGB"), hero_w, hero_h).convert("RGBA")
        canvas.paste(hero_im, (hero_x, hero_y))
        d = ImageDraw.Draw(canvas)
        d.rectangle([hero_x, hero_y, hero_x + hero_w, hero_y + hero_h], outline=(*GOLD_LINE, 225), width=2)
        title_cy, sub_y = 1236, 1326
    else:
        canvas = _fit_crop(Image.open(hero_path).convert("RGB"), W, H).convert("RGBA")
        yy, _ = np.mgrid[0:H, 0:W].astype(np.float32)
        sc = np.zeros((H, W, 4), dtype=np.float32)
        bot_t = np.clip((yy - 860.0) / 580.0, 0.0, 1.0)
        top_t = np.clip(1.0 - yy / 220.0, 0.0, 1.0)
        sc[:, :, 0:3] = 7.0
        sc[:, :, 3] = np.clip(np.maximum(np.power(top_t, 1.5) * 140.0, np.power(bot_t, 1.35) * 230.0), 0.0, 238.0)
        canvas.alpha_composite(Image.fromarray(sc.astype(np.uint8), mode="RGBA"))
        _draw_deco_frame(canvas, margin=38, line_w=2, bracket_len=42, bracket_w=4)
        d = ImageDraw.Draw(canvas)
        if badge:
            pw, _ = _text_size(d, badge, f_pill)
            _draw_pill(canvas, (W - 74 - pw - 60, 66, W - 74, 144), badge, f_pill, radius=12)
        title_cy, sub_y = 1196, 1296

    d = ImageDraw.Draw(canvas)
    sw, sh = _text_size(d, artist, f_artist)
    mw, _ = _text_size(d, song_full, f_song)
    box_w, box_h = sw + 60, sh + 32
    gap = 22
    # Auto-shrink song font gently if full line exceeds 1740px
    font_sz = 108
    while (box_w + gap + mw) > 1740 and font_sz > 54:
        font_sz -= 6
        f_song = _resolve_font(font_path, font_sz, bold=True)
        mw, _ = _text_size(d, song_full, f_song)

    x0 = (W - (box_w + gap + mw)) / 2.0
    _draw_pill(
        canvas,
        (int(round(x0)), int(round(title_cy - box_h / 2.0)), int(round(x0 + box_w)), int(round(title_cy + box_h / 2.0))),
        artist,
        f_artist,
        radius=14,
    )
    d = ImageDraw.Draw(canvas)
    _draw_text(d, (x0 + box_w + gap, title_cy), song_full, f_song, (*IVORY, 255), anchor_y="center", shadow=(0, 6, (0, 0, 0, 215)))
    if tagline:
        _draw_text(d, (W / 2.0, sub_y), tagline, f_sub, (*GOLD_BRIGHT, 255), anchor_x="center", anchor_y="top", shadow=(0, 4, (0, 0, 0, 210)))
    return canvas.convert("RGB")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate standard 4:3, 3:4, and 9:16 music MV social covers.")
    ap.add_argument("--hero", type=Path, required=True, help="Lossless 16:9 hero render PNG")
    ap.add_argument("--strip", type=Path, nargs="*", default=[], help="Optional 3-act filmstrip PNGs for 3:4 & 9:16")
    ap.add_argument("--strip-labels", type=str, nargs="*", default=[], help="Labels for strip tiles")
    ap.add_argument("--artist", type=str, required=True, help="Singer / artist name (primary crimson badge)")
    ap.add_argument("--song-line1", type=str, required=True, help="Song title line 1 (vertical giant lockup)")
    ap.add_argument("--song-line2", type=str, default="", help="Optional song title line 2")
    ap.add_argument("--song-full", type=str, default="", help="Full song title for 4:3 horizontal lockup")
    ap.add_argument("--tagline", type=str, default="", help="Secondary theme/style tagline")
    ap.add_argument("--badge", type=str, default="", help="Optional top-right format badge (e.g. '2K 3D MV')")
    ap.add_argument("--font", type=Path, default=None, help="Optional TTF/TTC font path (CJK recommended)")
    ap.add_argument("--slug", type=str, default="mv_cover", help="Output filename prefix")
    ap.add_argument("--out-dir", type=Path, required=True, help="Output directory")
    ap.add_argument("--include-9x16", action="store_true", help="Also emit 9:16 (1080x1920) vertical feed cover")
    args = ap.parse_args()

    song_full = args.song_full or f"{args.song_line1}{args.song_line2}"
    args.out_dir.mkdir(parents=True, exist_ok=True)

    p_3x4 = args.out_dir / f"{args.slug}_3x4_1242x1656.png"
    build_vertical_cover(
        hero_path=args.hero, strip_paths=args.strip, strip_labels=args.strip_labels,
        artist=args.artist, song_line1=args.song_line1, song_line2=args.song_line2,
        tagline=args.tagline, badge=args.badge, width=1242, height=1656, font_path=args.font,
    ).save(p_3x4, optimize=True)
    print(f"[OK] {p_3x4}")

    p_4x3_fr = args.out_dir / f"{args.slug}_4x3_framed_1920x1440.png"
    build_horizontal_4x3_cover(
        hero_path=args.hero, artist=args.artist, song_full=song_full,
        tagline=args.tagline, badge=args.badge, framed=True, font_path=args.font,
    ).save(p_4x3_fr, optimize=True)
    print(f"[OK] {p_4x3_fr}")

    p_4x3_fb = args.out_dir / f"{args.slug}_4x3_fullbleed_1920x1440.png"
    build_horizontal_4x3_cover(
        hero_path=args.hero, artist=args.artist, song_full=song_full,
        tagline=args.tagline, badge=args.badge, framed=False, font_path=args.font,
    ).save(p_4x3_fb, optimize=True)
    print(f"[OK] {p_4x3_fb}")

    if args.include_9x16:
        p_9x16 = args.out_dir / f"{args.slug}_9x16_1080x1920.png"
        build_vertical_cover(
            hero_path=args.hero, strip_paths=args.strip, strip_labels=args.strip_labels,
            artist=args.artist, song_line1=args.song_line1, song_line2=args.song_line2,
            tagline=args.tagline, badge=args.badge, width=1080, height=1920, font_path=args.font,
        ).save(p_9x16, optimize=True)
        print(f"[OK] {p_9x16}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
