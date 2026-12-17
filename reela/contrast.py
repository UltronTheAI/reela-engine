from __future__ import annotations

from PIL import Image

PALETTES={
 'primary':('#18181B','#F5F5F5'),'secondary':('#374151','#D1D5DB'),
 'blue':('#1D4ED8','#93C5FD'),'red':('#B91C1C','#FCA5A5'),
 'green':('#166534','#86EFAC'),'purple':('#6B21A8','#D8B4FE'),
 'orange':('#9A3412','#FDBA74'),'yellow':('#854D0E','#FDE047'),
 'code':('#164E63','#67E8F9')}

def linear(c):
    c=c/255
    return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4

def luminance(rgb):
    r,g,b=rgb[:3]
    return .2126*linear(r)+.7152*linear(g)+.0722*linear(b)

def contrast_ratio(a,b):
    hi,lo=sorted((luminance(a),luminance(b)),reverse=True)
    return (hi+.05)/(lo+.05)

def sample_region(image,box,grid=7):
    im=image.convert('RGB'); x,y,w,h=map(int,box); points=[]
    for iy in range(grid):
        for ix in range(grid):
            px=max(0,min(im.width-1,x+int((ix+.5)*w/grid))); py=max(0,min(im.height-1,y+int((iy+.5)*h/grid)))
            points.append(im.getpixel((px,py)))
    points.sort(key=luminance)
    return points[len(points)//2]

def resolve_color(image,box,role='primary',minimum=4.5):
    bg=sample_region(image,box); candidates=PALETTES.get(role,PALETTES['primary'])+PALETTES['primary']+PALETTES['secondary']
    ranked=sorted(set(candidates),key=lambda color:contrast_ratio(tuple(bytes.fromhex(color[1:])),bg),reverse=True)
    best=ranked[0]; ratio=contrast_ratio(tuple(bytes.fromhex(best[1:])),bg)
    return {'color':best,'background_sample':bg,'contrast_ratio':ratio,'backing':ratio<minimum}
