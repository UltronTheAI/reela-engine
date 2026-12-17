from pathlib import Path
from PIL import Image
ROOT=Path(__file__).parents[1]
def test_repaired_sticker_is_not_a_narrow_sprite_fragment():
    im=Image.open(ROOT/'assets/stickers/arrows.png'); assert im.size==(512,512); assert im.getchannel('A').getbbox()[2]-im.getchannel('A').getbbox()[0]>200
def test_repaired_backgrounds_are_full_vertical_canvases():
    for p in (ROOT/'assets/background').glob('*.png'):
        assert Image.open(p).size==(1080,1920)
def test_repaired_memes_are_square_768():
    for p in (ROOT/'assets/memes').glob('*.png'):
        assert Image.open(p).size==(768,768)
