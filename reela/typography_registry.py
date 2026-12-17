from __future__ import annotations
import json
from pathlib import Path
STYLE_IDS='serif-classic serif-bold serif-italic serif-editorial serif-vintage serif-elegant serif-condensed sans-clean sans-bold sans-rounded handwritten-blue handwritten-red handwritten-green handwritten-purple handwritten-casual handwritten-bold handwritten-cursive handwritten-pencil handwritten-marker handwritten-doodle highlight-yellow highlight-pink highlight-blue highlight-green highlight-orange underline-handdrawn underline-double circle-emphasis scribble-emphasis boxed-emphasis bubble-text outlined-text sticker-text cutout-text ransom-note comic-bold comic-italic retro-pop tilted-text wavy-text monospace terminal-green terminal-dark code-inline error-red success-green warning-yellow dramatic-bold whisper-small oversized-keyword'.split()
_fonts={'serif':'Libre Baskerville','sans':'Inter','hand':'Caveat','play':'Fredoka','mono':'JetBrains Mono'}
def _style(i,sid):
    family='serif' if sid.startswith('serif') else 'sans' if sid.startswith('sans') else 'hand' if sid.startswith('handwritten') else 'mono' if sid in ('monospace','terminal-green','terminal-dark','code-inline') else 'play'
    colors=['#2b2d33','#1d3557','#3a0ca3','#006d77','#9d0208','#f77f00','#2a9d8f','#111827']
    return {'id':sid,'font_asset':_fonts[family],'font_family':family,'font_size':48+(i%7)*7,'font_weight':'bold' if any(x in sid for x in ('bold','comic','dramatic','oversized')) else 'regular','fill_color':colors[i%len(colors)],'outline_color':'#ffffff' if i%3==0 else '#2b2d33','outline_width':2 if i%4 else 4,'letter_spacing':(i%5)-1,'word_spacing':4+(i%4)*2,'line_spacing':1.18+(i%3)*.08,'rotation':[-4,-2,0,2,4][i%5],'background_color':None,'background_padding':(8+(i%4)*3,5+(i%3)*2),'background_corner_radius':8+(i%5)*4,'underline': 'handdrawn' if 'underline-handdrawn'==sid else 'double' if sid=='underline-double' else None,'marker_highlight':sid.startswith('highlight-'),'shadow':{'enabled':sid in ('sticker-text','cutout-text','retro-pop','bubble-text'),'offset':(3,3),'blur':0},'alignment':'center','entrance_animation':['fade-in','pop','slide-up','bounce','typewriter'][i%5],'exit_animation':['fade-out','hard-cut','zoom-out'][i%3],'compatible_background_categories':['paper','scrapbook','notebook'],'semantic_tags':sid.split('-')}
def registry(): return {sid:_style(i,sid) for i,sid in enumerate(STYLE_IDS)}
def write_registry(path): Path(path).write_text(json.dumps({'schema_version':'1.0','styles':registry()},indent=2),encoding='utf-8')
def validate_registry(data):
    styles=data.get('styles',data); missing=[x for x in STYLE_IDS if x not in styles]; bad=[x for x in styles if not styles[x].get('font_asset') or not styles[x].get('fill_color')]
    if missing or bad: raise ValueError(f'typography registry invalid: missing={missing} bad={bad}')
    return True
