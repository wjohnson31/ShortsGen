from __future__ import annotations

import math
import subprocess
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Callable

import imageio_ffmpeg
from PIL import Image, ImageDraw

from .characters import (
    centered_text,
    draw_impulse,
    draw_milo,
    draw_multiline_centered,
    draw_speech_bubble,
    draw_theo,
    ease_out_back,
    load_font,
    oscillation,
    wrap_text,
)
from .models import Scene, SceneType, VideoSpec


ProgressCallback = Callable[[float, str], None]


@dataclass(frozen=True)
class RenderSettings:
    width: int = 720
    height: int = 1280
    fps: int = 12
    crf: int = 20
    preset: str = "veryfast"


PALETTES = {
    SceneType.hook: ((38, 32, 74), (100, 79, 168)),
    SceneType.situation: ((29, 45, 68), (57, 111, 150)),
    SceneType.explanation: ((49, 39, 74), (155, 85, 122)),
    SceneType.payoff: ((67, 37, 44), (194, 96, 82)),
    SceneType.call_to_action: ((37, 60, 55), (74, 151, 119)),
}


@lru_cache(maxsize=16)
def _gradient_background(size: tuple[int, int], top: tuple[int, int, int], bottom: tuple[int, int, int]) -> Image.Image:
    width, height = size
    colors = []
    for y in range(height):
        ratio = y / max(1, height - 1)
        colors.append(tuple(int(top[i] * (1 - ratio) + bottom[i] * ratio) for i in range(3)))
    strip = Image.new("RGB", (1, height))
    strip.putdata(colors)
    return strip.resize((width, height))


def _draw_brand(draw: ImageDraw.ImageDraw, width: int) -> None:
    pill = (width // 2 - 175, 42, width // 2 + 175, 102)
    draw.rounded_rectangle(pill, radius=28, fill=(255, 255, 255, 45), outline=(255, 255, 255), width=2)
    centered_text(
        draw,
        (width / 2, 72),
        "WHY ARE WE LIKE THIS?",
        load_font(23, bold=True),
        (255, 255, 255),
    )


def _draw_phone(draw: ImageDraw.ImageDraw, center: tuple[int, int], scale: float, text: str) -> None:
    cx, cy = center
    w, h = int(235 * scale), int(390 * scale)
    x1, y1, x2, y2 = cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2
    draw.rounded_rectangle((x1, y1, x2, y2), radius=int(35 * scale), fill=(28, 29, 38), outline=(245, 245, 245), width=max(2, int(5 * scale)))
    draw.rounded_rectangle((x1 + 16, y1 + 25, x2 - 16, y2 - 35), radius=int(22 * scale), fill=(245, 247, 250))
    draw.rounded_rectangle((cx - 42 * scale, y1 + 9 * scale, cx + 42 * scale, y1 + 20 * scale), radius=5, fill=(18, 18, 24))
    draw_speech_bubble(
        draw,
        (int(x1 + 34 * scale), int(y1 + 92 * scale), int(x2 - 24 * scale), int(y1 + 220 * scale)),
        text[:75],
        fill=(207, 235, 255),
        text_fill=(23, 37, 51),
        tail="left",
        font_size=max(20, int(27 * scale)),
    )
    draw.ellipse((cx - 8 * scale, y2 - 22 * scale, cx + 8 * scale, y2 - 6 * scale), fill=(210, 210, 215))


def _draw_clock(draw: ImageDraw.ImageDraw, center: tuple[int, int], radius: int, progress: float) -> None:
    cx, cy = center
    draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=(248, 245, 231), outline=(47, 45, 57), width=5)
    angle = progress * math.tau * 3 - math.pi / 2
    draw.line((cx, cy, cx + math.cos(angle) * radius * 0.62, cy + math.sin(angle) * radius * 0.62), fill=(52, 48, 60), width=6)
    draw.line((cx, cy, cx, cy - radius * 0.42), fill=(52, 48, 60), width=5)
    draw.ellipse((cx - 6, cy - 6, cx + 6, cy + 6), fill=(52, 48, 60))


def _draw_arrow(draw: ImageDraw.ImageDraw, start: tuple[int, int], end: tuple[int, int], progress: float) -> None:
    sx, sy = start
    ex = int(sx + (end[0] - sx) * progress)
    ey = int(sy + (end[1] - sy) * progress)
    draw.line((sx, sy, ex, ey), fill=(255, 240, 154), width=10)
    if progress > 0.75:
        angle = math.atan2(ey - sy, ex - sx)
        for delta in (-0.55, 0.55):
            draw.line((ex, ey, ex - math.cos(angle + delta) * 34, ey - math.sin(angle + delta) * 34), fill=(255, 240, 154), width=10)


def _caption_chunks(text: str, words_per_chunk: int = 7) -> list[str]:
    words = text.split()
    return [" ".join(words[i : i + words_per_chunk]) for i in range(0, len(words), words_per_chunk)] or [""]


