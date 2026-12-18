"""Import and interpret manually supplied reel analytics without overclaiming causality."""
from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import json

@dataclass(frozen=True)
class ReelAnalytics:
    views: int
    unique_viewers: int | None = None
    average_watch_time: float | None = None
    duration: float | None = None
    skip_rate: float | None = None
    retention: dict[str, float] | None = None
    likes: int = 0; comments: int = 0; shares: int = 0; saves: int = 0; reposts: int = 0; profile_visits: int = 0; follows: int = 0
    @classmethod
    def from_dict(cls, value):
        value=dict(value); value["views"]=int(value.get("views",0)); value["retention"]={str(k):float(v) for k,v in (value.get("retention") or {}).items()}; return cls(**{k:value[k] for k in cls.__dataclass_fields__ if k in value})

def load_analytics(path: str | Path) -> ReelAnalytics:
    return ReelAnalytics.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))

def analyze(analytics: ReelAnalytics, scenes: list[dict]) -> dict:
    retention=analytics.retention or {}; exits=[]
    for checkpoint, value in retention.items():
        if value < 0.4:
            t=float(str(checkpoint).rstrip("s")); scene=next((s for s in scenes if float(s.get("start_seconds",0))<=t<float(s.get("end_seconds",0))),None)
            exits.append({"checkpoint":checkpoint,"retention":value,"scene_id":scene.get("id") if scene else None,"narrative_role":(scene.get("narrative") or {}).get("role") if scene else None})
    return {"views":analytics.views,"normalized_rates":{"like_rate":analytics.likes/max(1,analytics.views),"share_rate":analytics.shares/max(1,analytics.views),"profile_visit_rate":analytics.profile_visits/max(1,analytics.views)},"early_dropoffs":exits,"causality":"correlation_only; compare multiple reels before changing a rule"}
