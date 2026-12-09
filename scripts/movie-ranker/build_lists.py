"""Build the Movie Ranker data files from TMDB.

Reads the TMDB key from scripts/movie-ranker/tmdb-creds.json ({"api_key": "..."})
or the TMDB_API_KEY environment variable. Both stay out of git.

    python3 scripts/movie-ranker/build_lists.py            # all lists
    python3 scripts/movie-ranker/build_lists.py pixar mcu  # just some

For each list it looks up every film below, skips anything not yet released,
downloads posters into movie-ranker/posters/<list>/, and writes
movie-ranker/data/<list>.json. It also asks TMDB for recent films from each
studio and prints any that aren't on the list, so new releases get noticed.
"""
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
SITE = os.path.join(ROOT, "movie-ranker")
CACHE = os.path.join(HERE, ".cache")
API = "https://api.themoviedb.org/3"
IMG = "https://image.tmdb.org/t/p/w342"
TODAY = dt.date.today().isoformat()


def load_key():
    k = os.environ.get("TMDB_API_KEY")
    if k:
        return k
    p = os.path.join(HERE, "tmdb-creds.json")
    if os.path.exists(p):
        with open(p) as f:
            return json.load(f)["api_key"]
    raise SystemExit("No TMDB key: set TMDB_API_KEY or create scripts/movie-ranker/tmdb-creds.json")


KEY = load_key()

# (title, year). Year is the original release year, used to disambiguate the search.
# tmdb= pins an exact TMDB id when the search is ambiguous; name= overrides the display title.
LISTS = {
    "disney": {
        "name": "Disney Animation",
        "company": 6125,  # Walt Disney Animation Studios
        "films": [
            ("Snow White and the Seven Dwarfs", 1937), ("Pinocchio", 1940), ("Fantasia", 1940),
            ("Dumbo", 1941), ("Bambi", 1942), ("Saludos Amigos", 1942), ("The Three Caballeros", 1944),
            ("Make Mine Music", 1946), ("Fun and Fancy Free", 1947), ("Melody Time", 1948),
            ("The Adventures of Ichabod and Mr. Toad", 1949), ("Cinderella", 1950),
            ("Alice in Wonderland", 1951), ("Peter Pan", 1953), ("Lady and the Tramp", 1955),
            ("Sleeping Beauty", 1959), ("One Hundred and One Dalmatians", 1961),
            ("The Sword in the Stone", 1963), ("The Jungle Book", 1967), ("The Aristocats", 1970),
            ("Robin Hood", 1973), ("The Many Adventures of Winnie the Pooh", 1977),
            ("The Rescuers", 1977), ("The Fox and the Hound", 1981), ("The Black Cauldron", 1985),
            ("The Great Mouse Detective", 1986), ("Oliver & Company", 1988),
            ("The Little Mermaid", 1989), ("The Rescuers Down Under", 1990),
            ("Beauty and the Beast", 1991), ("Aladdin", 1992), ("The Lion King", 1994),
            ("Pocahontas", 1995), ("The Hunchback of Notre Dame", 1996), ("Hercules", 1997),
            ("Mulan", 1998), ("Tarzan", 1999), ("Fantasia 2000", 1999), ("Dinosaur", 2000),
            ("The Emperor's New Groove", 2000), ("Atlantis: The Lost Empire", 2001),
            ("Lilo & Stitch", 2002), ("Treasure Planet", 2002), ("Brother Bear", 2003),
            ("Home on the Range", 2004), ("Chicken Little", 2005), ("Meet the Robinsons", 2007),
            ("Bolt", 2008), ("The Princess and the Frog", 2009), ("Tangled", 2010),
            ("Winnie the Pooh", 2011), ("Wreck-It Ralph", 2012), ("Frozen", 2013),
            ("Big Hero 6", 2014), ("Zootopia", 2016), ("Moana", 2016),
            ("Ralph Breaks the Internet", 2018), ("Frozen II", 2019),
            ("Raya and the Last Dragon", 2021), ("Encanto", 2021), ("Strange World", 2022),
            ("Wish", 2023), ("Moana 2", 2024), ("Zootopia 2", 2025), ("Hexed", 2026),
        ],
    },
    "pixar": {
        "name": "Pixar",
        "company": 3,  # Pixar
        "films": [
            ("Toy Story", 1995), ("A Bug's Life", 1998), ("Toy Story 2", 1999),
            ("Monsters, Inc.", 2001), ("Finding Nemo", 2003), ("The Incredibles", 2004),
            ("Cars", 2006), ("Ratatouille", 2007), ("WALL·E", 2008), ("Up", 2009),
            ("Toy Story 3", 2010), ("Cars 2", 2011), ("Brave", 2012),
            ("Monsters University", 2013), ("Inside Out", 2015), ("The Good Dinosaur", 2015),
            ("Finding Dory", 2016), ("Cars 3", 2017), ("Coco", 2017), ("Incredibles 2", 2018),
            ("Toy Story 4", 2019), ("Onward", 2020), ("Soul", 2020), ("Luca", 2021),
            ("Turning Red", 2022), ("Lightyear", 2022), ("Elemental", 2023),
            ("Inside Out 2", 2024), ("Elio", 2025), ("Hoppers", 2026), ("Toy Story 5", 2026),
        ],
    },
    "mcu": {
        "name": "Marvel Studios",
        "company": 420,  # Marvel Studios
        "films": [
            ("Iron Man", 2008), ("The Incredible Hulk", 2008), ("Iron Man 2", 2010), ("Thor", 2011),
            ("Captain America: The First Avenger", 2011), ("The Avengers", 2012),
            ("Iron Man 3", 2013), ("Thor: The Dark World", 2013),
            ("Captain America: The Winter Soldier", 2014), ("Guardians of the Galaxy", 2014),
            ("Avengers: Age of Ultron", 2015), ("Ant-Man", 2015),
            ("Captain America: Civil War", 2016), ("Doctor Strange", 2016),
            ("Guardians of the Galaxy Vol. 2", 2017), ("Spider-Man: Homecoming", 2017),
            ("Thor: Ragnarok", 2017), ("Black Panther", 2018), ("Avengers: Infinity War", 2018),
            ("Ant-Man and the Wasp", 2018), ("Captain Marvel", 2019), ("Avengers: Endgame", 2019),
            ("Spider-Man: Far From Home", 2019), ("Black Widow", 2021),
            ("Shang-Chi and the Legend of the Ten Rings", 2021), ("Eternals", 2021),
            ("Spider-Man: No Way Home", 2021),
            ("Doctor Strange in the Multiverse of Madness", 2022),
            ("Thor: Love and Thunder", 2022), ("Black Panther: Wakanda Forever", 2022),
            ("Ant-Man and the Wasp: Quantumania", 2023), ("Guardians of the Galaxy Vol. 3", 2023),
            ("The Marvels", 2023), ("Deadpool & Wolverine", 2024),
            ("Captain America: Brave New World", 2025), ("Thunderbolts*", 2025),
            ("The Fantastic 4: First Steps", 2025), ("Spider-Man: Brand New Day", 2026),
            ("Avengers: Doomsday", 2026),
        ],
    },
}


