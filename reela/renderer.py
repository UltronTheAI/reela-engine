from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import uuid
import warnings
from pathlib import Path
from PIL import Image
from PIL import ImageDraw, ImageFont

from .assets import AssetStore
from .compositor import Compositor
from .encoder import choose_encoder, ffmpeg_bin
from .typography import Typography
from .blueprint import validate_blueprint


class EncoderFailure(RuntimeError):
    pass


def select_scene(scenes, frame):
    for scene in scenes:
        if scene['start_frame'] <= frame < scene['end_frame']:
            return scene
    if frame < scenes[0]['start_frame']:
        return scenes[0]
    if frame >= scenes[-1]['end_frame']:
        return scenes[-1]
    raise ValueError(f'frame {frame} falls in a gap between scene intervals')


def _retry_file_operation(operation, *, attempts=6, initial_delay=0.04):
    """Retry transient Windows sharing violations without hiding permanent errors."""
    delay = initial_delay
    for attempt in range(attempts):
        try:
            return operation()
        except OSError as exc:
            transient = getattr(exc, 'winerror', None) in (5, 32, 33) or exc.errno in (13, 16, 26)
            if not transient or attempt + 1 == attempts:
                raise
            time.sleep(delay)
            delay *= 2


def _remove_if_present(path):
    path = Path(path)
    if path.exists():
        _retry_file_operation(path.unlink)


def _stop_process(proc, grace_seconds=5):
    """Close our input handle, then wait/terminate/kill only this child process."""
    if proc is None:
        return
    stream = getattr(proc, 'stdin', None)
    if stream is not None and not stream.closed:
        try:
            stream.close()
        except (OSError, BrokenPipeError):
            pass
    if proc.poll() is None:
        try:
            proc.terminate()
        except (OSError, ProcessLookupError):
            pass
        try:
            proc.wait(timeout=grace_seconds)
        except subprocess.TimeoutExpired:
            try:
                proc.kill()
            except (OSError, ProcessLookupError):
                pass
            proc.wait()
    else:
        # wait() also reaps an already exited process on all supported platforms.
        proc.wait()


