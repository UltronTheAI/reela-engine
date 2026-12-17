from __future__ import annotations
import argparse,json,time,sys
from pathlib import Path
from .config import RenderConfig,choose_seed
from .schemas import VoiceDocument
from .assets import AssetStore
from .planner import plan
from .renderer import Renderer
def main(argv=None):
    ap=argparse.ArgumentParser(description='Generate a scrapbook Instagram Reel locally')
    ap.add_argument('--preview',action='store_true'); ap.add_argument('--seed',type=int); ap.add_argument('--random',action='store_true'); ap.add_argument('--validate',action='store_true'); ap.add_argument('--plan-only',action='store_true'); ap.add_argument('--encoder',choices=['auto','nvenc','cpu'],default='auto'); ap.add_argument('--no-music',action='store_true'); ap.add_argument('--no-sfx',action='store_true'); ap.add_argument('--music-volume',type=float,default=.12); ap.add_argument('--sfx-volume',type=float,default=.30); ap.add_argument('--voice-volume',type=float,default=1.0); ap.add_argument('--output',default='output/reel.mp4'); ap.add_argument('--approximate-timing',action='store_true')
    a=ap.parse_args(argv); root=Path(__file__).parents[1]; store=AssetStore(root); errors=store.validate()
    print(f'Asset validation: {"OK" if not errors else "missing "+str(len(errors))}')
    if a.validate: return 0 if not errors else 2
    voice_json=root/'assets/voice/voice.json'; voice=root/'assets/voice/voice.mp3'
    if not voice_json.exists(): print(f'Missing narration schema: {voice_json}',file=sys.stderr); return 2
    doc=VoiceDocument.model_validate_json(voice_json.read_text(encoding='utf-8')); duration=0
    if voice.exists():
        import subprocess
        try: duration=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(voice)],text=True).strip())
        except Exception: duration=0
    if not duration: duration=max(2.0,len(' '.join(s.text for s in doc.sentences).split())/.32)
    seed=choose_seed(a.seed if a.seed is not None else doc.seed,a.random); cfg=RenderConfig.from_root(root,seed=seed,preview=a.preview,encoder=a.encoder,music_volume=a.music_volume,sfx_volume=a.sfx_volume,voice_volume=a.voice_volume,no_music=a.no_music,no_sfx=a.no_sfx,fps=doc.fps or 30); rng=__import__('random').Random(seed); scenes=plan(doc,store,rng,duration)
    (root/'output').mkdir(exist_ok=True); (root/'output/timeline.json').write_text(json.dumps({'seed':seed,'duration':duration,'scenes':scenes},indent=2),encoding='utf-8'); print(f'Narration duration: {duration:.2f}s | Scenes: {len(scenes)} | Seed: {seed}')
    if a.plan_only: return 0
    if not voice.exists(): print(f'Missing narration audio: {voice}',file=sys.stderr); return 2
    try: info=Renderer(cfg,store).render(scenes,a.output,voice); print(json.dumps(info,indent=2)); return 0
    except Exception as e: print(f'Render failed: {e}',file=sys.stderr); return 1
