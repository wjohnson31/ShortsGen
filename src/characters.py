from __future__ import annotations

import math
from functools import lru_cache
from pathlib import Path
from typing import Iterable

from PIL import Image, ImageDraw, ImageFont


FONT_PATHS = [
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    Path("/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"),
    Path("/Library/Fonts/Arial.ttf"),
    Path("C:/Windows/Fonts/arial.ttf"),
]


@lru_cache(maxsize=32)
def load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    preferred = [
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
        if bold
        else Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/Library/Fonts/Arial Bold.ttf") if bold else Path("/Library/Fonts/Arial.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf") if bold else Path("C:/Windows/Fonts/arial.ttf"),
    ]
    for path in preferred + FONT_PATHS:
        if path.exists():
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def centered_text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[float, float],
    text: str,
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    *,
    stroke_width: int = 0,
    stroke_fill: tuple[int, int, int] | None = None,
) -> None:
    box = draw.textbbox((0, 0), text, font=font, stroke_width=stroke_width)
    width = box[2] - box[0]
    height = box[3] - box[1]
    draw.text(
        (xy[0] - width / 2, xy[1] - height / 2),
        text,
        font=font,
        fill=fill,
        stroke_width=stroke_width,
        stroke_fill=stroke_fill,
    )


def wrap_text(text: str, font: ImageFont.ImageFont, max_width: int) -> list[str]:
    words = text.split()
    if not words:
        return []
    lines: list[str] = []
    current = words[0]
    probe = Image.new("RGB", (10, 10))
    draw = ImageDraw.Draw(probe)
    for word in words[1:]:
        candidate = f"{current} {word}"
        width = draw.textbbox((0, 0), candidate, font=font)[2]
        if width <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def draw_multiline_centered(
    draw: ImageDraw.ImageDraw,
    center_x: float,
    top_y: float,
    lines: Iterable[str],
    font: ImageFont.ImageFont,
    fill: tuple[int, int, int],
    *,
    line_gap: int = 8,
    stroke_width: int = 0,
    stroke_fill: tuple[int, int, int] | None = None,
) -> int:
    y = top_y
    for line in lines:
        box = draw.textbbox((0, 0), line, font=font, stroke_width=stroke_width)
        width = box[2] - box[0]
        height = box[3] - box[1]
        draw.text(
            (center_x - width / 2, y),
            line,
            font=font,
            fill=fill,
            stroke_width=stroke_width,
            stroke_fill=stroke_fill,
        )
        y += height + line_gap
    return int(y)


def draw_speech_bubble(
    draw: ImageDraw.ImageDraw,
    box: tuple[int, int, int, int],
    text: str,
    *,
    fill: tuple[int, int, int] = (255, 255, 255),
    text_fill: tuple[int, int, int] = (28, 27, 38),
    tail: str = "left",
    font_size: int = 36,
) -> None:
    x1, y1, x2, y2 = box
    draw.rounded_rectangle(box, radius=28, fill=fill)
    if tail == "left":
        draw.polygon([(x1 + 40, y2 - 8), (x1 + 18, y2 + 28), (x1 + 78, y2 - 5)], fill=fill)
    else:
        draw.polygon([(x2 - 40, y2 - 8), (x2 - 18, y2 + 28), (x2 - 78, y2 - 5)], fill=fill)
    font = load_font(font_size, bold=True)
    lines = wrap_text(text, font, x2 - x1 - 48)
    total_height = sum(draw.textbbox((0, 0), line, font=font)[3] for line in lines) + 8 * max(0, len(lines) - 1)
    draw_multiline_centered(
        draw,
        (x1 + x2) / 2,
        y1 + max(18, (y2 - y1 - total_height) / 2),
        lines,
        font,
        text_fill,
        line_gap=8,
    )


