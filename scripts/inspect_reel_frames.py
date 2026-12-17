"""Create scene-wide and consecutive-frame contact sheets from an encoded reel."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import cv2
from PIL import Image, ImageDraw


def read_frame(capture, frame_index):
    capture.set(cv2.CAP_PROP_POS_FRAMES, max(0, int(frame_index)))
    ok, frame = capture.read()
    if not ok:
        raise RuntimeError(f'could not decode frame {frame_index}')
    return Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))


def contact_sheet(items, path, columns=4, cell=(270, 510)):
    rows=(len(items)+columns-1)//columns
    sheet=Image.new('RGB',(columns*cell[0],rows*cell[1]),(244,241,233))
    draw=ImageDraw.Draw(sheet)
    for i,(label,image) in enumerate(items):
        image=image.copy(); image.thumbnail((cell[0]-16,cell[1]-38),Image.Resampling.LANCZOS)
        x=(i%columns)*cell[0]+(cell[0]-image.width)//2; y=(i//columns)*cell[1]+28
        sheet.paste(image,(x,y)); draw.text(((i%columns)*cell[0]+8,(i//columns)*cell[1]+7),label,fill=(20,20,20))
    path.parent.mkdir(parents=True,exist_ok=True); sheet.save(path)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--video',type=Path,required=True)
    parser.add_argument('--reel',type=Path,default=Path('reel.json'))
    parser.add_argument('--out',type=Path,default=Path('output/layout-audit'))
    args=parser.parse_args()
    blueprint=json.loads(args.reel.read_text(encoding='utf-8'))
    cap=cv2.VideoCapture(str(args.video))
    if not cap.isOpened(): raise RuntimeError(f'cannot open video {args.video}')
    fps=cap.get(cv2.CAP_PROP_FPS)
    scenes=[]
    for scene in blueprint['scenes']:
        start=int(scene['start_frame']); end=int(scene['end_frame'])
        early=min(end-1,start+max(0,min(round(.65*fps),(end-start)//3)))
        middle=min(end-1,start+(end-start)//2)
        scenes.append((f"{scene['id']} early {early}",read_frame(cap,early)))
        scenes.append((f"{scene['id']} middle {middle}",read_frame(cap,middle)))
    contact_sheet(scenes,args.out/'scene-contact.png')
    first=blueprint['scenes'][0]; start=int(first['start_frame'])
    sequential=[(f'frame {start+i}',read_frame(cap,start+i)) for i in (0,2,4,7,10,14,20,30)]
    contact_sheet(sequential,args.out/'consecutive-frames.png',columns=4,cell=(270,510))
    cap.release()
    print(f'Saved {len(scenes)} scene samples and {len(sequential)} consecutive frames to {args.out}')


if __name__=='__main__':
    main()
