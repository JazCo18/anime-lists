"""Keeps the family shelf growing by itself, using TMDB's UK age ratings, channels and streaming services.

A show or film must pass ok() to be listed. Anything doubtful is left out.
Needs a free TMDB key in TMDB_KEY. This product uses the TMDB API but is not endorsed or certified by TMDB."""
import concurrent.futures as cf, json, os, re, time, urllib.error, urllib.parse, urllib.request

KEY = os.environ.get("TMDB_KEY", "").strip()
API = "https://api.themoviedb.org/3"
KIDS, FAMILY, ANIM, COMEDY, DOC, REALITY, FANTASY_TV, ADVENTURE = 10762, 10751, 16, 35, 99, 10764, 10765, 12
NEVER = {27, 53, 80, 10752, 10768, 10767, 10763, 10749, 10766}   # horror, thriller, crime, war, talk, news, romance, soap
NEVER_WORDS = re.compile(r"adult animation|adult humor|\bgore\b|nudity|\bsex|erotic|serial killer|suicide|drug|slasher|rape|torture", re.I)
# Children's channels. Shows on these may be listed without an age rating, because the channel only makes children's TV.
CHANNELS = {"CBBC", "CBeebies", "CITV", "Nick Jr.", "Disney Junior", "PBS Kids", "Pop", "Tiny Pop", "Boomerang"}
BLOCK = set()   # TMDB numbers to leave out, e.g. {("tv", 123)}

def call(path, **q):
    """Never puts the key in an error message, because the build log is public."""
    h = {"Accept": "application/json", "User-Agent": "family-shelf"}
    if len(KEY) > 60: h["Authorization"] = f"Bearer {KEY}"
    else: q["api_key"] = KEY
    for i in range(6):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"{API}{path}?{urllib.parse.urlencode(q)}", headers=h), timeout=40) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code == 404: return {}
            if e.code not in (429, 500, 502, 503, 504): raise RuntimeError(f"TMDB {path}: {e.code}") from None
        except (urllib.error.URLError, TimeoutError): pass
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"TMDB {path}: no answer")

def ratings(kind, d):
    if kind == "tv": return {(r["iso_3166_1"], r["rating"]) for r in d.get("content_ratings", {}).get("results", []) if r.get("rating")}
    return {(r["iso_3166_1"], x["certification"]) for r in d.get("release_dates", {}).get("results", []) for x in r["release_dates"] if x.get("certification")}

def ok(kind, d):
    genres = {g["id"] for g in d.get("genres", [])}
    words = d.get("keywords", {}); words = words.get("results") or words.get("keywords") or []
    if d.get("adult") or (kind, d["id"]) in BLOCK or genres & NEVER: return False
    if not genres & ({KIDS, FAMILY} if kind == "tv" else {FAMILY}): return False
    if any(NEVER_WORDS.search(w["name"]) for w in words): return False
    found = ratings(kind, d); gb = {r for c, r in found if c == "GB"}; us = {r for c, r in found if c == "US"}
    for country, r in found:
        age = re.search(r"\d+", r.replace("Y7", ""))
        if age and int(age[0]) >= (12 if country == "GB" else 13): return False
    if us & {"R", "NC-17", "TV-MA", "M", "X"}: return False
    if gb: return gb <= {"U", "Uc", "PG", "ALL"}
    if kind == "movie": return False                        # films need a UK rating
    if us: return us <= {"TV-Y", "TV-Y7", "TV-Y7-FV", "TV-G"}
    return bool(CHANNELS & {n["name"] for n in d.get("networks", [])})

