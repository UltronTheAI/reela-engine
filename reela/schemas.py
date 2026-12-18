from __future__ import annotations
from typing import Optional
from pydantic import BaseModel, Field, ConfigDict, field_validator, model_validator
class Sentence(BaseModel):
    model_config=ConfigDict(extra="ignore")
    text: str = Field(min_length=1)
    highlight: list[str]=[]
    start: Optional[float]=None; end: Optional[float]=None
    character: Optional[str]=None; background: Optional[str]=None; animation: Optional[str]=None
    sfx: Optional[str]=None; stickers: list[str]=[]; layout: str="center"
    narrative: Optional[dict] = None
    visual_focus: Optional[str] = None
    @field_validator("start","end")
    @classmethod
    def nonnegative(cls,v):
        if v is not None and v<0: raise ValueError("timestamps must be nonnegative")
        return v
    @model_validator(mode="after")
    def valid_range(self):
        if self.start is not None and self.end is not None and self.end<=self.start: raise ValueError("end must be greater than start")
        return self
class KeywordStyle(BaseModel):
    text: str = Field(min_length=1); style: str='auto'; animation: Optional[str]=None; sfx: Optional[str]=None; occurrence: Optional[int]=None; start: Optional[int]=None; end: Optional[int]=None
class Caption(BaseModel):
    text: str=Field(min_length=1); style: str='auto'; keywords: list[KeywordStyle]=[]; highlight: list[str]=[]; start: Optional[float]=None; end: Optional[float]=None
    character: Optional[str]=None; background: Optional[str]=None; animation: Optional[str]=None; sfx: Optional[str]=None; stickers: list[str]=[]; layout: str='center'
    narrative: Optional[dict] = None
    visual_focus: Optional[str] = None
    @model_validator(mode='after')
    def valid(self):
        if self.start is not None and self.start<0 or self.end is not None and self.end<0: raise ValueError('caption timestamps must be nonnegative')
        if self.start is not None and self.end is not None and self.end<=self.start: raise ValueError('caption end must exceed start')
        return self
class VoiceDocument(BaseModel):
    model_config=ConfigDict(extra="allow")
    title: str="Reela"
    sentences: list[Sentence] = Field(default_factory=list)
    captions: Optional[list[Caption]]=None
    seed: Optional[int]=None; theme: str="pastel"; fps: Optional[int]=None
    resolution: Optional[tuple[int,int]]=None; music_volume: Optional[float]=None; sfx_volume: Optional[float]=None
    voice_volume: Optional[float]=None; animation_intensity: float=1.0; sticker_density: float=1.0
    background_change_frequency: float=3.0; music_start_offset: float=0.0
    profile: str = "personal_branding"
    target_duration: Optional[float] = None
    duration_strategy: str = "source"
    safe_areas: dict[str, float] = Field(default_factory=lambda: {"top": 80, "right": 160, "bottom": 320, "left": 70})
    hook_candidates: list[str] = Field(default_factory=list)
    @model_validator(mode="after")
    def ranges(self):
        if not self.sentences and not self.captions: raise ValueError('either sentences or captions is required')
        for n in ("music_volume","sfx_volume","voice_volume"):
            if getattr(self,n) is not None and not 0<=getattr(self,n)<=2: raise ValueError(f"{n} out of range")
        explicit=[s for s in self.sentences if s.start is not None or s.end is not None]
        if explicit and len(explicit)!=len(self.sentences): raise ValueError("timestamps must be supplied for every sentence or none")
        for a,b in zip(self.sentences,self.sentences[1:]):
            if a.end is not None and b.start is not None and b.start<a.end: raise ValueError("overlapping sentence ranges")
        if self.profile not in {"personal_branding","viral_discovery","educational","product_promotion","documentary_storytelling","startup_discovery"}:
            raise ValueError(f"unsupported content profile: {self.profile}")
        if self.target_duration is not None and self.target_duration <= 0: raise ValueError("target_duration must be positive")
        return self
    def normalized_captions(self):
        if self.captions is not None: return self.captions
        return [Caption(text=s.text,highlight=s.highlight,start=s.start,end=s.end,style='auto',character=s.character,background=s.background,animation=s.animation,sfx=s.sfx,stickers=s.stickers,layout=s.layout,narrative=s.narrative,visual_focus=s.visual_focus) for s in self.sentences]
