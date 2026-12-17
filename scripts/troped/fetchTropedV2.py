"""
fetchTropedV2.py
Reproducible v2 TMDB + Wikipedia fetcher for Troped.
Caches raw outputs under scripts/troped/.cache/ so buildTropedData.py can rebuild offline.

Usage:
  python3 scripts/troped/fetchTropedV2.py
"""

import json
import os
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests

sys.path.insert(0, os.path.dirname(__file__))
from buildTropedData import DROP_IDS, DROP_TITLES_EXACT

API_KEY = "f5cc68dfbe5836293db6212bb383ffff"
TMDB_BASE = "https://api.themoviedb.org/3"

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CACHE_DIR = os.path.join(REPO_ROOT, "scripts", "troped", ".cache")
DISCOVER_CACHE = os.path.join(CACHE_DIR, "discover_raw_v2.json")
TMDB_OUT = os.path.join(CACHE_DIR, "troped_full_tmdb_v2.json")
WIKI_OUT = os.path.join(CACHE_DIR, "troped_wiki_summaries_v2.json")
FLOOR_200_REPORT = os.path.join(CACHE_DIR, "recent_200_399_candidates.json")

# Staples allowlist that bypasses vote floors & genre/overview gates
STAPLE_ALLOWLIST_IDS = {
    1760,  # As Told by Ginger
    1948,  # Degrassi: The Next Generation (TMDB name: Degrassi)
    2153,  # Arthur
    4575,  # Lizzie McGuire
    3200,  # Even Stevens
    3022,  # Rugrats
    384,   # Doug
}

COMPETITION_KEYWORDS = [
    "competition", "contestant", "game show", "challenge", "eliminated",
    "reality", "race", "cooking", "chef", "baking", "teams",
    "culinary", "kitchen", "battle", "audition", "singers", "judges",
]

STRICT_BANS_ALWAYS = {99, 10763, 10767}  # Documentary, News, Talk
BAD_KEYWORDS_ALL = ["documentary", "docuseries", "reality series", "competition series", "unscripted"]
BAD_KEYWORDS_SCRIPTED_CD = ["docuseries", "reality series", "competition series"]

SESSION = requests.Session()
SESSION.headers.update({"User-Agent": "TropedCatalogBuilder/2.0 (https://canterburyegg.github.io)"})


def get_json(url, params=None, retries=5):
    for attempt in range(retries):
        try:
            r = SESSION.get(url, params=params, timeout=20)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                wait = float(r.headers.get("Retry-After", 1.5)) + 0.5
                time.sleep(wait)
                continue
            if r.status_code >= 500:
                time.sleep(1.0 + attempt)
                continue
            return None
        except requests.RequestException:
            time.sleep(1.0 + attempt)
    return None


def fetch_discover_query(label, base_params, max_pages=500):
    first = get_json(f"{TMDB_BASE}/discover/tv", {**base_params, "api_key": API_KEY, "language": "en-US", "page": 1})
    if not first:
        print(f"  [{label}] failed page 1")
        return []
    total_pages = min(first.get("total_pages", 1), max_pages)
    total_results = first.get("total_results", 0)
    print(f"  [{label}] total_results={total_results}, fetching {total_pages} pages...")
    results = list(first.get("results", []))

    if total_pages > 1:
        def fetch_page(p):
            d = get_json(f"{TMDB_BASE}/discover/tv", {**base_params, "api_key": API_KEY, "language": "en-US", "page": p})
            return d.get("results", []) if d else []

        with ThreadPoolExecutor(max_workers=16) as ex:
            futs = [ex.submit(fetch_page, p) for p in range(2, total_pages + 1)]
            for fut in as_completed(futs):
                results.extend(fut.result())

    return results