def _draw_caption(draw: ImageDraw.ImageDraw, width: int, height: int, text: str) -> None:
    font = load_font(43, bold=True)
    lines = wrap_text(text, font, width - 110)
    line_height = 52
    box_height = max(115, 48 + len(lines) * line_height)
    y1 = height - box_height - 82
    draw.rounded_rectangle((38, y1, width - 38, height - 82), radius=30, fill=(18, 18, 26), outline=(255, 255, 255), width=2)
    draw_multiline_centered(
        draw,
        width / 2,
        y1 + 24,
        lines,
        font,
        (255, 255, 255),
        line_gap=4,
    )
    centered_text(draw, (width / 2, height - 35), "AI-GENERATED NARRATION", load_font(18, bold=True), (225, 231, 235))


def _draw_headline(draw: ImageDraw.ImageDraw, width: int, text: str, scale: float = 1.0) -> None:
    font = load_font(max(38, int(58 * scale)), bold=True)
    lines = wrap_text(text.upper(), font, width - 90)
    draw_multiline_centered(
        draw,
        width / 2,
        145,
        lines,
        font,
        (255, 255, 255),
        line_gap=6,
        stroke_width=3,
        stroke_fill=(24, 22, 34),
    )


def _render_scene_frame(scene: Scene, width: int, height: int, local_progress: float, scene_index: int) -> Image.Image:
    top, bottom = PALETTES[scene.scene_type]
    image = _gradient_background((width, height), top, bottom).copy()
    draw = ImageDraw.Draw(image, "RGBA")

    # Decorative background particles
    for i in range(12):
        x = (i * 83 + scene_index * 51) % width
        y = 130 + ((i * 137 + scene_index * 89) % 760)
        r = 4 + (i % 4) * 3
        alpha = 25 + (i % 3) * 15
        draw.ellipse((x - r, y - r, x + r, y + r), fill=(255, 255, 255, alpha))

    _draw_brand(draw, width)
    entrance = ease_out_back(min(1.0, local_progress * 4.0))
    bob = oscillation(local_progress, 6, 1.25)
    _draw_headline(draw, width, scene.on_screen_text, scale=0.88 + 0.12 * entrance)

    if scene.scene_type == SceneType.hook:
        phone_x = int(width * (0.72 - 0.15 * (1 - entrance)))
        _draw_phone(draw, (phone_x, 570), 0.95, scene.visual_primary)
        draw_milo(image, (int(width * 0.28), 610), 0.95, emotion=scene.emotion, bob=bob)
        if local_progress > 0.45:
            draw_speech_bubble(draw, (70, 355, 390, 500), scene.visual_secondary, fill=(255, 246, 197), font_size=29)

    elif scene.scene_type == SceneType.situation:
        draw_milo(image, (int(width * 0.40), 650), 1.05, emotion=scene.emotion, bob=bob)
        _draw_phone(draw, (int(width * 0.73), 585), 0.68, scene.visual_primary)
        _draw_clock(draw, (125, 440), 78, local_progress)
        draw_speech_bubble(draw, (70, 760, 470, 900), scene.visual_secondary, fill=(255, 246, 197), font_size=28)

    elif scene.scene_type == SceneType.explanation:
        draw_theo(image, (int(width * 0.64), 535), 1.15, bob=bob)
        draw_milo(image, (int(width * 0.26), 700), 0.82, emotion=scene.emotion, bob=-bob)
        _draw_arrow(draw, (270, 585), (415, 550), min(1.0, local_progress * 1.8))
        draw_speech_bubble(draw, (290, 715, 650, 890), scene.visual_primary, fill=(235, 225, 255), font_size=27)
        centered_text(draw, (width / 2, 950), scene.visual_secondary[:40], load_font(28, bold=True), (255, 244, 174), stroke_width=2, stroke_fill=(44, 35, 55))

    elif scene.scene_type == SceneType.payoff:
        draw_milo(image, (int(width * 0.34), 650), 0.98, emotion=scene.emotion, bob=bob)
        draw_impulse(image, (int(width * 0.72), 560), 1.0, bob=-bob)
        draw_speech_bubble(draw, (345, 345, 665, 485), scene.visual_primary, fill=(255, 221, 213), font_size=29, tail="right")
        # Calendar cards
        for i, label in enumerate(["MON", "TUE", "WED"]):
            x1 = 90 + i * 155
            y1 = 805 + int(math.sin(local_progress * math.tau + i) * 8)
            draw.rounded_rectangle((x1, y1, x1 + 125, y1 + 120), radius=16, fill=(248, 244, 230), outline=(53, 49, 57), width=3)
            centered_text(draw, (x1 + 62, y1 + 38), label, load_font(22, bold=True), (76, 61, 64))
            centered_text(draw, (x1 + 62, y1 + 82), str(i + 1), load_font(34, bold=True), (41, 38, 45))
        centered_text(draw, (width / 2, 980), scene.visual_secondary[:46], load_font(29, bold=True), (255, 244, 174), stroke_width=2, stroke_fill=(50, 36, 44))

    else:
        draw_milo(image, (int(width * 0.50), 655), 0.95, emotion=scene.emotion, bob=bob)
        draw_theo(image, (int(width * 0.24), 540), 0.75, bob=-bob)
        draw_impulse(image, (int(width * 0.78), 540), 0.78, bob=bob)
        draw_speech_bubble(draw, (105, 790, 615, 925), scene.visual_primary, fill=(226, 255, 235), font_size=31)
        # Simple share icon
        nodes = [(280, 1010), (430, 955), (430, 1075)]
        draw.line((nodes[0], nodes[1]), fill=(255, 255, 255), width=10)
        draw.line((nodes[0], nodes[2]), fill=(255, 255, 255), width=10)
        for x, y in nodes:
            draw.ellipse((x - 24, y - 24, x + 24, y + 24), fill=(255, 255, 255), outline=(38, 82, 64), width=4)

    return image


