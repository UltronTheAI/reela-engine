"""Inspect audio with ffprobe, writing machine-readable metadata."""
from __future__ import annotations
import argparse,json,subprocess
from pathlib import Path
def inspect(p):
    try:
        r=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration:stream=codec_name,sample_rate,channels","-of","json",str(p)],capture_output=True,text=True,check=True)
        data=json.loads(r.stdout); s=(data.get("streams") or [{}])[0]; return {"duration_seconds":float(data.get("format",{}).get("duration",0)),"codec":s.get("codec_name"),"sample_rate":int(s["sample_rate"]) if s.get("sample_rate") else None,"channels":s.get("channels"),"available":True}
    except Exception as e: return {"available":False,"error":str(e)}
def main():
    ap=argparse.ArgumentParser(); ap.add_argument("--output",default="assets/audio_metadata.json"); a=ap.parse_args(); root=Path(__file__).parents[1]; result={}
    for p in sorted((root/"assets").glob("**/*.mp3")): result[str(p.relative_to(root)).replace("\\","/")]=inspect(p)
    Path(a.output).write_text(json.dumps(result,indent=2),encoding="utf-8"); print(json.dumps(result,indent=2))
if __name__=="__main__": main()
