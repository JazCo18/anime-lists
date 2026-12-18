#!/usr/bin/env python3
"""Builds matching "Dubbed" and "Subbed Only" anime lists for Nuvio / Stremio.

Data: AniList (shows), MAL-Dubs (English dubs), Fribb/anime-lists (show IDs).
Output: a folder of plain JSON files that GitHub Pages can host. No dependencies.
"""
import datetime as dt, difflib, html, json, os, re, shutil, sys, time, urllib.error, urllib.parse, urllib.request

import covers, family, kids

OUT = "site"
ADDON_ID = "community.anime.dubsplit"
PAGE, MAX_ITEMS = 100, 300
ANILIST = "https://graphql.anilist.co"
DUBS = "https://raw.githubusercontent.com/MAL-Dubs/MAL-Dubs/main/data/dubInfo.json"
IDMAP = "https://raw.githubusercontent.com/Fribb/anime-lists/master/anime-list-mini.json"
UA = {"User-Agent": "anime-lists (personal Nuvio add-on)", "Accept": "application/json"}

repo = os.environ.get("GITHUB_REPOSITORY", "owner/anime-lists")
owner, name = repo.split("/")
BASE = os.environ.get("BASE_URL") or f"https://{owner.lower()}.github.io/{name}"
TODAY = dt.date.fromisoformat(os.environ["TODAY"]) if os.environ.get("TODAY") else dt.date.today()

SEASONS = ["WINTER", "SPRING", "SUMMER", "FALL"]
def season_at(offset):
    n = TODAY.year * 4 + (TODAY.month - 1) // 3 + offset
    return SEASONS[n % 4], n // 4