def discover_all():
    if os.path.exists(DISCOVER_CACHE):
        print(f"Loading cached discover pool from {DISCOVER_CACHE}...")
        with open(DISCOVER_CACHE) as f:
            return json.load(f)

    queries = [
        ("en_2016plus_v200", {
            "sort_by": "vote_count.desc",
            "with_original_language": "en",
            "first_air_date.gte": "2016-01-01",
            "vote_count.gte": 200,
        }),
        ("en_2000_2015_v80", {
            "sort_by": "vote_count.desc",
            "with_original_language": "en",
            "first_air_date.gte": "2000-01-01",
            "first_air_date.lte": "2015-12-31",
            "vote_count.gte": 80,
        }),
        ("en_pre2000_v30", {
            "sort_by": "vote_count.desc",
            "with_original_language": "en",
            "first_air_date.lte": "1999-12-31",
            "vote_count.gte": 30,
        }),
        ("en_reality_v50", {
            "sort_by": "vote_count.desc",
            "with_original_language": "en",
            "with_genres": "10764",
            "vote_count.gte": 50,
        }),
        ("ja_v600", {
            "sort_by": "vote_count.desc",
            "with_original_language": "ja",
            "vote_count.gte": 600,
        }),
        ("global_v2500", {
            "sort_by": "vote_count.desc",
            "vote_count.gte": 2500,
        }),
    ]

    by_id = {}
    for label, params in queries:
        rows = fetch_discover_query(label, params)
        for s in rows:
            sid = s.get("id")
            if sid and sid not in by_id:
                by_id[sid] = s

    # Ensure staples allowlist IDs are present even if below discover thresholds
    for sid in sorted(STAPLE_ALLOWLIST_IDS):
        if sid not in by_id:
            d = get_json(f"{TMDB_BASE}/tv/{sid}", {"api_key": API_KEY, "language": "en-US"})
            if d:
                d["genre_ids"] = [g["id"] for g in d.get("genres", [])]
                by_id[sid] = d

    all_rows = sorted(by_id.values(), key=lambda x: (-x.get("vote_count", 0), x.get("id", 0)))
    os.makedirs(CACHE_DIR, exist_ok=True)
    with open(DISCOVER_CACHE, "w") as f:
        json.dump(all_rows, f)
    print(f"Saved {len(all_rows)} unique raw discover shows to {DISCOVER_CACHE}")
    return all_rows


def passes_v2_filters(show, recent_floor=400):
    sid = show["id"]
    title = show.get("name") or ""
    if sid in DROP_IDS or title in DROP_TITLES_EXACT or "porn" in title.lower():
        return False, "drop_list"
    if sid in STAPLE_ALLOWLIST_IDS:
        return True, "allowlist"

    overview = show.get("overview") or ""
    overview_lower = overview.lower()
    original_lang = show.get("original_language") or "en"
    genre_ids = set(show.get("genre_ids", []))
    vote_count = show.get("vote_count", 0)
    first_air_date = (show.get("first_air_date") or "")[:4]

    # Gate 1: Anime / Japanese (VIP entrance at >= 600 votes)
    if original_lang == "ja":
        if vote_count >= 600:
            return True, "ja_vip"
        return False, "ja_votes"

    # Gate 2: Non-English, non-Japanese global megahits (>= 2500 votes)
    if original_lang != "en":
        if vote_count < 2500:
            return False, "foreign_votes"
        if not genre_ids.isdisjoint(STRICT_BANS_ALWAYS | {10764}):
            return False, "foreign_ban"
        if 10766 in genre_ids and 18 not in genre_ids:
            return False, "foreign_soap"
        if not overview or len(overview) < 10:
            return False, "overview"
        return True, "global_megahit"

    # Gate 3: English shows
    is_reality = 10764 in genre_ids
    is_competition = is_reality and any(k in overview_lower for k in COMPETITION_KEYWORDS)

    if not is_competition:
        is_sketch_comedy = (35 in genre_ids and "sketch comedy" in overview_lower)
        bans = STRICT_BANS_ALWAYS - ({10763} if is_sketch_comedy else set())
        if not genre_ids.isdisjoint(bans):
            return False, "strict_ban"
        # Allow Soap (10766) when paired with Drama (18) and >= 100 votes
        if 10766 in genre_ids:
            if not (18 in genre_ids and vote_count >= 100):
                return False, "soap_ban"

    if is_reality and not is_competition:
        return False, "non_comp_reality"

    # Animated titles with ':' allowed at >= 400 votes (or Star Wars / Star Trek)
    if 16 in genre_ids and ":" in title:
        is_safe_franchise = "Star Wars" in title or "Star Trek" in title
        if not is_safe_franchise and vote_count < 400:
            return False, "anim_colon"

    if len(title) > 55:
        return False, "title_len"

    # Vote tiers
    if is_competition:
        if vote_count < 50:
            return False, "comp_votes"
    else:
        try:
            year = int(first_air_date)
        except Exception:
            year = 2025

        if year >= 2016 and vote_count < recent_floor:
            return False, "votes_2016plus"
        elif 2000 <= year <= 2015 and vote_count < 80:
            return False, "votes_2000_2015"
        elif year < 2000 and vote_count < 30:
            return False, "votes_pre2000"

    # Overview keyword purge (exempt scripted Comedy/Drama from "documentary"/"unscripted")
    if not is_competition:
        is_scripted_cd = bool(genre_ids & {35, 18}) and not bool(genre_ids & {99, 10764})
        kws = BAD_KEYWORDS_SCRIPTED_CD if is_scripted_cd else BAD_KEYWORDS_ALL
        if any(bad in overview_lower for bad in kws):
            return False, "overview_kw"

    if not overview or len(overview) < 10:
        return False, "overview"

    return True, "ok"


