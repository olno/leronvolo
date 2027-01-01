# LERONVOLO homepage

Static pages, published by GitHub Pages from `main` at <https://olno.github.io/leronvolo/>. **Everything pushed to `main` is public at once**, also the files in `site/` and `tools/`.

| Page | File | Made |
|---|---|---|
| Homepage | `index.html` | built |
| Hullrunner | `games/hullrunner/index.html` | built |
| Puzzler | `games/puzzler/index.html` | built |
| All news | `news/index.html` | built |
| News feed (Atom) | `feed.xml` | built |
| Privacy policy of Hullrunner, <https://olno.github.io/leronvolo/hullrunner/> | `hullrunner/index.html` | by hand |
| Privacy policy of Puzzler, <https://olno.github.io/leronvolo/puzzler/> | `puzzler/index.html` | by hand |

**Never move or rename the two policy pages, the repository or the account.** The games and the Play Console link to them, and GitHub does not redirect pages.

## Change something

Never edit a built page. Change the files in `site/`, then build, look at it, and commit both:

```
python tools/build.py
python tools/build.py --check
python -m http.server
```

`build.py` needs only Python. It stops when a picture, a policy or a field is missing. `--check` fails when a page was not built again.

| File | What is in it |
|---|---|
| `site/news.json` | The news |
| `site/games.json` | The games: texts, pictures with their descriptions, trailer, privacy policy, Google Play |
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

In `site/games.json`, set `public` to `true` and `play` to `https://play.google.com/store/apps/details?id=...`. "Coming to Google Play" then becomes a button. Add the news of the release and build.

## Add a game, or change its pictures

1. Make the small pictures (needs Pillow): `python tools/pictures.py <slug> <banner 1024 x 500> <picture for the trailer 16:9> <screenshots 9:16>`. Four or eight screenshots fill the rows.
2. Add the game to `site/games.json`, like the others, or correct the descriptions of its pictures. Only claims that are true of the game.
3. A new game needs its privacy policy first, in a folder of its own. Add that page to `POLICIES` in `tools/build.py`, so that no build can replace it.
4. Give it a colour in `assets/style.css`, like `.hullrunner`, and build.

## Rules

- No cookies, analytics or trackers, and nothing loaded from other servers: the policies say so. A trailer is a picture that links to YouTube.
- Links inside the site are relative, so that the site can get a domain of its own.
- Nothing private: no email addresses, no plans that are not announced.

Until 30 December 2026 this repository was `puzzler-policy`, and Puzzler's policy was the front page.