# ---------------------------------------------------------------- download
def get_json(url, body=None, tries=6):
    for i in range(tries):
        try:
            data = json.dumps(body).encode() if body else None
            h = dict(UA, **({"Content-Type": "application/json"} if body else {}))
            with urllib.request.urlopen(urllib.request.Request(url, data, h), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code not in (429, 500, 502, 503, 504) or i == tries - 1:
                raise RuntimeError(f"{url} -> {e.code}: {e.read()[:300]!r}")
            wait = int(e.headers.get("Retry-After") or 0) or 15 * (i + 1)
        except (urllib.error.URLError, TimeoutError):
            if i == tries - 1: raise
            wait = 10 * (i + 1)
        print(f"  waiting {wait}s", flush=True); time.sleep(wait + 1)

FIELDS = """id idMal title{romaji english} format status season seasonYear episodes popularity trending
averageScore genres tags{name rank} description(asHtml:false) bannerImage coverImage{extraLarge}
startDate{year month day}"""

def anilist(args, pages, extra=""):
    q = ("query($p:Int){Page(page:$p,perPage:50){pageInfo{hasNextPage} media(type:ANIME,isAdult:false,"
         f"countryOfOrigin:JP,{args}){{{FIELDS} {extra}}}}}}}")
    for p in range(1, pages + 1):
        r = get_json(ANILIST, {"query": q, "variables": {"p": p}})
        if r.get("errors"): raise RuntimeError(r["errors"])
        page = r["data"]["Page"]
        yield from page["media"]
        time.sleep(2.2)                       # AniList allows about 30 requests a minute
        if not page["pageInfo"]["hasNextPage"]: break

def download():
    pool, fmt = {}, "format_in:[TV,TV_SHORT,ONA,MOVIE]"
    spans = [(1960, 1979), (1980, 1989), (1990, 1994), (1995, 1999), (2000, 2002), (2003, 2005)]
    spans += [(y, y) for y in range(2006, TODAY.year + 1)]
    for a, b in spans:
        before = len(pool)
        args = (f"{fmt},startDate_greater:{a}0000,startDate_lesser:{b + 1}0000,"
                "popularity_greater:1500,sort:POPULARITY_DESC")
        for m in anilist(args, 8): pool[m["id"]] = m
        print(f"{a}-{b}: {len(pool) - before} shows", flush=True)
    rel = "relations{edges{relationType node{id}}}"
    for m in anilist(f"{fmt},status_in:[RELEASING,NOT_YET_RELEASED],sort:POPULARITY_DESC", 24, rel):
        pool[m["id"]] = m
    return list(pool.values()), get_json(DUBS), get_json(IDMAP)

# ---------------------------------------------------------------- shaping
def first(v): return (v[0] if v else None) if isinstance(v, list) else v

def show_id(m, ids):
    """IMDb/TMDB IDs first: they open the full series page and get the poster labels."""
    x, movie = ids.get(m["idMal"]) or {}, m["format"] == "MOVIE"
    if str(first(x.get("imdb_id")) or "").startswith("tt"): return first(x["imdb_id"])
    tmdb = x.get("themoviedb_id")
    if isinstance(tmdb, dict): tmdb = tmdb.get("movie" if movie else "tv")
    if first(tmdb): return f"tmdb:{first(tmdb)}"
    if not movie and first(x.get("tvdb_id")): return f"tvdb:{first(x['tvdb_id'])}"
    return f"mal:{m['idMal']}" if m["idMal"] else f"anilist:{m['id']}"

SEQUEL = re.compile(r"\b(season\s*[2-9]|[2-9](nd|rd|th)\s+season|part\s*[2-9]|final season|cour\s*2|II|III|IV)\b", re.I)
def is_sequel(m):
    edges = (m.get("relations") or {}).get("edges") or []
    return any(e["relationType"] == "PREQUEL" for e in edges) or bool(
        SEQUEL.search(f"{m['title'].get('english') or ''} {m['title'].get('romaji') or ''}"))

def date_text(d):
    if not d or not d.get("year"): return None
    if d.get("month") and d.get("day"): return dt.date(d["year"], d["month"], d["day"]).strftime("%-d %B %Y")
    return dt.date(d["year"], d["month"], 1).strftime("%B %Y") if d.get("month") else str(d["year"])

def card(m):
    text = html.unescape(re.sub(r"<[^>]+>", "", m.get("description") or ""))
    text = re.sub(r"\n{2,}", "\n\n", text).strip()
    when, eps = date_text(m["startDate"]), m.get("episodes")
    facts = [f"Starts {when}" if m["status"] == "NOT_YET_RELEASED" and when else None,
             f"{eps} episodes" if eps and eps > 1 else None]
    facts = " · ".join(f for f in facts if f)
    c = {"id": m["_id"], "type": m["_type"], "name": m["title"].get("english") or m["title"]["romaji"],
         "poster": m["coverImage"]["extraLarge"], "posterShape": "poster", "genres": m["genres"],
         "description": "\n\n".join(t for t in (facts, text) if t)}
    if m.get("bannerImage"): c["background"] = m["bannerImage"]
    if (m["startDate"] or {}).get("year"): c["releaseInfo"] = str(m["startDate"]["year"])
    return c

# ---------------------------------------------------------------- the lists
TAGGED = ["Cyberpunk", "Detective", "Historical", "Isekai", "Iyashikei", "Military", "Post-Apocalyptic", "School", "Space"]
GENRES = sorted(["Action", "Adventure", "Comedy", "Drama", "Fantasy", "Horror", "Mahou Shoujo", "Mecha", "Music", "Mystery",
                 "Psychological", "Romance", "Sci-Fi", "Slice of Life", "Sports", "Supernatural", "Thriller"] + TAGGED)
LABEL = {"Mahou Shoujo": "Magical Girl", "Iyashikei": "Healing & Cosy"}
def has_genre(m, g):
    if g not in TAGGED: return g in m["genres"]
    return any(t["name"] == g and (t["rank"] or 0) >= 60 for t in m["tags"])

pop = lambda m: -(m["popularity"] or 0)
trend = lambda m: -(m["trending"] or 0)
score = lambda m: -(m["averageScore"] or 0)
def soonest(m):
    d = m["startDate"] or {}
    return (d.get("year") or 9999, d.get("month") or 13, d.get("day") or 32, pop(m))

def plan():
    """(folder, [(tab, slug, type, filter, sort, whole_series)])
    whole_series=True: one card per show, dubbed if any season is.
    whole_series=False: judged season by season, so an undubbed new season stays in Subbed Only."""
    S, M = "series", "movie"
    now, nxt, last = season_at(0), season_at(1), season_at(-1)
    inseason = lambda s: lambda m: (m["season"], m["seasonYear"]) == s
    soon, live = (lambda m: m["status"] == "NOT_YET_RELEASED"), (lambda m: m["status"] == "RELEASING")
    era = lambda a, b: lambda m: a <= ((m["startDate"] or {}).get("year") or 0) <= b
    known = lambda n: lambda m: (m["popularity"] or 0) >= n
    both = lambda f, g: lambda m: f(m) and g(m)
    return [
        ("Seasons", "seasons", [
            ("This Season", "season-now", S, inseason(now), pop, False),
            ("Next Season", "season-next", S, inseason(nxt), pop, False),
            ("Last Season", "season-last", S, inseason(last), pop, False),
            ("Airing Now", "airing", S, live, pop, False),
            ("Announced", "announced", S, lambda m: soon(m) and not inseason(nxt)(m), pop, False)]),
        ("New Seasons", "returning", [
            ("Coming Soon", "sequel-soon", S, both(soon, is_sequel), soonest, False),
            ("Out Now", "sequel-now", S, both(live, is_sequel), pop, False)]),
        ("Trending", "trending", [
            ("Trending Now", "trending", S, lambda m: (m["trending"] or 0) > 0 and not soon(m), trend, True),
            ("Most Hyped", "hyped", S, soon, pop, False),
            ("Popular This Year", "year", S, lambda m: m["seasonYear"] == TODAY.year and not soon(m), pop, False),
            ("Top Rated", "top", S, known(10000), score, True),
            ("All-Time Popular", "popular", S, known(10000), pop, True)]),
        ("Genres", "genres", [(LABEL.get(g, g), "genre-" + re.sub(r"\W+", "-", g.lower()), S,
                               (lambda g: lambda m: has_genre(m, g) and not soon(m))(g), pop, True) for g in GENRES]),
        ("Decades", "decades", [(t, "era-" + t.lower().replace(" ", "-"), S, era(a, b), pop, True) for t, a, b in
            [("2020s", 2020, 2029), ("2010s", 2010, 2019), ("2000s", 2000, 2009), ("1990s", 1990, 1999), ("Classics", 1900, 1989)]]),
        ("Movies", "movies", [
            ("Popular", "movie-popular", M, lambda m: not soon(m), pop, False),
            ("Top Rated", "movie-top", M, known(5000), score, False),
            ("Recent", "movie-recent", M, lambda m: not soon(m) and m["startDate"]["year"] and m["startDate"]["year"] >= TODAY.year - 1,
             lambda m: tuple(-(m["startDate"][k] or 0) for k in ("year", "month", "day")), False),
            ("Upcoming", "movie-soon", M, soon, soonest, False)]),
    ]

SETS = [("dub", "Anime - Dubbed"), ("sub", "Anime - Subbed Only")]

def write(path, data):
    path = os.path.join(OUT, path); os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f: json.dump(data, f, ensure_ascii=False, separators=(",", ":"))

def build(shows, dubinfo, idlist):
    dubbed = set(dubinfo["dubbed"]) | set(dubinfo.get("incomplete", []))
    ids = {}
    for x in idlist:
        for mal in x["mal_id"] if isinstance(x.get("mal_id"), list) else [x.get("mal_id")]:
            if mal: ids[mal] = x
    if len(shows) < 1500 or len(dubbed) < 3000 or len(ids) < 10000:
        sys.exit(f"Data looks incomplete ({len(shows)} shows, {len(dubbed)} dubs, {len(ids)} IDs). Keeping the old lists.")
    series_dub = set()
    by_id = {m["id"]: m for m in shows}
    for m in shows:
        m["_type"] = "movie" if m["format"] == "MOVIE" else "series"
        m["_id"], m["_dub"] = show_id(m, ids), m["idMal"] in dubbed
    for m in shows:                           # new seasons without a full ID borrow the main show's
        if m["_type"] == "series" and m["_id"].startswith(("mal:", "anilist:")):
            for e in (m.get("relations") or {}).get("edges") or []:
                p = by_id.get(e["node"]["id"])
                if e["relationType"] == "PREQUEL" and p and p["_type"] == "series" and not p["_id"].startswith(("mal:", "anilist:")):
                    m["_id"] = p["_id"]; break
    for m in shows:
        if m["_dub"]: series_dub.add((m["_type"], m["_id"]))

    shutil.rmtree(OUT, ignore_errors=True)
    catalogs, collections, report, art = [], [], [], []
    for key, title in SETS:
        folders = []
        for folder, fslug, tabs in plan():
            sources, showcase = [], []
            for tab, slug, typ, keep, order, whole in tabs:
                cid, seen, items = f"{key}-{slug}", set(), []
                for m in sorted((m for m in shows if m["_type"] == typ and keep(m)), key=order):
                    is_dub = (typ, m["_id"]) in series_dub if whole else m["_dub"]
                    if is_dub != (key == "dub") or m["_id"] in seen: continue
                    seen.add(m["_id"]); items.append(card(m))
                    if len(items) == MAX_ITEMS: break
                # The required "All" option keeps these lists off the home screen; only the folders show.
                catalogs.append({"id": cid, "type": typ, "name": f"{'Dubbed' if key == 'dub' else 'Subbed'}: {tab}",
                                 "pageSize": PAGE, "showInHome": False,
                                 "extra": [{"name": "genre", "isRequired": True, "options": ["All"], "default": "All"}, {"name": "skip"}]})
                for skip in range(0, len(items) + PAGE, PAGE):
                    page, root = {"metas": items[skip:skip + PAGE]}, f"catalog/{typ}/{cid}"
                    names = ["genre=All&skip={0}", "skip={0}&genre=All", "skip={0}"]
                    for n in names: write(f"{root}/{n.format(skip)}.json", page)
                    if skip == 0: write(f"{root}.json", page); write(f"{root}/genre=All.json", page)
                sources.append({"addonId": ADDON_ID, "type": typ, "catalogId": cid, "genre": "All"})
                report.append((title, folder, tab, len(items))); showcase += items[:25]
            folders.append({"id": f"{key}-{fslug}", "title": folder, "tileShape": "LANDSCAPE", "hideTitle": True,
                            "coverImageUrl": f"{BASE}/covers/{key}-{fslug}.jpg", "catalogSources": sources})
            art.append((f"{key}-{fslug}", folder, key, showcase))
        collections.append({"id": f"anime-{key}", "title": title, "pinToTop": False, "viewMode": "TABBED_GRID",
                            "showAllTab": False, "focusGlowEnabled": True, "folders": folders})
    write("manifest.json", {"id": ADDON_ID, "version": TODAY.strftime("1.%Y.%-m%d"), "name": "Anime: Dubbed & Subbed",
        "description": "Matching dubbed and subbed-only anime lists, refreshed daily. Data: AniList, MAL-Dubs, Fribb/anime-lists.",
        "resources": ["catalog"], "types": ["series", "movie"], "idPrefixes": ["tt", "tmdb:", "tvdb:", "mal:", "anilist:"],
        "catalogs": catalogs, "behaviorHints": {"configurable": False}})
    write("collections.json", collections)
    covers.make(art, f"{OUT}/covers", TODAY)
    open(f"{OUT}/.nojekyll", "w").close()
    rows = "".join(f"<tr><td>{a}<td>{b}<td>{c}<td>{n}" for a, b, c, n in report)
    with open(f"{OUT}/index.html", "w", encoding="utf-8") as f:
        f.write(f"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>Anime lists</title>
<style>body{{font:16px/1.5 system-ui;margin:2rem auto;max-width:44rem;padding:0 1rem}}td,th{{padding:.2rem .8rem .2rem 0;text-align:left}}</style>
<h1>Anime lists</h1><p>Last refreshed {TODAY:%-d %B %Y}.</p><p>Add-on link: <code>{BASE}/manifest.json</code><br>
Collections file: <a href=collections.json>collections.json</a></p><table><tr><th>Collection<th>Folder<th>Tab<th>Shows{rows}</table>
<p>Data from AniList, MAL-Dubs (AGPL-3.0) and Fribb/anime-lists.</p>""")
    return report

# ---------------------------------------------------------------- family shelf
KIDS_ID, KIDS_CACHE = "community.family.shelf", "kids-ids.json"
plain = lambda t: re.sub(r"[^a-z0-9]+", "", t.lower().replace("&", "and").replace("é", "e").replace("pokemon:", "pokemon"))

def find(title, year, typ, cache):
    """Match a title and year to its IMDb ID. Unsure matches are left out, never guessed."""
    key = f"{typ}|{title}|{year}"
    if key not in cache:
        url = f"https://v3-cinemeta.strem.io/catalog/{typ}/top/search={urllib.parse.quote(title, safe='')}.json"
        best = None
        for m in get_json(url, tries=3).get("metas") or []:
            y = re.match(r"\d{4}", str(m.get("releaseInfo") or m.get("year") or ""))
            gap = abs(int(y[0]) - year) if y else 9
            like = difflib.SequenceMatcher(None, plain(title), plain(m["name"])).ratio()
            if gap <= 1 and like >= .85 and (best is None or (like, -gap) > best[0]): best = ((like, -gap), m)
        if not best: print(f"kids: NOT FOUND {title} ({year})"); return None
        m = best[1]; cache[key] = {"id": m["id"], "name": m["name"], "info": m.get("releaseInfo")}
        print(f"kids: {title} ({year}) -> {m['name']} {m.get('releaseInfo')} {m['id']}", flush=True); time.sleep(.4)
    return cache[key]

def build_kids():
    cache = json.load(open(KIDS_CACHE)) if os.path.exists(KIDS_CACHE) else {}
    catalogs, collections, art = [], [], []
    auto = family.Shelf(TODAY) if family.KEY else None
    print("kids: automatic lists " + ("on" if auto else "off (no TMDB_KEY)"))

    def add(c, title, tabs):
        sources = []
        for tab, cid, typ, metas in tabs:
            catalogs.append({"id": cid, "type": typ, "name": tab, "pageSize": PAGE, "showInHome": False,
                             "extra": [{"name": "genre", "isRequired": True, "options": ["All"], "default": "All"}, {"name": "skip"}]})
            for skip in range(0, max(len(metas), 1) + PAGE, PAGE):      # ends on an empty page
                page = {"metas": metas[skip:skip + PAGE]}
                names = [f"{cid}/genre=All&skip={skip}.json", f"{cid}/skip={skip}&genre=All.json"] + ([f"{cid}.json", f"{cid}/genre=All.json"] if not skip else [])
                for n in names: write(f"kids/catalog/{typ}/{n}", page)
            sources.append({"addonId": KIDS_ID, "type": typ, "catalogId": cid, "genre": "All"})
            print(f"kids: {title} / {tab} {len(metas)}")
        art.append((c, title, "kids", [m for t in tabs for m in t[3]]))
        return {"id": c, "title": title, "tileShape": "LANDSCAPE", "hideTitle": True, "coverImageUrl": f"{BASE}/covers/{c}.jpg", "catalogSources": sources}

    def shelf(cid, title, folders):
        collections.append({"id": cid, "title": title, "pinToTop": True, "viewMode": "TABBED_GRID", "showAllTab": False,
                            "focusGlowEnabled": True, "folders": folders})

    picked = {}
    for typ, block in (("series", kids.TV), ("movie", kids.FILM)):
        for slug, (name, text) in block.items():
            metas = picked[slug] = []
            for t, y in kids.entries(text):
                try: hit = find(t, y, typ, cache)
                except Exception as e: print(f"kids: skipped {t}: {e}"); continue
                if hit and hit["id"] not in [m["id"] for m in metas]:
                    metas.append({"id": hit["id"], "type": typ, "name": hit["name"], "posterShape": "poster",
                                  "poster": f"https://images.metahub.space/poster/medium/{hit['id']}/img", "releaseInfo": hit["info"]})
    if auto:
        auto.learn_networks(sorted({m["id"] for s in kids.TV for m in picked[s]}))
        for slug, metas in picked.items():
            have = {m["id"] for m in metas}
            metas += [m for m in auto.extra(slug) if m["id"] not in have]
    for typ, cid, title, block in (("series", "family-tv", "TV Shows", kids.TV), ("movie", "family-films", "Films", kids.FILM)):
        shelf(cid, title, [add(f"kids-{s}", n, [(n, f"kids-{s}", typ, picked[s])]) for s, (n, _) in block.items()])
    if auto:
        shelf("family-channels", "Channels & Streaming", [add(f"kids-{k}", t, [(tab, f"kids-{k}-{typ}", typ, metas) for tab, typ, metas in tabs])
                                                          for k, t, tabs in auto.channels()])
        print(f"kids: {len(auto.seen)} checked, {auto.dropped} left out")
    write("kids/manifest.json", {"id": KIDS_ID, "version": TODAY.strftime("1.%Y.%-m%d"), "name": "Family Shelf",
        "description": "Family shows and films, refreshed daily. This product uses the TMDB API but is not endorsed or certified by TMDB.",
        "resources": ["catalog"], "types": ["series", "movie"], "idPrefixes": ["tt"], "catalogs": catalogs, "behaviorHints": {"configurable": False}})
    write("kids/collections.json", collections)
    covers.make(art, f"{OUT}/covers", TODAY)
    json.dump(cache, open(KIDS_CACHE, "w"), indent=1, ensure_ascii=False, sort_keys=True)

if __name__ == "__main__":
    for row in build(*download()): print("%-20s %-12s %-18s %4d" % row)
    build_kids()
