from __future__ import annotations
import json,time,subprocess
from pathlib import Path
from PIL import Image
from .assets import AssetStore
from .compositor import Compositor
from .encoder import choose_encoder,ffmpeg_bin
from .typography import Typography
class Renderer:
    def __init__(self,config,store): self.config=config; self.store=store
    def render(self,plan,output,voice_path=None):
        w,h=self.config.output_size; fps=self.config.fps; exe=ffmpeg_bin('ffmpeg')
        if not exe: raise RuntimeError('FFmpeg is not available on PATH')
        enc=choose_encoder(self.config.encoder); output=Path(output); output.parent.mkdir(parents=True,exist_ok=True); temp=output.with_suffix('.partial.mp4')
        cmd=[exe,'-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r',str(fps),'-i','-']
        audio_inputs=[]
        if voice_path: cmd += ['-i',str(voice_path)]; audio_inputs.append(('1:a',0))
        music=self.config.root/'assets/music/music.mp3'
        music_present=bool(voice_path and not self.config.no_music and music.exists())
        if music_present: cmd += ['-stream_loop','-1','-i',str(music)]; audio_inputs.append((f'{len(audio_inputs)+1}:a',0))
        if voice_path and not self.config.no_sfx:
            for scene in plan:
                if not scene.get('sfx'): continue
                sfx=next((p for p in (self.config.root/'assets/sfx').glob('*.mp3') if p.stem.lower()==str(scene['sfx']).lower()),None)
                if sfx: cmd += ['-i',str(sfx)]; audio_inputs.append((f'{len(audio_inputs)+1}:a',int(scene['start']*1000)))
        filter_complex=None
        if voice_path and audio_inputs:
            filters=[f'[{audio_inputs[0][0]}]volume={self.config.voice_volume}[voice]']; mix=['[voice]']
            if music_present:
                filters.append(f'[{audio_inputs[1][0]}]volume={self.config.music_volume}[music]'); mix.append('[music]')
            for i,(src,delay) in enumerate(audio_inputs[2:],2): filters.append(f'[{src}]volume={self.config.sfx_volume},adelay={delay}|{delay}[s{i}]'); mix.append(f'[s{i}]')
            filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.95[aout]'); filter_complex=';'.join(filters)
        cmd += ['-map','0:v:0']
        if filter_complex: cmd += ['-filter_complex',filter_complex,'-map','[aout]','-c:a','aac','-ar','48000','-ac','2']
        else: cmd += ['-an']
        cmd += ['-c:v',enc,'-pix_fmt','yuv420p','-movflags','+faststart','-y',str(temp)]
        try: proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
        except OSError as e:
            if enc!='libx264':
                cmd[cmd.index('-c:v')+1]='libx264'; proc=subprocess.Popen(cmd,stdin=subprocess.PIPE); enc='libx264'
            else: raise RuntimeError(f'FFmpeg could not start: {e}')
        typo=Typography(self.config.root); comp=Compositor((w,h)); bg_cache={}; sticker_cache={}; total=max(1,int(max(x['end'] for x in plan)*fps)); started=time.perf_counter()
        try:
            for frame in range(total):
                t=frame/fps; scene=next((x for x in plan if x['start']<=t<x['end']),plan[-1]); bg_cache.setdefault(scene['background'],self.store.image(scene['background'],(w,h))); bg=bg_cache[scene['background']].resize((w,h),Image.Resampling.LANCZOS)
                imgs=[]
                for p in scene['stickers']: sticker_cache.setdefault(p,self.store.image(p,(260,260))); imgs.append(sticker_cache[p].copy())
                im=comp.frame(bg,imgs,typo,scene,t); proc.stdin.write(im.tobytes())
            proc.stdin.close(); rc=proc.wait()
            if rc: raise RuntimeError(f'FFmpeg exited with code {rc}')
            temp.replace(output)
        except BaseException:
            try: proc.kill(); proc.wait()
            except Exception: pass
            if temp.exists(): temp.unlink()
            raise
        return {'encoder':enc,'frames':total,'seconds':time.perf_counter()-started,'output':str(output)}
    def render_blueprint(self, blueprint, output, voice_path=None):
        # No planning occurs here: this is a pure adapter from serialized scene data to frames.
        plan=[]
        for s in blueprint['scenes']:
            c=s['captions'][0] if s.get('captions') else {'text':'','words':[]}
            plan.append({'text':c['text'],'highlight':[],'start':s['start_frame']/blueprint['video']['fps'],'end':s['end_frame']/blueprint['video']['fps'],'background':str(self.config.root/cast_path(s['background']['asset'])),'stickers':[str(self.config.root/cast_path(x['asset'])) for x in s.get('stickers',[])],'animation':'pop','layout':'center'})
        return self.render(plan,output,voice_path)

def cast_path(value):
    return value.replace('\\','/')
