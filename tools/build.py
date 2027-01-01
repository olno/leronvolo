"""Builds the pages, and the list that the games fetch, from site/*.json. Needs only Python.

python tools/build.py            writes the pages
python tools/build.py --check    writes nothing, fails if a page is out of date
python tools/build.py --news <file> --out <folder>   a preview with other news in another folder
"""
import argparse
import hashlib
import json
import re
import shutil
import sys
from datetime import date
from html import escape
from pathlib import Path

sys.dont_write_bytecode = True
from check_games import PICTURES, PLAY, image_size

ROOT = Path(__file__).resolve().parent.parent
# The privacy policies. The games and Google Play link to them: they are never built, moved or changed here.
POLICIES = {"hullrunner/index.html", "puzzler/index.html"}
LATEST = 5
LAZY = ' loading="lazy"'


def fail(message):
    sys.exit(f"Not built: {message}")


def read(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        fail(f"{path}: {error}")


def lines(entry):
    return [entry["text"]] if isinstance(entry["text"], str) else entry["text"]


def check_games(games):
    for game in games:
        name = game["slug"]
        if not re.fullmatch(r"[a-z0-9-]+", name):
            fail(f"the slug {name!r} may only have a-z, 0-9 and -")
        folder = ROOT / "assets" / name
        for file in [game["banner"][0], game["preview"], game["trailer_picture"][0], *(p[0] for p in game["pictures"])]:
            if not (folder / file).is_file():
                fail(f"{name}: assets/{name}/{file} is missing")
        if not (ROOT / game["policy"] / "index.html").is_file():
            fail(f"{name}: there is no privacy policy at {game['policy']}")
        if not game["trailer"].startswith("https://www.youtube.com/watch?v="):
            fail(f"{name}: the trailer is not an address on YouTube")
        if not game.get("package"):
            fail(f"{name}: \"package\" is missing, the name of the game's Android package")
        if game["public"] and game["play"] != PLAY + game["package"]:
            fail(f"{name}: a public game needs its Google Play address in \"play\": {PLAY}{game['package']}")


def check_news(news, games):
    seen = set()
    for entry in news:
        name = entry.get("id", "an entry without id")
        for key in ("id", "date", "game", "version", "title", "text"):
            if not entry.get(key):
                fail(f"news, {name}: {key!r} is missing")
        if not re.fullmatch(r"[a-z0-9][a-z0-9.-]*", name) or name in seen:
            fail(f"news, {name}: an id is used once, and only has a-z, 0-9, . and -")
        seen.add(name)
        try:
            date.fromisoformat(entry["date"])
        except ValueError:
            fail(f"news, {name}: write the date as 2027-01-31")
        if entry["game"] not in games:
            fail(f"news, {name}: there is no game {entry['game']!r}")
    # Newest first. Entries of the same day keep their order in the file.
    return sorted(news, key=lambda entry: entry["date"], reverse=True)


def page(site, path, title, description, body, picture, theme=""):
    up = "../" * path.count("/")
    e = escape
    return f"""<!DOCTYPE html>
<!-- Built by tools/build.py from site/*.json. Do not edit. -->
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<meta name="theme-color" content="#16092e">
<meta property="og:type" content="website">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{e(site['address'] + path.removesuffix('index.html'))}">
<meta property="og:image" content="{e(site['address'] + picture)}">
<meta name="twitter:card" content="summary_large_image">
<link rel="icon" href="{up}assets/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{up}assets/style.css">
<link rel="alternate" type="application/atom+xml" title="{e(site['name'])} news" href="{up}feed.xml">
</head>
<body{f' class="{theme}"' if theme else ''}>
<a class="skip" href="#content">Skip to the content</a>
{body}
</body>
</html>
"""


def menu(site, games, up, here):
    def link(href, text, key):
        current = ' aria-current="page"' if key == here else ""
        return f'<li><a href="{up}{href}"{current}>{escape(text)}</a></li>'

    links = [link(f"games/{g['slug']}/", g["name"], g["slug"]) for g in games.values()] + [link("news/", "News", "news")]
    home = "" if here == "home" else f'<a class="home" href="{up}"><img src="{up}assets/logo.svg" width="720" height="140" alt="{escape(site["name"])}, home"></a>'
    return f'<nav class="menu" aria-label="Site">{home}<ul>{"".join(links)}</ul></nav>'


def footer(site, games, up):
    policies = "".join(f'<li><a href="{up}{g["policy"]}">Privacy policy of {escape(g["name"])}</a></li>' for g in games.values())
    return f"""<footer class="band">
<ul>{policies}<li><a href="{up}feed.xml">News feed (Atom)</a></li></ul>
<p>{escape(site['name'])}. Google Play is a trademark of Google LLC.</p>
</footer>"""


def news_list(entries, games, up, level, show_game=True):
    items = []
    for entry in entries:
        game = games[entry["game"]]
        day = date.fromisoformat(entry["date"])
        when = f"{day.day} {day:%B %Y}"
        text = lines(entry)
        body = f"<p>{escape(text[0])}</p>" if len(text) == 1 else "<ul>" + "".join(f"<li>{escape(line)}</li>" for line in text) + "</ul>"
        name = f'<a href="{up}games/{game["slug"]}/">{escape(game["name"])}</a> ' if show_game else "Version "
        items.append(f"""<li><article id="{entry['id']}" class="{game['slug']}">
<p class="when"><time datetime="{entry['date']}">{when}</time><span>{name}{escape(entry['version'])}</span></p>
<div><h{level}>{escape(entry['title'])}</h{level}>
{body}</div>
</article></li>""")
    return '<ol class="news">\n' + "\n".join(items) + "\n</ol>"


def status(game):
    if game["public"]:
        return f'<a class="play" href="{escape(game["play"])}">Get it on Google Play<span class="hidden">: {escape(game["name"])}</span></a>'
    return '<p class="soon">Coming to Google Play</p>'


def picture(up, game, source, extra=""):
    file, width, height, *alt = source
    return f'<img src="{up}assets/{game["slug"]}/{file}" width="{width}" height="{height}" alt="{escape(alt[0] if alt else "")}"{extra}>'


def home_page(site, games, news):
    if news:
        more = f'\n<p class="more"><a href="news/">All news</a></p>' if len(news) > LATEST else ""
        latest = news_list(news[:LATEST], games, "", 3) + more
    else:
        latest = '<p class="none">No releases yet. News about both games will be here.</p>' if len(games) == 2 else '<p class="none">No releases yet. News about the games will be here.</p>'
    cards = "\n".join(f"""<article class="game {g['slug']}">
<a href="games/{g['slug']}/" tabindex="-1" aria-hidden="true">{picture('', g, g['banner'][:3])}</a>
<h3><a href="games/{g['slug']}/">{escape(g['full_name'])}</a></h3>
<p>{escape(g['about'])}</p>
{status(g)}
<p class="links"><a href="games/{g['slug']}/">About {escape(g['name'])}</a> <a href="{g['policy']}">Privacy policy<span class="hidden"> of {escape(g['name'])}</span></a></p>
</article>""" for g in games.values())
    body = f"""<header class="hero">
{menu(site, games, '', 'home')}
<h1><img src="assets/logo.svg" width="720" height="140" alt="{escape(site['name'])}"></h1>
</header>
<main id="content">
<section class="band latest{'' if news else ' empty'}" aria-labelledby="news"><h2 id="news">News</h2>
{latest}
</section>
<section class="band" aria-labelledby="games"><h2 id="games">Games</h2>
<div class="games">
{cards}
</div>
</section>
</main>
{footer(site, games, '')}"""
    first = next(iter(games.values()))
    return page(site, "index.html", f"{site['name']}: {' and '.join(g['name'] for g in games.values())}", site["description"], body, f"assets/{first['slug']}/{first['preview']}")


def game_page(site, games, news, game):
    up = "../../"
    own = [entry for entry in news if entry["game"] == game["slug"]]
    name = escape(game["name"])
    features = "".join(f"<div><dt>{escape(head)}</dt><dd>{escape(text)}</dd></div>" for head, text in game["features"])
    pictures = "".join(f"<li>{picture(up, game, source, LAZY)}</li>" for source in game["pictures"])
    text = "".join(f"<p>{escape(line)}</p>" for line in game["text"])
    latest = news_list(own, games, up, 3, show_game=False) if own else f'<p class="none">No releases yet. News about {name} will be here.</p>'
    body = f"""<header>
{menu(site, games, up, game['slug'])}
</header>
<main id="content">
<div class="band top">
{picture(up, game, game['banner'])}
<div><h1>{escape(game['full_name'])}</h1>
<p class="short">{escape(game['short'])}</p>
{status(game)}
</div>
</div>
<section class="band about" aria-labelledby="about"><h2 id="about">About the game</h2>
<div class="text">{text}<p class="facts">{escape(game['facts'])}</p></div>
<dl>{features}</dl>
</section>
<section class="band shots" aria-labelledby="pictures"><h2 id="pictures">Screenshots</h2>
<ul>{pictures}</ul>
</section>
<section class="band film" aria-labelledby="trailer"><h2 id="trailer">Trailer</h2>
<a href="{escape(game['trailer'])}" rel="noreferrer">{picture(up, game, game['trailer_picture'], LAZY)}<span>Watch the trailer of {name} on YouTube</span></a>
</section>
<section class="band latest{'' if own else ' empty'}" aria-labelledby="news"><h2 id="news">News</h2>
{latest}
</section>
<section class="band" aria-labelledby="privacy"><h2 id="privacy">Privacy</h2>
<p>What {name} stores and what it sends to Google is in the <a href="{up}{game['policy']}">privacy policy of {name}</a>.</p>
</section>
</main>
{footer(site, games, up)}"""
    return page(site, f"games/{game['slug']}/index.html", f"{game['full_name']} - {site['name']}", f"{game['short']} {game['about']}", body, f"assets/{game['slug']}/{game['preview']}", game["slug"])


def news_page(site, games, news):
    all_news = news_list(news, games, "../", 2) if news else '<p class="none">No releases yet. News about the games will be here.</p>'
    body = f"""<header>
{menu(site, games, '../', 'news')}
</header>
<main id="content">
<div class="band latest"><h1>News</h1>
{all_news}
</div>
</main>
{footer(site, games, '../')}"""
    first = next(iter(games.values()))
    return page(site, "news/index.html", f"News - {site['name']}", f"Releases and updates of the games by {site['name']}.", body, f"assets/{first['slug']}/{first['preview']}")


def feed(site, games, news):
    e = escape
    entries = "".join(f"""  <entry>
    <id>{site['feed_id']}/news/{entry['id']}</id>
    <title>{e(games[entry['game']]['name'])} {e(entry['version'])}: {e(entry['title'])}</title>
    <updated>{entry['date']}T00:00:00Z</updated>
    <link href="{e(site['address'])}news/#{entry['id']}"/>
    <content type="text">{e(chr(10).join(lines(entry)))}</content>
  </entry>
""" for entry in news)
    return f"""<?xml version="1.0" encoding="utf-8"?>
<!-- Built by tools/build.py from site/*.json. Do not edit. -->
<feed xmlns="http://www.w3.org/2005/Atom">
  <id>{site['feed_id']}/news</id>
  <title>{e(site['name'])} news</title>
  <author><name>{e(site['name'])}</name></author>
  <updated>{news[0]['date'] if news else site['feed_start']}T00:00:00Z</updated>
  <link href="{e(site['address'])}"/>
  <link rel="self" href="{e(site['address'])}feed.xml"/>
{entries}</feed>
"""


def list_picture(game, kind):
    files = list((ROOT / "games" / "pictures").glob(f"{game['slug']}-{kind}-*"))
    if len(files) != 1:
        fail(f"{game['slug']}: games/pictures/ has {len(files)} pictures for the {kind}, run tools/game_pictures.py")
    data = files[0].read_bytes()
    size = image_size(data)
    if not size:
        fail(f"{files[0].name} is not a PNG or JPEG")
    return {"file": f"pictures/{files[0].name}", "width": size[1], "height": size[2], "bytes": len(data), "sha256": hashlib.sha256(data).hexdigest()}


def games_list(games):
    """The list that installed games read. Never change the meaning of a field, see README.md."""
    content = {"version": 1, "games": [{
        "id": game["package"],
        "name": game["name"],
        "short": game["short"],
        "text": game["about"],
        **{kind: list_picture(game, kind) for kind in PICTURES},
        "play": PLAY + game["package"],
        "public": game["public"],
    } for game in games.values()]}
    return json.dumps(content, indent=2, ensure_ascii=False) + "\n"


def main():
    options = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    options.add_argument("--check", action="store_true")
    options.add_argument("--news", type=Path, default=ROOT / "site" / "news.json")
    options.add_argument("--out", type=Path, default=ROOT)
    options = options.parse_args()

    site = read(ROOT / "site" / "site.json")
    games = {game["slug"]: game for game in read(ROOT / "site" / "games.json")}
    check_games(games.values())
    news = check_news(read(options.news), games)
    out = options.out.resolve()
    if options.news.resolve() != ROOT / "site" / "news.json" and out == ROOT:
        fail("other news needs --out, or the preview would replace the site")

    pages = {"index.html": home_page(site, games, news), "news/index.html": news_page(site, games, news), "feed.xml": feed(site, games, news), "games/games.json": games_list(games)}
    for game in games.values():
        pages[f"games/{game['slug']}/index.html"] = game_page(site, games, news, game)
    if POLICIES & pages.keys():
        fail("a page would replace a privacy policy")

    if options.check:
        old = [path for path, text in pages.items() if not (out / path).is_file() or (out / path).read_text(encoding="utf-8") != text]
        if old:
            sys.exit("Out of date, run python tools/build.py: " + ", ".join(old))
        print("All pages are up to date.")
        return
    if out != ROOT:
        shutil.copytree(ROOT / "assets", out / "assets", dirs_exist_ok=True)
        shutil.copytree(ROOT / "games" / "pictures", out / "games" / "pictures", dirs_exist_ok=True)
        for policy in POLICIES:
            (out / policy).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / policy, out / policy)
    for path, text in pages.items():
        (out / path).parent.mkdir(parents=True, exist_ok=True)
        (out / path).write_text(text, encoding="utf-8", newline="\n")
    print(f"Built {len(pages)} files, {len(news)} news.")


main()
