from __future__ import annotations
import subprocess,tempfile,time
from pathlib import Path
from PIL import Image
from .assets import AssetStore
from .compositor import Compositor
from .encoder import choose_encoder,ffmpeg_bin,probe_capabilities
from .typography import Typography
class EncoderFailure(RuntimeError): pass
class Renderer:
    def __init__(self,config,store): self.config=config; self.store=store
    def render(self,plan,output,voice_path=None):
        requested=self.config.encoder; encoder,cap=choose_encoder(requested,self.config.root); fallback_reason=None
        if requested == 'auto' and encoder == 'libx264' and cap.get('nvenc') and not cap['nvenc'].get('ok'):
            fallback_reason=cap['nvenc'].get('reason')
        try: info=self._render_once(plan,output,voice_path,encoder); info.update({'ffmpeg_version':cap.get('ffmpeg_version'),'driver_version':cap.get('driver_version'),'nvenc_status':cap.get('nvenc',{}),'fallback_reason':fallback_reason}); return info
        except (EncoderFailure,BrokenPipeError,OSError,subprocess.SubprocessError) as first:
            if encoder!='h264_nvenc' or requested=='nvenc': raise RuntimeError(str(first)) from first
            fallback_reason=str(first); info=self._render_once(plan,output,voice_path,'libx264'); info.update({'ffmpeg_version':cap.get('ffmpeg_version'),'driver_version':cap.get('driver_version'),'nvenc_status':cap.get('nvenc',{}),'fallback_reason':fallback_reason}); return info
    def _render_once(self,plan,output,voice_path,encoder):
        exe=ffmpeg_bin('ffmpeg')
        if not exe: raise RuntimeError('FFmpeg is not available on PATH')
        w,h=self.config.output_size; fps=self.config.fps; output=Path(output); output.parent.mkdir(parents=True,exist_ok=True); temp=output.with_suffix('.partial.mp4')
        if temp.exists(): temp.unlink()
        cmd=[exe,'-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r',str(fps),'-i','-']; audio_inputs=[]
        if voice_path: cmd += ['-i',str(voice_path)]; audio_inputs.append(('1:a',0))
        music=self.config.root/'assets/music/music.mp3'; music_present=bool(voice_path and not self.config.no_music and music.exists())
        if music_present: cmd += ['-stream_loop','-1','-i',str(music)]; audio_inputs.append((f'{len(audio_inputs)+1}:a',0))
        if voice_path and not self.config.no_sfx:
            for scene in plan:
                if not scene.get('sfx'): continue
                sfx=next((p for p in (self.config.root/'assets/sfx').glob('*.mp3') if p.stem.lower()==str(scene['sfx']).lower()),None)
                if sfx: cmd += ['-i',str(sfx)]; audio_inputs.append((f'{len(audio_inputs)+1}:a',int(scene['start']*1000)))
        fc=None
        if voice_path and audio_inputs:
            filters=[f'[{audio_inputs[0][0]}]volume={self.config.voice_volume}[voice]']; mix=['[voice]']
            if music_present: filters.append(f'[{audio_inputs[1][0]}]volume={self.config.music_volume}[music]'); mix.append('[music]')
            for i,(src,delay) in enumerate(audio_inputs[2:],2): filters.append(f'[{src}]volume={self.config.sfx_volume},adelay={delay}|{delay}[s{i}]'); mix.append(f'[s{i}]')
            filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.95[aout]'); fc=';'.join(filters)
        cmd += ['-map','0:v:0']
        if fc: cmd += ['-filter_complex',fc,'-map','[aout]','-c:a','aac','-ar','48000','-ac','2']
        else: cmd += ['-an']
        cmd += ['-c:v',encoder,'-pix_fmt','yuv420p']
        if encoder=='libx264': cmd += ['-preset','ultrafast' if self.config.preview else 'veryfast','-crf','20']
        duration=max(0.0,max(x['end'] for x in plan))
        cmd += ['-t',f'{duration:.6f}','-movflags','+faststart','-y',str(temp)]
        err_file=temp.with_suffix('.ffmpeg.stderr'); started=time.perf_counter()
        try:
            with err_file.open('w+',encoding='utf-8',errors='replace') as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
                typo=Typography(self.config.root); comp=Compositor((w,h)); bg_cache={}; sticker_cache={}; total=max(1,int(max(x['end'] for x in plan)*fps))
                try:
                    for frame in range(total):
                        t=frame/fps; scene=next((x for x in plan if x['start']<=t<x['end']),plan[-1]); bg_cache.setdefault(scene['background'],self.store.image(scene['background'],(w,h))); bg=bg_cache[scene['background']].resize((w,h),Image.Resampling.LANCZOS); imgs=[]
                        for p in scene['stickers']: sticker_cache.setdefault(p,self.store.image(p,(260,260))); imgs.append(sticker_cache[p].copy())
                        proc.stdin.write(comp.frame(bg,imgs,typo,scene,t).tobytes())
                    proc.stdin.close()
                except (BrokenPipeError,OSError) as e:
                    try: proc.kill()
                    except OSError: pass
                    proc.wait(); raise EncoderFailure(f'encoder pipe failed ({encoder}): {e}') from e
                rc=proc.wait(); err.seek(0); stderr=err.read().strip()
            if rc!=0: raise EncoderFailure(f'{encoder} failed with exit {rc}: {stderr}')
            if not temp.exists() or temp.stat().st_size==0: raise EncoderFailure(f'{encoder} produced no output: {stderr}')
            temp.replace(output); return {'encoder':encoder,'frames':total,'seconds':time.perf_counter()-started,'output':str(output),'output_bytes':output.stat().st_size}
        finally:
            if err_file.exists(): err_file.unlink()
            if temp.exists(): temp.unlink()
    def render_blueprint(self,blueprint,output,voice_path=None):
        plan=[]
        for s in blueprint['scenes']:
            c=s['captions'][0] if s.get('captions') else {'text':''}; plan.append({'text':c['text'],'highlight':[],'start':s['start_frame']/blueprint['video']['fps'],'end':s['end_frame']/blueprint['video']['fps'],'background':str(self.config.root/cast_path(s['background']['asset'])),'stickers':[str(self.config.root/cast_path(x['asset'])) for x in s.get('stickers',[])],'animation':'pop','layout':'center'})
        return self.render(plan,output,voice_path)
def cast_path(value): return value.replace('\\','/')
