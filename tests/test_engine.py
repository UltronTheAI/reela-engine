import json
from pathlib import Path
from reela.animations import ease
from reela.assets import AssetStore
from reela.planner import plan
from reela.schemas import VoiceDocument
ROOT=Path(__file__).parents[1]
def test_schema_rejects_bad_timestamp():
    try: VoiceDocument.model_validate({'sentences':[{'text':'x','start':2,'end':1}]})
    except Exception: return
    assert False
def test_planner_is_seed_deterministic():
    d=VoiceDocument.model_validate({'sentences':[{'text':'coding with a laptop'},{'text':'failure'}]})
    s=AssetStore(ROOT); import random
    assert plan(d,s,random.Random(5),4)==plan(d,s,random.Random(5),4)
def test_ease_bounds():
    assert ease(0)==0 and ease(1)==1 and 0<=ease(.5)<=1
