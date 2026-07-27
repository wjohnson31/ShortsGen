from __future__ import annotations

import argparse
import os
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

from src.audio import AudioSettings, synthesize_scene_audio
from src.models import Category
from src.openai_service import GenerationSettings, generate_video_spec
from src.renderer import RenderSettings, render_video


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Generate a relatable cartoon short.")
    parser.add_argument("topic")
    parser.add_argument("--category", default=Category.social_awkwardness.value, choices=[c.value for c in Category])
    parser.add_argument("--voice", default="marin")
    parser.add_argument("--text-model", default=os.getenv("OPENAI_TEXT_MODEL", "gpt-5.6"))
    parser.add_argument("--tts-model", default=os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"))
    parser.add_argument("--full-hd", action="store_true")
    args = parser.parse_args()

    api_key = os.getenv("OPENAI_API_KEY", "")
    if not api_key:
        raise SystemExit("Set OPENAI_API_KEY in your environment or .env file.")

    output_dir = Path("outputs") / datetime.now().strftime("%Y%m%d-%H%M%S")
    output_dir.mkdir(parents=True, exist_ok=True)
    spec = generate_video_spec(
        api_key=api_key,
        topic=args.topic,
        category=Category(args.category),
        settings=GenerationSettings(text_model=args.text_model),
    )
    (output_dir / "video_spec.json").write_text(spec.model_dump_json(indent=2), encoding="utf-8")
    audio = synthesize_scene_audio(
        api_key=api_key,
        spec=spec,
        output_path=output_dir / "narration.wav",
        settings=AudioSettings(model=args.tts_model, voice=args.voice),
        progress=lambda value, message: print(f"[{value:>5.0%}] {message}"),
    )
    width, height = (1080, 1920) if args.full_hd else (720, 1280)
    video = render_video(
        spec=spec,
        audio_path=audio.path,
        scene_durations=audio.scene_durations,
        output_path=output_dir / "short.mp4",
        settings=RenderSettings(width=width, height=height),
        progress=lambda value, message: print(f"[{value:>5.0%}] {message}"),
    )
    print(f"Created: {video.resolve()}")


if __name__ == "__main__":
    main()