def render_video(
    *,
    spec: VideoSpec,
    audio_path: Path,
    scene_durations: list[float],
    output_path: Path,
    settings: RenderSettings | None = None,
    progress: ProgressCallback | None = None,
) -> Path:
    settings = settings or RenderSettings()
    if len(scene_durations) != len(spec.scenes):
        raise ValueError("Each scene must have a matching audio duration.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    total_duration = sum(scene_durations)
    total_frames = max(1, math.ceil(total_duration * settings.fps))
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    base_width, base_height = 720, 1280

    command = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{base_width}x{base_height}",
        "-r",
        str(settings.fps),
        "-i",
        "-",
        "-i",
        str(audio_path),
    ]
    if (settings.width, settings.height) != (base_width, base_height):
        command.extend(["-vf", f"scale={settings.width}:{settings.height}:flags=bicubic"])
    command.extend([
        "-c:v",
        "libx264",
        "-preset",
        settings.preset,
        "-crf",
        str(settings.crf),
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "aac",
        "-b:a",
        "160k",
        "-movflags",
        "+faststart",
        str(output_path),
    ])

    process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert process.stdin is not None

    cumulative: list[float] = []
    running = 0.0
    for duration in scene_durations:
        running += duration
        cumulative.append(running)
    caption_chunks = [_caption_chunks(scene.narration) for scene in spec.scenes]

    try:
        for frame_index in range(total_frames):
            t = min(total_duration - 1e-6, frame_index / settings.fps)
            scene_index = next(i for i, end in enumerate(cumulative) if t < end)
            scene_start = 0.0 if scene_index == 0 else cumulative[scene_index - 1]
            duration = scene_durations[scene_index]
            local_progress = (t - scene_start) / max(0.001, duration)
            scene = spec.scenes[scene_index]

            frame = _render_scene_frame(scene, base_width, base_height, local_progress, scene_index)
            draw = ImageDraw.Draw(frame, "RGBA")
            chunks = caption_chunks[scene_index]
            chunk_index = min(len(chunks) - 1, int(local_progress * len(chunks)))
            _draw_caption(draw, base_width, base_height, chunks[chunk_index])
            try:
                process.stdin.write(frame.tobytes())
            except BrokenPipeError as exc:
                # FFmpeg has already exited, so surface its diagnostic instead of
                # leaking the much less useful pipe error to the UI.
                stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
                return_code = process.wait()
                detail = stderr.strip() or f"FFmpeg exited with status {return_code}"
                raise RuntimeError(f"FFmpeg stopped while rendering: {detail}") from exc

            if progress and frame_index % max(1, settings.fps) == 0:
                progress(0.42 + 0.56 * (frame_index / total_frames), f"Rendering frame {frame_index + 1}/{total_frames}")

        process.stdin.close()
        stderr = process.stderr.read().decode("utf-8", errors="replace") if process.stderr else ""
        return_code = process.wait()
        if return_code != 0:
            raise RuntimeError(f"FFmpeg failed: {stderr.strip()}")
    except Exception:
        if process.poll() is None:
            process.kill()
        raise

    if progress:
        progress(1.0, "Video ready")
    return output_path


def render_preview_frame(spec: VideoSpec, output_path: Path, settings: RenderSettings | None = None) -> Path:
    settings = settings or RenderSettings()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    base_width, base_height = 720, 1280
    frame = _render_scene_frame(spec.scenes[0], base_width, base_height, 0.65, 0)
    draw = ImageDraw.Draw(frame, "RGBA")
    _draw_caption(draw, base_width, base_height, _caption_chunks(spec.scenes[0].narration)[0])
    if (settings.width, settings.height) != (base_width, base_height):
        frame = frame.resize((settings.width, settings.height), Image.Resampling.LANCZOS)
    frame.save(output_path)
    return output_path
