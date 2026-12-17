from __future__ import annotations
import json
from pathlib import Path
from PIL import Image
class AssetStore:
    def __init__(self, root):
        self.root=Path(root); self.manifest=json.loads((self.root/'assets/manifest.json').read_text(encoding='utf-8'))
        self.records=self.manifest['assets']; self.by_path={x['relative_path']:x for x in self.records}; self.cache={}
    def available(self, category=None):
        return [x for x in self.records if x['availability']=='available' and (category is None or x['category']==category) and (self.root/x['relative_path']).exists()]
    def paths(self, category): return [self.root/x['relative_path'] for x in self.available(category)]
    def image(self, path, size=None):
        p=Path(path); key=(str(p),size)
        if key not in self.cache:
            im=Image.open(p).convert('RGBA')
            if size: im.thumbnail(size,Image.Resampling.LANCZOS)
            self.cache[key]=im.copy(); im.close()
        return self.cache[key].copy()
    def resolve(self, name, category=None):
        n=Path(name).stem.lower().replace('_','-')
        candidates=[x for x in self.available(category) if Path(x['relative_path']).stem.lower()==n or n in x.get('tags',[])]
        return self.root/candidates[0]['relative_path'] if candidates else None
    def validate(self):
        errors=[]
        for x in self.records:
            if x['availability']=='available' and not (self.root/x['relative_path']).exists(): errors.append(x['relative_path'])
        return errors
