from __future__ import annotations
import json, shutil, subprocess, time
from pathlib import Path
def ffmpeg_bin(name): return shutil.which(name)
def ffmpeg_version(exe=None):
    exe=exe or ffmpeg_bin('ffmpeg')
    if not exe:return 'unavailable'
    try:return subprocess.run([exe,'-version'],capture_output=True,text=True,timeout=8).stdout.splitlines()[0]
    except Exception:return 'unknown'
def nvidia_driver_version():
    try:
        r=subprocess.run(['nvidia-smi','--query-gpu=driver_version','--format=csv,noheader,nounits'],capture_output=True,text=True,timeout=8)
        if r.returncode==0 and r.stdout.strip(): return r.stdout.strip().splitlines()[0]
    except (OSError,subprocess.SubprocessError): pass
    return 'unavailable'
def has_encoder(name):
    exe=ffmpeg_bin('ffmpeg')
    if not exe:return False
    try:return name in subprocess.run([exe,'-hide_banner','-encoders'],capture_output=True,text=True,check=True,timeout=8).stdout
    except (OSError,subprocess.SubprocessError):return False
def nvenc_smoke_test(exe=None):
    exe=exe or ffmpeg_bin('ffmpeg')
    if not exe:return {'ok':False,'reason':'ffmpeg unavailable'}
    if not has_encoder('h264_nvenc'):return {'ok':False,'reason':'h264_nvenc is not listed by FFmpeg'}
    try:
        r=subprocess.run([exe,'-hide_banner','-loglevel','error','-f','lavfi','-i','color=c=black:s=16x16:r=1','-frames:v','1','-c:v','h264_nvenc','-f','null','-'],capture_output=True,text=True,timeout=15)
        if r.returncode==0:return {'ok':True,'reason':'smoke test passed'}
        return {'ok':False,'reason':(r.stderr or '').strip().replace('\n',' ') or f'ffmpeg exit {r.returncode}'}
    except (OSError,subprocess.SubprocessError) as e:return {'ok':False,'reason':str(e)}
def encoder_capability_cache(root): return Path(root)/'cache/encoder_capabilities.json'
def probe_capabilities(root,refresh=False):
    exe=ffmpeg_bin('ffmpeg'); key=f'{ffmpeg_version(exe)}|{nvidia_driver_version()}'; p=encoder_capability_cache(root); data={}
    if p.exists() and not refresh:
        try:data=json.loads(p.read_text())
        except json.JSONDecodeError:data={}
    if key not in data:
        smoke=nvenc_smoke_test(exe); data[key]={'ffmpeg_version':ffmpeg_version(exe),'driver_version':nvidia_driver_version(),'nvenc':smoke,'checked_at':time.time()}; p.parent.mkdir(parents=True,exist_ok=True); p.write_text(json.dumps(data,indent=2),encoding='utf-8')
    return data.get(key,{'ffmpeg_version':ffmpeg_version(exe),'driver_version':nvidia_driver_version(),'nvenc':{'ok':False,'reason':'no result'}})
def choose_encoder(requested='auto',root=None):
    if requested=='cpu':return 'libx264',{'reason':'explicit CPU selection'}
    cap=probe_capabilities(root or Path.cwd())
    if cap['nvenc'].get('ok'):return 'h264_nvenc',cap
    if requested=='nvenc':raise RuntimeError('NVENC explicitly requested but unavailable: '+cap['nvenc'].get('reason','unknown'))
    return 'libx264',cap
def video_args(width,height,fps,encoder,preset='veryfast',crf=20):
    args=['-f','rawvideo','-pix_fmt','rgba','-s',f'{width}x{height}','-r',str(fps),'-i','-','-an','-c:v',encoder,'-pix_fmt','yuv420p']
    if encoder=='libx264':args += ['-preset',preset,'-crf',str(crf)]
    return args+['-movflags','+faststart','-y','-f','mp4','-']
