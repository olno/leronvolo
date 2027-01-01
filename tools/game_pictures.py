"""Makes the banner and icon of a game for the list that the games fetch. Needs Pillow.

python tools/game_pictures.py <slug> <banner 1024 x 500> <icon 512 x 512>

Takes the store pictures in their own size and saves them without loss as PNG, which Godot can load at run time.
Writes games/pictures/<slug>-banner-<hash>.png and <slug>-icon-<hash>.png and removes the older ones of this game.
Then run tools/build.py and tools/check_games.py.
"""
import hashlib
import io
import re
import sys
from pathlib import Path

from PIL import Image

sys.dont_write_bytecode = True
from check_games import PICTURES

if len(sys.argv) != 4 or not re.fullmatch(r"[a-z0-9-]+", sys.argv[1]):
    sys.exit(__doc__)
slug = sys.argv[1]
folder = Path(__file__).resolve().parent.parent / "games" / "pictures"

made = {}
for (kind, (width, height, limit)), source in zip(PICTURES.items(), sys.argv[2:]):
    picture = Image.open(source)
    if picture.size != (width, height):
        sys.exit(f"{source} is {picture.width} x {picture.height}, the {kind} must be {width} x {height}")
    if picture.convert("RGBA").getextrema()[3][0] < 255:
        sys.exit(f"{source} is transparent in places, the {kind} must not be")
    data = io.BytesIO()
    # A new picture, so that nothing else in the source comes along.
    clean = Image.new("RGB", picture.size)
    clean.paste(picture.convert("RGB"))
    clean.save(data, "PNG", optimize=True)
    data = data.getvalue()
    if len(data) > limit:
        sys.exit(f"The {kind} has {len(data)} bytes, the limit is {limit}")
    made[kind] = data

folder.mkdir(parents=True, exist_ok=True)
for kind, data in made.items():
    for old in folder.glob(f"{slug}-{kind}-*"):
        old.unlink()
    target = folder / f"{slug}-{kind}-{hashlib.sha256(data).hexdigest()[:8]}.png"
    target.write_bytes(data)
    print(f"{target.name}: {len(data)} bytes")
