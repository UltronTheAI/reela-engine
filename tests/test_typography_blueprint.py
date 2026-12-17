import json
from pathlib import Path
from reela.typography_registry import STYLE_IDS,registry,validate_registry
from reela.schemas import VoiceDocument
from reela.assets import AssetStore
from reela.config import RenderConfig
from reela.blueprint import build_blueprint,validate_blueprint
ROOT=Path(__file__).parents[1]
def test_fifty_registered_styles_are_present_and_configured():
    r=registry(); assert len(STYLE_IDS)==50 and len(r)==50; validate_registry({'styles':r}); assert len({(v['fill_color'],v['outline_width'],v['entrance_animation'],v['font_family']) for v in r.values()})>=20
def test_multword_keyword_and_occurrence_are_serialized():
    d=VoiceDocument.model_validate({'captions':[{'text':'crash crash now','keywords':[{'text':'crash','style':'error-red','occurrence':2}]}]})
    b=build_blueprint(d,AssetStore(ROOT),7,2.0,RenderConfig.from_root(ROOT,seed=7)); validate_blueprint(b); styles=[w['style'] for w in b['scenes'][0]['captions'][0]['words']]; assert styles[1]=='error-red' and styles[0]==styles[2]
def test_blueprint_seconds_cover_all_frames():
    b=json.loads((ROOT/'reel.json').read_text()); validate_blueprint(b); assert b['seconds'][0]['start_frame']==0 and b['seconds'][-1]['end_frame']==b['video']['total_frames']