def _probe_render(path, expected_size, expected_duration, require_audio):
    probe = ffmpeg_bin('ffprobe')
    if not probe:
        raise EncoderFailure('FFprobe is required to validate the rendered MP4 before publishing it')
    cmd = [probe, '-v', 'error', '-show_entries',
           'stream=codec_type,codec_name,width,height:format=duration,size',
           '-of', 'json', str(path)]
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise EncoderFailure(f'FFprobe validation could not run: {exc}') from exc
    if result.returncode:
        raise EncoderFailure(f'FFprobe rejected rendered MP4 (exit {result.returncode}): {result.stderr.strip()}')
    try:
        metadata = json.loads(result.stdout)
        streams = metadata['streams']
        fmt = metadata['format']
        video = next(stream for stream in streams if stream.get('codec_type') == 'video')
        duration = float(fmt['duration'])
        size = int(fmt.get('size', Path(path).stat().st_size))
    except (KeyError, ValueError, TypeError, StopIteration, json.JSONDecodeError) as exc:
        raise EncoderFailure(f'FFprobe returned incomplete MP4 metadata: {exc}') from exc
    if size <= 0 or Path(path).stat().st_size <= 0:
        raise EncoderFailure('FFprobe found an empty MP4')
    if (video.get('width'), video.get('height')) != tuple(expected_size):
        raise EncoderFailure(f'Unexpected video dimensions: {video.get("width")}x{video.get("height")}')
    if duration <= 0 or abs(duration - expected_duration) > max(0.15, 2 / 30):
        raise EncoderFailure(f'Unexpected MP4 duration {duration:.3f}s (expected {expected_duration:.3f}s)')
    if require_audio and not any(s.get('codec_type') == 'audio' for s in streams):
        raise EncoderFailure('Rendered MP4 is missing the expected audio stream')
    return metadata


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
        scenes=blueprint['scenes']; active=select_scene(scenes,frame)
        def render(s):
            image=comp.render_scene(s,frame, self._asset, typo, (blueprint['video']['width'],blueprint['video']['height']),self.config.debug_layout)
            return self._apply_camera(image,s,frame)
        idx=scenes.index(active); transition=active.get('transitions',{}); duration=int(transition.get('duration_frames',0)); kind=transition.get('type','hard-cut')
        if idx and duration and kind!='hard-cut' and frame-active['start_frame']<duration:
            previous=scenes[idx-1]; old=comp.render_scene(previous,previous['end_frame']-1,self._asset,typo,(blueprint['video']['width'],blueprint['video']['height']),self.config.debug_layout); new=render(active); p=min(1.0,(frame-active['start_frame']+1)/max(1,duration))
            if kind=='white-flash':
                out=ImageBlend(old,new,p); flash=max(0,1-abs(p-.5)*2); overlay=old.copy(); overlay.paste((255,255,255,255),(0,0,overlay.width,overlay.height)); result=ImageBlend(out,overlay,flash*.55)
            elif kind in ('paper-slide','slide-left','slide-right'):
                width,height=new.size; shift=round(width*(1-p))
                if kind=='slide-right': shift=-shift
                result=Image.new('RGBA',(width,height)); result.paste(old,(-shift,0)); result.paste(new,(shift if kind!='slide-right' else width-shift,0))
            else:
                result=ImageBlend(old,new,p)
        else:
            result=render(active)
        if self.config.debug_sync:
            result=self._draw_sync_overlay(result,blueprint,active,frame)
        return result

    def _apply_camera(self, image, scene, frame):
        """Apply the pre-directed, deterministic camera envelope after composition."""
        camera=scene.get('camera') or {}; effect=str(camera.get('effect','none')); strength=max(0.0,min(.35,float(camera.get('strength',0))))
        if effect in ('none','static') or strength == 0: return image
        span=max(1,scene['end_frame']-scene['start_frame']); p=max(0.0,min(1.0,(frame-scene['start_frame'])/span))
        if effect in ('push_in','punch_in','slow_zoom','zoom_in'): zoom=1.0+strength*(.35 if effect in ('punch_in','zoom_in') else p)
        elif effect in ('pull_out','zoom_out'): zoom=1.0+strength*(1.0-p)
        else: zoom=1.0
        if zoom == 1.0: return image
        w,h=image.size; nw,nh=max(w+2,round(w/zoom)),max(h+2,round(h/zoom)); left=(w-nw)//2; top=(h-nh)//2
        crop=image.crop((left,top,left+nw,top+nh)).resize((w,h),Image.Resampling.LANCZOS)
        return crop

    def _draw_sync_overlay(self,image,blueprint,scene,frame):
        fps=blueprint['video']['fps']; caption=next((c for c in scene.get('captions',[]) if c['start_frame']<=frame<c['end_frame']),None)
        words=caption.get('words',[]) if caption else []
        expected=next((w.get('text','') for w in words if w.get('start_frame',0)<=frame<w.get('end_frame',0)), '—')
        confidence=scene.get('alignment_confidence')
        lines=[f"t={frame/fps:.3f}s frame={frame}",f"scene={scene['id']}",f"caption={caption.get('text','-')[:90] if caption else '-'}",f"spoken word={expected} confidence={confidence if confidence is not None else 'n/a'}"]
        draw=ImageDraw.Draw(image,'RGBA'); font=ImageFont.load_default(); widths=[draw.textbbox((0,0),line,font=font)[2] for line in lines]
        height=14*len(lines)+14; draw.rounded_rectangle((12,12,max(widths,default=100)+28,height),radius=6,fill=(0,0,0,205))
        for index,line in enumerate(lines): draw.text((22,18+index*14),line,font=font,fill=(255,255,255,255))
        return image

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

    def _command(self, blueprint, output, voice_path, encoder, temp_path=None):
        v=blueprint['video']; w,h=self.config.output_size; fps=v['fps']; temp=Path(temp_path) if temp_path else Path(output).with_suffix('.partial.mp4')
        cmd=[ffmpeg_bin('ffmpeg'),'-hide_banner','-loglevel','error','-f','rawvideo','-pix_fmt','rgba','-s',f'{w}x{h}','-r',str(fps),'-i','-']; inputs=self._audio_inputs(cmd,blueprint,voice_path); filters=[]; mix=[]
        if inputs:
            for n,(source,delay,gain,event) in enumerate(inputs):
                label=f'a{n}'; extra=[]
                if event.get('trim_start') is not None: extra.append(f"atrim=start={float(event['trim_start'])}")
                if event.get('trim_duration') is not None: extra.append(f"atrim=duration={float(event['trim_duration'])}")
                if event.get('fade_in') is not None: extra.append(f"afade=t=in:st=0:d={float(event['fade_in'])}")
                if event.get('fade_out') is not None and event.get('trim_duration') is not None: extra.append(f"afade=t=out:st={max(0,float(event['trim_duration'])-float(event['fade_out']))}:d={float(event['fade_out'])}")
                label_expr=f'[{source}]asetpts=PTS-STARTPTS,volume={float(gain)}'+(','+','.join(extra) if extra else '')+(f',adelay={delay}|{delay}' if delay else '')+f'[{label}]'; filters.append(label_expr); mix.append(f'[{label}]')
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
        output=Path(output); output.parent.mkdir(parents=True,exist_ok=True)
        job_id=uuid.uuid4().hex
        temp=output.parent / f'.{output.stem}.{job_id}.partial{output.suffix or ".mp4"}'
        err_file=output.parent / f'.{output.stem}.{job_id}.ffmpeg.stderr'
        cmd,_=self._command(blueprint,output,voice_path,encoder,temp)
        started=time.perf_counter(); proc=None; published=False
        try:
            comp=Compositor(self.config.output_size); typo=Typography(self.config.root)
            layout_report=comp.prepare_blueprint(blueprint,self._asset,typo,(blueprint['video']['width'],blueprint['video']['height']))
            if self.config.debug_layout:
                report_path=output.parent/'layout-report.json'
                report_temp=report_path.with_name(f'.{report_path.name}.{job_id}.tmp')
                try:
                    report_temp.write_text(json.dumps(layout_report,indent=2,default=list),encoding='utf-8')
                    _retry_file_operation(lambda:os.replace(report_temp,report_path))
                finally:
                    _remove_if_present(report_temp)
            if layout_report['remaining_violations'] and not self.config.debug_layout:
                summary='; '.join(f"{v.get('scene_id', '?')}/{v.get('element',v.get('a','?'))}: {v.get('reason', 'layout violation')}" for v in layout_report['remaining_violations'][:8])
                raise ValueError(f'composition preflight found unresolved layout violations: {summary}')
            with err_file.open('w+b') as err:
                proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.DEVNULL,stderr=err,bufsize=0)
                stdin=proc.stdin
                if stdin is None: raise EncoderFailure(f'{encoder} did not provide a frame input pipe')
                try:
                    for frame in range(blueprint['video']['total_frames']):
                        if proc.poll() is not None:
                            raise EncoderFailure(f'{encoder} exited early with status {proc.returncode}')
                        pixels=self._scene_frame(blueprint,frame,comp,typo).tobytes()
                        stdin.write(pixels)
                    if not stdin.closed:
                        stdin.close()
                    rc=proc.wait(timeout=getattr(self.config,'render_timeout',3600))
                except subprocess.TimeoutExpired as exc:
                    try:
                        _stop_process(proc)
                    except Exception as cleanup_error:
                        exc.add_note(f'Process termination also failed: {cleanup_error}')
                    raise EncoderFailure(f'{encoder} exceeded the render timeout') from exc
                except BaseException as render_error:
                    # Includes compositor exceptions and Ctrl+C: always reap this child
                    # before leaving the stderr context or touching its files.
                    try:
                        _stop_process(proc)
                    except Exception as cleanup_error:
                        render_error.add_note(f'Process termination also failed: {cleanup_error}')
                    raise
                err.flush(); err.seek(0); stderr=err.read().decode('utf-8',errors='replace').strip()
            # Popen has exited and both parent and child stderr handles are now closed.
            if rc!=0: raise EncoderFailure(f'{encoder} failed with exit {rc}: {stderr}')
            if not temp.exists() or temp.stat().st_size==0: raise EncoderFailure(f'{encoder} produced no output: {stderr}')
            video=blueprint['video']
            _probe_render(temp,self.config.output_size,float(video['duration']),bool(voice_path and Path(voice_path).exists()))
            # os.replace is atomic on a single filesystem and leaves an old successful
            # output untouched if publication fails. Never unlink the destination first.
            _retry_file_operation(lambda: os.replace(temp,output))
            published=True
            try:
                _remove_if_present(err_file)
            except OSError as exc:
                # The validated output is already published. Keep a locked log for
                # later cleanup rather than turning a successful render into failure.
                warnings.warn(f'Could not remove FFmpeg log {err_file}: {exc}', RuntimeWarning)
            return {'encoder':encoder,'frames':blueprint['video']['total_frames'],'seconds':time.perf_counter()-started,'output':str(output),'output_bytes':output.stat().st_size}
        except EncoderFailure as exc:
            if err_file.exists() and str(err_file) not in str(exc):
                raise EncoderFailure(f'{exc} (FFmpeg diagnostics: {err_file})') from exc
            raise
        except BaseException as exc:
            # Keep cancellation semantics, but attach the retained per-job log to
            # ordinary failures so callers can locate encoder diagnostics.
            if err_file.exists():
                message=f'FFmpeg diagnostics preserved at {err_file}'
                if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                    exc.add_note(message)
                else:
                    raise EncoderFailure(f'{exc} ({message})') from exc
            raise
        finally:
            # Idempotent safety net for every exit path, including Popen startup,
            # Python exceptions, timeouts and KeyboardInterrupt.
            active_error=sys.exc_info()[1]
            cleanup_errors=[]
            if proc is not None:
                try:
                    _stop_process(proc)
                except Exception as cleanup_error:
                    cleanup_errors.append(cleanup_error)
            if not published:
                try:
                    _remove_if_present(temp)
                except Exception as cleanup_error:
                    cleanup_errors.append(cleanup_error)
            if cleanup_errors:
                details='; '.join(str(error) for error in cleanup_errors)
                if active_error is not None:
                    active_error.add_note(f'Render cleanup also failed: {details}')
                else:
                    raise cleanup_errors[0]

    def render_blueprint(self, blueprint, output, voice_path=None):
        if blueprint.get('seconds') is not None:
            validate_blueprint(blueprint,self.config.root)
        requested=self.config.encoder; encoder,cap=choose_encoder(requested,self.config.root)
        nvenc_cap=cap.get('nvenc',{})
        fallback=nvenc_cap.get('reason') if requested=='auto' and encoder=='libx264' and isinstance(nvenc_cap,dict) and not nvenc_cap.get('ok') else None
        try:
            result=self._render_once(blueprint,output,voice_path,encoder)
        except (EncoderFailure,BrokenPipeError,OSError,subprocess.SubprocessError) as first:
            if encoder!='h264_nvenc' or requested=='nvenc': raise
            fallback=str(first); result=self._render_once(blueprint,output,voice_path,'libx264')
        result.update({'ffmpeg_version':cap.get('ffmpeg_version'),'driver_version':cap.get('driver_version'),'nvenc_status':cap.get('nvenc',{}),'fallback_reason':fallback}); return result


def ImageBlend(old,new,amount):
    return Image.blend(old.convert('RGBA'),new.convert('RGBA'),max(0,min(1,float(amount))))
