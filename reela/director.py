"""Deterministic narrative direction for scrapbook reels.

The director is deliberately provider-independent: an AI provider may supply
source material or candidate copy, but the renderer receives a validated,
fully-resolved direction object and never improvises creative choices.
"""
from __future__ import annotations

from dataclasses import dataclass, asdict
import re
from typing import Iterable

NARRATIVE_ROLES = {
    "primary_hook", "secondary_hook", "re_hook", "context", "setup",
    "curiosity_gap", "conflict", "escalation", "contrast", "discovery",
    "evidence", "achievement", "failure", "emotional_low", "emotional_high",
    "turning_point", "revelation", "payoff", "reflection", "call_to_action",
    "closing",
}

PROFILES = {
    "personal_branding": {"hook": 0.92, "emotion": 0.82, "cta": "reflection"},
    "viral_discovery": {"hook": 1.0, "emotion": 0.72, "cta": "share"},
    "educational": {"hook": 0.78, "emotion": 0.52, "cta": "save"},
    "product_promotion": {"hook": 0.86, "emotion": 0.6, "cta": "demo"},
    "documentary_storytelling": {"hook": 0.86, "emotion": 0.9, "cta": "reflection"},
    "startup_discovery": {"hook": 0.94, "emotion": 0.7, "cta": "curiosity"},
}

@dataclass(frozen=True)
class SceneDirection:
    role: str
    emotion: str
    intensity: float
    curiosity: float
    visual_intensity: float
    information_density: float
    importance: float
    intended_response: str
    visual_focus: str
    open_loops: tuple[str, ...]
    resolved_loops: tuple[str, ...]
    editing_strategy: str
    recommended_duration: float
    layout_preset: str
    camera_effect: str
    transition: str
    sfx: str | None = None

    def as_dict(self):
        result = asdict(self)
        result["open_loops"] = list(self.open_loops)
        result["resolved_loops"] = list(self.resolved_loops)
        return result

def _has(text: str, *words: str) -> bool:
    value = text.casefold()
    return any(word in value for word in words)

def classify_role(index: int, total: int, text: str, previous: str | None = None) -> str:
    if index == 0: return "primary_hook"
    if index == total - 1: return "closing"
    if _has(text, "but", "however", "instead", "failed", "crash", "bug"): return "conflict"
    if _has(text, "newspaper", "recognized", "featured", "built", "database", "liorandb"): return "evidence" if _has(text, "newspaper", "featured") else "revelation"
    if _has(text, "then", "later", "after", "from") and previous == "primary_hook": return "context"
    if _has(text, "curious", "wondered", "question", "why"): return "curiosity_gap"
    if index % 3 == 0: return "re_hook"
    return "setup"

def _layout(role: str, text: str) -> str:
    if _has(text, "database", "rust", "code", "programming", "computer"): return "evidence_showcase"
    if _has(text, "newspaper", "recognized", "featured"): return "newspaper_collage"
    if any(c.isdigit() for c in text): return "oversized_number"
    return {
        "primary_hook": "full_screen_typography", "re_hook": "keyword_hero",
        "conflict": "split_composition", "closing": "minimal_reflective",
        "curiosity_gap": "question_answer", "context": "timeline",
        "revelation": "hero_achievement", "evidence": "evidence_showcase",
    }.get(role, "layered_scrapbook")

def direct_scene(index: int, total: int, text: str, duration: float, profile: str = "personal_branding", previous_role: str | None = None) -> SceneDirection:
    role = classify_role(index, total, text, previous_role)
    high = role in {"primary_hook", "re_hook", "revelation", "achievement", "conflict"}
    low = role in {"context", "reflection", "closing"}
    emotion = "surprise" if role in {"primary_hook", "revelation"} else "tension" if role in {"conflict", "curiosity_gap"} else "warmth" if role in {"closing", "reflection"} else "focus"
    intensity = 0.92 if high else 0.42 if low else 0.68
    if profile in PROFILES: intensity = min(1.0, intensity * (0.9 + PROFILES[profile]["emotion"] * 0.15))
    curiosity = 0.9 if role in {"primary_hook", "re_hook", "curiosity_gap", "conflict"} else 0.35 if role in {"payoff", "closing"} else 0.58
    focus = "headline" if role in {"primary_hook", "revelation", "re_hook"} else "evidence" if role == "evidence" else "character"
    opens = ("origin_story",) if role in {"primary_hook", "context", "curiosity_gap"} else ()
    resolved = ("origin_story",) if role in {"revelation", "payoff", "closing"} else ()
    strategy = "impact_cut" if high else "hold_and_explain" if low else "phrase_reveal"
    return SceneDirection(role, emotion, round(intensity, 3), round(curiosity, 3), round(intensity, 3), round(min(1, len(text.split()) / 12), 3), 1.0 if high else 0.7, "continue" if curiosity > .6 else "connect", focus, opens, resolved, strategy, max(0.8, duration), _layout(role, text), "punch_in" if high else "slow_zoom" if low else "push_in", "hard-cut" if high else "paper-slide", "soft_impact" if role in {"primary_hook", "revelation"} else None)

def direct_scenes(texts: Iterable[str], durations: Iterable[float], profile: str = "personal_branding") -> list[SceneDirection]:
    texts, durations = list(texts), list(durations)
    out=[]; previous=None
    for i, (text, duration) in enumerate(zip(texts, durations)):
        item=direct_scene(i, len(texts), text, duration, profile, previous)
        out.append(item); previous=item.role
    return out
