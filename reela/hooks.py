"""Fact-preserving hook candidates and deterministic selection."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import re

STRATEGIES = ("achievement", "contradiction", "transformation", "unexpected_fact", "question", "curiosity", "conflict", "outcome_first", "evidence_first")

@dataclass(frozen=True)
class HookCandidate:
    text: str
    strategy: str
    scores: dict[str, float]
    factual_basis: tuple[str, ...]
    visual_potential: float
    selected: bool = False

    @property
    def score(self): return round(sum(self.scores.values()) / max(1, len(self.scores)), 4)
    def as_dict(self):
        d=asdict(self); d["factual_basis"]=list(self.factual_basis); d["score"]=self.score; return d

def generate_candidates(facts: list[str]) -> list[HookCandidate]:
    if not facts: return []
    first=facts[0].strip().rstrip(".")
    joined=" ".join(f.strip().rstrip(".") for f in facts[:2])
    candidates=[
        (f"{first}.", "outcome_first"),
        (f"It started with {first.lower()}.", "unexpected_fact"),
        (f"What happens when {first.lower()}?", "question"),
        (f"From {first.lower()} to a story still in progress.", "transformation"),
        (f"{joined}.", "evidence_first"),
    ]
    out=[]
    for text,strategy in candidates:
        words=len(text.split()); concrete=sum(bool(re.search(r"\d|Windows|Rust|database|newspaper|computer", w, re.I)) for w in text.split())
        scores={"clarity":1.0 if words<=12 else .72,"curiosity":.92 if strategy in {"question","unexpected_fact","contradiction"} else .7,"specificity":min(1, .55+concrete*.12),"emotional_impact":.82 if strategy in {"transformation","outcome_first"} else .64,"novelty":.75,"relevance":.95,"factual_accuracy":1.0,"visual_potential":.86,"audience_relevance":.8}
        out.append(HookCandidate(text,strategy,scores,tuple(facts[:2]),scores["visual_potential"]))
    return out

def select_hook(candidates: list[HookCandidate]) -> HookCandidate:
    if not candidates: raise ValueError("at least one factual hook candidate is required")
    best=max(candidates,key=lambda item:(item.score, -len(item.text), item.strategy))
    return HookCandidate(best.text,best.strategy,best.scores,best.factual_basis,best.visual_potential,True)
