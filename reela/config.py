from __future__ import annotations
from dataclasses import dataclass
from pathlib import Path
import random
@dataclass
class RenderConfig:
    root: Path
    width: int=1080; height: int=1920; fps: int=30
    seed: int=0; music_volume: float=.12; sfx_volume: float=.30; voice_volume: float=1.0
    animation_intensity: float=1.0; sticker_density: float=1.0; music_offset: float=0.0
    encoder: str="auto"; no_music: bool=False; no_sfx: bool=False; preview: bool=False
    debug_layout: bool=False
    debug_sync: bool=False
    @property
    def output_size(self): return (720,1280) if self.preview else (self.width,self.height)
    @classmethod
    def from_root(cls, root, **kwargs): return cls(Path(root), **kwargs)
def choose_seed(seed=None, randomize=False): return random.SystemRandom().randrange(1,2**31) if randomize or seed is None else seed
