"""Checks games/games.json, the list that the games fetch, and its pictures. Needs only Python.

python tools/check_games.py            checks the list in this repository
python tools/check_games.py <folder>   checks a copy of games/ in another folder

It reads only what is published, never site/games.json. The limits are in README.md too. Never raise them: installed
games reject a list that is over them.
"""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path

PLAY = "https://play.google.com/store/apps/details?id="
TEXTS = {"name": 30, "short": 80, "text": 300}
PICTURES = {"banner": (1024, 500, 150 * 1024), "icon": (512, 512, 50 * 1024)}
ALL_PICTURES = 1024 * 1024
LIST = 32 * 1024
GAMES = 20


def image_size(data):
    """The format, width and height of a PNG or JPEG, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n" and data[12:16] == b"IHDR" and len(data) >= 24:
        return ("png", *struct.unpack(">II", data[16:24]))
    if data[:2] == b"\xff\xd8":
        at = 2
        while at + 9 <= len(data) and data[at] == 0xFF:
            kind, length = data[at + 1], struct.unpack(">H", data[at + 2:at + 4])[0]
            if 0xC0 <= kind <= 0xCF and kind not in (0xC4, 0xC8, 0xCC):
                height, width = struct.unpack(">HH", data[at + 5:at + 9])
                return "jpg", width, height
            at += 2 + length
    return None


def check_picture(folder, where, kind, picture):
    """The errors of one picture, and its size in bytes."""
    if not isinstance(picture, dict):
        return [f"{where}: is missing"], 0
    file = picture.get("file")
    if not isinstance(file, str) or not re.fullmatch(r"pictures/[a-z0-9-]+\.(png|jpg)", file):
        return [f"{where}: {file!r} is not a PNG or JPEG in pictures/"], 0
    if not (folder / file).is_file():
        return [f"{where}: {file} is missing"], 0
    data = (folder / file).read_bytes()
    width, height, limit = PICTURES[kind]
    errors = []
    if image_size(data) != (file[-3:], width, height):
        errors.append(f"{where}: {file} is {image_size(data)}, not {(file[-3:], width, height)}")
    if (picture.get("width"), picture.get("height")) != (width, height):
        errors.append(f"{where}: the list must say {width} x {height}")
    if type(picture.get("bytes")) is not int or picture["bytes"] != len(data):
        errors.append(f"{where}: the list says {picture.get('bytes')!r} bytes, {file} has {len(data)}")
    if len(data) > limit:
        errors.append(f"{where}: {file} has {len(data)} bytes, the limit is {limit}")
    if picture.get("sha256") != hashlib.sha256(data).hexdigest():
        errors.append(f"{where}: the hash is not that of {file}")
    return errors, len(data)


def check(folder):
    """All errors of the list in this folder, and the list."""
    try:
        data = (folder / "games.json").read_bytes()
        content = json.loads(data.decode("utf-8"))
    except (OSError, ValueError) as error:
        return [f"games.json: {error}"], None
    if not isinstance(content, dict) or type(content.get("version")) is not int or content["version"] != 1:
        return ["version: must be 1, or installed games keep their old list"], None
    games = content.get("games")
    if not isinstance(games, list) or not games or not all(isinstance(game, dict) for game in games):
        return ["games: must be a list of games"], None

    errors, seen, used, total = [], set(), set(), 0
    if len(data) > LIST:
        errors.append(f"games.json has {len(data)} bytes, the limit is {LIST}")
    if len(games) > GAMES:
        errors.append(f"{len(games)} games, the limit is {GAMES}")
    for number, game in enumerate(games, 1):
        name = game.get("id")
        if not isinstance(name, str) or not re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z][a-z0-9_]*)+", name):
            errors.append(f"game {number}: the id {name!r} is not a package name")
            name = f"game {number}"
        elif name in seen:
            errors.append(f"{name}: the id is used twice")
        seen.add(name)
        for key, limit in TEXTS.items():
            text = game.get(key)
            if not isinstance(text, str) or not text.strip():
                errors.append(f"{name}, {key}: is missing")
                continue
            if len(text) > limit:
                errors.append(f"{name}, {key}: has {len(text)} characters, the limit is {limit}")
            if not re.fullmatch(r"[ -~]+", text):
                errors.append(f"{name}, {key}: may only have printable ASCII, on one line")
        if game.get("play") != PLAY + str(game.get("id")):
            errors.append(f"{name}, play: {game.get('play')!r} is not the address of this game on Google Play")
        if type(game.get("public")) is not bool:
            errors.append(f"{name}, public: must be true or false")
        for kind in PICTURES:
            found, size = check_picture(folder, f"{name}, {kind}", kind, game.get(kind))
            errors += found
            total += size
            if isinstance(game.get(kind), dict):
                used.add(game[kind].get("file"))
    if total > ALL_PICTURES:
        errors.append(f"all pictures have {total} bytes, the limit is {ALL_PICTURES}")
    for file in sorted((folder / "pictures").glob("*")):
        if f"pictures/{file.name}" not in used:
            errors.append(f"pictures/{file.name}: no game uses it")
    return errors, content


if __name__ == "__main__":
    if len(sys.argv) > 2 or sys.argv[1:2] in (["-h"], ["--help"]):
        sys.exit(__doc__)
    target = Path(sys.argv[1]) if len(sys.argv) == 2 else Path(__file__).resolve().parent.parent / "games"
    problems, checked = check(target)
    if problems:
        sys.exit("The list of games is wrong:\n" + "\n".join(f"- {problem}" for problem in problems))
    public = sum(game["public"] for game in checked["games"])
    print(f"The list of games is right: {len(checked['games'])} games, {public} public.")
