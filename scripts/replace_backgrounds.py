from pathlib import Path
from PIL import Image,ImageOps
ROOT=Path(__file__).parents[1]; GEN=Path(r'C:\Users\Omen\.codex\generated_images\01a282d5-7ed1-7182-9285-5a33faacef4e')
M={'abstract-blue-yellow':'exec-b8e0f7a3-a204-4b80-ae4c-fbdbfe58313c.png','kraft-paper':'exec-767cf0e9-bcb7-4385-989f-a22ae9436c4f.png','spiral-notebook':'exec-efb92a66-4644-434e-a7e5-9cae824ea347.png','spiral-yellow':'exec-3d4bca1e-b884-4ccd-9482-04b633b8f9b6.png','sticky-notes':'exec-f0f028be-0960-4330-8482-84d639793369.png','vertical-ruled-paper':'exec-f467582f-e86e-4ebe-b2b7-ae4a7e848b17.png','white-crumpled-paper':'exec-94a3597b-8809-4506-987f-5266cc42f4f9.png','white-notebook':'exec-4ae863e5-6f8b-404b-860e-a9868730f1be.png','yellow-crumpled-paper':'exec-b4218c07-cf7a-47e9-8b9a-d5611d65f579.png','yellow-grid':'exec-82af0aa1-2a8f-4038-b717-53e0e21f806f.png'}
for name,fn in M.items():
    im=Image.open(GEN/fn).convert('RGB'); ImageOps.fit(im,(1080,1920),method=Image.Resampling.LANCZOS).save(ROOT/'assets/background'/f'{name}.png',optimize=True)
print('backgrounds_replaced=10')
