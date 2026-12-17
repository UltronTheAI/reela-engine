import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).parents[1]))
from reela.schemas import VoiceDocument
from reela.assets import AssetStore
from reela.config import RenderConfig
from reela.blueprint import build_blueprint,validate_blueprint
root=Path(__file__).parents[1]; doc=VoiceDocument.model_validate_json((root/'examples/voice.json').read_text(encoding='utf-8')); cfg=RenderConfig.from_root(root,seed=42); bp=build_blueprint(doc,AssetStore(root),42,10.0,cfg); validate_blueprint(bp); (root/'reel.json').write_text(json.dumps(bp,indent=2),encoding='utf-8'); print('reel.json written')
