# LERONVOLO homepage

Static pages, published by GitHub Pages from `main` at <https://olno.github.io/leronvolo/>. **Everything pushed to `main` is public at once**, also the files in `site/` and `tools/`.

| Page | File | Made |
|---|---|---|
| Homepage | `index.html` | built |
| Hullrunner | `games/hullrunner/index.html` | built |
| Puzzler | `games/puzzler/index.html` | built |
| All news | `news/index.html` | built |
| News feed (Atom) | `feed.xml` | built |
| List of games that the games fetch, <https://olno.github.io/leronvolo/games/games.json> | `games/games.json` | built |
| Privacy policy of Hullrunner, <https://olno.github.io/leronvolo/hullrunner/> | `hullrunner/index.html` | by hand |
| Privacy policy of Puzzler, <https://olno.github.io/leronvolo/puzzler/> | `puzzler/index.html` | by hand |

**Never move or rename the two policy pages, the list of games, the repository or the account.** The games and the Play Console link to them, and GitHub does not redirect pages.

## Change something

Never edit a built page. Change the files in `site/`, then build, look at it, and commit both:

```
python tools/build.py
python tools/build.py --check
python tools/check_games.py
python -m http.server
```

`build.py` needs only Python. It stops when a picture, a policy or a field is missing. `--check` fails when a page was not built again. `check_games.py` fails when something in the list of games is wrong.

| File | What is in it |
|---|---|
| `site/news.json` | The news |
| `site/games.json` | The games: Android package, texts, pictures with their descriptions, trailer, privacy policy, Google Play |
| `site/site.json` | The full address of the site, only here, and its description. Never change `feed_id`, or feed readers show all news again |
| `assets/` | Style, logo, pictures |

## Add news

News are releases and updates that anyone can install. **Builds for testers are not news.**

When an update of a game becomes public, take the notes that players get in the game:

```
python tools/add_news.py hullrunner --version 1.1.0 --build 20 --notes <whats_new.json of the game>
```

It adds one entry with the notes of every build after the last public one, up to this one. The first release of a game, and a game without such a file, need `--text "..."` instead of `--notes`, once for each line. Read the entry in `site/news.json`, change what is not clear to a player, and build.

An entry can also be written by hand:

```json
{ "id": "hullrunner-20", "date": "2027-01-31", "game": "hullrunner", "version": "1.1.0", "build": 20, "title": "What is new in Hullrunner", "text": ["One line.", "Another line."] }
```

`text` is one text or a list. `build` is the version code in Google Play; without it, `add_news.py` does not know where the next notes begin. Never change the `id` of an entry that is published: links and the feed use it. The order in the file does not matter, except for entries of the same day.

## When a game is public on Google Play

In `site/games.json`, set `public` to `true` and `play` to `https://play.google.com/store/apps/details?id=...`. "Coming to Google Play" then becomes a button, and the other games begin to show the game. Only do it when anyone can install the game, not for a test. Add the news of the release and build.

## Add a game, or change its pictures

1. Make the small pictures (needs Pillow): `python tools/pictures.py <slug> <banner 1024 x 500> <picture for the trailer 16:9> <screenshots 9:16>`. Four or eight screenshots fill the rows.
2. Add the game to `site/games.json`, like the others, or correct the descriptions of its pictures. Only claims that are true of the game.
3. Make its banner and icon for the list of games, from the store pictures (needs Pillow): `python tools/game_pictures.py <slug> <banner 1024 x 500> <icon 512 x 512>`.
4. A new game needs its privacy policy first, in a folder of its own. Add that page to `POLICIES` in `tools/build.py`, so that no build can replace it.
5. Give it a colour in `assets/style.css`, like `.hullrunner`, and build.

## The list of games

`games/games.json` is for the page "Other games" in every game. The games fetch it, keep it on the phone and show it offline. It is built from `site/games.json`, so a game is added in one place. The order is the order to show.

| Field | Meaning |
|---|---|
| `version` | The version of the format, always 1 |
| `games` | All games, also those that are not public |
| `id` | The Android package. Never changes, and no other game gets it |
| `name`, `short`, `text` | The name, one short line, and a longer text (`about` in `site/games.json`). English |
| `banner`, `icon` | A picture, PNG or JPEG |
| `file` in a picture | Its address, relative to the folder of the list. A changed picture gets a new name |
| `width`, `height`, `bytes`, `sha256` in a picture | Its size in pixels and bytes, and its SHA-256 in small hexadecimal letters. A game fetches the picture again when the hash is new, and rejects one that does not match |
| `play` | The address on Google Play. It only works when `public` is true |
| `public` | True only when anyone can install the game from Google Play. A game never shows one that is not public |

| Limit | |
|---|---|
| `name`, `short`, `text` | 30, 80 and 300 characters. Printable ASCII, one line |
| `banner` | 1024 x 500, at most 150 KB |
| `icon` | 512 x 512, at most 50 KB |
| All pictures | at most 1 MB |
| The list | at most 32 KB and 20 games |

**Installed games go on reading this for years.** Once a game that reads the list is released:

- The address of the list and the meaning of the fields never change. No field is removed or renamed.
- New fields may be added. Old versions ignore them.
- The limits are never raised, and `version` stays 1: installed games reject anything else and keep their old list.
- Before the site gets a domain of its own, test that the released games still reach the list.

## Rules

- No cookies, analytics or trackers, and nothing loaded from other servers: the policies say so. A trailer is a picture that links to YouTube.
- Links inside the site are relative, so that the site can get a domain of its own.
- Nothing private: no email addresses, no plans that are not announced.

Until 30 December 2026 this repository was `puzzler-policy`, and Puzzler's policy was the front page.
