import json
from pathlib import Path
ROOT=Path(__file__).parents[1]
def test_quality_report_has_no_invalid_images():
    q=json.loads((ROOT/'output/asset-previews/quality-report.json').read_text())
    assert not q['invalid']
def test_contact_sheets_exist():
    for name in ('characters','backgrounds','stickers','memes'):
        assert (ROOT/'output/asset-previews'/f'{name}.jpg').exists()