def filter_candidates(raw_rows):
    # Sort by vote_count desc so canonical/higher-voted show always enters seen_titles first
    ordered = sorted(raw_rows, key=lambda x: (-x.get("vote_count", 0), x.get("id", 0)))

    passed = []
    seen_title_keys = set()  # (title_lower, primary_country_or_lang) so US/UK & Anime/Live pairs survive while same-country dupes dedupe
    recent_200_399 = []

    for show in ordered:
        ok, reason = passes_v2_filters(show, recent_floor=400)
        if not ok:
            # Check what recent_floor=200 would add
            if reason == "votes_2016plus":
                ok200, _ = passes_v2_filters(show, recent_floor=200)
                if ok200:
                    recent_200_399.append({
                        "id": show["id"],
                        "title": show.get("name", ""),
                        "year": (show.get("first_air_date") or "")[:4],
                        "votes": show.get("vote_count", 0),
                        "origin_country": show.get("origin_country", []),
                    })
            continue

        # Fix seen_titles bug: ONLY check/add AFTER passing all filters!
        title_norm = (show.get("name") or "").strip().lower()
        co = show.get("origin_country") or []
        lang = show.get("original_language") or "en"
        # Preserve canonical US vs UK and Anime vs Live-Action pairs, dedupe same-region duplicates
        region = "JP_ANIME" if (lang == "ja" and 16 in set(show.get("genre_ids", []))) else (co[0] if co else "UNK")
        key = (title_norm, region)
        if key in seen_title_keys and show["id"] not in STAPLE_ALLOWLIST_IDS:
            continue
        seen_title_keys.add(key)
        passed.append(show)

    with open(FLOOR_200_REPORT, "w") as f:
        json.dump(recent_200_399, f, indent=2)

    print(f"Filtered v2 candidates: {len(passed)} shows (plus {len(recent_200_399)} shows in 2016+ 200-399 vote band)")
    return passed


def pick_content_rating(cr_results):
    by_cc = {}
    for item in cr_results:
        cc = item.get("iso_3166_1")
        rating = (item.get("rating") or "").strip()
        if cc and rating and cc not in by_cc:
            by_cc[cc] = rating
    for cc in ("US", "GB", "CA", "AU"):
        if cc in by_cc:
            return by_cc[cc]
    for rating in by_cc.values():
        return rating
    return ""


