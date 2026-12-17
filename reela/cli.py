from __future__ import annotations
import argparse,json,shutil,sys,time,traceback
from pathlib import Path
from .config import RenderConfig,choose_seed
from .schemas import VoiceDocument
from .assets import AssetStore
from .blueprint import build_blueprint,validate_blueprint
from .alignment import align_caption_words
from .renderer import Renderer
from .encoder import ffmpeg_bin,ffmpeg_version,nvidia_driver_version
from .typography_registry import validate_registry,registry
from .typography import Typography
from PIL import Image,ImageDraw
def root_path(): return Path(__file__).parents[1]
def load_registry(root):
    data=json.loads((root/'typography.json').read_text(encoding='utf-8')); validate_registry(data); return data
def duration_for(voice,doc):
    if not voice.exists():
        raise RuntimeError(f'Missing narration audio: {voice}')
    import subprocess
    try:
        value=float(subprocess.check_output(['ffprobe','-v','error','-show_entries','format=duration','-of','default=nw=1:nk=1',str(voice)],text=True).strip())
    except Exception as exc:
        raise RuntimeError('Unable to obtain authoritative narration duration with FFprobe') from exc
    if value <= 0: raise RuntimeError('Narration duration is empty or invalid')
    return value
def write_atomic(path,data):
    tmp=path.with_suffix(path.suffix+'.partial'); tmp.write_text(json.dumps(data,indent=2),encoding='utf-8'); tmp.replace(path)
def print_render_diagnostics(result, blueprint=None):
    if blueprint:
        print(f"Narration duration: {blueprint.get('narration_duration', blueprint['video']['duration']):.3f}s | Blueprint duration: {blueprint['video']['duration']:.3f}s | Total frames: {blueprint['video']['total_frames']}")
    elapsed=max(float(result.get('seconds',0)),1e-9)
    print(f"FFmpeg: {result.get('ffmpeg_version') or ffmpeg_version(ffmpeg_bin('ffmpeg'))} | NVIDIA driver: {result.get('driver_version') or nvidia_driver_version()}")
    print(f"Selected encoder: {result.get('encoder')} | Rendering FPS: {result.get('frames',0)/elapsed:.2f} | Execution: {elapsed:.2f}s | Output: {result.get('output_bytes',0)} bytes")
    if result.get('fallback_reason'): print(f"Encoder fallback reason: {result['fallback_reason']}")
