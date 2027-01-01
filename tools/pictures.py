"""Makes the small pictures of a game from its store pictures. Needs Pillow.

python tools/pictures.py <slug> <banner> <trailer picture> <screenshot> [<screenshot> ...]

Writes assets/<slug>/: banner.webp and preview.png (for links shared in chats), trailer.webp, and 1.webp, 2.webp, ...
for the screenshots in the order given. Then check the sizes and the descriptions in site/games.json.
"""
import sys
from pathlib import Path

from PIL import Image


def save(source, target, width):
    picture = Image.open(source).convert("RGB")
    height = round(picture.height * width / picture.width)
    if width != picture.width:
        picture = picture.resize((width, height), Image.Resampling.LANCZOS)
    if target.suffix == ".png":
        picture.quantize(128).save(target, optimize=True)
    else:
        picture.save(target, quality=82, method=6)
    print(f"{target.name}: {width} x {height}, {target.stat().st_size // 1024} KB")


if len(sys.argv) < 5:
    sys.exit(__doc__)
slug, banner, trailer, *screenshots = sys.argv[1:]
folder = Path(__file__).resolve().parent.parent / "assets" / slug
folder.mkdir(parents=True, exist_ok=True)
save(banner, folder / "banner.webp", 1024)
save(banner, folder / "preview.png", 1024)
save(trailer, folder / "trailer.webp", 960)
for number, screenshot in enumerate(screenshots, 1):
    save(screenshot, folder / f"{number}.webp", 540)