def enrich_tmdb(candidates):
    existing = {}
    if os.path.exists(TMDB_OUT):
        with open(TMDB_OUT) as f:
            for s in json.load(f):
                existing[s["id"]] = s
        print(f"Loaded {len(existing)} already-enriched TMDB shows from cache.")

    to_fetch = [c for c in candidates if c["id"] not in existing]
    print(f"Enriching {len(to_fetch)} shows via TMDB /tv/{{id}}...")

    def fetch_one(c):
        sid = c["id"]
        d = get_json(
            f"{TMDB_BASE}/tv/{sid}",
            {
                "api_key": API_KEY,
                "language": "en-US",
                "append_to_response": "keywords,content_ratings,credits,recommendations,external_ids",
            },
        )
        if not d:
            return None
        kws = [k["name"].lower() for k in (d.get("keywords") or {}).get("results", []) if k.get("name")]
        cr = pick_content_rating((d.get("content_ratings") or {}).get("results", []))
        cast = [p["name"] for p in (d.get("credits") or {}).get("cast", [])[:5] if p.get("name")]
        recs = [r["id"] for r in (d.get("recommendations") or {}).get("results", []) if r.get("id")]
        ext = d.get("external_ids") or {}
        return {
            "id": sid,
            "title": d.get("name") or c.get("name", ""),
            "first_air_date": d.get("first_air_date") or "",
            "vote_count": d.get("vote_count") or c.get("vote_count", 0),
            "original_language": d.get("original_language") or c.get("original_language", "en"),
            "origin_country": d.get("origin_country") or c.get("origin_country", []),
            "genres": [g["name"] for g in d.get("genres", []) if g.get("name")],
            "keywords": kws,
            "content_rating": cr,
            "episode_run_time": d.get("episode_run_time") or [],
            "overview": d.get("overview") or "",
            "created_by": [p["name"] for p in d.get("created_by", []) if p.get("name")],
            "networks": [n["name"] for n in d.get("networks", []) if n.get("name")],
            "cast": cast,
            "number_of_seasons": d.get("number_of_seasons") or 0,
            "recommendations": recs,
            "wikidata_id": ext.get("wikidata_id") or "",
        }

    done = 0
    if to_fetch:
        with ThreadPoolExecutor(max_workers=24) as ex:
            futs = [ex.submit(fetch_one, c) for c in to_fetch]
            for fut in as_completed(futs):
                res = fut.result()
                if res:
                    existing[res["id"]] = res
                done += 1
                if done % 250 == 0 or done == len(to_fetch):
                    print(f"  TMDB enriched {done}/{len(to_fetch)}")

    cand_ids = {c["id"] for c in candidates}
    final_list = [existing[c["id"]] for c in candidates if c["id"] in existing]
    with open(TMDB_OUT, "w") as f:
        json.dump(final_list, f)
    print(f"Saved {len(final_list)} enriched TMDB shows to {TMDB_OUT}")
    return final_list


