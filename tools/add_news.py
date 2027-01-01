"""Adds a public release to site/news.json. Only for releases that anyone can install, never for builds for testers.

An update, with the notes players already got in the game:
    python tools/add_news.py <game> --version 1.1.0 --build 20 --notes <whats_new.json of the game>
A first release, or a game without such a file:
    python tools/add_news.py <game> --version 1.0.0 --build 17 --text "One line." [--text "Another line."]

--notes takes the notes of every build after the last public one, so notes of builds that only testers had come along.
--title and --date replace the title and today's date. Read the entry before you build the pages.
"""
import argparse
import json
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FILE = ROOT / "site" / "news.json"

options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
options.add_argument("game")
options.add_argument("--version", required=True, help="as players see it")
options.add_argument("--build", required=True, type=int, help="the version code in Google Play")
source = options.add_mutually_exclusive_group(required=True)
source.add_argument("--notes", type=Path)
source.add_argument("--text", action="append")
options.add_argument("--title")
options.add_argument("--date", default=date.today().isoformat())
options.add_argument("--file", type=Path, default=FILE, help=argparse.SUPPRESS)
options = options.parse_args()

games = {game["slug"]: game for game in json.loads((ROOT / "site" / "games.json").read_text(encoding="utf-8"))}
if options.game not in games:
    sys.exit(f"There is no game {options.game!r} in site/games.json.")
news = json.loads(options.file.read_text(encoding="utf-8"))
public = [entry["build"] for entry in news if entry["game"] == options.game and "build" in entry]
last = max(public, default=None)
if last is not None and options.build <= last:
    sys.exit(f"Build {last} is already in the news, so {options.build} is not a new release.")

if options.notes:
    if last is None:
        sys.exit("The first release needs --text: new players do not know the versions before it.")
    versions = json.loads(options.notes.read_text(encoding="utf-8"))
    # "next" has the notes of a build that is not made yet.
    text = [note for version in versions if isinstance(version["version"], int) and last < version["version"] <= options.build for note in version["notes"]]
    if not text:
        sys.exit(f"There are no notes for the builds after {last} up to {options.build}. Nothing was added.")
else:
    text = options.text

name = games[options.game]["name"]
entry = {
    "id": f"{options.game}-{options.build}",
    "date": options.date,
    "game": options.game,
    "version": options.version,
    "build": options.build,
    "title": options.title or (f"{name} is out" if last is None else f"What is new in {name}"),
    "text": text[0] if len(text) == 1 else text,
}
options.file.write_text(json.dumps([entry, *news], ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
print(json.dumps(entry, ensure_ascii=False, indent=2))
print("\nAdded. Read it, then run: python tools/build.py")