def preview_styles(root):
    out=root/'output/style-previews'; out.mkdir(parents=True,exist_ok=True); typo=Typography(root); ids=list(registry()); cell=(320,115); sheet=Image.new('RGB',(cell[0]*4,cell[1]*13),(247,243,233)); d=ImageDraw.Draw(sheet)
    for i,sid in enumerate(ids):
        x=(i%4)*cell[0]; y=(i//4)*cell[1]; layer=Image.new('RGBA',cell,(247,243,233,255)); typo.draw_rich(layer,[{'text':'Aa Bb Cc','style':sid}],box=(8,30,cell[0]-16,65)); sheet.paste(layer.convert('RGB'),(x,y)); d.text((x+8,y+8),sid,fill=(20,20,20))
    sheet.save(out/'contact-sheet.jpg',quality=92); sheet.save(out/'mixed-caption-examples.jpg',quality=92); return str(out/'contact-sheet.jpg')
def main(argv=None):
    ap=argparse.ArgumentParser(); ap.add_argument('--preview',action='store_true'); ap.add_argument('--seed',type=int); ap.add_argument('--random',action='store_true'); ap.add_argument('--validate',action='store_true'); ap.add_argument('--validate-reel',action='store_true'); ap.add_argument('--inspect-reel',action='store_true'); ap.add_argument('--plan-only',action='store_true'); ap.add_argument('--render-only',action='store_true'); ap.add_argument('--reel',default='reel.json'); ap.add_argument('--preview-styles',action='store_true'); ap.add_argument('--encoder',choices=['auto','nvenc','cpu'],default='auto'); ap.add_argument('--no-music',action='store_true'); ap.add_argument('--no-sfx',action='store_true'); ap.add_argument('--music-volume',type=float,default=.12); ap.add_argument('--sfx-volume',type=float,default=.30); ap.add_argument('--voice-volume',type=float,default=1.0); ap.add_argument('--output',default='output/reel.mp4'); ap.add_argument('--debug-layout',action='store_true'); a=ap.parse_args(argv)
    root=root_path(); load_registry(root)
    if a.preview_styles: print(preview_styles(root)); return 0
    store=AssetStore(root); print(f'Asset validation: {"OK" if not store.validate() else "WARN"}')
    reel=root/a.reel
    if a.validate_reel or a.inspect_reel:
        try: bp=json.loads(reel.read_text(encoding='utf-8')); validate_blueprint(bp,root)
        except Exception as e: print(f'reel.json invalid: {e}',file=sys.stderr); return 2
        if a.validate_reel: print('reel.json: valid'); return 0
        scenes=bp['scenes']; chars=sum(len(s.get('characters',[])) for s in scenes); stickers=sum(len(s.get('stickers',[])) for s in scenes); memes=sum(len(s.get('memes',[])) for s in scenes); sfx=sum(len(s.get('sound_effects',[])) for s in scenes); keywords=sum(1 for s in scenes for c in s.get('captions',[]) for w in c.get('words',[]) if w.get('style')!=c.get('style'))
        print(json.dumps({'total_scenes':len(scenes),'total_frames':bp['video']['total_frames'],'characters':chars,'character_coverage_percent':round(100*sum(max(0,x['end_frame']-x['start_frame']) for s in scenes for x in s.get('characters',[]))/bp['video']['total_frames'],2),'stickers':stickers,'memes':memes,'sound_effects':sfx,'keyword_styled_words':keywords,'transitions':sum(1 for s in scenes if s.get('transitions',{}).get('type')!='hard-cut'),'narration_duration':bp.get('narration_duration'),'expected_output_duration':bp['video']['duration']},indent=2)); return 0
    if a.render_only:
        try: bp=json.loads(reel.read_text(encoding='utf-8')); validate_blueprint(bp,root)
        except Exception as e: print(f'Cannot load blueprint: {e}',file=sys.stderr); return 2
        cfg=RenderConfig.from_root(root,preview=a.preview,encoder=a.encoder,no_music=a.no_music,no_sfx=a.no_sfx,music_volume=a.music_volume,sfx_volume=a.sfx_volume,voice_volume=a.voice_volume,fps=bp['video']['fps'],debug_layout=a.debug_layout); voice=root/bp['audio']['voice']['file']
        try:
            out=a.output
            if a.debug_layout and out=='output/reel.mp4': out='output/reel.debug-layout.mp4'
            result=Renderer(cfg,store).render_blueprint(bp,out,voice if voice.exists() else None); print_render_diagnostics(result,bp); print(json.dumps(result,indent=2)); return 0
        except Exception:
            print('Render failed; complete traceback follows:',file=sys.stderr); traceback.print_exc(file=sys.stderr); return 1
    if a.validate: return 0 if not store.validate() else 2
    voice_json=root/'assets/voice/voice.json'; voice=root/'assets/voice/voice.mp3'
    if not voice_json.exists(): print(f'Missing narration schema: {voice_json}',file=sys.stderr); return 2
    try:
        doc=VoiceDocument.model_validate_json(voice_json.read_text(encoding='utf-8')); seed=choose_seed(a.seed if a.seed is not None else doc.seed,a.random); cfg=RenderConfig.from_root(root,seed=seed,preview=a.preview,encoder=a.encoder,music_volume=a.music_volume,sfx_volume=a.sfx_volume,voice_volume=a.voice_volume,no_music=a.no_music,no_sfx=a.no_sfx,fps=doc.fps or 30); narration_duration=duration_for(voice,doc); aligned_words={}; alignment_mode='approximate'; alignment_warnings=['word-level transcription unavailable; equal-interval fallback is explicitly recorded']
        try:
            from .transcription import transcribe
            transcript=transcribe(voice,str(root/'cache/transcripts'))
            if transcript.get('words'):
                captions=doc.normalized_captions(); step=narration_duration/max(1,len(captions))
                for i,caption in enumerate(captions):
                    a0=float(caption.start if caption.start is not None else i*step); b0=float(caption.end if caption.end is not None else (i+1)*step); aligned_words[i],missing=align_caption_words(caption.text,a0,b0,transcript['words'])
                    if missing: alignment_warnings.append(f'caption {i+1}: {missing} words used fallback timing')
                alignment_mode='whisper-word-timestamps'; alignment_warnings=[]
        except Exception as alignment_error:
            alignment_warnings.append(str(alignment_error))
        print(f'Alignment: {alignment_mode}' + (f' | warnings={len(alignment_warnings)}' if alignment_warnings else ''))
        bp=build_blueprint(doc,store,seed,narration_duration,cfg,aligned_words=aligned_words,alignment_mode=alignment_mode,alignment_warnings=alignment_warnings); validate_blueprint(bp,root)
    except Exception as e:
        print(f'Input processing failed: {e}',file=sys.stderr); return 2
    if reel.exists():
        hist=root/'output/blueprint-history'; hist.mkdir(parents=True,exist_ok=True); shutil.copy2(reel,hist/f'{reel.stem}-{int(time.time())}.json')
    write_atomic(reel,bp); print(f'Blueprint written: {reel} | scenes={len(bp["scenes"])} frames={bp["video"]["total_frames"]} seed={seed}')
    if a.plan_only: return 0
    try:
        result=Renderer(cfg,store).render_blueprint(bp,a.output,voice if voice.exists() else None); print_render_diagnostics(result,bp); print(json.dumps(result,indent=2)); return 0
    except Exception:
        print('Render failed; complete traceback follows:',file=sys.stderr); traceback.print_exc(file=sys.stderr); return 1
