# Relatable Cartoon Shorts MVP

A local Streamlit app that turns one relatable behavior into a finished vertical short featuring three original cartoon characters:

- **Milo** — the overthinker
- **Theo** — the logical floating brain
- **Impulse** — the chaotic bad-advice creature

The app uses your OpenAI API key for:

1. A validated five-scene script through the **Responses API + Structured Outputs**.
2. Scene-by-scene narration through **`gpt-4o-mini-tts`**.

The cartoons, captions, timing, and MP4 are rendered locally with Pillow and FFmpeg. No paid stock-video or video-generation service is required.

## What the MVP does

- Accepts a specific relatable topic.
- Generates exactly five scenes: hook, situation, explanation, payoff, CTA.
- Lets you edit and revalidate the generated JSON.
- Draws original reusable characters and simple props.
- Generates synchronized OpenAI narration for every scene.
- Renders a 9:16 H.264 MP4 with captions.
- Exports the video, caption copy, narration, and structured script.
- Adds an on-video disclosure that the narration is AI-generated.

## Quick start

Requires Python 3.11 or newer.

```bash
cd relatable-shorts-mvp
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
cp .env.example .env
```

Open `.env` and replace the placeholder:

```dotenv
OPENAI_API_KEY=sk-your-real-key
OPENAI_TEXT_MODEL=gpt-5.6
OPENAI_TTS_MODEL=gpt-4o-mini-tts
```

Never commit `.env` or paste your key into client-side JavaScript.

Run the app:

```bash
./run.sh
```

Or:

```bash
python -m streamlit run app.py
```

Then open the local URL Streamlit prints, normally `http://localhost:8501`.

## CLI usage

```bash
python cli.py "Waiting so long to answer a text that replying feels awkward"
```

Optional:

```bash
python cli.py \
  "Becoming productive right before bed" \
  --category procrastination \
  --voice cedar \
  --full-hd
```

## Output

Each render creates a folder under `outputs/` containing:

```text
short.mp4
narration.wav
video_spec.json
caption.txt
```

## Architecture

```text
Topic
  ↓
OpenAI Responses API
  ↓
Pydantic VideoSpec validation
  ↓
OpenAI TTS, one WAV per scene
  ↓
Local character + caption renderer
  ↓
FFmpeg MP4 encoding
```

The project uses `imageio-ffmpeg`, which supplies an FFmpeg executable in most environments. You usually do not need to install FFmpeg separately.

## Recommended workflow

1. Generate a script.
2. Edit the wording until it sounds like something a person would actually say.
3. Render the fast 720×1280 version.
4. Check the hook, caption readability, pacing, and factual claims.
5. Render Full HD only after approving the draft.
6. Post manually during the MVP phase and record views, watch time, rewatches, shares, and comments.

Do not fully automate publishing until the content itself repeatedly performs well. Human approval also reduces repetitive-content and factual-risk problems.

## OpenAI references

- Responses API: https://developers.openai.com/api/docs/guides/migrate-to-responses
- Structured Outputs: https://developers.openai.com/api/docs/guides/structured-outputs
- Text to speech: https://developers.openai.com/api/docs/guides/text-to-speech

## Known MVP limitations

- Captions are synchronized by scene and evenly divided into short chunks, not word-level timestamps.
- Visuals use procedural cartoon art rather than lip-synced character animation.
- There is no automatic publishing or analytics ingestion yet.
- The script model may need to be changed if your API project does not have access to the default model.
- API usage is billed separately from a ChatGPT subscription.
