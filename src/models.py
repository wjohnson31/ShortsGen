from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, Field, model_validator


class Category(str, Enum):
    social_awkwardness = "social awkwardness"
    overthinking = "overthinking"
    relationships = "relationships and texting"
    procrastination = "procrastination"
    work_school = "work and school"
    money = "money habits"
    phone_habits = "phone habits"


class SceneType(str, Enum):
    hook = "hook"
    situation = "situation"
    explanation = "explanation"
    payoff = "payoff"
    call_to_action = "call_to_action"


class CharacterName(str, Enum):
    milo = "Milo"
    theo = "Theo"
    impulse = "Impulse"


class Scene(BaseModel):
    scene_type: SceneType
    narration: str = Field(min_length=8, max_length=260)
    character: CharacterName
    emotion: Literal[
        "neutral",
        "worried",
        "embarrassed",
        "confused",
        "confident",
        "excited",
        "annoyed",
        "mischievous",
    ]
    visual_primary: str = Field(min_length=1, max_length=100)
    visual_secondary: str = Field(min_length=1, max_length=100)
    on_screen_text: str = Field(min_length=1, max_length=70)


class VideoSpec(BaseModel):
    title: str = Field(min_length=5, max_length=80)
    category: Category
    hook: str = Field(min_length=8, max_length=120)
    scenes: list[Scene] = Field(min_length=5, max_length=5)
    caption: str = Field(min_length=5, max_length=180)
    hashtags: list[str] = Field(min_length=2, max_length=5)

    @model_validator(mode="after")
    def validate_scene_order(self) -> "VideoSpec":
        expected = [
            SceneType.hook,
            SceneType.situation,
            SceneType.explanation,
            SceneType.payoff,
            SceneType.call_to_action,
        ]
        actual = [scene.scene_type for scene in self.scenes]
        if actual != expected:
            raise ValueError(f"Scenes must appear in this order: {expected}")
        return self

    @property
    def full_narration(self) -> str:
        return " ".join(scene.narration.strip() for scene in self.scenes)

    @property
    def word_count(self) -> int:
        return len(self.full_narration.split())
