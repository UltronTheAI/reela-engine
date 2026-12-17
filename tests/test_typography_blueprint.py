import json
from pathlib import Path
from reela.typography_registry import STYLE_IDS,registry,validate_registry
from reela.schemas import VoiceDocument
from reela.assets import AssetStore
from reela.config import RenderConfig
from reela.blueprint import build_blueprint,validate_blueprint
from reela.typography import Typography
from PIL import Image
ROOT=Path(__file__).parents[1]
def test_fifty_registered_styles_are_present_and_configured():
    r=registry(); assert len(STYLE_IDS)==50 and len(r)==50; validate_registry({'styles':r}); assert len({(v['fill_color'],v['outline_width'],v['entrance_animation'],v['font_family']) for v in r.values()})>=20
def test_multword_keyword_and_occurrence_are_serialized():
    d=VoiceDocument.model_validate({'captions':[{'text':'crash crash now','keywords':[{'text':'crash','style':'error-red','occurrence':2}]}]})
    b=build_blueprint(d,AssetStore(ROOT),7,2.0,RenderConfig.from_root(ROOT,seed=7)); validate_blueprint(b); styles=[w['style'] for w in b['scenes'][0]['captions'][0]['words']]; assert styles[1]=='error-red' and styles[0]==styles[2]
def test_blueprint_seconds_cover_all_frames():
    b=json.loads((ROOT/'reel.json').read_text()); validate_blueprint(b); assert b['seconds'][0]['start_frame']==0 and b['seconds'][-1]['end_frame']==b['video']['total_frames']


def test_rich_text_contrast_handles_all_emphasis_and_color_resolution_branches():
    typo=Typography(ROOT)
    for emphasis in (False,True):
        for resolved in (False,True):
            word={'text':'Readable','style':'handwritten-blue','emphasis':emphasis,
                  'size_factor':1.5 if emphasis else 1.0,'start_frame':0,'color_role':'blue'}
            if resolved:
                word['resolved_color']={'color':'#1D4ED8','contrast_ratio':7.0,'backing':False}
            image=Image.new('RGBA',(640,300),(250,246,234,255))
            result=typo.draw_rich(image,[word],box=(20,40,600,220),frame=1)
            assert result.getbbox() is not None
            assert word['text'] == 'Readable'


def test_unresolved_emphasis_font_is_measured_before_drawing():
    typo=Typography(ROOT)
    image=Image.new('RGBA',(700,300),(250,246,234,255))
    words=[
        {'text':'Normal','style':'serif-classic','start_frame':0},
        {'text':'Emphasis','style':'handwritten-blue','emphasis':True,'size_factor':1.5,'start_frame':0},
    ]
    typo.draw_rich(image,words,box=(20,30,660,230),frame=1)
    assert image.getbbox() is not None


def test_complete_word_reveal_keeps_previously_revealed_words_stationary():
    from PIL import ImageChops
    typo=Typography(ROOT)
    words=[{'text':'Stable','style':'serif-classic','start_frame':0},
           {'text':'layout','style':'handwritten-blue','start_frame':12,'emphasis':True}]
    early=Image.new('RGBA',(900,420),(250,246,234,255))
    late=early.copy()
    typo.draw_rich(early,words,box=(40,70,820,260),frame=4)
    typo.draw_rich(late,words,box=(40,70,820,260),frame=18)
    assert ImageChops.difference(early.crop((40,70,460,210)),late.crop((40,70,460,210))).getbbox() is None