def draw_milo(
    image: Image.Image,
    center: tuple[int, int],
    scale: float = 1.0,
    *,
    emotion: str = "neutral",
    bob: float = 0.0,
) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    cx, cy = center
    cy += int(bob)
    s = scale

    # Shadow
    draw.ellipse(
        [cx - 95 * s, cy + 205 * s, cx + 95 * s, cy + 240 * s],
        fill=(28, 28, 45, 55),
    )

    # Hoodie body
    draw.rounded_rectangle(
        [cx - 110 * s, cy + 70 * s, cx + 110 * s, cy + 220 * s],
        radius=int(48 * s),
        fill=(91, 77, 170),
        outline=(45, 38, 88),
        width=max(2, int(5 * s)),
    )
    draw.polygon(
        [(cx - 75 * s, cy + 82 * s), (cx, cy + 155 * s), (cx + 75 * s, cy + 82 * s)],
        fill=(116, 99, 199),
    )
    draw.line([(cx, cy + 153 * s), (cx, cy + 210 * s)], fill=(45, 38, 88), width=max(2, int(4 * s)))

    # Neck
    draw.rounded_rectangle(
        [cx - 28 * s, cy + 42 * s, cx + 28 * s, cy + 92 * s],
        radius=int(12 * s),
        fill=(222, 164, 122),
    )

    # Head
    draw.ellipse(
        [cx - 91 * s, cy - 105 * s, cx + 91 * s, cy + 70 * s],
        fill=(238, 184, 140),
        outline=(55, 43, 50),
        width=max(2, int(5 * s)),
    )

    # Hair
    hair = (57, 42, 50)
    draw.pieslice([cx - 96 * s, cy - 120 * s, cx + 96 * s, cy + 42 * s], 180, 355, fill=hair)
    for dx, dy, r in [(-68, -82, 35), (-28, -104, 42), (18, -104, 40), (59, -80, 35)]:
        draw.ellipse(
            [cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s],
            fill=hair,
        )

    # Eyes / brows
    eye_y = cy - 8 * s
    eye_dx = 34 * s
    eye_r = 9 * s
    pupil_shift = 0
    if emotion in {"worried", "embarrassed", "confused"}:
        pupil_shift = 2 * s
    draw.ellipse([cx - eye_dx - eye_r, eye_y - eye_r, cx - eye_dx + eye_r, eye_y + eye_r], fill=(32, 30, 38))
    draw.ellipse([cx + eye_dx - eye_r, eye_y - eye_r, cx + eye_dx + eye_r, eye_y + eye_r], fill=(32, 30, 38))
    brow_y = cy - 35 * s
    if emotion in {"worried", "embarrassed"}:
        draw.line([(cx - 58 * s, brow_y + 7 * s), (cx - 20 * s, brow_y - 4 * s)], fill=hair, width=max(2, int(6 * s)))
        draw.line([(cx + 20 * s, brow_y - 4 * s), (cx + 58 * s, brow_y + 7 * s)], fill=hair, width=max(2, int(6 * s)))
    elif emotion == "confused":
        draw.line([(cx - 58 * s, brow_y), (cx - 20 * s, brow_y - 8 * s)], fill=hair, width=max(2, int(6 * s)))
        draw.line([(cx + 20 * s, brow_y + 2 * s), (cx + 58 * s, brow_y + 12 * s)], fill=hair, width=max(2, int(6 * s)))
    else:
        draw.line([(cx - 58 * s, brow_y), (cx - 20 * s, brow_y)], fill=hair, width=max(2, int(6 * s)))
        draw.line([(cx + 20 * s, brow_y), (cx + 58 * s, brow_y)], fill=hair, width=max(2, int(6 * s)))

    # Mouth
    mouth_y = cy + 34 * s
    if emotion in {"worried", "embarrassed"}:
        draw.arc([cx - 30 * s, mouth_y - 5 * s, cx + 30 * s, mouth_y + 34 * s], 205, 335, fill=(70, 42, 49), width=max(2, int(5 * s)))
    elif emotion in {"excited", "confident"}:
        draw.arc([cx - 33 * s, mouth_y - 18 * s, cx + 33 * s, mouth_y + 25 * s], 15, 165, fill=(70, 42, 49), width=max(2, int(5 * s)))
    elif emotion == "annoyed":
        draw.line([(cx - 25 * s, mouth_y + 8 * s), (cx + 25 * s, mouth_y + 2 * s)], fill=(70, 42, 49), width=max(2, int(5 * s)))
    else:
        draw.arc([cx - 25 * s, mouth_y - 12 * s, cx + 25 * s, mouth_y + 18 * s], 15, 165, fill=(70, 42, 49), width=max(2, int(4 * s)))


