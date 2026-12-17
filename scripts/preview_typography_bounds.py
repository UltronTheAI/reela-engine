"""Render all registered typography styles through the production text renderer."""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from reela.typography import Typography  # noqa: E402
from reela.typography_registry import STYLE_IDS  # noqa: E402

SAMPLES = (
    "The quick brown fox jumps over the lazy dog.",
    "Typography, programming, debugging: gypqj.,!?()",
    "In 2019, he moved into a new house.",
    "Java, Python, TypeScript and Rust.",
    "ABCDEFGHIJKLMNOPQRSTUVWXYZ",
    "abcdefghijklmnopqrstuvwxyz 0123456789.,!?()",
)


def words(text: str, style_id: str):
    tokens=[]
    for token in text.split():
        if len(token)>12:
            tokens.extend(token[index:index+8] for index in range(0,len(token),8))
        else:
            tokens.append(token)
    return [{"text": token, "style": style_id, "start_frame": 0,
             "animation": "hard-cut"} for token in tokens]


def render_gallery(typography: Typography, size: tuple[int, int], path: Path) -> None:
    width, height = size
    row_height = max(210, int(height * .14))
    gallery = Image.new("RGBA", (width, row_height * len(STYLE_IDS)), (248, 246, 239, 255))
    draw = ImageDraw.Draw(gallery)
    for index, style_id in enumerate(STYLE_IDS):
        y = index * row_height
        draw.line((0, y, width, y), fill=(218, 213, 201, 255), width=1)
        draw.text((int(width * .025), y + 8), style_id, fill=(70, 70, 70, 255))
        sample = "Agypqj.,!?()"
        typography.draw_rich(
            gallery,
            [dict(token, rotation=0) for token in words(sample, style_id)],
            box=(int(width * .025), y + int(row_height * .30), int(width * .93), int(row_height * .65)),
            frame=30,
        )
    gallery.convert("RGB").save(path, quality=95)


def main() -> int:
    output = ROOT / "output" / "typography-glyph-diagnostics"
    output.mkdir(parents=True, exist_ok=True)
    typography = Typography(ROOT)
    render_gallery(typography, (1080, 1920), output / "styles-1080x1920.jpg")
    render_gallery(typography, (720, 1280), output / "styles-720x1280.jpg")
    full_gallery = Image.open(output / "styles-1080x1920.jpg").convert("RGB")
    row_height = full_gallery.height // len(STYLE_IDS)
    contact = Image.new("RGB", (5 * 340, 10 * 220), (242, 239, 231))
    for index, style_id in enumerate(STYLE_IDS):
        tile = full_gallery.crop((0, index * row_height, full_gallery.width, (index + 1) * row_height))
        tile.thumbnail((330, 190), Image.Resampling.LANCZOS)
        x=(index % 5) * 340 + 5; y=(index // 5) * 220 + 25
        contact.paste(tile, (x, y))
        ImageDraw.Draw(contact).text((x, y - 19), style_id, fill=(30, 30, 30))
    contact.save(output / "all-styles-contact.png")

    # Representative copy test cases, each measured and rendered by draw_rich.
    for target in ((1080, 1920), (720, 1280)):
        cases = Image.new("RGBA", target, (248, 246, 239, 255))
        row = target[1] // len(SAMPLES)
        styles = ("serif-classic", "handwritten-blue", "serif-editorial",
                  "terminal-dark", "sans-bold", "highlight-yellow")
        for index, sample in enumerate(SAMPLES):
            y=index*row
            ImageDraw.Draw(cases).text((20, y+4), f"Case {index+1}", fill=(80, 80, 80, 255))
            typography.draw_rich(cases, words(sample, styles[index]),
                box=(20, y+24, target[0]-40, row-28), frame=30)
        cases.save(output / f"glyph-cases-{target[0]}x{target[1]}.png")

    # A full-resolution mixed-font/multiline composition with descenders,
    # punctuation, backgrounds, marker highlight and underline treatments.
    mixed = Image.new("RGBA", (1080, 1920), (247, 243, 233, 255))
    draw = ImageDraw.Draw(mixed)
    draw.text((70, 150), "Mixed typography / glyph bounds", fill=(45, 45, 45, 255))
    typography.draw_rich(mixed, [
        {"text": "Typography,", "style": "serif-editorial", "start_frame": 0,
         "animation": "hard-cut"},
        {"text": "programming", "style": "highlight-yellow", "emphasis": True,
         "start_frame": 0, "animation": "hard-cut"},
        {"text": "debugging:", "style": "handwritten-blue", "emphasis": True,
         "start_frame": 0, "animation": "hard-cut"},
        {"text": "gypqj.,!?()", "style": "underline-handdrawn", "start_frame": 0,
         "animation": "hard-cut"},
        {"text": "Java, Python,", "style": "serif-classic", "start_frame": 0,
         "animation": "hard-cut"},
        {"text": "TypeScript and Rust.", "style": "terminal-green", "start_frame": 0,
         "animation": "hard-cut"},
    ], box=(70, 420, 940, 730), frame=30)
    mixed.save(output / "mixed-multiline-1080x1920.png")

    frames = output / "consecutive-frames"
    frames.mkdir(exist_ok=True)
    animated_words = [
        {"text": "Descenders", "style": "serif-editorial", "start_frame": 0,
         "animation": "slide-up", "animation_duration_frames": 10},
        {"text": "gypqj", "style": "handwritten-blue", "emphasis": True,
         "start_frame": 8, "animation": "pop", "animation_duration_frames": 12,
         "rotation": 4},
    ]
    for frame in range(6, 22, 2):
        image = Image.new("RGBA", (720, 1280), (248, 246, 239, 255))
        typography.draw_rich(image, animated_words, box=(50, 430, 620, 330), frame=frame)
        image.save(frames / f"frame-{frame:02d}.png")
    frame_files=sorted(frames.glob("frame-*.png"))
    strip=Image.new("RGB", (4*360, 2*660), (238, 235, 228))
    for index, file in enumerate(frame_files):
        image=Image.open(file).convert("RGB"); image.thumbnail((350, 620), Image.Resampling.LANCZOS)
        x=(index%4)*360+5; y=(index//4)*660+30
        strip.paste(image,(x,y)); ImageDraw.Draw(strip).text((x,y-20),file.stem,fill=(20,20,20))
    strip.save(output / "consecutive-frame-contact.png")
    print(f"Typography diagnostics written to {output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
