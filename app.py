from __future__ import annotations

import os
import re
from datetime import datetime
from pathlib import Path

import streamlit as st
from dotenv import load_dotenv

from src.audio import AudioSettings, synthesize_scene_audio
from src.models import Category, VideoSpec
from src.openai_service import GenerationSettings, generate_video_spec
from src.renderer import RenderSettings, render_preview_frame, render_video


load_dotenv()
ROOT = Path(__file__).parent
OUTPUTS = ROOT / "outputs"
OUTPUTS.mkdir(exist_ok=True)

st.set_page_config(
    page_title="Why Are We Like This? — Shorts Factory",
    page_icon="🎬",
    layout="wide",
)

st.title("🎬 Relatable Cartoon Shorts Factory")
st.caption(
    "Generate an original five-scene script, OpenAI narration, synchronized captions, "
    "and a vertical MP4 featuring Milo, Theo, and Impulse."
)

with st.sidebar:
    st.header("OpenAI settings")
    env_key = os.getenv("OPENAI_API_KEY", "")
    api_key = st.text_input(
        "OpenAI API key",
        value=env_key,
        type="password",
        help="Kept in this server process and never written to an output file.",
    )
    text_model = st.text_input(
        "Script model",
        value=os.getenv("OPENAI_TEXT_MODEL", "gpt-5.6"),
    )
    tts_model = st.text_input(
        "Speech model",
        value=os.getenv("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
    )
    voice = st.selectbox(
        "Narrator voice",
        [
            "marin",
            "cedar",
            "coral",
            "nova",
            "alloy",
            "ash",
            "ballad",
            "echo",
            "fable",
            "onyx",
            "sage",
            "shimmer",
            "verse",
        ],
    )
    quality = st.selectbox("Render quality", ["Fast — 720×1280", "Full HD — 1080×1920"])
    st.info("The exported video includes an AI-narration disclosure.")

left, right = st.columns([1, 1])
with left:
    topic = st.text_area(
        "Relatable behavior",
        value="Waiting so long to answer a text that replying starts to feel awkward",
        height=100,
        help="Describe one specific behavior or moment, not a broad subject.",
    )
    category = st.selectbox(
        "Category",
        options=list(Category),
        format_func=lambda value: value.value.title(),
    )
with right:
    tone = st.text_input("Tone", value="funny, warm, self-aware, and fast-paced")
    st.markdown("**Good topic examples**")
    st.caption(
        "Opening the fridge repeatedly • Becoming productive at midnight • "
        "Rehearsing a conversation that never happens • Avoiding one simple email"
    )

if st.button("1. Generate script", type="primary", use_container_width=True):
    if not api_key.strip():
        st.error("Add your OpenAI API key in the sidebar or .env file.")
    else:
        with st.spinner("Writing and validating the five-scene script..."):
            try:
                spec = generate_video_spec(
                    api_key=api_key,
                    topic=topic,
                    category=category,
                    tone=tone,
                    settings=GenerationSettings(text_model=text_model),
                )
                generated_json = spec.model_dump_json(indent=2)
                st.session_state["spec_json"] = generated_json
                st.session_state["script_editor"] = generated_json
                st.session_state.pop("video_path", None)
                st.success(f"Script generated: {spec.word_count} narrated words")
            except Exception as exc:
                st.exception(exc)

if "spec_json" in st.session_state:
    st.divider()
    st.subheader("Review and edit")
    st.caption(
        "You can edit narration, text, or visual instructions. Keep exactly five scenes "
        "in the existing order so the renderer can validate the result."
    )
    if "script_editor" not in st.session_state:
        st.session_state["script_editor"] = st.session_state["spec_json"]
    edited_json = st.text_area(
        "Video specification",
        height=520,
        key="script_editor",
    )

    preview_col, details_col = st.columns([1, 1])
    valid_spec: VideoSpec | None = None
    try:
        valid_spec = VideoSpec.model_validate_json(edited_json)
        st.session_state["spec_json"] = valid_spec.model_dump_json(indent=2)
        preview_path = OUTPUTS / "current_preview.png"
        render_preview_frame(valid_spec, preview_path)
        with preview_col:
            st.image(str(preview_path), caption="First-scene visual preview", width=360)
        with details_col:
            st.markdown(f"### {valid_spec.title}")
            st.write(valid_spec.caption)
            st.code(" ".join(f"#{tag.lstrip('#')}" for tag in valid_spec.hashtags))
            st.metric("Narration words", valid_spec.word_count)
            st.success("Script structure is valid.")
    except Exception as exc:
        with details_col:
            st.error(f"Fix the JSON before rendering: {exc}")

    render_button = st.button(
        "2. Generate narration and render MP4",
        type="primary",
        use_container_width=True,
        disabled=valid_spec is None or not api_key.strip(),
    )

    if render_button and valid_spec is not None:
        slug = re.sub(r"[^a-z0-9]+", "-", valid_spec.title.lower()).strip("-")[:48]
        run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
        run_dir = OUTPUTS / f"{run_id}-{slug}"
        run_dir.mkdir(parents=True, exist_ok=True)
        audio_path = run_dir / "narration.wav"
        video_path = run_dir / "short.mp4"
        spec_path = run_dir / "video_spec.json"
        caption_path = run_dir / "caption.txt"

        progress_bar = st.progress(0.0)
        status = st.empty()

        def update_progress(value: float, message: str) -> None:
            progress_bar.progress(float(min(1.0, max(0.0, value))))
            status.caption(message)

        try:
            spec_path.write_text(valid_spec.model_dump_json(indent=2), encoding="utf-8")
            caption_path.write_text(
                valid_spec.caption
                + "\n\n"
                + " ".join(f"#{tag.lstrip('#')}" for tag in valid_spec.hashtags),
                encoding="utf-8",
            )

            audio = synthesize_scene_audio(
                api_key=api_key,
                spec=valid_spec,
                output_path=audio_path,
                settings=AudioSettings(model=tts_model, voice=voice),
                progress=update_progress,
            )
            width, height = (1080, 1920) if quality.startswith("Full") else (720, 1280)
            render_video(
                spec=valid_spec,
                audio_path=audio.path,
                scene_durations=audio.scene_durations,
                output_path=video_path,
                settings=RenderSettings(width=width, height=height),
                progress=update_progress,
            )
            st.session_state["video_path"] = str(video_path)
            st.session_state["caption_path"] = str(caption_path)
            st.success(f"Rendered {audio.total_duration:.1f}-second video")
        except Exception as exc:
            st.exception(exc)

if "video_path" in st.session_state:
    st.divider()
    st.subheader("Finished video")
    final_video = Path(st.session_state["video_path"])
    st.video(str(final_video))
    download_col, caption_col = st.columns(2)
    with download_col:
        st.download_button(
            "Download MP4",
            data=final_video.read_bytes(),
            file_name=final_video.name,
            mime="video/mp4",
            use_container_width=True,
        )
    with caption_col:
        caption_file = Path(st.session_state["caption_path"])
        st.download_button(
            "Download caption",
            data=caption_file.read_bytes(),
            file_name="caption.txt",
            mime="text/plain",
            use_container_width=True,
        )
