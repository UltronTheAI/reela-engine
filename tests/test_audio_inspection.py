import json
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_audio_metadata_covers_supplied_files():
    m=json.loads((ROOT/'assets/audio_metadata.json').read_text())
    for p in list((ROOT/'assets/sfx').glob('*.mp3'))+list((ROOT/'assets/music').glob('*.mp3')):
        x=m[p.relative_to(ROOT).as_posix()]
        assert 'available' in x
        if x['available']: assert x['duration_seconds']>0
        else: assert x.get('error')