def fetch_wikipedia(tmdb_shows):
    wiki_map = {}
    if os.path.exists(WIKI_OUT):
        with open(WIKI_OUT) as f:
            wiki_map = json.load(f)
        print(f"Loaded {len(wiki_map)} cached Wikipedia entries.")

    needed = [s for s in tmdb_shows if str(s["id"]) not in wiki_map]
    if not needed:
        return wiki_map

    # 1. Resolve Wikidata QIDs -> enwiki titles in batches of 50
    qid_to_shows = {}
    no_qid = []
    for s in needed:
        qid = s.get("wikidata_id")
        if qid:
            qid_to_shows.setdefault(qid, []).append(s)
        else:
            no_qid.append(s)

    qids = list(qid_to_shows.keys())
    sid_to_wtitle = {}
    print(f"Resolving {len(qids)} Wikidata IDs -> enwiki titles...")

    def resolve_batch(batch):
        d = get_json(
            "https://www.wikidata.org/w/api.php",
            {
                "action": "wbgetentities",
                "ids": "|".join(batch),
                "props": "sitelinks",
                "sitefilter": "enwiki",
                "format": "json",
            },
        )
        out = {}
        if d and "entities" in d:
            for qid, ent in d["entities"].items():
                sl = (ent.get("sitelinks") or {}).get("enwiki")
                if sl and sl.get("title"):
                    out[qid] = sl["title"]
        return out

    batches = [qids[i:i + 50] for i in range(0, len(qids), 50)]
    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(resolve_batch, batches):
            for qid, wt in res.items():
                for s in qid_to_shows[qid]:
                    sid_to_wtitle[str(s["id"])] = wt

    unresolved = [s for s in needed if str(s["id"]) not in sid_to_wtitle]
    print(f"Resolved {len(sid_to_wtitle)}/{len(needed)} via Wikidata; {len(unresolved)} fallback search...")

    def search_wiki(s):
        q = f'"{s["title"]}" television series'
        d = get_json(
            "https://en.wikipedia.org/w/api.php",
            {
                "action": "query",
                "list": "search",
                "srsearch": q,
                "srlimit": 1,
                "format": "json",
            },
        )
        hits = ((d or {}).get("query") or {}).get("search") or []
        if hits:
            return str(s["id"]), hits[0]["title"]
        return str(s["id"]), ""

    if unresolved:
        with ThreadPoolExecutor(max_workers=8) as ex:
            for sid, wt in ex.map(search_wiki, unresolved):
                if wt:
                    sid_to_wtitle[sid] = wt

    # 2. Fetch extracts + categories from en.wikipedia.org in batches of 20 titles
    wtitle_to_sids = {}
    for sid, wt in sid_to_wtitle.items():
        wtitle_to_sids.setdefault(wt, []).append(sid)

    unique_titles = list(wtitle_to_sids.keys())
    print(f"Fetching Wikipedia extracts + categories for {len(unique_titles)} pages...")

    def fetch_wiki_batch(titles):
        # Fetch extracts first (exintro=1, explaintext=1)
        params_ext = {
            "action": "query",
            "titles": "|".join(titles),
            "prop": "extracts",
            "exintro": 1,
            "explaintext": 1,
            "exlimit": "max",
            "redirects": 1,
            "format": "json",
        }
        d_ext = get_json("https://en.wikipedia.org/w/api.php", params_ext) or {}
        q_ext = d_ext.get("query") or {}

        # Build redirect/normalized map from input title -> final title
        norm_map = {x["from"]: x["to"] for x in q_ext.get("normalized", [])}
        redir_map = {x["from"]: x["to"] for x in q_ext.get("redirects", [])}

        def resolve_t(t):
            t = norm_map.get(t, t)
            t = redir_map.get(t, t)
            return t

        by_final = {}
        for p in (q_ext.get("pages") or {}).values():
            ft = p.get("title")
            if ft:
                by_final[ft] = {"title": ft, "extract": p.get("extract") or "", "categories": []}

        # Fetch non-hidden categories with pagination
        params_cat = {
            "action": "query",
            "titles": "|".join(titles),
            "prop": "categories",
            "cllimit": "max",
            "clshow": "!hidden",
            "redirects": 1,
            "format": "json",
        }
        while True:
            d_cat = get_json("https://en.wikipedia.org/w/api.php", params_cat) or {}
            q_cat = d_cat.get("query") or {}
            for p in (q_cat.get("pages") or {}).values():
                ft = p.get("title")
                if ft and ft in by_final:
                    for c in p.get("categories") or []:
                        ct = c.get("title", "")
                        if ct.startswith("Category:"):
                            ct = ct[9:]
                        if ct:
                            by_final[ft]["categories"].append(ct)
            cont = d_cat.get("continue")
            if cont and "clcontinue" in cont:
                params_cat["clcontinue"] = cont["clcontinue"]
            else:
                break

        out = {}
        for orig_t in titles:
            ft = resolve_t(orig_t)
            if ft in by_final:
                out[orig_t] = by_final[ft]
        return out

    title_batches = [unique_titles[i:i + 20] for i in range(0, len(unique_titles), 20)]
    done = 0
    with ThreadPoolExecutor(max_workers=8) as ex:
        for res in ex.map(fetch_wiki_batch, title_batches):
            for orig_t, info in res.items():
                for sid in wtitle_to_sids[orig_t]:
                    wiki_map[sid] = info
            done += 1
            if done % 25 == 0 or done == len(title_batches):
                print(f"  Wiki batches {done}/{len(title_batches)}")

    # Fill empty entries for any show with no wiki hit so cache is complete
    for s in tmdb_shows:
        sid = str(s["id"])
        if sid not in wiki_map:
            wiki_map[sid] = {"title": "", "extract": "", "categories": []}

    with open(WIKI_OUT, "w") as f:
        json.dump(wiki_map, f)
    print(f"Saved {len(wiki_map)} Wikipedia summaries/categories to {WIKI_OUT}")
    return wiki_map


CORRECTIONS_PATH = os.path.join(REPO_ROOT, "scripts", "troped", "troped_corrections.json")


def apply_corrections(candidates):
    """Hand audit: force-add shows the vote floors missed, drop junk the filters let through."""
    if not os.path.exists(CORRECTIONS_PATH):
        return candidates
    with open(CORRECTIONS_PATH) as f:
        corr = json.load(f)
    remove_ids = {r["tmdb_id"] for r in corr.get("remove", [])}
    out = [c for c in candidates if c["id"] not in remove_ids]
    have = {c["id"] for c in out}
    added = 0
    for a in corr.get("add", []):
        if a["tmdb_id"] not in have and a["tmdb_id"] not in remove_ids:
            out.append({"id": a["tmdb_id"], "name": a.get("title", "")})
            have.add(a["tmdb_id"])
            added += 1
    print(f"Corrections: removed {len(candidates) - (len(out) - added)}, added {added}")
    return out


def main():
    os.makedirs(CACHE_DIR, exist_ok=True)
    raw = discover_all()
    candidates = apply_corrections(filter_candidates(raw))
    tmdb_shows = enrich_tmdb(candidates)
    fetch_wikipedia(tmdb_shows)
    print("Done! Ready to run buildTropedData.py.")


if __name__ == "__main__":
    main()
