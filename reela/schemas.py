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
    @field_validator("start","end")
    @classmethod
    def nonnegative(cls,v):
        if v is not None and v<0: raise ValueError("timestamps must be nonnegative")
        return v
    @model_validator(mode="after")
    def valid_range(self):
        if self.start is not None and self.end is not None and self.end<=self.start: raise ValueError("end must be greater than start")
        return self
class VoiceDocument(BaseModel):
    model_config=ConfigDict(extra="allow")
    title: str="Reela"
    sentences: list[Sentence] = Field(min_length=1)
    seed: Optional[int]=None; theme: str="pastel"; fps: Optional[int]=None
    resolution: Optional[tuple[int,int]]=None; music_volume: Optional[float]=None; sfx_volume: Optional[float]=None
    voice_volume: Optional[float]=None; animation_intensity: float=1.0; sticker_density: float=1.0
    background_change_frequency: float=3.0; music_start_offset: float=0.0
    @model_validator(mode="after")
    def ranges(self):
        for n in ("music_volume","sfx_volume","voice_volume"):
            if getattr(self,n) is not None and not 0<=getattr(self,n)<=2: raise ValueError(f"{n} out of range")
        explicit=[s for s in self.sentences if s.start is not None or s.end is not None]
        if explicit and len(explicit)!=len(self.sentences): raise ValueError("timestamps must be supplied for every sentence or none")
        for a,b in zip(self.sentences,self.sentences[1:]):
            if a.end is not None and b.start is not None and b.start<a.end: raise ValueError("overlapping sentence ranges")
        return self