class Shelf:
    def __init__(self, today):
        self.today, self.seen, self.dropped = today, {}, 0
        self.providers = {k: {p["provider_name"].lower(): p["provider_id"] for p in call(f"/watch/providers/{k}", watch_region="GB")["results"]} for k in ("tv", "movie")}
        self.networks = {}

    def learn_networks(self, imdb_ids):
        """Reads channel numbers off well-known shows instead of relying on remembered ones."""
        def one(i):
            hit = call(f"/find/{i}", external_source="imdb_id").get("tv_results") or []
            return call(f"/tv/{hit[0]['id']}").get("networks", []) if hit else []
        with cf.ThreadPoolExecutor(8) as ex:
            for nets in ex.map(one, imdb_ids):
                for n in nets: self.networks.setdefault(n["name"].lower(), n["id"])

    def keyword(self, name):
        return next((str(k["id"]) for k in call("/search/keyword", query=name)["results"] if k["name"].lower() == name), None)

    def detail(self, kind, i):
        if (kind, i) not in self.seen:
            extra = "external_ids,keywords," + ("content_ratings" if kind == "tv" else "release_dates")
            d = call(f"/{kind}/{i}", append_to_response=extra, language="en-GB")
            imdb = (d.get("external_ids") or {}).get("imdb_id")
            good = bool(d and imdb and d.get("poster_path") and ok(kind, d))
            self.dropped += not good
            date = d.get("first_air_date") or d.get("release_date") or ""
            self.seen[kind, i] = good and {"id": imdb, "type": "series" if kind == "tv" else "movie", "name": d.get("name") or d.get("title"),
                "posterShape": "poster", "poster": f"https://image.tmdb.org/t/p/w500{d['poster_path']}", "description": d.get("overview") or "",
                "releaseInfo": date[:4], **({"background": f"https://image.tmdb.org/t/p/w1280{d['backdrop_path']}"} if d.get("backdrop_path") else {})}
        return self.seen[kind, i]

    def discover(self, kind, pages=4, channel=None, service=None, **q):
        if channel:
            ids = [str(self.networks[c.lower()]) for c in channel if c.lower() in self.networks]
            if not ids: print(f"family: no channel number for {channel}"); return []
            q["with_networks"] = "|".join(ids)
        if service:
            ids = [str(self.providers[kind][s.lower()]) for s in service if s.lower() in self.providers[kind]]
            if not ids: print(f"family: service not listed {service} {kind}"); return []
            q.update(with_watch_providers="|".join(ids), watch_region="GB")
        q.setdefault("with_genres", f"{KIDS}|{FAMILY}" if kind == "tv" else f"{FAMILY}")
        if kind == "movie": q.update({"certification_country": "GB", "certification.lte": "PG", "region": "GB"})
        q.setdefault("sort_by", "popularity.desc"); ids = []
        for p in range(1, pages + 1):
            r = call(f"/discover/{kind}", include_adult="false", language="en-GB", page=p, **q)
            ids += [m["id"] for m in r.get("results", [])]
            if p >= r.get("total_pages", 0): break
        with cf.ThreadPoolExecutor(8) as ex: return [m for m in ex.map(lambda i: self.detail(kind, i), dict.fromkeys(ids)) if m]

    def extra(self, slug):
        """More for each hand-picked folder."""
        kw, enough = self.keyword, {"vote_count.gte": 20}
        f = lambda *g: ",".join(map(str, (FAMILY,) + g))
        if slug == "cbbc": return self.discover("tv", 6, channel=["CBBC"])
        if slug == "saturday": return self.discover("tv", channel=["Nickelodeon", "Disney Channel", "Cartoon Network", "CITV", "ABC", "Fox Kids", "Kids' WB"], **{"first_air_date.lte": "2009-12-31", "vote_count.gte": 10})
        if slug == "cartoons": return self.discover("tv", 5, with_genres=f"{ANIM},{KIDS}", with_original_language="en", **{"vote_count.gte": 10})
        if slug == "magic": return self.discover("tv", with_genres=f"{KIDS},{FANTASY_TV}", **{"vote_count.gte": 5})
        if slug == "animals": return self.discover("tv", with_keywords="|".join(filter(None, map(kw, ("animals", "animal", "wildlife", "zoo", "pets")))) or "0")
        if slug == "learn": return self.discover("tv", with_genres=f"{KIDS},{DOC}") + self.discover("tv", 2, with_genres=f"{KIDS},{REALITY}")
        if slug == "disney": return self.discover("movie", 5, service=["Disney Plus"], with_genres=f(ANIM), **enough)
        if slug == "funny": return self.discover("movie", with_genres=f(COMEDY), **enough)
        if slug == "adventure": return self.discover("movie", with_genres=f(ADVENTURE), **enough)
        if slug == "christmas": return self.discover("movie", with_keywords=kw("christmas") or "0", **enough)
        return []

    def channels(self):
        """(key, title, [(tab, type, shows)]) for the automatic collection."""
        from datetime import timedelta
        since, now = (self.today - timedelta(days=365)).isoformat(), self.today.isoformat()
        both = lambda *s: [("Shows", "series", self.discover("tv", 5, service=s)), ("Films", "movie", self.discover("movie", 5, service=s))]
        rows = [("new", "Brand New", [("Shows", "series", self.discover("tv", **{"first_air_date.gte": since, "first_air_date.lte": now})),
                                      ("Films", "movie", self.discover("movie", **{"primary_release_date.gte": since, "primary_release_date.lte": now}))]),
                ("netflix", "Netflix", both("Netflix")), ("disneyplus", "Disney+", both("Disney Plus")), ("iplayer", "BBC iPlayer", both("BBC iPlayer")),
                ("prime", "Prime Video", both("Amazon Prime Video")), ("itvx", "ITVX", both("ITVX"))]
        for key, title, nets in (("cbeebies", "CBeebies", ["CBeebies"]), ("cn", "Cartoon Network", ["Cartoon Network"]), ("disneych", "Disney Channel", ["Disney Channel"]),
                                 ("nick", "Nickelodeon", ["Nickelodeon"])):
            rows.append((key, title, [("Shows", "series", self.discover("tv", 5, channel=nets))]))
        return [(k, t, tabs) for k, t, tabs in ((k, t, [x for x in tabs if x[2]]) for k, t, tabs in rows) if tabs]