def draw_theo(
    image: Image.Image,
    center: tuple[int, int],
    scale: float = 1.0,
    *,
    bob: float = 0.0,
) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    cx, cy = center
    cy += int(bob)
    s = scale
    brain_fill = (255, 186, 211)
    outline = (91, 47, 80)

    lumps = [(-48, -15, 52), (-15, -38, 55), (25, -35, 53), (55, -8, 48), (25, 22, 55), (-25, 25, 58)]
    for dx, dy, r in lumps:
        draw.ellipse(
            [cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s],
            fill=brain_fill,
            outline=outline,
            width=max(2, int(4 * s)),
        )

    # Glasses
    for dx in (-36, 36):
        draw.ellipse(
            [cx + (dx - 26) * s, cy - 18 * s, cx + (dx + 26) * s, cy + 30 * s],
            outline=(40, 39, 58),
            width=max(2, int(6 * s)),
        )
        draw.ellipse(
            [cx + (dx - 5) * s, cy + 1 * s, cx + (dx + 5) * s, cy + 11 * s],
            fill=(31, 30, 40),
        )
    draw.line([(cx - 10 * s, cy + 5 * s), (cx + 10 * s, cy + 5 * s)], fill=(40, 39, 58), width=max(2, int(5 * s)))
    draw.arc([cx - 24 * s, cy + 24 * s, cx + 24 * s, cy + 55 * s], 15, 165, fill=outline, width=max(2, int(4 * s)))

    # Clipboard
    draw.rounded_rectangle(
        [cx + 70 * s, cy + 25 * s, cx + 145 * s, cy + 120 * s],
        radius=int(8 * s),
        fill=(249, 244, 217),
        outline=(64, 61, 70),
        width=max(2, int(3 * s)),
    )
    draw.rectangle([cx + 90 * s, cy + 15 * s, cx + 125 * s, cy + 38 * s], fill=(95, 91, 102))
    for offset in (53, 72, 91):
        draw.line([(cx + 86 * s, cy + offset * s), (cx + 132 * s, cy + offset * s)], fill=(125, 119, 126), width=max(1, int(2 * s)))


def draw_impulse(
    image: Image.Image,
    center: tuple[int, int],
    scale: float = 1.0,
    *,
    bob: float = 0.0,
) -> None:
    draw = ImageDraw.Draw(image, "RGBA")
    cx, cy = center
    cy += int(bob)
    s = scale
    red = (239, 75, 82)
    dark = (89, 30, 45)

    draw.ellipse([cx - 70 * s, cy - 65 * s, cx + 70 * s, cy + 75 * s], fill=red, outline=dark, width=max(2, int(5 * s)))
    draw.polygon([(cx - 44 * s, cy - 45 * s), (cx - 73 * s, cy - 105 * s), (cx - 10 * s, cy - 67 * s)], fill=red, outline=dark)
    draw.polygon([(cx + 44 * s, cy - 45 * s), (cx + 73 * s, cy - 105 * s), (cx + 10 * s, cy - 67 * s)], fill=red, outline=dark)
    draw.ellipse([cx - 44 * s, cy - 18 * s, cx - 18 * s, cy + 8 * s], fill=(255, 248, 223))
    draw.ellipse([cx + 18 * s, cy - 18 * s, cx + 44 * s, cy + 8 * s], fill=(255, 248, 223))
    draw.ellipse([cx - 35 * s, cy - 8 * s, cx - 25 * s, cy + 2 * s], fill=dark)
    draw.ellipse([cx + 25 * s, cy - 8 * s, cx + 35 * s, cy + 2 * s], fill=dark)
    draw.arc([cx - 38 * s, cy + 5 * s, cx + 38 * s, cy + 48 * s], 10, 170, fill=dark, width=max(2, int(5 * s)))
    # Tiny wings / arms
    draw.line([(cx - 62 * s, cy + 38 * s), (cx - 102 * s, cy + 4 * s)], fill=dark, width=max(2, int(8 * s)))
    draw.line([(cx + 62 * s, cy + 38 * s), (cx + 103 * s, cy + 4 * s)], fill=dark, width=max(2, int(8 * s)))


def ease_out_back(t: float) -> float:
    t = min(1.0, max(0.0, t))
    c1 = 1.70158
    c3 = c1 + 1
    return 1 + c3 * (t - 1) ** 3 + c1 * (t - 1) ** 2


def oscillation(t: float, amplitude: float = 8.0, cycles: float = 1.5) -> float:
    return math.sin(t * math.tau * cycles) * amplitude
