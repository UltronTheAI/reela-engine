from pathlib import Path
def test_at_least_thirty_backgrounds():
    assert len(list((Path(__file__).parents[1]/'assets/background').glob('*.png')))>=30