def get(path, **params):
    params["api_key"] = KEY
    os.makedirs(CACHE, exist_ok=True)
    tag = re.sub(r"[^A-Za-z0-9]+", "_", path + "_" + "_".join(f"{k}{v}" for k, v in sorted(params.items()) if k != "api_key"))
    fn = os.path.join(CACHE, tag[:180] + ".json")
    # discovery and anything about unreleased films should stay fresh
    if os.path.exists(fn) and "discover" not in path and time.time() - os.path.getmtime(fn) < 7 * 86400:
        with open(fn) as f:
            return json.load(f)
    url = f"{API}{path}?{urllib.parse.urlencode(params)}"
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=20) as r:
                data = json.load(r)
            break
        except Exception as e:  # rate limits and blips
            if attempt == 3:
                raise
            time.sleep(1.5 * (attempt + 1))
    with open(fn, "w") as f:
        json.dump(data, f)
    return data


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", s.replace("&", "and"))


def find(title, year):
    best = None
    for yr_param in ("primary_release_year", "year"):
        for y in (year, year + 1, year - 1):
            res = get("/search/movie", query=title, **{yr_param: y}).get("results", [])
            exact = [r for r in res if norm(r.get("title", "")) == norm(title) or norm(r.get("original_title", "")) == norm(title)]
            if exact:
                return max(exact, key=lambda r: r.get("vote_count", 0))
            if res and best is None:
                best = res[0]
    return best


def download(url, dest):
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    with urllib.request.urlopen(url, timeout=30) as r, open(dest, "wb") as f:
        f.write(r.read())


def build(key):
    spec = LISTS[key]
    out, skipped, problems = [], [], []
    for entry in spec["films"]:
        title, year = entry[0], entry[1]
        hit = find(title, year)
        if not hit:
            problems.append(f"not found: {title} ({year})")
            continue
        m = get(f"/movie/{hit['id']}")
        date = m.get("release_date") or ""
        if norm(m["title"]) != norm(title):
            problems.append(f"check match: wanted '{title}' ({year}), got '{m['title']}' ({date}) id={m['id']}")
        if not date or date > TODAY:
            skipped.append(f"{m['title']} ({date or 'no date'})")
            continue
        if not m.get("poster_path"):
            problems.append(f"no poster: {m['title']}")
            continue
        rel = f"posters/{key}/{m['id']}.jpg"
        download(IMG + m["poster_path"], os.path.join(SITE, rel))
        out.append({"id": str(m["id"]), "title": m["title"], "year": int(date[:4]), "date": date, "poster": rel})

    out.sort(key=lambda x: x["date"])
    have = {f["id"] for f in out}
    pinned = {str(find(t, y)["id"]) for t, y in spec["films"] if find(t, y)}

    # anything recent from this studio that isn't on the list?
    maybe = []
    for page in (1, 2):
        d = get("/discover/movie", with_companies=spec["company"], sort_by="primary_release_date.desc",
                **{"primary_release_date.gte": "2023-01-01", "primary_release_date.lte": TODAY,
                   "with_runtime.gte": 70, "page": page})
        for r in d.get("results", []):
            if str(r["id"]) not in have and str(r["id"]) not in pinned:
                maybe.append(f"{r['title']} ({r.get('release_date', '?')}) id={r['id']}")

    with open(os.path.join(SITE, "data", f"{key}.json"), "w") as f:
        json.dump({"key": key, "name": spec["name"], "updated": TODAY, "films": out}, f, indent=1, ensure_ascii=False)

    print(f"\n== {spec['name']}: {len(out)} films (released by {TODAY})")
    for s in skipped:
        print("   not out yet:", s)
    for p in problems:
        print("   !", p)
    for m in maybe:
        print("   ? studio film not on the list:", m)


if __name__ == "__main__":
    os.makedirs(os.path.join(SITE, "data"), exist_ok=True)
    for k in sys.argv[1:] or list(LISTS):
        build(k)
