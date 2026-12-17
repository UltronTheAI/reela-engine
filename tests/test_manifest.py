import json
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_manifest_ids_and_paths():
    m=json.loads((ROOT/'assets/manifest.json').read_text()); ids=[a['id'] for a in m['assets']]
    assert len(ids)==len(set(ids))
    for a in m['assets']:
        if a['availability']=='available': assert (ROOT/a['relative_path']).exists()
def test_character_unavailability_is_explicit():
    chars=[a for a in json.loads((ROOT/'assets/manifest.json').read_text())['assets'] if a['category']=='character']
    assert len(chars)==30 and all(a['availability']=='unavailable' for a in chars)
