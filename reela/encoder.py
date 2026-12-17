from __future__ import annotations
import shutil,subprocess
def ffmpeg_bin(name): return shutil.which(name)
def has_encoder(name):
    exe=ffmpeg_bin('ffmpeg')
    if not exe:return False
    try: return name in subprocess.run([exe,'-hide_banner','-encoders'],capture_output=True,text=True,check=True).stdout
    except OSError:return False
def choose_encoder(requested='auto'):
    if requested=='cpu': return 'libx264'
    if requested in ('nvenc','auto') and has_encoder('h264_nvenc'): return 'h264_nvenc'
    return 'libx264'
def video_args(width,height,fps,encoder):
    return ['-f','rawvideo','-pix_fmt','rgba','-s',f'{width}x{height}','-r',str(fps),'-i','-','-an','-c:v',encoder,'-pix_fmt','yuv420p','-movflags','+faststart','-y','-f','mp4','-']
