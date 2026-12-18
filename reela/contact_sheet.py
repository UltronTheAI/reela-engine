"""Deterministic portrait contact sheets for render QA."""
from __future__ import annotations
from pathlib import Path
from PIL import Image, ImageDraw

def make_contact_sheet(samples: list[tuple[str, Image.Image]], output: str | Path, columns: int = 16, rows: int = 5, tile=(120,216)) -> Path:
    output=Path(output); capacity=columns*rows
    samples=samples[:capacity]; sheet=Image.new('RGB',(columns*tile[0],rows*tile[1]),(244,241,233)); draw=ImageDraw.Draw(sheet)
    for i,(label, image) in enumerate(samples):
        thumb=image.convert('RGB').resize(tile,Image.Resampling.LANCZOS)
        x=(i%columns)*tile[0]; y=(i//columns)*tile[1]; sheet.paste(thumb,(x,y)); draw.rectangle((x,y,x+tile[0]-1,y+18),fill=(0,0,0,170)); draw.text((x+3,y+3),label[:18],fill=(255,255,255))
    output.parent.mkdir(parents=True,exist_ok=True); sheet.save(output,quality=92); return output

def qa_report(blueprint: dict, layout_report: dict | None = None) -> dict:
    scenes=blueprint.get('scenes',[]); seen=[]; repeated=[]
    for scene in scenes:
        preset=scene.get('narrative',{}).get('layout_preset',scene.get('layout'))
        if preset in seen[-2:]: repeated.append({'scene_id':scene.get('id'),'layout':preset,'severity':'warning'})
        seen.append(preset)
    violations=(layout_report or {}).get('remaining_violations',[])
    return {'scene_count':len(scenes),'repeated_layouts':repeated,'layout_violations':violations,'checks':{'has_character_layer':all(bool(s.get('characters')) for s in scenes),'contiguous_timeline':all(a['end_frame']==b['start_frame'] for a,b in zip(scenes,scenes[1:]))},'severity_summary':{'error':len(violations),'warning':len(repeated)}}
