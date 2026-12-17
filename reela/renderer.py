from __future__ import annotations

import subprocess
import time
from pathlib import Path
from PIL import Image

from .assets import AssetStore
from .compositor import Compositor
from .encoder import choose_encoder, ffmpeg_bin
from .typography import Typography


class EncoderFailure(RuntimeError):
    pass


class Renderer:
    def __init__(self, config, store: AssetStore):
        self.config, self.store = config, store

    def render(self, plan, output, voice_path=None):
        """Legacy plan entry point retained for compatibility."""
        scenes=[]
        for i,item in enumerate(plan):
            background=Path(item.get('background',''))
            background=str(background.relative_to(self.config.root)).replace('\\','/') if background.is_absolute() and str(background).startswith(str(self.config.root)) else 'assets/background/minimal-white.png'
            scenes.append({'id':f'legacy-{i}','start_frame':round(item['start']*self.config.fps),'end_frame':round(item['end']*self.config.fps),'background':{'asset':background},'characters':[],'captions':[{'id':f'caption-{i}','text':item.get('text',''),'style':'serif-classic','box':[70,650,850,420],'start_frame':round(item['start']*self.config.fps),'end_frame':round(item['end']*self.config.fps),'words':[]}],'stickers':[{'asset':str(Path(x).relative_to(self.config.root)).replace('\\','/') if Path(x).is_absolute() else str(x),'x':200+j*200,'y':400,'width':180,'start_frame':round(item['start']*self.config.fps),'end_frame':round(item['end']*self.config.fps),'animation':{'type':'pop'}} for j,x in enumerate(item.get('stickers',[]))],'memes':[],'sound_effects':[],'transitions':{'type':'hard-cut','duration_frames':0}})
        bp={'video':{'width':self.config.width,'height':self.config.height,'fps':self.config.fps,'duration':max(x['end_frame'] for x in scenes)/self.config.fps,'total_frames':max(x['end_frame'] for x in scenes)},'audio':{},'scenes':scenes}
        return self.render_blueprint(bp,output,voice_path)

    def _asset(self, relative, size=None):
        return self.store.image(self.config.root / str(relative).replace('\\','/'), size)

    def _scene_frame(self, blueprint, frame, comp, typo):
        scenes=blueprint['scenes']; active=next((s for s in scenes if s['start_frame']<=frame<s['end_frame']),scenes[-1])
        def render(s): return comp.render_scene(s,frame, self._asset, typo, (blueprint['video']['width'],blueprint['video']['height']))
        idx=scenes.index(active); transition=active.get('transitions',{}); duration=int(transition.get('duration_frames',0)); kind=transition.get('type','hard-cut')
        if idx and duration and kind!='hard-cut' and frame-active['start_frame']<duration:
            previous=scenes[idx-1]; old=comp.render_scene(previous,previous['end_frame']-1,self._asset,typo,(blueprint['video']['width'],blueprint['video']['height'])); new=render(active); p=(frame-active['start_frame'])/max(1,duration)
            if kind=='white-flash':
                out=ImageBlend(old,new,p); flash=max(0,1-abs(p-.5)*2); overlay=old.copy(); overlay.paste((255,255,255,255),(0,0,overlay.width,overlay.height)); return ImageBlend(out,overlay,flash*.55)
            if kind in ('paper-slide','slide-left','slide-right'):
                from PIL import ImageChops
                width,height=new.size; shift=round(width*(1-p))
                if kind=='slide-right': shift=-shift
                result=Image.new('RGBA',(width,height)); result.paste(old,(-shift,0)); result.paste(new,(shift if kind!='slide-right' else width-shift,0)); return result
            return ImageBlend(old,new,p)
        return render(active)

    def _audio_inputs(self, cmd, blueprint, voice_path):
        inputs=[]; audio=blueprint.get('audio',{})
        if voice_path and Path(voice_path).exists(): cmd += ['-i',str(voice_path)]; inputs.append(('1:a',0,audio.get('voice',{}).get('volume',self.config.voice_volume),{}))
        music=audio.get('music',{}); music_path=self.config.root / str(music.get('file','assets/music/music.mp3'))
        music_present=bool(voice_path and music_path.exists() and not self.config.no_music)
        if music_present: cmd += ['-stream_loop','-1','-i',str(music_path)]; inputs.append((f'{len(inputs)+1}:a',0,music.get('volume',self.config.music_volume),{}))
        if voice_path and not self.config.no_sfx:
            for scene in blueprint.get('scenes',[]):
                for event in scene.get('sound_effects',[]):
                    path=self.config.root / str(event.get('asset',''))
                    if not path.exists(): raise FileNotFoundError(f'missing sound effect: {event.get("asset")}')
                    delay=round(event.get('start_frame',scene['start_frame'])*1000/blueprint['video']['fps']); cmd += ['-i',str(path)]; inputs.append((f'{len(inputs)+1}:a',delay,event.get('gain',audio.get('sfx_volume',self.config.sfx_volume)),event))
        return inputs

    def _command(self, blueprint, output, voice_path, encoder):
        v=blueprint['video']; w,h=self.config.output_size; fps=v['fps']; temp=Path(output).with_suffix('.partial.mp4')
        cmd=[ffmpeg_bin('ffmpeg'),'-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r',str(fps),'-i','-']; inputs=self._audio_inputs(cmd,blueprint,voice_path); filters=[]; mix=[]
        if inputs:
            for n,(source,delay,gain,event) in enumerate(inputs):
                label=f'a{n}'; extra=[]
                if event.get('trim_start') is not None: extra.append(f"atrim=start={float(event['trim_start'])}")
                if event.get('trim_duration') is not None: extra.append(f"atrim=duration={float(event['trim_duration'])}")
                if event.get('fade_in') is not None: extra.append(f"afade=t=in:st=0:d={float(event['fade_in'])}")
                if event.get('fade_out') is not None and event.get('trim_duration') is not None: extra.append(f"afade=t=out:st={max(0,float(event['trim_duration'])-float(event['fade_out']))}:d={float(event['fade_out'])}")
                label_expr=f'[{source}]volume={float(gain)}'+(','+','.join(extra) if extra else '')+(f',adelay={delay}|{delay}' if delay else '')+f'[{label}]'; filters.append(label_expr); mix.append(f'[{label}]')
            filters.append(''.join(mix)+f'amix=inputs={len(mix)}:duration=first:dropout_transition=2:normalize=0,alimiter=limit=0.95[aout]')
        cmd += ['-map','0:v:0']
        if filters: cmd += ['-filter_complex',';'.join(filters),'-map','[aout]','-c:a','aac','-ar','48000','-ac','2']
        else: cmd += ['-an']
        cmd += ['-c:v',encoder,'-pix_fmt','yuv420p']
        if encoder=='libx264': cmd += ['-preset','ultrafast' if self.config.preview else 'veryfast','-crf','20']
        cmd += ['-t',f'{v["duration"]:.6f}','-movflags','+faststart','-y',str(temp)]
        return cmd,temp

    def _render_once(self, blueprint, output, voice_path, encoder):
        exe=ffmpeg_bin('ffmpeg')
        if not exe: raise RuntimeError('FFmpeg is not available on PATH')
        output=Path(output); output.parent.mkdir(parents=True,exist_ok=True); cmd,temp=self._command(blueprint,output,voice_path,encoder)
        if temp.exists(): temp.unlink()
        err_file=temp.with_suffix('.ffmpeg.stderr'); started=time.perf_counter(); proc=None
        try:
            with err_file.open('w+',encoding='utf-8',errors='replace') as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=err)
                comp=Compositor(self.config.output_size); typo=Typography(self.config.root)
                try:
                    for frame in range(blueprint['video']['total_frames']):
                        pixels=self._scene_frame(blueprint,frame,comp,typo).tobytes(); proc.stdin.write(pixels)
                    proc.stdin.close()
                except (BrokenPipeError,OSError) as exc:
                    try: proc.kill()
                    except OSError: pass
                    proc.wait(); raise EncoderFailure(f'encoder pipe failed ({encoder}): {exc}') from exc
                rc=proc.wait(); err.seek(0); stderr=err.read().strip()
            if rc!=0: raise EncoderFailure(f'{encoder} failed with exit {rc}: {stderr}')
            if not temp.exists() or temp.stat().st_size==0: raise EncoderFailure(f'{encoder} produced no output: {stderr}')
            temp.replace(output)
            return {'encoder':encoder,'frames':blueprint['video']['total_frames'],'seconds':time.perf_counter()-started,'output':str(output),'output_bytes':output.stat().st_size}
        finally:
            if proc and proc.stdin and not proc.stdin.closed:
                try: proc.stdin.close()
                except OSError: pass
            if err_file.exists(): err_file.unlink()
            if temp.exists(): temp.unlink()

    def render_blueprint(self, blueprint, output, voice_path=None):
        requested=self.config.encoder; encoder,cap=choose_encoder(requested,self.config.root)
        fallback=cap.get('nvenc',{}).get('reason') if requested=='auto' and encoder=='libx264' and not cap.get('nvenc',{}).get('ok') else None
        try:
            result=self._render_once(blueprint,output,voice_path,encoder)
        except (EncoderFailure,BrokenPipeError,OSError,subprocess.SubprocessError) as first:
            if encoder!='h264_nvenc' or requested=='nvenc': raise RuntimeError(str(first)) from first
            fallback=str(first); result=self._render_once(blueprint,output,voice_path,'libx264')
        result.update({'ffmpeg_version':cap.get('ffmpeg_version'),'driver_version':cap.get('driver_version'),'nvenc_status':cap.get('nvenc',{}),'fallback_reason':fallback}); return result


def ImageBlend(old,new,amount):
    return Image.blend(old.convert('RGBA'),new.convert('RGBA'),max(0,min(1,float(amount))))
