from __future__ import annotations

from dataclasses import dataclass

from openai import OpenAI

from .models import Category, VideoSpec


SYSTEM_PROMPT = """
You are the head writer for an original short-form animated series called
"Why Are We Like This?" The recurring cast is:

- Milo: a relatable overthinker in an oversized hoodie.
- Theo: a tiny floating logical brain with glasses.
- Impulse: a tiny chaotic red creature who gives terrible advice.

Write one highly relatable, funny, broadly understandable video for viewers
ages 16-35. The video must feel human and specific rather than generic AI copy.
Use only the three original characters above. Do not imitate copyrighted
characters, creators, shows, or scripts.

Return exactly five scenes in this order:
1. hook
2. situation
3. explanation
4. payoff
5. call_to_action

Requirements:
- Total narration should usually be 75-100 words, suitable for about 25-35 seconds.
- The hook must make the viewer recognize themselves immediately.
- Keep any psychology explanation modest and accurate. Do not diagnose medical
  or mental-health conditions and do not invent scientific claims.
- The explanation must use plain language.
- Each scene should have one clear visual action that can be drawn with simple
  cartoon shapes, message bubbles, clocks, phones, thought bubbles, or labels.
- on_screen_text must be punchy and no longer than about seven words.
- End with a natural prompt to comment, share, or tag a friend.
- Hashtags must omit the # symbol.
""".strip()


@dataclass(frozen=True)
class GenerationSettings:
    text_model: str = "gpt-5.6"


def generate_video_spec(
    *,
    api_key: str,
    topic: str,
    category: Category,
    tone: str = "funny, warm, and self-aware",
    settings: GenerationSettings | None = None,
) -> VideoSpec:
    """Generate a validated short-video specification using Structured Outputs."""
    if not api_key.strip():
        raise ValueError("An OpenAI API key is required.")
    if len(topic.strip()) < 4:
        raise ValueError("Please provide a more specific topic.")

    settings = settings or GenerationSettings()
    client = OpenAI(api_key=api_key.strip())

    user_prompt = f"""
Create a video about this relatable behavior:
{topic.strip()}

Category: {category.value}
Tone: {tone}

Make the scenario concrete enough that a viewer could comment, "This is
literally me." Avoid generic filler, unsupported statistics, and clinical
claims. The CTA should fit the topic rather than sounding like an advertisement.
""".strip()

    response = client.responses.parse(
        model=settings.text_model,
        instructions=SYSTEM_PROMPT,
        input=user_prompt,
        text_format=VideoSpec,
        store=False,
    )

    if response.output_parsed is None:
        raise RuntimeError("OpenAI returned no structured script.")

    return response.output_parsed
