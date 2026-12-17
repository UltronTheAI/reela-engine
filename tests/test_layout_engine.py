from pathlib import Path
import math

from PIL import Image, ImageDraw

from reela.layout import LayoutEngine
from reela.typography import Typography
from reela.contrast import resolve_color


ROOT=Path(__file__).parents[1]


def padded_art(color=(230,80,40,255)):
    image=Image.new('RGBA',(220,180),(0,0,0,0))
    ImageDraw.Draw(image).rounded_rectangle((35,25,185,155),radius=18,fill=color)
    return image


def test_alpha_padding_is_not_part_of_visible_layout_bounds():
    engine=LayoutEngine((1080,1920))
    scene={'characters':[{'id':'hero','asset':'hero.png','x':540,'y':900,'height':400,'start_frame':0,'end_frame':60}]}
    _,report=engine.solve(scene,lambda _:padded_art(),Typography(ROOT))
    hero=report['elements'][0]
    assert hero['alpha_bounds']==(35,25,186,156)
    # 400px requested height scales the alpha content (151/131), not the
    # full 220x180 source canvas; the 1.2 pop envelope is then included.
    assert hero['visible_rect'][2] < (400*220/180*1.2)


def test_text_character_and_sticker_collisions_are_resolved_deterministically():
    scene={
        'id':'collision-scene',
        'captions':[{'id':'caption','text':'A readable caption','style':'serif-classic','layout':'center','box':[100,600,800,250],
                     'words':[{'text':'A','style':'serif-classic'},{'text':'readable','style':'serif-classic'},{'text':'caption','style':'serif-classic'}],
                     'start_frame':0,'end_frame':90}],
        'characters':[{'id':'hero','asset':'hero.png','x':540,'y':850,'height':650,'start_frame':0,'end_frame':90}],
        'stickers':[{'id':f's{i}','asset':f's{i}.png','x':540,'y':850,'width':250,'start_frame':0,'end_frame':90} for i in range(3)],
    }
    engine=LayoutEngine((1080,1920))
    solved_a,report_a=engine.solve(scene,lambda _:padded_art(),Typography(ROOT))
    solved_b,report_b=engine.solve(scene,lambda _:padded_art(),Typography(ROOT))
    assert solved_a==solved_b
    assert report_a==report_b
    assert report_a['detected_collisions']
    assert report_a['resolved_collisions']
    assert not report_a['remaining_violations']
    assert len(solved_a['stickers']) <= 3


def test_animated_envelope_and_safe_area_are_included():
    scene={'id':'motion','stickers':[{'id':'slide','asset':'slide.png','x':540,'y':220,'height':200,
                                       'start_frame':0,'end_frame':30,'animation':{'type':'slide-up','intensity':1.0}}]}
    _,report=LayoutEngine((720,1280)).solve(scene,lambda _:padded_art(),Typography(ROOT))
    element=report['elements'][0]
    assert element['animation_envelope']['y']==100
    x,y,w,h=element['visible_rect']; sx,sy,sw,sh=report['safe_area']
    assert x>=sx and y>=sy and x+w<=sx+sw and y+h<=sy+sh


def test_long_caption_measurement_produces_a_bounded_text_region():
    caption={'id':'long','text':'This is a very long sentence that needs word aware wrapping in an allocated region.',
             'style':'serif-classic','layout':'center','box':[80,450,820,450],
             'words':[{'text':word,'style':'serif-classic'} for word in 'This is a very long sentence that needs word aware wrapping in an allocated region.'.split()],
             'start_frame':0,'end_frame':100}
    _,report=LayoutEngine((1080,1920)).solve({'captions':[caption]},lambda _:padded_art(),Typography(ROOT))
    rect=report['elements'][0]['visible_rect']
    assert rect[2] <= 820 and rect[3] <= 450


def test_reference_light_and_dark_grid_backgrounds_resolve_contrast():
    for filename,expected in [('white-grid.png','#18181B'),('black-grid.png','#F5F5F5')]:
        with Image.open(ROOT/'assets/background'/filename) as source:
            resolved=resolve_color(source,(120,200,760,260),'primary',7.0)
        assert resolved['color']==expected
        assert resolved['contrast_ratio']>=7.0


def test_default_safe_areas_scale_with_preview_resolution():
    full=LayoutEngine((1080,1920)).safe
    preview=LayoutEngine((720,1280)).safe
    assert all(math.isclose(actual,value*2/3) for actual,value in zip(preview,full))


def test_caption_box_wider_than_safe_area_is_reflowed_before_preflight():
    captions = [
        {'id':'caption-011','text':'In 2023, his work appeared in multiple newspapers, and he was interviewed.',
         'style':'serif-vintage','layout':'center','box':[100,280,880,500],
         'words':[{'text':word,'style':'serif-vintage'} for word in
                  'In 2023, his work appeared in multiple newspapers, and he was interviewed.'.split()],
         'start_frame':0,'end_frame':90},
        {'id':'caption-014','text':"And now, he's preparing for his next chapter.",
         'style':'serif-classic','layout':'center','box':[100,280,880,500],
         'words':[{'text':word,'style':'serif-classic'} for word in
                  "And now, he's preparing for his next chapter.".split()],
         'start_frame':90,'end_frame':180},
    ]
    engine=LayoutEngine((1080,1920),{'top':80,'right':160,'bottom':320,'left':70})
    solved,report=engine.solve({'id':'safe-caption-test','captions':captions},lambda _:padded_art(),Typography(ROOT))
    assert not report['remaining_violations']
    safe_x,_,safe_w,_=report['safe_area']
    safe_right=safe_x+safe_w
    for caption,element in zip(solved['captions'],report['elements']):
        assert caption['box'][2] <= safe_w
        x,y,w,h=element['visible_rect']
        assert x>=safe_x and x+w<=safe_right
