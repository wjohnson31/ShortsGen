from __future__ import annotations

import wave
from pathlib import Path

from src.models import VideoSpec
from src.renderer import RenderSettings, render_preview_frame, render_video


def demo_spec() -> VideoSpec:
    return VideoSpec.model_validate(
        {
            "title": "Why replying late gets harder",
            "category": "social awkwardness",
            "hook": "Why replying late gets harder",
            "scenes": [
                {
                    "scene_type": "hook",
                    "narration": "Have you ever waited so long to answer a text that replying became awkward?",
                    "character": "Milo",
                    "emotion": "worried",
                    "visual_primary": "Are we still hanging out?",
                    "visual_secondary": "I will answer later",
                    "on_screen_text": "WHY DOES THIS HAPPEN?",
                },
                {
                    "scene_type": "situation",
                    "narration": "You see the message and decide you will answer in just a few minutes.",
                    "character": "Milo",
                    "emotion": "confused",
                    "visual_primary": "Two hours later",
                    "visual_secondary": "Now I need an excuse",
                    "on_screen_text": "THE TASK GETS BIGGER",
                },
                {
                    "scene_type": "explanation",
                    "narration": "Your brain avoids the tiny discomfort now, but avoiding it makes the next attempt feel harder.",
                    "character": "Theo",
                    "emotion": "confident",
                    "visual_primary": "Avoid now, worry later",
                    "visual_secondary": "Small discomfort becomes bigger",
                    "on_screen_text": "YOUR BRAIN DELAYS DISCOMFORT",
                },
                {
                    "scene_type": "payoff",
                    "narration": "Congratulations. You turned a five second reply into a three day emotional project.",
                    "character": "Impulse",
                    "emotion": "mischievous",
                    "visual_primary": "Send another message!",
                    "visual_secondary": "Day three: still thinking",
                    "on_screen_text": "A THREE DAY PROJECT",
                },
                {
                    "scene_type": "call_to_action",
                    "narration": "Tag the friend who always replies after the plans already happened.",
                    "character": "Milo",
                    "emotion": "excited",
                    "visual_primary": "We all know one",
                    "visual_secondary": "Share this",
                    "on_screen_text": "WHO DOES THIS?",
                },
            ],
            "caption": "Why do we all do this?",
            "hashtags": ["relatable", "psychology", "texting"],
        }
    )


def test_spec_and_preview(tmp_path: Path) -> None:
    spec = demo_spec()
    assert len(spec.scenes) == 5
    assert spec.word_count > 50
    preview = render_preview_frame(spec, tmp_path / "preview.png")
    assert preview.exists()
    assert preview.stat().st_size > 10_000


def test_short_video_render(tmp_path: Path) -> None:
    spec = demo_spec()
    audio_path = tmp_path / "silent.wav"
    sample_rate = 24_000
    with wave.open(str(audio_path), "wb") as writer:
        writer.setnchannels(1)
        writer.setsampwidth(2)
        writer.setframerate(sample_rate)
        writer.writeframes(b"\x00\x00" * sample_rate)

    output = render_video(
        spec=spec,
        audio_path=audio_path,
        scene_durations=[0.2] * 5,
        output_path=tmp_path / "short.mp4",
        settings=RenderSettings(width=360, height=640, fps=2, preset="ultrafast"),
    )
    assert output.exists()
    assert output.stat().st_size > 1_000
