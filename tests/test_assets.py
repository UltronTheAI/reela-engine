from pathlib import Path
from PIL import Image
ROOT=Path(__file__).parents[1]
NAMES='white-grid cream-grid yellow-grid blue-grid pink-grid white-notebook cream-notebook blue-notebook vertical-ruled-paper horizontal-ruled-paper dotted-paper kraft-paper white-crumpled-paper blue-crumpled-paper pink-crumpled-paper yellow-crumpled-paper newspaper-texture vintage-paper spiral-blue spiral-pink spiral-yellow abstract-blue-yellow abstract-pink-cream abstract-green-cream blue-sky-clouds pastel-stars sticky-notes spiral-notebook black-grid minimal-white'.split()
def test_background_inventory_and_size():
    for name in NAMES:
        with Image.open(ROOT/'assets/background'/f'{name}.png') as im: assert im.size==(1080,1920)
def test_transparent_libraries():
    for p in list((ROOT/'assets/stickers').glob('*.png'))+list((ROOT/'assets/memes').glob('*.png')): assert Image.open(p).mode=='RGBA'
