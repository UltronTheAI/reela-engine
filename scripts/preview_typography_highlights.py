from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from reela.typography import Typography, role_for  # noqa: E402
from reela.typography_registry import STYLE_IDS  # noqa: E402
from reela.contrast import resolve_color  # noqa: E402

BACKGROUND_NAMES = (
    "black-grid", "white-notebook", "pink-grid", "vintage-paper",
    "blue-sky-clouds", "cream-grid",
)
EXAMPLE = "Agypq, Wow!"


def background_image(name: str, size: tuple[int, int]) -> Image.Image:
    path = ROOT / "assets" / "background" / f"{name}.png"
    with Image.open(path) as source:
        bg = source.convert("RGB")
        ratio = max(size[0] / bg.width, size[1] / bg.height)
        bg = bg.resize((round(bg.width * ratio), round(bg.height * ratio)), Image.Resampling.LANCZOS)
        left = (bg.width - size[0]) // 2
        top = (bg.height - size[1]) // 2
        return bg.crop((left, top, left + size[0], top + size[1])).convert("RGBA")


def main() -> None:
    out = ROOT / "output" / "typography-diagnostics"
    out.mkdir(parents=True, exist_ok=True)
    typo = Typography(ROOT)
    cell_w, cell_h = 340, 190
    sheet = Image.new("RGB", (cell_w * len(BACKGROUND_NAMES), cell_h * len(STYLE_IDS)), "white")
    label_font = ImageFont.truetype("arial.ttf", 14) if Path("C:/Windows/Fonts/arial.ttf").exists() else ImageFont.load_default()
    for row, style_id in enumerate(STYLE_IDS):
        for col, bg_name in enumerate(BACKGROUND_NAMES):
            cell = background_image(bg_name, (cell_w, cell_h))
            draw = ImageDraw.Draw(cell, "RGBA")
            draw.rectangle((0, 0, cell_w, 24), fill=(255, 255, 255, 175))
            draw.text((6, 4), f"{style_id}  |  {bg_name}", font=label_font, fill="#111827")
            resolved = resolve_color(cell, (10, 31, cell_w - 20, cell_h - 36), role_for(style_id), 7.0)
            if style_id.startswith(("highlight-",)) or style_id in ("boxed-emphasis", "bubble-text", "sticker-text", "cutout-text", "ransom-note", "terminal-green", "terminal-dark", "code-inline"):
                # Reproduce the prior bug: scene resolution says white even though a light fill sits under the glyph.
                resolved = {"color": "#F5F5F5", "contrast_ratio": 12, "backing": False}
            sample_words = ["Agypq,"] if style_id == "oversized-keyword" else EXAMPLE.split()
            words = [{"text": token, "style": style_id, "emphasis": style_id == "oversized-keyword",
                      "start_frame": 0, "animation": "hard-cut", "resolved_color": resolved}
                     for token in sample_words]
            typo.draw_rich(cell, words, box=(10, 31, cell_w - 20, cell_h - 42), frame=20)
            sheet.paste(cell.convert("RGB"), (col * cell_w, row * cell_h))
    sheet.save(out / "contact-sheet.png", quality=92)

    # Actual production renderer animation proof: shared phrase decoration + text.
    frames = []
    for frame in (0, 3, 6, 9, 12, 16):
        cell = background_image("black-grid", (720, 360))
        words = [
            {"text": "Yellow", "style": "highlight-yellow", "emphasis": True, "start_frame": 0,
             "animation": "marker-swipe", "animation_duration_frames": 9},
            {"text": "highlight!", "style": "highlight-yellow", "emphasis": True, "start_frame": 3,
             "animation": "marker-swipe", "animation_duration_frames": 9},
        ]
        typo.draw_rich(cell, words, box=(45, 70, 630, 210), frame=frame)
        frames.append(cell.convert("RGB"))
    frames[0].save(out / "highlight-animation.gif", save_all=True, append_images=frames[1:],
                   duration=100, loop=0, optimize=False)
    frames[-1].save(out / "highlight-animation-final.png")
    frame_w, frame_h = 360, 180
    frame_sheet = Image.new("RGB", (frame_w * 3, frame_h * 2), "#E9E4D8")
    for index, frame_image in enumerate(frames):
        thumb = frame_image.copy().resize((frame_w, frame_h - 22), Image.Resampling.LANCZOS)
        frame_sheet.paste(thumb, ((index % 3) * frame_w, (index // 3) * frame_h + 22))
        ImageDraw.Draw(frame_sheet).text(((index % 3) * frame_w + 8, (index // 3) * frame_h + 4),
                                        f"frame {index} / narration 30 fps", fill="#18181B")
    frame_sheet.save(out / "highlight-animation-frames.png")
    print(f"Wrote {out / 'contact-sheet.png'} ({len(STYLE_IDS)} styles × {len(BACKGROUND_NAMES)} backgrounds)")
    print(f"Wrote {out / 'highlight-animation.gif'}")
    print(f"Wrote {out / 'highlight-animation-frames.png'}")


if __name__ == "__main__":
    main()
