from __future__ import annotations

import contextlib
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Callable

from openai import OpenAI

from .models import VideoSpec


ProgressCallback = Callable[[float, str], None]


@dataclass(frozen=True)
class AudioSettings:
    model: str = "gpt-4o-mini-tts"
    voice: str = "marin"
    instructions: str = (
        "Speak like an energetic, funny short-form narrator. Use natural pacing, "
        "clear emphasis, and a warm conversational tone. Do not sound like an ad."
    )
    pause_ms: int = 180


@dataclass(frozen=True)
class AudioTrack:
    path: Path
    scene_durations: list[float]
    total_duration: float


def _read_wav(path: Path) -> tuple[wave._wave_params, bytes, float]:
    with contextlib.closing(wave.open(str(path), "rb")) as reader:
        params = reader.getparams()
        frames = reader.readframes(reader.getnframes())
        duration = reader.getnframes() / float(reader.getframerate())
    return params, frames, duration


def synthesize_scene_audio(
    *,
    api_key: str,
    spec: VideoSpec,
    output_path: Path,
    settings: AudioSettings | None = None,
    progress: ProgressCallback | None = None,
) -> AudioTrack:
    """Generate one WAV per scene, then concatenate them for exact timing."""
    settings = settings or AudioSettings()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scene_durations: list[float] = []

    with TemporaryDirectory(prefix="relatable_audio_") as temp_dir:
        temp_root = Path(temp_dir)
        scene_files = [temp_root / f"scene_{index:02d}.wav" for index in range(len(spec.scenes))]

        def synthesize_scene(index: int) -> int:
            # Each worker gets its own client/connection so the independent scene
            # requests can run concurrently without sharing streaming state.
            client = OpenAI(api_key=api_key.strip())
            scene = spec.scenes[index]
            scene_path = scene_files[index]
            with client.audio.speech.with_streaming_response.create(
                model=settings.model,
                voice=settings.voice,
                input=scene.narration,
                instructions=settings.instructions,
                response_format="wav",
            ) as response:
                response.stream_to_file(scene_path)
            return index

        worker_count = min(3, len(spec.scenes))
        with ThreadPoolExecutor(max_workers=worker_count) as executor:
            futures = [
                executor.submit(synthesize_scene, index)
                for index in range(len(spec.scenes))
            ]
            for completed, future in enumerate(as_completed(futures), start=1):
                future.result()
                if progress:
                    progress(
                        0.08 + (completed / max(1, len(spec.scenes))) * 0.30,
                        f"Generated narration {completed}/{len(spec.scenes)}",
                    )

        first_params: wave._wave_params | None = None
        pause_frames = b""

        with contextlib.closing(wave.open(str(output_path), "wb")) as writer:
            for index, scene_path in enumerate(scene_files):
                params, frames, duration = _read_wav(scene_path)

                if first_params is None:
                    first_params = params
                    writer.setnchannels(params.nchannels)
                    writer.setsampwidth(params.sampwidth)
                    writer.setframerate(params.framerate)
                    silence_samples = int(params.framerate * settings.pause_ms / 1000)
                    pause_frames = (
                        b"\x00" * silence_samples * params.nchannels * params.sampwidth
                    )
                else:
                    compatible = (
                        params.nchannels == first_params.nchannels
                        and params.sampwidth == first_params.sampwidth
                        and params.framerate == first_params.framerate
                    )
                    if not compatible:
                        raise RuntimeError("OpenAI returned incompatible WAV formats.")

                writer.writeframes(frames)
                scene_duration = duration

                if index < len(scene_files) - 1:
                    writer.writeframes(pause_frames)
                    scene_duration += settings.pause_ms / 1000

                scene_durations.append(scene_duration)

    total_duration = sum(scene_durations)
    if progress:
        progress(0.40, "Narration ready")

    return AudioTrack(
        path=output_path,
        scene_durations=scene_durations,
        total_duration=total_duration,
    )
