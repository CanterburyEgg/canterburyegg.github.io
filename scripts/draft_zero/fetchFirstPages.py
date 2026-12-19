#!/usr/bin/env python3
"""
Fetch, cache, and parse screenplay first pages for Draft Zero.

Sources:
  1. IMSDb HTML (via all-scripts.html index, movies only)
  2. Script Slug PDF fallback (movies and TV pilots, using TMDB for TV pilot names)

Outputs:
  - jsons/draft_zero_pages.json
  - scripts/draft_zero/fetch_report.md

Raw downloads are cached under scripts/draft_zero/.cache/ (gitignored).
"""

import argparse
import concurrent.futures
import csv
import html as html_lib
import json
import os
import random
import re
import statistics
import sys
import threading
import time
from collections import Counter
from pathlib import Path
from urllib.parse import quote, unquote

import fitz  # PyMuPDF
import requests
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter

# --- PATHS ---
REPO_ROOT = Path(__file__).resolve().parents[2]
SOURCE_CSV = REPO_ROOT / "lists" / "redactle_source_list.csv"
COMMON_WORDS_PATH = REPO_ROOT / "lists" / "common_words.txt"
DICTIONARY_PATH = REPO_ROOT / "lists" / "dictionary.txt"
OUTPUT_JSON = REPO_ROOT / "jsons" / "draft_zero_pages.json"
REPORT_MD = Path(__file__).resolve().parent / "fetch_report.md"
CACHE_DIR = Path(__file__).resolve().parent / ".cache"
RAW_CACHE_DIR = CACHE_DIR / "raw"
IMSDB_INDEX_CACHE = CACHE_DIR / "imsdb_index.json"
TMDB_PILOTS_CACHE = CACHE_DIR / "tmdb_pilots.json"
TMDB_CREDITS_CACHE = CACHE_DIR / "tmdb_credits.json"

TMDB_API_KEY = "f5cc68dfbe5836293db6212bb383ffff"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

# Polite rate limiting per host
_HOST_LOCKS = {}
_HOST_LAST = {}
_LOCK_GUARD = threading.Lock()


def polite_wait(host: str, min_interval: float = 0.25):
    with _LOCK_GUARD:
        if host not in _HOST_LOCKS:
            _HOST_LOCKS[host] = threading.Lock()
            _HOST_LAST[host] = 0.0
        lock = _HOST_LOCKS[host]
    with lock:
        now = time.monotonic()
        elapsed = now - _HOST_LAST[host]
        if elapsed < min_interval:
            time.sleep(min_interval - elapsed)
        _HOST_LAST[host] = time.monotonic()


def make_session() -> requests.Session:
    s = requests.Session()
    adapter = HTTPAdapter(pool_connections=16, pool_maxsize=16, max_retries=1)
    s.mount("https://", adapter)
    s.mount("http://", adapter)
    s.headers.update(HEADERS)
    return s


# =============================================================================
# PHASE 1: FETCHING & CACHING
# =============================================================================

def normalize_title_key(title: str) -> str:
    """Normalize a movie title for matching against IMSDb index."""
    t = title.strip().lower()
    t = t.replace("&", " and ")
    # Move trailing ", the" / ", a" / ", an" to front
    m = re.match(r"^(.*),\s*(the|a|an)$", t)
    if m:
        t = f"{m.group(2)} {m.group(1)}"
    t = re.sub(r"^(the|a|an)\s+", "", t)
    t = re.sub(r"[^a-z0-9]+", " ", t).strip()
    return t


def load_or_fetch_imsdb_index(session: requests.Session) -> dict:
    """Fetch https://imsdb.com/all-scripts.html once and cache title -> script URL."""
    if IMSDB_INDEX_CACHE.exists():
        with open(IMSDB_INDEX_CACHE, "r", encoding="utf-8") as f:
            return json.load(f)

    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    polite_wait("imsdb.com", 0.3)
    res = session.get("https://imsdb.com/all-scripts.html", timeout=20)
    res.raise_for_status()
    soup = BeautifulSoup(res.text, "html.parser")

    index = {}
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if "/Movie Scripts/" not in href or not href.endswith(" Script.html"):
            continue
        # Extract clean script name from href: "/Movie Scripts/Dark Knight, The Script.html"
        raw_name = unquote(href.split("/Movie Scripts/", 1)[1])
        if raw_name.endswith(" Script.html"):
            raw_name = raw_name[: -len(" Script.html")]
        key = normalize_title_key(raw_name)
        landing_url = f"https://imsdb.com{quote(href, safe='/')}"
        # Standard direct script URL on IMSDb: spaces -> hyphens
        slug = re.sub(r"\s+", "-", raw_name.strip())
        direct_url = f"https://imsdb.com/scripts/{quote(slug, safe='-,')}.html"
        if key not in index:
            index[key] = {
                "raw_name": raw_name,
                "landing_url": landing_url,
                "direct_url": direct_url,
            }

    with open(IMSDB_INDEX_CACHE, "w", encoding="utf-8") as f:
        json.dump(index, f, indent=2)
    return index


def load_tmdb_pilots_cache() -> dict:
    if TMDB_PILOTS_CACHE.exists():
        with open(TMDB_PILOTS_CACHE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_tmdb_pilots_cache(cache: dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = TMDB_PILOTS_CACHE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)
    tmp.replace(TMDB_PILOTS_CACHE)


def get_tv_pilot_name(session: requests.Session, tmdb_id: int, pilots_cache: dict, cache_lock: threading.Lock):
    key = str(tmdb_id)
    with cache_lock:
        if key in pilots_cache:
            return pilots_cache[key]

    pilot_name = None
    if TMDB_API_KEY:
        url = f"https://api.themoviedb.org/3/tv/{tmdb_id}/season/1?api_key={TMDB_API_KEY}"
        try:
            polite_wait("api.themoviedb.org", 0.08)
            r = session.get(url, timeout=8)
            if r.status_code == 200:
                data = r.json()
                eps = data.get("episodes") or []
                if eps:
                    pilot_name = eps[0].get("name")
        except Exception:
            pass

    with cache_lock:
        pilots_cache[key] = pilot_name
    return pilot_name


def load_tmdb_credits_cache() -> dict:
    if TMDB_CREDITS_CACHE.exists():
        with open(TMDB_CREDITS_CACHE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_tmdb_credits_cache(cache: dict):
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = TMDB_CREDITS_CACHE.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=2)
    tmp.replace(TMDB_CREDITS_CACHE)


def fetch_tmdb_top10_characters(
    session: requests.Session,
    tmdb_id: int,
    media_type: str,
    credits_cache: dict,
    cache_lock: threading.Lock,
) -> list:
    """Fetch and cache top-10 billed character names from TMDB credits."""
    key = f"{media_type}:{tmdb_id}"
    with cache_lock:
        if key in credits_cache:
            return credits_cache[key]

    chars = []
    if TMDB_API_KEY:
        endpoint = "tv" if media_type == "tv" else "movie"
        url = f"https://api.themoviedb.org/3/{endpoint}/{tmdb_id}/credits?api_key={TMDB_API_KEY}"
        try:
            polite_wait("api.themoviedb.org", 0.06)
            r = session.get(url, timeout=8)
            if r.status_code == 200:
                cast = r.json().get("cast") or []
                for c in cast[:10]:
                    ch = (c.get("character") or "").strip()
                    if ch:
                        chars.append(ch)
        except Exception:
            pass
        # For TV shows, fallback to aggregate_credits if regular credits is empty
        if not chars and media_type == "tv":
            url2 = f"https://api.themoviedb.org/3/tv/{tmdb_id}/aggregate_credits?api_key={TMDB_API_KEY}"
            try:
                polite_wait("api.themoviedb.org", 0.06)
                r2 = session.get(url2, timeout=8)
                if r2.status_code == 200:
                    cast2 = r2.json().get("cast") or []
                    for c in cast2[:10]:
                        roles = c.get("roles") or []
                        if roles and roles[0].get("character"):
                            chars.append(roles[0]["character"].strip())
            except Exception:
                pass

    with cache_lock:
        credits_cache[key] = chars
    return chars


def extract_character_name_tokens(character_strings: list) -> set:
    """Extract distinctive first/last name tokens from TMDB character strings."""
    tokens = set()
    for ch in character_strings:
        # Remove parentheticals like (voice), (uncredited), (young)
        cleaned = re.sub(r"\([^)]*\)", " ", ch)
        # Split on /, commas, quotes, spaces
        for tok in re.split(r"[\s/,\"'\(\)\[\]]+", cleaned):
            t = re.sub(r"[^A-Za-z\-]", "", tok).strip("-")
            low = t.lower()
            if len(low) < 3:
                continue
            if low in GENERIC_ROLES or low in HONORIFICS or low in TITLE_FUNCTION_WORDS or low in ("himself", "herself", "themselves", "self", "voice", "narrator", "various", "additional", "uncredited"):
                continue
            tokens.add(low)
    return tokens


def extract_full_script_text(raw_path: Path, source_type: str) -> str:
    """Extract full (or first 50 pages) raw text of a cached script for verification."""
    try:
        if source_type == "imsdb":
            raw = raw_path.read_text(encoding="utf-8", errors="replace")
            soup = BeautifulSoup(raw, "html.parser")
            body = soup.find("pre") or soup.find("td", class_="scrtext")
            if not body:
                tds = soup.find_all("td")
                body = max(tds, key=lambda x: len(x.get_text())) if tds else None
            return normalize_text(body.get_text()) if body else ""
        else:
            doc = fitz.open(str(raw_path))
            parts = []
            for pno in range(min(50, len(doc))):
                parts.append(normalize_text(doc[pno].get_text("text")))
            doc.close()
            return "\n".join(parts)
    except Exception:
        return ""


def extract_title_page_years(raw_path: Path, source_type: str, title: str) -> list:
    """Extract 4-digit draft/script years from the title page (excluding years inside the title itself)."""
    title_years = {int(y) for y in re.findall(r"\b(19\d{2}|20[0-2]\d)\b", title)}
    head_lines = []
    try:
        if source_type == "imsdb":
            raw = raw_path.read_text(encoding="utf-8", errors="replace")
            soup = BeautifulSoup(raw, "html.parser")
            body = soup.find("pre") or soup.find("td", class_="scrtext")
            if body:
                for ln in normalize_text(body.get_text()).splitlines()[:55]:
                    s = ln.strip()
                    if not s:
                        continue
                    if SCENE_HEADING_RE.match(strip_scene_numbers(s)) or TRANSITION_ONLY_RE.match(s):
                        break
                    head_lines.append(s)
        else:
            doc = fitz.open(str(raw_path))
            # Only inspect leading title pages (before first scene heading / long prose page)
            for pno in range(min(3, len(doc))):
                txt = normalize_text(doc[pno].get_text("text"))
                non_empty = [l.strip() for l in txt.splitlines() if l.strip()]
                if not non_empty:
                    continue
                if any(SCENE_HEADING_RE.match(strip_scene_numbers(l)) for l in non_empty):
                    break
                if sum(1 for l in non_empty if len(l) >= 45) >= 6:
                    break
                head_lines.extend(non_empty)
            doc.close()
    except Exception:
        return []

    head_text = "\n".join(head_lines)
    # Match explicit 4-digit years (1930-2026) and ignore phone numbers/zip codes/years in the movie title
    years = []
    for m in re.finditer(r"(?<!\d)(19[3-9]\d|20[0-2]\d)(?!\d)", head_text):
        y = int(m.group(1))
        if y in title_years:
            continue
        # Ignore years preceded by a hyphen like 555-1998 (phone numbers)
        if m.start() > 0 and head_text[m.start() - 1] == "-":
            continue
        years.append(y)
    return years


def check_script_matches_tmdb(
    raw_path: Path,
    source_type: str,
    title: str,
    release_year: int,
    character_strings: list,
) -> tuple:
    """
    Verify that the fetched script actually belongs to this movie/show:
      1. Title-page year (if any) must be within 3 years of release_year.
      2. At least one top-10 billed character name token must appear in the full script text.
    Returns (is_ok, fail_reason, full_text).
    """
    full_text = extract_full_script_text(raw_path, source_type)

    # 1. Title-page year check
    tp_years = extract_title_page_years(raw_path, source_type, title)
    if tp_years:
        # Use the year closest to release_year (handles "1st Draft 1995 / Revised 1998" for 1999 film)
        closest = min(tp_years, key=lambda y: abs(y - release_year))
        if abs(closest - release_year) > 3:
            return False, f"wrong_script_year (title_page={closest}, release={release_year})", full_text

    # 2. Top-10 character name check
    char_tokens = extract_character_name_tokens(character_strings)
    if char_tokens and full_text:
        matched = False
        for tok in char_tokens:
            if re.search(rf"\b{re.escape(tok)}\b", full_text, flags=re.IGNORECASE):
                matched = True
                break
        if not matched:
            return False, "wrong_script_credits", full_text

    return True, None, full_text


def fetch_imsdb_html(session: requests.Session, title: str, imsdb_index: dict):
    """Return (html_text, url) if found on IMSDb, else (None, None)."""
    candidates = []
    # Special cases from redactedScriptScraper.py
    if "Spider-Verse" in title:
        if "Across" in title:
            candidates.append("https://imsdb.com/scripts/Spider-Man-Across-the-Spider-Verse.html")
        elif "Into" in title:
            candidates.append("https://imsdb.com/scripts/Spider-Man-Into-the-Spider-Verse.html")

    key = normalize_title_key(title)
    entry = imsdb_index.get(key)
    if not entry and ":" in title:
        # Try without colon or with subtitle only if exact key misses
        alt_key = normalize_title_key(title.replace(":", " "))
        entry = imsdb_index.get(alt_key)

    if entry:
        candidates.append(entry["direct_url"])
        candidates.append(entry["landing_url"])

    for url in list(dict.fromkeys(candidates)):
        try:
            polite_wait("imsdb.com", 0.25)
            res = session.get(url, timeout=12)
            if res.status_code != 200:
                continue
            soup = BeautifulSoup(res.text, "html.parser")
            body = soup.find("pre") or soup.find("td", class_="scrtext")
            if body and len(body.get_text()) > 1500:
                return res.text, url

            # Landing page: follow "Read ... Script" link
            for link in soup.find_all("a", href=True):
                href = link["href"]
                txt = link.get_text().lower()
                if "/scripts/" in href and href.endswith(".html") and "read" in txt and "script" in txt:
                    script_url = (
                        f"https://imsdb.com{href}" if href.startswith("/") else f"https://imsdb.com/scripts/{href}"
                    )
                    polite_wait("imsdb.com", 0.25)
                    s_res = session.get(script_url, timeout=12)
                    if s_res.status_code == 200:
                        s_soup = BeautifulSoup(s_res.text, "html.parser")
                        s_body = s_soup.find("pre") or s_soup.find("td", class_="scrtext")
                        if s_body and len(s_body.get_text()) > 1500:
                            return s_res.text, script_url
        except Exception:
            continue

    return None, None


def imsdb_looks_like_older_remake(html_text: str, target_year: int) -> bool:
    """Detect if an IMSDb script is clearly an older movie with the same title (e.g. 1998 Avengers for 2012)."""
    soup = BeautifulSoup(html_text, "html.parser")
    body = soup.find("pre") or soup.find("td", class_="scrtext")
    if not body:
        return False
    head = "\n".join(body.get_text().splitlines()[:50])
    # Look for explicit 4-digit years in the title page / header
    years = [int(y) for y in re.findall(r"\b(19\d{2}|20[0-2]\d)\b", head)]
    if years:
        max_year = max(years)
        if max_year <= target_year - 5:
            return True
    return False


def build_scriptslug_patterns(title: str, year: int, media_type: str, pilot_name=None) -> list:
    s = title.replace("'", "").replace("\u2019", "")
    s = re.sub(r"[^a-zA-Z0-9]+", "-", s).strip("-").lower()

    if "Chocolate Factory" in title:
        s = s.replace("chocolate", "choclate")

    slugs = [s]
    if "hallows" in s:
        slugs.append(s.replace("hallows", "hollows"))
    if "hollows" in s:
        slugs.append(s.replace("hollows", "hallows"))
    if "&" in title:
        s_and = re.sub(r"[^a-zA-Z0-9]+", "-", title.replace("&", "and").replace("'", "")).strip("-").lower()
        if s_and not in slugs:
            slugs.append(s_and)

    year_str = str(year)
    years = [year_str, str(year - 1), str(year + 1)]
    patterns = []

    pilot_slugs = []
    if media_type == "tv" and pilot_name:
        def slugify_tv(text):
            t = text.lower().replace("'s", "s").replace("\u2019s", "s").replace("'", "").replace("\u2019", "")
            t = re.sub(r"[^a-z0-9\s]", " ", t)
            return "-".join(t.split())

        p_slug = slugify_tv(pilot_name)
        p_clean = re.sub(
            r"^(chapter|pilot|part|episode)\s*(\d+|one|1)\s*[:\-]*\s*",
            "",
            pilot_name,
            flags=re.IGNORECASE,
        )
        p_clean_slug = slugify_tv(p_clean)
        pilot_slugs.extend([p_slug, p_clean_slug])
        if "Wednesday" in title:
            pilot_slugs.append(p_clean_slug + "s")

    for slug in slugs:
        if media_type == "tv":
            for ps in list(dict.fromkeys(p for p in pilot_slugs if p)):
                patterns.append(f"{slug}-101-{ps}-{year_str}")
                patterns.append(f"{slug}-101-{ps}")
            patterns.append(f"{slug}-pilot-{year_str}")
            patterns.append(f"{slug}-pilot")
            patterns.append(f"{slug}-101-pilot-{year_str}")
            patterns.append(f"{slug}-101-pilot")
        else:
            for y in years:
                patterns.append(f"{slug}-{y}")
            patterns.append(slug)
            patterns.append(f"{slug}-script")
            patterns.append(f"{slug}-scripted-{year_str}")

    if ":" in title and media_type != "tv":
        s_part = re.sub(r"[^a-zA-Z0-9]+", "-", title.replace(":", " ").replace("'", "")).strip("-").lower()
        for y in years:
            patterns.append(f"{s_part}-{y}")
        patterns.append(s_part)

    return list(dict.fromkeys(patterns))


def fetch_scriptslug_pdf(session: requests.Session, title: str, year: int, media_type: str, pilot_name=None):
    """Return (pdf_bytes, url) if found on Script Slug, else (None, None)."""
    patterns = build_scriptslug_patterns(title, year, media_type, pilot_name)
    for p in patterns:
        url = f"https://assets.scriptslug.com/live/pdf/scripts/{p}.pdf"
        try:
            polite_wait("assets.scriptslug.com", 0.12)
            h = session.head(url, timeout=8)
            if h.status_code == 200:
                polite_wait("assets.scriptslug.com", 0.12)
                r = session.get(url, timeout=20)
                if r.status_code == 200 and len(r.content) > 1000:
                    return r.content, url
        except Exception:
            continue
    return None, None


def fetch_one_candidate(
    row: dict,
    imsdb_index: dict,
    pilots_cache: dict,
    pilots_lock: threading.Lock,
    force_refetch: bool = False,
) -> dict:
    tmdb_id = int(row["tmdb_id"])
    title = row["title"].strip()
    year = int(row["year"])
    media_type = row["media_type"].strip().lower()

    meta_path = RAW_CACHE_DIR / f"{tmdb_id}.json"
    if meta_path.exists() and not force_refetch:
        with open(meta_path, "r", encoding="utf-8") as f:
            return json.load(f)

    session = make_session()
    source_type = "miss"
    source_url = None
    raw_file = None

    # 1. Movies: try IMSDb first
    imsdb_html = None
    imsdb_url = None
    if media_type != "tv":
        imsdb_html, imsdb_url = fetch_imsdb_html(session, title, imsdb_index)
        if imsdb_html and imsdb_looks_like_older_remake(imsdb_html, year):
            # Prefer Script Slug year-matched PDF if available
            pdf_bytes, slug_url = fetch_scriptslug_pdf(session, title, year, media_type)
            if pdf_bytes:
                raw_name = f"{tmdb_id}.pdf"
                (RAW_CACHE_DIR / raw_name).write_bytes(pdf_bytes)
                source_type = "scriptslug"
                source_url = slug_url
                raw_file = raw_name
                imsdb_html = None

    if imsdb_html:
        raw_name = f"{tmdb_id}.html"
        (RAW_CACHE_DIR / raw_name).write_text(imsdb_html, encoding="utf-8", errors="replace")
        source_type = "imsdb"
        source_url = imsdb_url
        raw_file = raw_name

    # 2. Script Slug fallback (movies not on IMSDb, and all TV shows)
    if source_type == "miss":
        pilot_name = None
        if media_type == "tv":
            pilot_name = get_tv_pilot_name(session, tmdb_id, pilots_cache, pilots_lock)
        pdf_bytes, slug_url = fetch_scriptslug_pdf(session, title, year, media_type, pilot_name)
        if pdf_bytes:
            raw_name = f"{tmdb_id}.pdf"
            (RAW_CACHE_DIR / raw_name).write_bytes(pdf_bytes)
            source_type = "scriptslug"
            source_url = slug_url
            raw_file = raw_name

    meta = {
        "tmdb_id": tmdb_id,
        "title": title,
        "year": year,
        "media_type": media_type,
        "source_type": source_type,
        "source_url": source_url,
        "raw_file": raw_file,
    }
    tmp = meta_path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    tmp.replace(meta_path)
    return meta


# =============================================================================
# PHASE 2: SCREENPLAY PARSING (STRUCTURE PRESERVING)
# =============================================================================

SCENE_HEADING_RE = re.compile(
    r"^(?:INT\.?\s*/\s*EXT\.?|EXT\.?\s*/\s*INT\.?|I\s*/\s*E\.?|INT\.|EXT\.|INT\s+[-–—]|EXT\s+[-–—]|INTERIOR\b|EXTERIOR\b)",
    re.IGNORECASE,
)

TRANSITION_ONLY_RE = re.compile(
    r"^(?:"
    r"FADE\s+IN:?|FADE\s+OUT\.?:?|FADE\s+TO\s+BLACK\.?:?|FADE\s+UP\.?:?|FADE\s+DOWN\.?:?|"
    r"(?:SMASH|MATCH|JUMP|HARD|QUICK|TIME|SHOCK|FLASH)?\s*CUT\s+TO:?|"
    r"DISSOLVE\s+TO:?|WIPE\s+TO:?|IRIS\s+(?:IN|OUT)\.?|PRE-?LAP:?|BACK\s+TO(?:\s+SCENE)?:?|"
    r"INTERCUT(?:\s+WITH)?:?|SPLIT\s+SCREEN:?|"
    r"(?:END\s+OF\s+)?(?:TEASER|COLD\s+OPEN|PROLOGUE|EPILOGUE|ACT\s+(?:ONE|TWO|THREE|FOUR|FIVE|SIX|I|II|III|IV|V|VI|\d+))\.?:?|"
    r"PART\s+(?:ONE|TWO|THREE|I|II|III|1|2|3)\.?:?|"
    r"(?:OPENING\s+)?(?:CREDITS?|TITLES?|MAIN\s+TITLES?|TITLE\s+SEQUENCE|TITLE\s+CARD|MAIN\s+ON\s+END)\.?|"
    r"(?:A\s+)?BLACK\s+SCREEN\.?:?|SCREEN\s+BLACK\.?:?|OVER\s+BLACK\.?:?|IN\s+BLACK\.?:?|"
    r"FROM\s+BLACK\.?:?|BLACK\.?:?|DARKNESS\.?:?|IN\s+DARKNESS\.?:?|OPEN\s+ON:?|"
    r"BEGIN\s+TITLES\.?:?|END\s+TITLES\.?:?|ROLL\s+CREDITS\.?:?|ROLL\s+TITLES\.?:?|"
    r"\(CONTINUED\)|CONTINUED:?(?:\s*\(\d+\))?|\(MORE\)|MORE|\(CONT['’]?D\)|CONT['’]?D"
    r")$",
    re.IGNORECASE,
)

PAGE_NUM_RE = re.compile(r"^(?:-?\s*\d{1,3}[A-Z]?\.?\s*-?|PAGE\s+\d+.*)$", re.IGNORECASE)

TITLE_PAGE_META_RE = re.compile(
    r"(?:"
    r"\b(?:written|screenplay|story|teleplay|created|directed|produced|adapted|developed|transcribed)\s+by\b|"
    r"\bbased\s+(?:up)?on\b|"
    r"\b(?:shooting|production|final|first|second|third|fourth|revised|early|unproduced|network|studio|table|polish|pink|blue|yellow|green|goldenrod|buff|salmon|cherry|white)\s+(?:script|draft|revision|pages?)\b|"
    r"\bwith\s+revision\s*#?\d|\bissued\s+to\s+production\b|"
    r"\ball\s+rights\s+reserved\b|"
    r"\bno\s+portion\s+(?:of\s+this\s+script\s+)?may\s+be\b|"
    r"\bconfidential\s+and\s+proprietary\b|"
    r"\bintended\s+solely\s+for\s+use\s+by\b|"
    r"\bprior\s+written\s+consent\b|"
    r"\bfor\s+educational\s+(?:use|purposes)\s+only\b|"
    r"\bwork-in-progress\b.*\btranscript\b|"
    r"\bthis\s+script\s+was\s+transcribed\b|"
    r"\bcopyright\b|©|\(c\)\s*\d{4}|"
    r"\bwga\b|\bwgaw\b|\bregistered\b|"
    r"\b(?:agency|management|entertainment|pictures|studios|productions|television|inc\.|llc)\b|"
    r"\b\d{1,2}[/\-\.]\d{1,2}[/\-\.]\d{2,4}\b|"
    r"\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b|"
    r"^\s*by\s*$|^\s*by\s+[A-Z][a-z]+|"
    r"^\s*(?:writer'?s?\s+|author'?s?\s+)?note\s*:|"
    r"^\s*episode\s+#?\d+|^\s*pilot\s*$|^\s*draft\s*$"
    r")",
    re.IGNORECASE,
)

RUNNING_HEADER_RE = re.compile(
    r"(?:"
    r"(?:shooting|production|final|revised|first|second|full\s+)?(?:blue|pink|yellow|green|goldenrod|white|cherry|lavender)\s*(?:script|draft|rev\.?|-|\d)|"
    r"(?:shooting|production|final|revised|first|second)\s+(?:script|draft|rev\.?)|"
    r"\b\d{1,2}/\d{1,2}/\d{2,4}\b.*\b\d{1,3}\.?$|"
    r"^\s*\d{1,3}\.\s*$|"
    r"\brev(?:ision)?\.?\s*(?:\d{1,2}/\d{1,2}|\([A-Za-z]+\s+\d+)|"
    r"©|PRIVILEGED\s+AND\s+CONFIDENTIAL|SCRIPTED\s+EDIT|https?://|"
    r"^\s*[\dA-Z.]*\s*[\(\{]?CONTINUED:?[\)\}]?|"
    r"^\s*OMITTED\b"
    r")",
    re.IGNORECASE,
)

SCENE_NUM_TOKEN_RE = re.compile(r"^[A-Z]?\d{1,3}[A-Z]?\.?$")

ABBREV_END_RE = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Prof|Sgt|Lt|Capt|Gen|Col|Maj|Det|Rev|St|Jr|Sr|vs|etc|Inc|Ltd|Co|U\.S|a\.m|p\.m|e\.g|i\.e)\.$",
    re.IGNORECASE,
)


def normalize_text(s: str) -> str:
    # Decode Private Use Area (0xF000 + ASCII) font encodings used in some older PDFs
    if any(0xF020 <= ord(c) <= 0xF09F for c in s):
        chars = []
        for c in s:
            o = ord(c)
            if 0xF020 <= o <= 0xF07E:
                chars.append(chr(o - 0xF000))
            elif o in (0xF091, 0xF092):
                chars.append("'")
            elif o in (0xF093, 0xF094):
                chars.append('"')
            elif o in (0xF096, 0xF097):
                chars.append("-")
            else:
                chars.append(c)
        s = "".join(chars)
    s = html_lib.unescape(s)
    # Decode literal [U+XXXX] ligature/unicode escapes emitted by some PDF text layers
    if "[U+" in s:
        s = re.sub(r"\[U\+([0-9A-Fa-f]{4})\]", lambda m: chr(int(m.group(1), 16)), s)
    s = s.replace("\ufb00", "ff").replace("\ufb01", "fi").replace("\ufb02", "fl").replace("\ufb03", "ffi").replace("\ufb04", "ffl")
    s = s.replace("\u2018", "'").replace("\u2019", "'")
    s = s.replace("\u201c", '"').replace("\u201d", '"')
    s = s.replace("\u2013", "-").replace("\u2014", "--")
    s = s.replace("\u2026", "...")
    s = s.replace("\xa0", " ").replace("\u200b", "")
    # Remove form feeds and control chars
    s = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f]", "", s)
    return s


def strip_scene_numbers(text: str) -> str:
    """Strip flanking screenplay scene numbers like '1  INT. TAXI CAB - MORNING  1'."""
    t = text.strip()
    t = re.sub(r"^[A-Z]?\d{1,3}[A-Z]?\s+(?=(?:INT|EXT|I/E|INTERIOR|EXTERIOR)\b)", "", t, flags=re.IGNORECASE)
    t = re.sub(r"\s+[A-Z]?\d{1,3}[A-Z]?$", "", t)
    return t.strip()


def strip_revision_marks(text: str) -> str:
    t = text.strip()
    # Remove trailing revision asterisks
    t = re.sub(r"\s+\*+$", "", t)
    t = re.sub(r"^\*+\s+", "", t)
    return t.strip()


def is_title_page_pdf(page_lines: list, title: str) -> bool:
    """Decide if an entire PDF page is a title page, cast page, or blank page."""
    non_empty = [l["text"].strip() for l in page_lines if l["text"].strip()]
    if not non_empty:
        return True
    # If there's an explicit scene heading, it's NOT a title page
    if any(SCENE_HEADING_RE.match(strip_scene_numbers(t)) for t in non_empty):
        return False
    # Cast, glossary, lexicon, sets, chronology, and writer-note frontmatter pages (even when long)
    head_lines = " ".join(non_empty[:5]).upper()
    head_compact = re.sub(r"(?<=\b[A-Z])\s+(?=[A-Z]\b)", "", head_lines)
    if re.search(
        r"\b(?:PREFACE|LEXICON|GLOSSARY|CAST\s+OF\s+CHARACTERS|DRAMATIS\s+PERSONAE|CHRONOLOGY|NON-SPEAKING|INTERIORS\s+LOCATION|EXTERIORS\s+LOCATION|SUPPLEMENTARY\s+GUIDE|SETTING:|LOCATIONS:|LIV'?S\s+VISIONS)\b"
        r"|\b(?:CAST|CHARACTERS|SETS)\b(?:\s|$)",
        head_compact,
    ):
        return True
    # Continuation of bulleted glossary or roman-numeral frontmatter (e.g. Pacific Rim pg 3, Northman pg 2-4)
    if any(re.match(r"^(?:ii|iii|iv|v)\.\s*$", t, re.I) for t in non_empty[:3]):
        return True
    if sum(t.count("•") for t in non_empty) >= 4:
        return True
    joined = " ".join(non_empty)
    # Explicit title-page / copyright / "Written by" metadata (since there is no scene heading on this page)
    if TITLE_PAGE_META_RE.search(joined) and len(non_empty) <= 35:
        return True
    # If there's a long prose paragraph (4+ consecutive lines of 40+ chars), it's story
    long_lines = sum(1 for t in non_empty if len(t) >= 45)
    if long_lines >= 6:
        return False
    if TITLE_PAGE_META_RE.search(joined):
        return True
    if len(non_empty) <= 8:
        # Very sparse page (title only, quote, or cast list header)
        title_norm = re.sub(r"[^a-z0-9]", "", title.lower())
        joined_norm = re.sub(r"[^a-z0-9]", "", joined.lower())
        if title_norm and title_norm in joined_norm:
            return True
        if len(joined.split()) <= 15:
            return True
    # Cast / characters page
    first_up = non_empty[0].upper()
    if first_up in ("CAST", "CHARACTERS", "CAST OF CHARACTERS", "DRAMATIS PERSONAE", "PLAYERS", "NOTE", "NOTES"):
        return True
    return False


def extract_lines_from_pdf(pdf_path: Path, title: str):
    """
    Extract structured line dicts from the first ~10 pages of a PDF using PyMuPDF.
    Each line dict: {text, indent_cat, blank_before, raw_x}
    indent_cat in {'left', 'dialogue', 'paren', 'speaker', 'right'}
    """
    try:
        doc = fitz.open(str(pdf_path))
    except Exception:
        return None, "pdf_open_error"

    if len(doc) == 0:
        return None, "empty_pdf"

    max_pages = min(10, len(doc))
    raw_pages = []
    total_chars = 0

    for pno in range(max_pages):
        page = doc[pno]
        ph = page.rect.height
        pw = page.rect.width
        rot = page.rotation
        d = page.get_text("dict")
        spans_by_line = []
        for b in d.get("blocks", []):
            if b.get("type") != 0:
                continue
            for line in b.get("lines", []):
                txt = normalize_text("".join(s.get("text", "") for s in line.get("spans", [])))
                if not txt.strip():
                    continue
                x0, y0, x1, y1 = line["bbox"]
                if rot == 180:
                    x0, y0, x1, y1 = pw - x1, ph - y1, pw - x0, ph - y0
                spans_by_line.append({"x0": x0, "y0": y0, "x1": x1, "y1": y1, "text": txt})

        # Sort by y0 then x0, and merge fragments on the same visual line (|dy| <= 2.8pt)
        spans_by_line.sort(key=lambda s: (round(s["y0"], 1), s["x0"]))
        merged = []
        for sp in spans_by_line:
            t_strip = sp["text"].strip()
            # Drop right-margin revision asterisks
            if sp["x0"] > pw * 0.80 and t_strip in ("*", "**", "***"):
                continue
            # Drop standalone margin scene numbers
            if (sp["x0"] < 82 or sp["x0"] > pw * 0.80) and SCENE_NUM_TOKEN_RE.match(t_strip):
                continue
            # Drop top/bottom running headers & footers
            if sp["y0"] < 55 and (
                PAGE_NUM_RE.match(t_strip)
                or RUNNING_HEADER_RE.search(t_strip)
                or TRANSITION_ONLY_RE.match(t_strip)
            ):
                continue
            if sp["y0"] > ph - 55 and (
                PAGE_NUM_RE.match(t_strip)
                or TRANSITION_ONLY_RE.match(t_strip)
                or RUNNING_HEADER_RE.search(t_strip)
            ):
                continue

            if merged and abs(sp["y0"] - merged[-1]["y0"]) <= 2.8:
                # Skip duplicate fake-bold spans drawn at nearly the same x/y (e.g. Speed, Saving Private Ryan)
                if abs(sp["x0"] - merged[-1]["x0"]) <= 4.0 and sp["text"].strip() == merged[-1]["text"].strip():
                    continue
                # Same visual line: join if close horizontally, else space
                gap = sp["x0"] - merged[-1]["x1"]
                sep = " " if gap > 2.5 and not merged[-1]["text"].endswith(" ") and not sp["text"].startswith(" ") else ""
                merged[-1]["text"] += sep + sp["text"]
                merged[-1]["x1"] = max(merged[-1]["x1"], sp["x1"])
            else:
                merged.append(dict(sp))

        total_chars += sum(len(m["text"].strip()) for m in merged)
        raw_pages.append(merged)

    doc.close()

    if total_chars < 250:
        return None, "scanned_pdf"

    # Skip leading title/blank/cast pages
    start_page = 0
    while start_page < len(raw_pages) and is_title_page_pdf(raw_pages[start_page], title):
        start_page += 1
    if start_page >= len(raw_pages):
        start_page = 0

    body_pages = raw_pages[start_page:]

    # Detect repeated running headers/footers across pages
    first_lines = Counter(p[0]["text"].strip() for p in body_pages if p)
    last_lines = Counter(p[-1]["text"].strip() for p in body_pages if p)
    repeated_hf = {k for k, v in first_lines.items() if v >= 2 and len(k) < 80} | {
        k for k, v in last_lines.items() if v >= 2 and len(k) < 80
    }

    # Estimate base left margin x0 and typical line spacing
    wide_xs = []
    dys = []
    for p in body_pages:
        prev_y = None
        for m in p:
            t = m["text"].strip()
            if t in repeated_hf:
                continue
            if len(t) >= 35:
                wide_xs.append(m["x0"])
            if prev_y is not None:
                dy = m["y0"] - prev_y
                if 8.0 <= dy <= 18.0:
                    dys.append(dy)
            prev_y = m["y0"]

    if wide_xs:
        wide_xs.sort()
        base_x = wide_xs[max(0, int(len(wide_xs) * 0.15))]
    else:
        all_xs = sorted(m["x0"] for p in body_pages for m in p)
        base_x = all_xs[max(0, int(len(all_xs) * 0.15))] if all_xs else 108.0

    line_h = statistics.median(dys) if dys else 12.0
    blank_thresh = max(line_h * 1.45, 17.0)

    out_lines = []
    for p_idx, p in enumerate(body_pages):
        prev_y = None
        for m in p:
            t = strip_revision_marks(re.sub(r"\s+", " ", m["text"]).strip())
            if not t or t in repeated_hf:
                continue
            if PAGE_NUM_RE.match(t):
                continue
            if prev_y is None:
                # Page break: don't force blank if continuing a sentence, handle in block builder
                blank_before = (p_idx > 0 and len(out_lines) > 0)
                page_break = (p_idx > 0)
            else:
                blank_before = (m["y0"] - prev_y) > blank_thresh
                page_break = False
            prev_y = m["y0"]

            dx = m["x0"] - base_x
            if dx >= 250:
                cat = "right"
            elif dx >= 115:
                cat = "paren" if (t.startswith("(") and (t.endswith(")") or len(t) < 35)) else "speaker"
            elif dx >= 38:
                if t.startswith("(") and t.endswith(")"):
                    cat = "paren"
                else:
                    cat = "dialogue"
            else:
                cat = "left"

            out_lines.append({
                "text": t,
                "cat": cat,
                "blank_before": blank_before,
                "page_break": page_break,
                "dx": dx,
            })

    return out_lines, None


def extract_lines_from_imsdb(html_path: Path):
    """Extract structured line dicts from an IMSDb HTML file."""
    raw_bytes = html_path.read_bytes()
    try:
        raw = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raw = raw_bytes.decode("cp1252", errors="replace")
    soup = BeautifulSoup(raw, "html.parser")
    body = soup.find("pre") or soup.find("td", class_="scrtext")
    if not body:
        tds = soup.find_all("td")
        if tds:
            body = max(tds, key=lambda x: len(x.get_text()))
    if not body:
        return None, "no_script_body"

    text = normalize_text(body.get_text())
    raw_lines = text.splitlines()[:450]  # First ~450 lines covers title page + several pages

    # Measure leading spaces of wide lines to find base_indent
    indents = []
    for rl in raw_lines:
        expanded = rl.expandtabs(8)
        stripped = expanded.strip()
        if len(stripped) >= 35:
            indents.append(len(expanded) - len(expanded.lstrip(" ")))
    if indents:
        indents.sort()
        base_indent = indents[max(0, int(len(indents) * 0.15))]
    else:
        base_indent = 0

    out_lines = []
    blank_pending = True
    for rl in raw_lines:
        expanded = rl.expandtabs(8)
        stripped = strip_revision_marks(re.sub(r"\s+", " ", expanded.strip()))
        if not stripped:
            blank_pending = True
            continue
        if re.match(r"^[-=_*]{4,}$", stripped):
            blank_pending = True
            continue
        if PAGE_NUM_RE.match(stripped):
            continue

        lead = len(expanded) - len(expanded.lstrip(" "))
        di = lead - base_indent

        if di >= 38:
            cat = "right"
        elif di >= 15:
            cat = "paren" if (stripped.startswith("(") and stripped.endswith(")")) else "speaker"
        elif di >= 5:
            if stripped.startswith("(") and stripped.endswith(")"):
                cat = "paren"
            else:
                cat = "dialogue"
        else:
            cat = "left"

        out_lines.append({
            "text": stripped,
            "cat": cat,
            "blank_before": blank_pending,
            "page_break": False,
            "dx": di,
        })
        blank_pending = False

    if len(out_lines) < 10:
        return None, "too_short"

    return out_lines, None


def looks_like_speaker_cue(text: str) -> bool:
    """Check if text is a plausible screenplay character/speaker cue."""
    t = text.strip()
    if not t or len(t) > 48:
        return False
    if SCENE_HEADING_RE.match(strip_scene_numbers(t)):
        return False
    if TRANSITION_ONLY_RE.match(t):
        return False
    if t.startswith("(") and t.endswith(")"):
        return False
    # Strip parenthetical extensions like (V.O.), (O.S.), (CONT'D), (in Japanese)
    base = re.sub(r"\s*\([^)]*\)", "", t).strip()
    if not base or len(base) > 35:
        return False
    # Must contain at least one letter, and almost all letters uppercase
    letters = [c for c in base if c.isalpha()]
    if not letters:
        return False
    upper_ratio = sum(1 for c in letters if c.isupper()) / len(letters)
    if upper_ratio < 0.9:
        return False
    # Shouldn't end with sentence punctuation (except honorifics/abbrevs)
    if base.endswith(("!", "?", ":", ";")):
        return False
    if base.endswith(".") and not ABBREV_END_RE.search(base):
        return False
    # Shouldn't have > 5 words
    if len(base.split()) > 5:
        return False
    return True


def is_all_caps_slugline(text: str) -> bool:
    """Short ALL-CAPS standalone line like 'DAWN. CRASHING SURF.' or 'SPACE.' or 'NEW ANGLE - AN RV'."""
    t = text.strip()
    if not t or len(t) > 65:
        return False
    letters = [c for c in t if c.isalpha()]
    if not letters:
        return False
    if any(c.islower() for c in letters):
        return False
    words = t.split()
    if len(words) <= 7:
        return True
    return False


def find_story_start_index(lines: list, title: str) -> int:
    """Find the index of the first story line, skipping title page and front matter."""
    title_norm = re.sub(r"[^a-z0-9]", "", title.lower())
    n = min(len(lines), 160)

    # First, find the last title-page metadata line within the first 50 lines
    # (before any scene heading or real prose)
    last_meta_idx = -1
    for i in range(min(len(lines), 60)):
        t = lines[i]["text"]
        t_clean = strip_scene_numbers(t)
        if SCENE_HEADING_RE.match(t_clean):
            return i
        if TRANSITION_ONLY_RE.match(t):
            # Transition like FADE IN: or SCREEN BLACK marks story start right after
            return i + 1
        # Check if this line is title-page metadata or an author-credit list (e.g. "Jim Abrahams, David Zucker & Jerry Zucker")
        t_norm = re.sub(r"[^a-z0-9]", "", t.lower())
        is_spaced_title = bool(re.match(r"^(?:[A-Z]\s+){3,}[A-Z]", t))
        is_author_list = bool(
            last_meta_idx >= 0
            and i <= last_meta_idx + 4
            and re.match(r"^[A-Z][a-zA-Z'\.\-]+(?:\s+[A-Z][a-zA-Z'\.\-]+)*(?:\s*(?:,|&|and)\s+[A-Z][a-zA-Z'\.\-]+(?:\s+[A-Z][a-zA-Z'\.\-]+)*)+$", t)
        )
        if (
            TITLE_PAGE_META_RE.search(t)
            or is_spaced_title
            or is_author_list
            or (title_norm and len(title_norm) >= 3 and (t_norm == title_norm or t_norm == title_norm + "pilot"))
            or re.match(r"^[\"']?[A-Z0-9\s:,\-'\"]{2,40}[\"']?$", t) and i <= 5 and not any(c.islower() for c in t)
        ):
            last_meta_idx = i
            continue
        # If we hit a real prose line (lowercase, >= 7 words, not meta)
        words = t.split()
        if len(words) >= 7 and any(c.islower() for c in t) and not TITLE_PAGE_META_RE.search(t):
            # If we already saw metadata, start here (or 1 line earlier if it's a slugline like SPACE.)
            if last_meta_idx >= 0:
                if i > last_meta_idx + 1 and is_all_caps_slugline(lines[i - 1]["text"]):
                    return i - 1
                return i
            # Even without metadata, if this is a clean prose line at the start of a PDF body page
            return i

    # If we saw metadata lines, start right after them
    if last_meta_idx >= 0:
        idx = last_meta_idx + 1
        # Skip short author name lines immediately following "Written by" / "by"
        while idx < n:
            t = lines[idx]["text"]
            if SCENE_HEADING_RE.match(strip_scene_numbers(t)):
                return idx
            if TRANSITION_ONLY_RE.match(t):
                return idx + 1
            if TITLE_PAGE_META_RE.search(t):
                idx += 1
                continue
            # Short centered/indented author/date/contact line
            if len(t.split()) <= 5 and lines[idx]["cat"] in ("dialogue", "speaker", "right") and not looks_like_speaker_cue(t):
                idx += 1
                continue
            break
        return idx

    return 0


def join_wrapped_lines(parts: list) -> str:
    """Join hard-wrapped screenplay lines cleanly."""
    if not parts:
        return ""
    out = parts[0].strip()
    for nxt in parts[1:]:
        nxt = nxt.strip()
        if not nxt:
            continue
        # Join hyphenated word break: "crystal-" + "like" -> "crystal-like"
        if out.endswith("-") and not out.endswith("--") and nxt and nxt[0].islower():
            out = out + nxt
        else:
            out = out + " " + nxt
    return re.sub(r"\s+", " ", out).strip()


def clean_speaker_name(raw_speaker: str) -> str:
    """Clean speaker cue: strip (CONT'D) and (MORE), preserve (V.O.) / (O.S.)."""
    s = re.sub(r"\s*\(\s*CONT['’]?D\s*\)", "", raw_speaker, flags=re.IGNORECASE)
    s = re.sub(r"\s*\(\s*MORE\s*\)", "", s, flags=re.IGNORECASE)
    s = re.sub(r"\s+", " ", s).strip()
    return s


def parse_lines_to_blocks(lines: list, title: str):
    """Parse structured lines into [{type, ...}] blocks for the first screenplay page."""
    if not lines:
        return [], "no_lines"

    start_idx = find_story_start_index(lines, title)
    body = lines[start_idx:]

    blocks = []
    i = 0
    n = len(body)

    while i < n:
        ln = body[i]
        txt = ln["text"].strip()

        # Skip transitions, page numbers, running headers, CONTINUED
        if not txt or TRANSITION_ONLY_RE.match(txt) or PAGE_NUM_RE.match(txt) or RUNNING_HEADER_RE.search(txt):
            i += 1
            continue
        if ln["cat"] == "right" and (txt.endswith(":") or TRANSITION_ONLY_RE.match(txt)):
            i += 1
            continue

        # 1. Explicit scene heading
        clean_hdg = strip_scene_numbers(txt)
        if SCENE_HEADING_RE.match(clean_hdg):
            blocks.append({"type": "heading", "text": clean_hdg})
            i += 1
            continue

        # 2. Dialogue block: speaker cue followed by parenthetical or dialogue
        is_speaker = False
        dial_dx = None
        if looks_like_speaker_cue(txt):
            if ln["cat"] in ("speaker", "dialogue"):
                if i + 1 < n:
                    nxt = body[i + 1]
                    nxt_txt = nxt["text"].strip()
                    if (
                        nxt["cat"] in ("dialogue", "paren")
                        or (nxt_txt.startswith("(") and nxt_txt.endswith(")"))
                        or (not nxt["blank_before"] and any(c.islower() for c in nxt_txt))
                    ):
                        is_speaker = True
                        dial_dx = nxt["dx"]
            elif ln["cat"] == "left" and i + 1 < n:
                # Poorly indented script: ALL-CAPS speaker immediately followed by dialogue without blank line
                nxt = body[i + 1]
                nxt_txt = nxt["text"].strip()
                if (
                    not nxt["blank_before"]
                    and not SCENE_HEADING_RE.match(strip_scene_numbers(nxt_txt))
                    and not TRANSITION_ONLY_RE.match(nxt_txt)
                    and (
                        nxt["cat"] in ("dialogue", "paren")
                        or (nxt_txt.startswith("(") and nxt_txt.endswith(")"))
                        or (any(c.islower() for c in nxt_txt) and ("(" in txt or nxt["dx"] >= ln["dx"] and nxt["dx"] > 0))
                    )
                ):
                    is_speaker = True
                    dial_dx = nxt["dx"]

        if is_speaker:
            speaker = clean_speaker_name(txt)
            i += 1
            # Consume one or more (parenthetical?, dialogue_lines) segments for this speaker
            cur_paren = None
            cur_dial = []

            def flush_dial():
                nonlocal cur_paren, cur_dial
                if cur_dial:
                    blk = {"type": "dialogue", "speaker": speaker, "text": join_wrapped_lines(cur_dial)}
                    if cur_paren:
                        blk["parenthetical"] = cur_paren
                    blocks.append(blk)
                    cur_paren = None
                    cur_dial = []

            while i < n:
                dl = body[i]
                dtxt = dl["text"].strip()
                if not dtxt:
                    i += 1
                    continue
                if TRANSITION_ONLY_RE.match(dtxt) or PAGE_NUM_RE.match(dtxt) or RUNNING_HEADER_RE.search(dtxt):
                    i += 1
                    continue
                if dl["blank_before"] and not dl["page_break"]:
                    if not cur_dial and not cur_paren and dl["cat"] in ("dialogue", "paren"):
                        pass
                    else:
                        break
                if SCENE_HEADING_RE.match(strip_scene_numbers(dtxt)):
                    break
                if dl["cat"] == "right":
                    break
                if dl["cat"] == "left" and not (dtxt.startswith("(") and dtxt.endswith(")")):
                    # Allow low-indent dialogue if it matches the detected dial_dx (> 0)
                    if not (dial_dx is not None and dial_dx > 0 and dl["dx"] >= dial_dx):
                        break
                if dl["cat"] == "speaker" and looks_like_speaker_cue(dtxt):
                    if clean_speaker_name(dtxt) == speaker and ("CONT" in dtxt.upper() or dl["page_break"]):
                        i += 1
                        continue
                    break

                # Parenthetical line
                if dl["cat"] == "paren" or (dtxt.startswith("(") and dtxt.endswith(")")):
                    if cur_dial:
                        flush_dial()
                    p_parts = [dtxt]
                    while not dtxt.endswith(")") and i + 1 < n and not body[i + 1]["blank_before"]:
                        i += 1
                        dtxt = body[i]["text"].strip()
                        p_parts.append(dtxt)
                    cur_paren = join_wrapped_lines(p_parts)
                    i += 1
                    continue

                # Dialogue text line
                cur_dial.append(dtxt)
                i += 1

            flush_dial()
            continue

        # 3. Short ALL-CAPS standalone mini-slugline (e.g. 'DAWN. CRASHING SURF.', 'SPACE.', 'NEW ANGLE - AN RV')
        # Exception: if the next line starts with a lowercase letter (e.g. 'CITY OF ANGELS' / 'lies spread out...'),
        # treat this ALL-CAPS line as the start of an action sentence instead of a heading!
        next_is_lowercase_cont = False
        if i + 1 < n:
            nxt_t = body[i + 1]["text"].strip()
            if nxt_t and nxt_t[0].islower() and body[i + 1]["cat"] == "left":
                next_is_lowercase_cont = True

        if (
            is_all_caps_slugline(txt)
            and not next_is_lowercase_cont
            and (i + 1 >= n or body[i + 1]["blank_before"] or SCENE_HEADING_RE.match(strip_scene_numbers(body[i + 1]["text"])))
        ):
            blocks.append({"type": "heading", "text": txt})
            i += 1
            continue

        # 4. Action paragraph: join consecutive non-blank lines (and lowercase continuations / mid-sentence wraps across page breaks or centered cards)
        act_parts = [txt]
        i += 1
        while i < n:
            al = body[i]
            atxt = al["text"].strip()
            if not atxt:
                i += 1
                continue
            if TRANSITION_ONLY_RE.match(atxt) or PAGE_NUM_RE.match(atxt) or RUNNING_HEADER_RE.search(atxt):
                if act_parts[-1].endswith((".", "!", "?", '"', "'")):
                    break
                i += 1
                continue
            prev_ends_terminal = bool(re.search(r'[.!?]["\'\)\]]*$', act_parts[-1].strip()))
            is_lower_cont = bool(atxt and atxt[0].islower())
            if al["blank_before"] and not al["page_break"]:
                # Allow joining ALL-CAPS lead-in with immediate lowercase continuation (e.g. "CITY OF ANGELS" + "lies spread out...")
                if not (len(act_parts) == 1 and is_all_caps_slugline(act_parts[0]) and is_lower_cont and al["cat"] == "left"):
                    break
            if al["page_break"] and prev_ends_terminal:
                break
            if SCENE_HEADING_RE.match(strip_scene_numbers(atxt)):
                break
            if looks_like_speaker_cue(atxt) and i + 1 < n and body[i + 1]["cat"] in ("dialogue", "paren"):
                break
            # Allow non-left cat ONLY if continuing an unfinished sentence (e.g. centered title card wrap like King's Speech)
            if al["cat"] != "left":
                if not (not prev_ends_terminal and not al["blank_before"] and (is_lower_cont or len(atxt.split()) <= 4)):
                    break
            act_parts.append(atxt)
            i += 1

        para = join_wrapped_lines(act_parts)
        # Strip leading inline transition prefixes like "OVER BLACK. Low volume..." or "FADE IN: ..."
        para = re.sub(
            r"^(?:OVER\s+BLACK|IN\s+BLACK|ON\s+BLACK|BLACK\s+SCREEN|SCREEN\s+BLACK|FADE\s+IN|OPEN\s+ON)[.:—\-]+\s+",
            "",
            para,
            flags=re.IGNORECASE,
        ).strip()
        if para:
            blocks.append({"type": "action", "text": para})

        # Stop parsing once we have plenty of blocks (> 400 words)
        if count_blocks_words(blocks) > 420:
            break

    # Drop any leading boilerplate / legal-notice / script-note blocks before the story starts
    BOILERPLATE_BLOCK_RE = re.compile(
        r"(?:"
        r"\bno\s+portion\s+(?:of\s+this\s+script\s+)?may\s+be\b|"
        r"\bconfidential\s+and\s+proprietary\b|"
        r"\bintended\s+solely\s+for\s+use\s+by\b|"
        r"\bprior\s+written\s+consent\b|"
        r"\bfor\s+educational\s+(?:use|purposes)\s+only\b|"
        r"\b(?:early|unproduced|first|second|final|shooting|production)\s+draft\b|"
        r"\bwith\s+revision\s*#?\d|\bissued\s+to\s+production\b|"
        r"\bthis\s+script\s+was\s+transcribed\b|"
        r"\bwork-in-progress\b.*\btranscript\b|"
        r"^\s*(?:writer'?s?\s+|author'?s?\s+)?note\s*:|"
        r"\bthis\s+(?:movie|film|script)\s+is\s+dedicated\s+to\b|"
        r"\(\s*(?:19|20)\d{2}\s*\)\s+by\s+[A-Z]|"
        r"\ball\s+rights\s+reserved\b"
        r")",
        re.IGNORECASE,
    )
    while blocks and blocks[0]["type"] == "action" and BOILERPLATE_BLOCK_RE.search(blocks[0]["text"]):
        blocks.pop(0)

    # Trim to ~1 screenplay page (target 180-260 words)
    page_blocks = slice_first_page(blocks)
    return page_blocks, None


def count_block_words(blk: dict) -> int:
    if blk["type"] == "dialogue":
        w = len(blk["text"].split())
        if blk.get("parenthetical"):
            w += len(blk["parenthetical"].split())
        return w
    return len(blk["text"].split())


def count_blocks_words(blocks: list) -> int:
    return sum(count_block_words(b) for b in blocks)


def slice_first_page(blocks: list) -> list:
    """Keep blocks from start of story through roughly 1 screenplay page (180-260 words)."""
    kept = []
    total = 0
    for blk in blocks:
        bw = count_block_words(blk)
        if total >= 180:
            # Already in target zone; only add next block if it keeps us <= 270
            if total + bw <= 270:
                kept.append(blk)
                total += bw
            else:
                break
        else:
            # Haven't reached 180 yet; avoid a single massive block blowing past 340 if we already have >= 150
            if total >= 150 and total + bw > 320:
                break
            kept.append(blk)
            total += bw

    # Drop trailing dangling headings if we still have >= 150 words
    while kept and kept[-1]["type"] == "heading" and count_blocks_words(kept[:-1]) >= 150:
        kept.pop()

    return kept


def split_sentences(text: str) -> list:
    """Split a paragraph into sentences, respecting common abbreviations and ellipses."""
    if not text:
        return []
    # Protect abbreviations by replacing their period temporarily
    protected = re.sub(
        r"\b(Mr|Mrs|Ms|Dr|Prof|Sgt|Lt|Capt|Gen|Col|Maj|Det|Rev|St|Jr|Sr|vs|etc|Inc|Ltd|Co|U\.S|a\.m|p\.m|e\.g|i\.e)\.",
        r"\1<DOT>",
        text,
        flags=re.IGNORECASE,
    )
    # Protect initials like "J. K. Rowling" or "D.C."
    protected = re.sub(r"\b([A-Z])\.(?=\s*[A-Z]\.)", r"\1<DOT>", protected)
    protected = re.sub(r"\b([A-Z])\.(?=\s+[A-Z][a-z])", r"\1<DOT>", protected)
    # Protect ellipses when followed by lowercase
    protected = re.sub(r"\.\.\.(?=\s+[a-z])", "<ELLIPSIS>", protected)

    parts = re.split(r'(?<=[.!?])["\'\)\]]*\s+(?=[A-Z"\'\(\[]|\d)', protected)
    sentences = []
    for p in parts:
        s = p.replace("<DOT>", ".").replace("<ELLIPSIS>", "...").strip()
        if s:
            sentences.append(s)
    return sentences


def validate_opening(blocks: list) -> tuple:
    """
    Validate quality gates:
      - at least 2 non-heading blocks
      - first real sentence of 4+ words
      - first page of 150+ words
      - no encoding/title-page garbage
    Returns (is_valid, drop_reason).
    """
    if not blocks:
        return False, "no_blocks"

    non_heading = [b for b in blocks if b["type"] in ("action", "dialogue")]
    if len(non_heading) < 2:
        return False, "fewer_than_2_non_heading_blocks"

    total_words = count_blocks_words(blocks)
    if total_words < 150:
        return False, "under_150_words"

    first_blk = non_heading[0]
    first_text = first_blk["text"]
    sents = split_sentences(first_text)
    if not sents:
        return False, "no_first_sentence"

    first_sent = sents[0].strip()
    first_sent_words = [w for w in re.findall(r"[A-Za-z0-9']+", first_sent) if any(c.isalnum() for c in w)]
    if len(first_sent_words) < 4:
        return False, "first_sentence_under_4_words"

    # First sentence must end with real terminal punctuation (not truncated mid-clause)
    if not re.search(r'[.!?]["\'\)\]]*$', first_sent):
        return False, "truncated_first_sentence"

    # Check for encoding / CID / spaced-letter garbage
    all_text = " ".join(b["text"] for b in non_heading)
    if "(cid:" in all_text.lower():
        return False, "pdf_cid_garbage"

    non_ascii = sum(1 for c in all_text if ord(c) > 127)
    if len(all_text) > 0 and (non_ascii / len(all_text)) > 0.12:
        return False, "non_english_or_encoding_garbage"

    all_words = all_text.split()
    single_char_ratio = sum(1 for w in all_words if len(w) == 1 and w.lower() not in ("a", "i")) / max(1, len(all_words))
    if single_char_ratio > 0.20:
        return False, "spaced_character_garbage"

    # Check if still stuck on title page / legal boilerplate
    first_low = first_text.lower()
    if any(k in first_low for k in ("written by", "screenplay by", "teleplay by", "all rights reserved", "copyright ©", "shooting script")):
        return False, "title_page_leak"

    return True, None


def is_ocr_garbage(blocks: list, dictionary: set) -> bool:
    """Detect badly OCR'd PDFs where many lowercase prose words aren't real English words."""
    non_heading = [b["text"] for b in blocks if b["type"] in ("action", "dialogue")]
    text = " ".join(non_heading)
    low_words = re.findall(r"\b[a-z]{4,}\b", text)
    if len(low_words) < 25:
        return False
    bad = sum(1 for w in low_words if not is_in_dictionary(w, dictionary))
    return (bad / len(low_words)) > 0.30


# =============================================================================
# PHASE 3: PROPER NOUN REDACTION BUILDER
# =============================================================================

GENERIC_ROLES = {
    "man", "men", "woman", "women", "boy", "boys", "girl", "girls", "kid", "kids",
    "child", "children", "baby", "babies", "guy", "guys", "person", "people",
    "voice", "voices", "narrator", "announcer", "newscaster", "anchor", "reporter",
    "host", "guest", "crowd", "all", "both", "everyone", "everybody", "someone",
    "somebody", "stranger", "passerby", "bystander", "guard", "guards", "security",
    "cop", "cops", "police", "officer", "officers", "agent", "agents", "detective",
    "sheriff", "deputy", "trooper", "soldier", "soldiers", "pilot", "captain",
    "sergeant", "lieutenant", "general", "colonel", "major", "private", "corporal",
    "admiral", "commander", "chief", "boss", "leader", "doctor", "nurse", "paramedic",
    "medic", "patient", "surgeon", "dentist", "therapist", "lawyer", "attorney",
    "judge", "bailiff", "juror", "witness", "clerk", "cashier", "teller", "waiter",
    "waitress", "server", "bartender", "barista", "chef", "cook", "baker", "butcher",
    "driver", "cabbie", "chauffeur", "trucker", "passenger", "commuter", "rider",
    "cyclist", "stewardess", "attendant", "receptionist", "secretary", "assistant",
    "manager", "director", "producer", "editor", "writer", "teacher", "professor",
    "principal", "dean", "student", "pupil", "coach", "referee", "umpire", "player",
    "fan", "spectator", "priest", "pastor", "minister", "rabbi", "monk", "nun",
    "bishop", "father", "mother", "mom", "dad", "mommy", "daddy", "parent", "parents",
    "son", "daughter", "brother", "sister", "uncle", "aunt", "cousin", "grandma",
    "grandpa", "grandmother", "grandfather", "wife", "husband", "fiance", "boyfriend",
    "girlfriend", "lover", "friend", "neighbor", "landlord", "tenant", "owner",
    "customer", "client", "shopper", "buyer", "seller", "vendor", "dealer", "thief",
    "robber", "burglar", "mugger", "killer", "assassin", "hitman", "sniper", "gangster",
    "mobster", "thug", "goon", "henchman", "prisoner", "inmate", "convict", "captive",
    "hostage", "victim", "suspect", "fugitive", "spy", "hacker", "scientist", "engineer",
    "technician", "mechanic", "plumber", "janitor", "maid", "butler", "housekeeper",
    "gardener", "farmer", "rancher", "cowboy", "hunter", "fisherman", "sailor", "pirate",
    "knight", "king", "queen", "prince", "princess", "duke", "lord", "lady", "servant",
    "slave", "peasant", "villager", "citizen", "resident", "worker", "employee", "intern",
    "executive", "president", "mayor", "senator", "governor", "congressman", "ambassador",
    "spokesman", "operator", "dispatcher", "caller", "listener", "viewer", "reader",
    "old", "young", "little", "big", "tall", "short", "fat", "thin", "bald", "bearded",
    "blonde", "blond", "brunette", "redhead", "elderly", "teenage", "teen", "senior",
    "junior", "first", "second", "third", "male", "female", "black", "white", "brown",
    "grey", "gray", "dark", "pale", "perky", "gruff", "nervous", "angry", "scared",
    "tired", "drunk", "homeless", "dead", "wounded", "injured", "masked", "hooded",
    "armed", "uniformed", "plainclothes", "undercover", "lead", "head", "main", "other",
    "another", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "clown", "clowns", "teenager", "youth", "figure", "shadow", "creature",
    "monster", "alien", "robot", "android", "ghost", "spirit", "voiceover", "radio",
    "tv", "intercom", "phone", "computer", "speaker", "crowd", "group", "team",
}

HONORIFICS = {
    "mr", "mrs", "ms", "miss", "dr", "prof", "sgt", "lt", "capt", "gen", "col",
    "maj", "det", "rev", "sir", "lord", "lady", "st", "saint", "jr", "sr", "ii", "iii", "iv",
}

SCREENPLAY_STOPWORDS = {
    "int", "ext", "day", "night", "morning", "evening", "afternoon", "dawn", "dusk",
    "noon", "midnight", "later", "continuous", "cont", "same", "moments", "flashback",
    "flashforward", "present", "past", "future", "super", "chyron", "title", "card",
    "subtitle", "establishing", "intercut", "angle", "close", "wide", "tight", "medium",
    "insert", "pov", "cu", "ecu", "mcu", "bg", "fg", "os", "vo", "oc", "sfx", "vfx",
    "mos", "contd", "more", "cut", "fade", "dissolve", "smash", "match", "wipe", "pan",
    "tilt", "zoom", "track", "push", "pull", "dolly", "crane", "steadicam", "handheld",
    "freeze", "frame", "slow", "motion", "slo", "mo", "beat", "pause", "silence",
    "black", "white", "screen", "camera", "lens", "shot", "scene", "act", "teaser",
    "prologue", "epilogue", "end", "back", "over", "into", "onto", "from", "off",
    "then", "now", "here", "there", "outside", "inside", "above", "below", "through",
}

NON_PROPER_ACRONYMS = {
    "suv", "tv", "dj", "id", "ok", "okay", "vip", "atm", "dna", "rna", "gps", "icu",
    "er", "pa", "ac", "bc", "ad", "am", "pm", "mph", "kph", "rpm", "led", "lcd",
    "vhs", "dvd", "cd", "pc", "wifi", "usb", "sim", "pin", "pdf", "html", "http", "sms",
    "bbq", "diy", "faq", "rsvp", "asap", "tbd", "tba", "aka", "eta", "btw", "omg", "wtf",
    "lol", "fyi", "rip", "mia", "pow", "doa", "emt", "cpr", "iv", "bp", "iq", "eq",
    "ph", "uv", "ir", "fm", "hd", "sd", "ar", "vr", "ai", "pr", "hr", "vp", "ceo",
    "cfo", "cto", "coo", "md", "phd", "ba", "bs", "ma", "llc", "inc", "ltd", "corp",
    "ave", "blvd", "rd", "ln", "ct", "pl", "pkwy", "hwy", "apt", "ste", "fl", "bldg",
    "no", "nos", "vol", "ch", "pp", "vs", "etc", "eg", "ie", "rv", "atv",
}

COMMON_PLACE_NOUNS = {
    "castle", "bank", "street", "road", "room", "house", "building", "tower", "bridge",
    "park", "school", "college", "university", "hospital", "station", "airport", "hotel",
    "motel", "bar", "cafe", "restaurant", "diner", "club", "church", "temple", "palace",
    "island", "mountain", "river", "lake", "ocean", "sea", "beach", "forest", "desert",
    "valley", "canyon", "hill", "hills", "city", "town", "village", "county", "state",
    "country", "nation", "republic", "empire", "kingdom", "army", "navy", "military",
    "force", "forces", "police", "department", "bureau", "agency", "office", "committee",
    "council", "court", "center", "centre", "institute", "foundation", "museum", "library",
    "theater", "theatre", "arena", "stadium", "square", "plaza", "avenue", "boulevard",
    "highway", "freeway", "alley", "lane", "drive", "way", "space", "air", "land", "star",
    "moon", "sun", "earth", "world", "door", "window", "floor", "wall", "roof", "car",
    "truck", "bus", "train", "plane", "ship", "boat", "gun", "pistol", "rifle", "knife",
    "sword", "mask", "suit", "coat", "hat", "bag", "box", "sign", "phone", "screen",
    "table", "chair", "bed", "desk", "light", "fire", "water", "blood", "music", "song",
    "voice", "sound", "sandcastle", "convoy", "vista",
}

TITLE_FUNCTION_WORDS = {
    "the", "a", "an", "of", "in", "on", "at", "to", "for", "with", "by", "from", "and",
    "or", "but", "nor", "so", "yet", "is", "are", "was", "were", "be", "been", "being",
    "it", "its", "his", "her", "my", "our", "your", "their", "this", "that", "these",
    "those", "vs", "part", "chapter", "episode", "vol", "volume", "into", "onto", "over",
    "under", "out", "up", "down", "off", "about", "as", "not", "no", "all", "one", "two",
    "three", "four", "five", "who", "what", "where", "when", "why", "how", "we", "you",
    "he", "she", "they", "me", "him", "us", "them", "if", "than", "then",
}

CONTRACTIONS = {
    "don't", "can't", "won't", "isn't", "aren't", "wasn't", "weren't", "haven't",
    "hasn't", "hadn't", "wouldn't", "couldn't", "shouldn't", "didn't", "doesn't",
    "that's", "there's", "here's", "what's", "who's", "where's", "when's", "how's",
    "he's", "she's", "it's", "we're", "they're", "you're", "we've", "they've", "you've",
    "we'll", "they'll", "you'll", "he'll", "she'll", "it'll", "he'd", "she'd", "they'd",
    "we'd", "you'd", "let's", "ain't", "y'all", "i'm", "i've", "i'll", "i'd", "ma'am",
    "o'clock", "c'mon", "gonna", "wanna", "gotta", "kinda", "sorta", "ya", "yeah", "yep",
    "nope", "nah", "uh", "um", "hmm", "huh", "hey", "hi", "hello", "bye", "ok", "okay",
    "oh", "ah", "aw", "ow", "ugh", "whoa", "wow", "yay", "shh", "psst", "ha", "haha",
}

# Days, months, holidays, seasons — never redact unless part of the title
DAYS_MONTHS_HOLIDAYS = {
    "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december",
    "christmas", "thanksgiving", "halloween", "easter", "valentine", "valentines",
    "hanukkah", "chanukah", "passover", "diwali", "kwanzaa", "ramadan", "yule",
    "anniversary", "birthday", "eve", "holiday", "holidays", "season", "seasons",
    "spring", "summer", "autumn", "fall", "winter", "weekend", "weekday",
}

# Dialect / contraction / interjection tokens that aren't in dictionary.txt
DIALECT_NON_PROPER = {
    "jes", "sump'n", "sumpn", "where're", "what're", "who're", "how're", "when're",
    "why're", "there're", "that'll", "this'll", "who'll", "what'll", "there'll",
    "who've", "what've", "would've", "could've", "should've", "might've", "must've",
    "who'd", "what'd", "where'd", "how'd", "why'd", "that'd", "there'd", "it'd",
    "y'all", "ya'll", "c'mon", "gonna", "wanna", "gotta", "kinda", "sorta", "outta",
    "lotta", "dunno", "ain't", "nothin", "somethin", "doin", "goin", "comin", "lookin",
    "talkin", "walkin", "runnin", "gettin", "makin", "takin", "givin", "sayin", "playin",
    "tryin", "cryin", "dyin", "lyin", "buyin", "flyin", "workin", "thinkin", "feel'n",
    "ohhh", "oooh", "ooooh", "ahhh", "aaah", "uhhh", "ummm", "hmmm", "shhh", "yeahhh",
    "yea", "yep", "yup", "nope", "nah", "uh-huh", "mm-hmm", "ugh", "whoa", "woah",
    "geez", "jeez", "sheesh", "whew", "phew", "yikes", "oops", "whoops", "ouch", "oww",
    "heh", "meh", "bleh", "psst", "tsk", "pfft", "grrr", "argh", "aargh",
}

# Hyphenated descriptor prefixes/suffixes that are ordinary compounds, not proper nouns
HYPHEN_COMMON_PREFIXES = {
    "pre", "post", "mid", "re", "non", "un", "semi", "anti", "sub", "over", "under",
    "self", "half", "full", "well", "ill", "all", "ex", "co", "multi", "mini", "micro",
    "macro", "ultra", "super", "hyper", "auto", "counter", "cross", "double", "triple",
    "single", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten",
    "middle", "upper", "lower", "inner", "outer", "near", "far", "high", "low", "long",
    "short", "old", "new", "young", "big", "small", "dark", "light", "bright", "pale",
    "red", "blue", "green", "black", "white", "grey", "gray", "brown", "gold", "silver",
    "yellow", "orange", "pink", "purple", "blond", "blonde",
}

HYPHEN_COMMON_SUFFIXES = {
    "aged", "shaped", "tinted", "colored", "coloured", "like", "looking", "style",
    "styled", "old", "year", "years", "foot", "feet", "inch", "inches", "story", "storey",
    "piece", "way", "sided", "handed", "eyed", "haired", "skinned", "faced", "legged",
    "bodied", "minded", "hearted", "headed", "necked", "backed", "bellied", "footed",
    "covered", "filled", "lined", "coated", "stained", "streaked", "rimmed", "framed",
    "mounted", "powered", "driven", "built", "made", "born", "bred", "raised", "worn",
    "out", "up", "down", "in", "off", "on", "over", "back", "through", "to", "by",
}

# Major places/names that happen to be valid Scrabble words in dictionary.txt
SCRABBLE_PROPER_PLACES = {
    "paris", "china", "turkey", "jordan", "georgia", "peru", "chile", "mali", "chad",
    "lima", "york", "phoenix", "mesa", "fargo", "buffalo", "jersey", "virginia",
    "carolina", "dakota", "montana", "maine", "indiana", "florida", "nevada", "utah",
    "idaho", "ohio", "iowa", "texas", "alaska", "hawaii", "rome", "berlin", "moscow",
    "tokyo", "seoul", "cairo", "dubai", "miami", "vegas", "boston", "seattle", "denver",
    "dallas", "austin", "atlanta", "detroit", "chicago", "brooklyn", "manhattan", "queens",
    "bronx", "hollywood", "malibu", "compton", "harlem", "washington", "oregon",
    "colorado", "kansas", "alabama", "louisiana", "missouri", "maryland", "delaware",
    "vermont", "wyoming", "nebraska", "oklahoma", "arkansas", "kentucky", "tennessee",
    "mississippi", "wisconsin", "minnesota", "michigan", "illinois", "pennsylvania",
    "massachusetts", "connecticut", "london", "england", "france", "germany", "italy",
    "spain", "russia", "japan", "korea", "india", "mexico", "canada", "brazil", "egypt",
    "greece", "ireland", "scotland", "wales", "australia", "africa", "europe", "asia",
    "america", "angeles", "francisco", "diego", "vegas", "orleans",
}


def is_contraction_or_dialect(w_low: str) -> bool:
    if w_low in CONTRACTIONS or w_low in DIALECT_NON_PROPER:
        return True
    if re.search(r"(?:'re|'ve|'ll|'d|n't|'n|in')$", w_low):
        return True
    return False


def is_ordinary_hyphenated_compound(w_clean: str, dictionary: set) -> bool:
    """Return True if a hyphenated word is an ordinary descriptor (Pre-dawn, Middle-aged, RED-tinted, Chicken-shaped)."""
    if "-" not in w_clean:
        return False
    parts = [p for p in w_clean.split("-") if p]
    if len(parts) < 2:
        return True
    lows = [p.lower() for p in parts]
    # Common descriptor prefix or suffix (e.g. Pre-dawn, Middle-aged, RED-tinted, Chicken-shaped)
    if lows[0] in HYPHEN_COMMON_PREFIXES or lows[-1] in HYPHEN_COMMON_SUFFIXES:
        return True
    # If all parts are ordinary dictionary words (e.g. "twenty-two", "close-up", "well-known")
    if all(is_in_dictionary(p, dictionary) or p.isdigit() for p in lows):
        # Exception: genuine hyphenated proper names where BOTH parts are Title Case & neither is a common descriptor
        # (e.g. "Spider-Man", "X-Men", "Trans-Am") -> keep if it's a known non-dict or title/char word
        return True
    return False


def load_wordlists():
    common = set()
    if COMMON_WORDS_PATH.exists():
        common = {w.strip().lower() for w in COMMON_WORDS_PATH.read_text().splitlines() if w.strip()}
    dictionary = set()
    if DICTIONARY_PATH.exists():
        dictionary = {w.strip().lower() for w in DICTIONARY_PATH.read_text().splitlines() if w.strip()}
    return common, dictionary


def is_in_dictionary(word_low: str, dictionary: set) -> bool:
    if word_low in dictionary or word_low in CONTRACTIONS or word_low in DIALECT_NON_PROPER:
        return True
    # Possessive / plural / verb inflection check
    base = re.sub(r"'s$", "", word_low)
    if base in dictionary:
        return True
    if base.endswith("s") and len(base) > 3 and base[:-1] in dictionary:
        return True
    if base.endswith("es") and len(base) > 4 and base[:-2] in dictionary:
        return True
    if base.endswith("ed") and len(base) > 4 and (base[:-2] in dictionary or base[:-1] in dictionary):
        return True
    if base.endswith("ing") and len(base) > 5 and (base[:-3] in dictionary or (base[:-3] + "e") in dictionary):
        return True
    if "-" in base:
        parts = [p for p in base.split("-") if p]
        if parts and all(p in dictionary or p.isdigit() for p in parts):
            return True
    return False


def build_redaction_list(
    blocks: list,
    title: str,
    common_words: set,
    dictionary: set,
    tmdb_char_tokens: set = None,
    full_script_text: str = "",
) -> list:
    """
    Build exact case-insensitive whole-word redaction strings for the first page.
    Rule of thumb:
      - Must be a character name, place, brand/org, or distinctive title word.
      - Days, months, holidays, hyphenated ordinary compounds, contractions/dialect,
        and words found lowercase elsewhere in the script or in dictionary.txt as common words
        are NOT redacted unless they are part of the title (or a confirmed character/place name).
    """
    tmdb_char_tokens = tmdb_char_tokens or set()
    candidates = {}  # lower -> preferred display casing

    # Full page text
    all_page_texts = []
    for b in blocks:
        if b["type"] == "dialogue":
            all_page_texts.append(b["speaker"])
            if b.get("parenthetical"):
                all_page_texts.append(b["parenthetical"])
            all_page_texts.append(b["text"])
        else:
            all_page_texts.append(b["text"])
    full_page_str = "\n".join(all_page_texts)

    # Collect words that appear strictly lowercase on page 1 or in the first ~15k chars of the script
    # (strong proof that a word is used as an ordinary common noun/verb/adjective)
    lowercase_sample = full_page_str + "\n" + (full_script_text[:15000] if full_script_text else "")
    lowercase_in_script = set(re.findall(r"\b[a-z]{2,}\b", lowercase_sample))

    # Distinctive words from the title (ALWAYS allowed to be redacted if present on page 1)
    title_words_low = set()
    for tok in re.findall(r"[A-Za-z][A-Za-z'\-]*", title):
        tok_clean = re.sub(r"'s$", "", tok, flags=re.IGNORECASE)
        low = tok_clean.lower()
        if len(low) >= 3 and low not in TITLE_FUNCTION_WORDS and low not in common_words:
            title_words_low.add(low)

    def add_term(term: str, is_title_word: bool = False, is_confirmed_char: bool = False):
        t = re.sub(r"^[^A-Za-z0-9]+|[^A-Za-z0-9]+$", "", term)
        t = re.sub(r"'s$", "", t, flags=re.IGNORECASE)
        if not t or len(t) < 2 or t.isdigit():
            return
        low = t.lower()
        if low in common_words or low in HONORIFICS or low in ("i", "a", "an"):
            return
        if not is_title_word:
            if low in DAYS_MONTHS_HOLIDAYS:
                return
            if is_contraction_or_dialect(low):
                return
            if "-" in t and is_ordinary_hyphenated_compound(t, dictionary):
                return
            # If the word appears lowercase elsewhere in the script, do NOT redact
            # unless it's a confirmed character name or major place
            if low in lowercase_in_script and not is_confirmed_char and low not in SCRABBLE_PROPER_PLACES:
                return
        if low not in candidates:
            candidates[low] = t

    # 1. Title's distinctive words (if present on page 1)
    for tok in re.findall(r"[A-Za-z][A-Za-z'\-]*", title):
        tok_clean = re.sub(r"'s$", "", tok, flags=re.IGNORECASE)
        low = tok_clean.lower()
        if low in title_words_low and re.search(rf"\b{re.escape(low)}\b", full_page_str, flags=re.IGNORECASE):
            add_term(tok_clean, is_title_word=True)

    # 2. Confirmed TMDB top-10 character names appearing on page 1
    for tok_low in tmdb_char_tokens:
        if tok_low in GENERIC_ROLES or tok_low in common_words or tok_low in DAYS_MONTHS_HOLIDAYS:
            continue
        # Only redact if it appears capitalized or ALL-CAPS on page 1 (or if it's non-dictionary)
        m = re.search(rf"\b([A-Z][A-Za-z'\-]*)\b", full_page_str)
        for cm in re.finditer(rf"\b{re.escape(tok_low)}\b", full_page_str, flags=re.IGNORECASE):
            matched_str = cm.group(0)
            if matched_str[0].isupper() or not is_in_dictionary(tok_low, dictionary):
                add_term(matched_str.capitalize() if matched_str.isupper() else matched_str, is_confirmed_char=True)
                break

    # 3. Dialogue speaker names (excluding generic roles, honorifics, dictionary common words used lowercase)
    speaker_names_low = set()
    for b in blocks:
        if b["type"] != "dialogue":
            continue
        spk = re.sub(r"\([^)]*\)", "", b["speaker"]).strip()
        for tok in re.split(r"[\s/&,\-]+", spk):
            tok_clean = re.sub(r"[^A-Za-z']", "", tok)
            tok_clean = re.sub(r"'s$", "", tok_clean, flags=re.IGNORECASE)
            low = tok_clean.lower()
            if len(low) < 2:
                continue
            if (
                low in GENERIC_ROLES
                or low in HONORIFICS
                or low in SCREENPLAY_STOPWORDS
                or low in COMMON_PLACE_NOUNS
                or low in DAYS_MONTHS_HOLIDAYS
                or low in common_words
                or low in TITLE_FUNCTION_WORDS
            ):
                continue
            # If speaker token is a common dictionary word AND appears lowercase in prose, skip unless in TMDB chars
            if low in lowercase_in_script and is_in_dictionary(low, dictionary) and low not in tmdb_char_tokens:
                continue
            speaker_names_low.add(low)
            add_term(tok_clean.capitalize() if tok_clean.isupper() else tok_clean, is_confirmed_char=True)

    # 4. Character introduction patterns in action text: "ANDY DUFRESNE, mid-20's" / "BOB, 45"
    char_intro_re = re.compile(
        r"\b([A-Z][A-Z']+(?:\s+[A-Z][A-Z']+){0,2})\s*,?\s*(?:\(?\d{1,2}s?\)?|(?:early|mid|late)[-\s]\d{2}'?s?|(?:twenties|thirties|forties|fifties|sixties|seventies|eighties|teens))\b",
        re.IGNORECASE,
    )
    for b in blocks:
        if b["type"] != "action":
            continue
        for m in char_intro_re.finditer(b["text"]):
            phrase = m.group(1)
            if not all(w[0].isupper() for w in phrase.split()):
                continue
            for w in phrase.split():
                w_clean = re.sub(r"'s$", "", w, flags=re.IGNORECASE)
                low = w_clean.lower()
                if (
                    low in GENERIC_ROLES
                    or low in HONORIFICS
                    or low in SCREENPLAY_STOPWORDS
                    or low in COMMON_PLACE_NOUNS
                    or low in DAYS_MONTHS_HOLIDAYS
                    or low in common_words
                    or low in TITLE_FUNCTION_WORDS
                ):
                    continue
                if low in lowercase_in_script and is_in_dictionary(low, dictionary) and low not in tmdb_char_tokens:
                    continue
                add_term(w_clean.capitalize() if w_clean.isupper() else w_clean, is_confirmed_char=True)

    # 5. Scan headings, action & dialogue for non-dictionary proper nouns and known places
    for b in blocks:
        if b["type"] == "heading":
            for tok in re.findall(r"[A-Za-z][A-Za-z'\-]*", b["text"]):
                tok_clean = re.sub(r"'s$", "", tok, flags=re.IGNORECASE)
                low = tok_clean.lower()
                if (
                    len(low) < 2
                    or low in SCREENPLAY_STOPWORDS
                    or low in GENERIC_ROLES
                    or low in COMMON_PLACE_NOUNS
                    or low in NON_PROPER_ACRONYMS
                    or low in DAYS_MONTHS_HOLIDAYS
                    or low in common_words
                ):
                    continue
                if low in SCRABBLE_PROPER_PLACES or not is_in_dictionary(low, dictionary):
                    add_term(tok_clean.capitalize() if tok_clean.isupper() else tok_clean)
            continue

        texts_to_scan = [b["text"]]
        if b.get("parenthetical"):
            texts_to_scan.append(b["parenthetical"])

        for txt in texts_to_scan:
            for sent in split_sentences(txt):
                tokens = list(re.finditer(r"[A-Za-z][A-Za-z'\-]*", sent))
                for idx, m in enumerate(tokens):
                    raw_w = m.group(0)
                    w_clean = re.sub(r"'s$", "", raw_w, flags=re.IGNORECASE)
                    low = w_clean.lower()
                    if (
                        len(low) < 2
                        or low in common_words
                        or low in HONORIFICS
                        or low in DAYS_MONTHS_HOLIDAYS
                        or is_contraction_or_dialect(low)
                    ):
                        continue
                    if "-" in w_clean and is_ordinary_hyphenated_compound(w_clean, dictionary):
                        continue

                    prefix = sent[: m.start()]
                    is_sent_start = (idx == 0) or bool(re.search(r'(?:[.!?]["\'\)]*|--|:|["\(\[])\s*$', prefix))

                    # Case A: ALL-CAPS word (len >= 2)
                    if w_clean.isupper() and len(w_clean) >= 2:
                        if (
                            low in SCREENPLAY_STOPWORDS
                            or low in GENERIC_ROLES
                            or low in NON_PROPER_ACRONYMS
                            or low in TITLE_FUNCTION_WORDS
                            or low in COMMON_PLACE_NOUNS
                        ):
                            continue
                        if low in SCRABBLE_PROPER_PLACES or not is_in_dictionary(low, dictionary):
                            add_term(w_clean if len(w_clean) <= 4 else w_clean.capitalize())
                            # Companion ALL-CAPS first/last name (e.g. JAKE SULLY, NEIL McCAULEY, SAN QUENTIN)
                            if idx > 0 and (m.start() - tokens[idx - 1].end()) <= 2:
                                prev_w = re.sub(r"'s$", "", tokens[idx - 1].group(0), flags=re.IGNORECASE)
                                prev_low = prev_w.lower()
                                if (
                                    prev_w.isupper()
                                    and len(prev_w) >= 2
                                    and prev_low not in GENERIC_ROLES
                                    and prev_low not in SCREENPLAY_STOPWORDS
                                    and prev_low not in TITLE_FUNCTION_WORDS
                                    and prev_low not in COMMON_PLACE_NOUNS
                                    and prev_low not in DAYS_MONTHS_HOLIDAYS
                                    and prev_low not in common_words
                                    and prev_low not in HONORIFICS
                                    and (prev_low in ("new", "san", "los", "las", "santa", "saint", "fort", "mount") or prev_low not in lowercase_in_script)
                                ):
                                    add_term(prev_w.capitalize(), is_confirmed_char=(prev_low in tmdb_char_tokens))
                        continue

                    # Case B: Title Case word (starts with uppercase, has lowercase)
                    if w_clean[0].isupper() and any(c.islower() for c in w_clean):
                        if low in GENERIC_ROLES and low not in speaker_names_low and low not in tmdb_char_tokens:
                            continue
                        if low in SCREENPLAY_STOPWORDS or low in TITLE_FUNCTION_WORDS:
                            continue
                        # Non-dictionary proper noun OR known Scrabble-collision place
                        if not is_in_dictionary(low, dictionary) or low in SCRABBLE_PROPER_PLACES:
                            add_term(w_clean)
                            # If preceded by "New"/"San"/"Los"/"Las"/"Santa"/"Fort"/"Mount" in Title Case (e.g. "New England", "San Quentin")
                            if idx > 0 and (m.start() - tokens[idx - 1].end()) <= 2:
                                prev_w = re.sub(r"'s$", "", tokens[idx - 1].group(0), flags=re.IGNORECASE)
                                if prev_w[0].isupper() and prev_w.lower() in ("new", "san", "los", "las", "santa", "fort", "mount"):
                                    add_term(prev_w, is_confirmed_char=True)
                        elif not is_sent_start:
                            # Mid-sentence Title Case word that IS in dictionary.txt:
                            # Only redact if it's paired with a non-dictionary proper noun (e.g. "Harlan Thrombey", "Donnie Darko", "Matt Damon")
                            # AND NOT used lowercase elsewhere in the script and NOT a common place noun!
                            if low in COMMON_PLACE_NOUNS or low in lowercase_in_script:
                                continue
                            has_proper_neighbor = False
                            if idx > 0 and (m.start() - tokens[idx - 1].end()) <= 2:
                                pw = re.sub(r"'s$", "", tokens[idx - 1].group(0), flags=re.IGNORECASE)
                                pl = pw.lower()
                                if (pw[0].isupper() and not pw.isupper() and pl not in SCREENPLAY_STOPWORDS
                                        and pl not in NON_PROPER_ACRONYMS
                                        and (not is_in_dictionary(pl, dictionary) or pl in tmdb_char_tokens)):
                                    has_proper_neighbor = True
                            if idx + 1 < len(tokens) and (tokens[idx + 1].start() - m.end()) <= 2:
                                nw = re.sub(r"'s$", "", tokens[idx + 1].group(0), flags=re.IGNORECASE)
                                nl = nw.lower()
                                if (nw[0].isupper() and not nw.isupper() and nl not in SCREENPLAY_STOPWORDS
                                        and nl not in NON_PROPER_ACRONYMS
                                        and (not is_in_dictionary(nl, dictionary) or nl in tmdb_char_tokens)):
                                    has_proper_neighbor = True
                            if has_proper_neighbor:
                                add_term(w_clean)

    # 6. Dotted geographic/org initialisms (U.S., U.K., U.N., D.C., L.A., N.Y., F.B.I., C.I.A.)
    for init in ("U.S.", "U.K.", "U.N.", "D.C.", "L.A.", "N.Y.", "F.B.I.", "C.I.A.", "U.S.A."):
        if re.search(rf"(?<![A-Za-z]){re.escape(init)}(?![A-Za-z])", full_page_str):
            candidates[init.lower()] = init

    # Final filter: only keep terms that actually appear as whole words in the page
    final_terms = []
    for low, display in sorted(candidates.items()):
        if "." in low:
            if re.search(rf"(?<![A-Za-z]){re.escape(low)}(?![A-Za-z])", full_page_str, flags=re.IGNORECASE):
                final_terms.append(display)
        elif re.search(rf"\b{re.escape(low)}\b", full_page_str, flags=re.IGNORECASE):
            final_terms.append(display)

    return final_terms


def apply_redactions(text: str, redact_list: list) -> str:
    if not redact_list or not text:
        return text
    sorted_terms = sorted(redact_list, key=len, reverse=True)
    dotted = [t for t in sorted_terms if "." in t]
    plain = [t for t in sorted_terms if "." not in t]
    out = text
    if dotted:
        pat_dot = re.compile(r"(?<![A-Za-z])(?:" + "|".join(re.escape(t) for t in dotted) + r")(?![A-Za-z])", re.IGNORECASE)
        out = pat_dot.sub("█████", out)
    if plain:
        pat_plain = re.compile(r"\b(?:" + "|".join(re.escape(t) for t in plain) + r")\b", re.IGNORECASE)
        out = pat_plain.sub("█████", out)
    return out


# =============================================================================
# MAIN PIPELINE & REPORTING
# =============================================================================

def stage_1_text(blocks: list) -> str:
    for b in blocks:
        if b["type"] in ("action", "dialogue"):
            sents = split_sentences(b["text"])
            if sents:
                return sents[0]
    return ""


def stage_3_text(blocks: list) -> str:
    for b in blocks:
        if b["type"] in ("action", "dialogue"):
            if b["type"] == "dialogue":
                p = f" {b['parenthetical']}" if b.get("parenthetical") else ""
                return f"{b['speaker']}{p}: {b['text']}"
            return b["text"]
    return ""


def main():
    parser = argparse.ArgumentParser(description="Fetch & parse Draft Zero screenplay first pages.")
    parser.add_argument("--fetch-only", action="store_true", help="Only fetch & cache raw scripts.")
    parser.add_argument("--parse-only", action="store_true", help="Only parse cached scripts and write outputs.")
    parser.add_argument("--limit", type=int, default=None, help="Limit number of candidates to process.")
    parser.add_argument("--workers", type=int, default=5, help="Concurrent fetch workers (default 5).")
    parser.add_argument("--refetch-misses", action="store_true", help="Retry previously cached misses.")
    args = parser.parse_args()

    RAW_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    with open(SOURCE_CSV, "r", encoding="utf-8") as f:
        candidates = list(csv.DictReader(f))
    if args.limit:
        candidates = candidates[: args.limit]

    print(f"Loaded {len(candidates)} candidates from {SOURCE_CSV.name}")

    # --- PHASE 1: FETCH ---
    metas = []
    if not args.parse_only:
        session = make_session()
        print("Loading/fetching IMSDb all-scripts index...")
        imsdb_index = load_or_fetch_imsdb_index(session)
        print(f"IMSDb index has {len(imsdb_index)} movies.")

        pilots_cache = load_tmdb_pilots_cache()
        pilots_lock = threading.Lock()

        done_count = 0
        hit_imsdb = 0
        hit_slug = 0
        misses = 0
        t0 = time.time()

        def worker(row):
            tmdb_id = int(row["tmdb_id"])
            meta_path = RAW_CACHE_DIR / f"{tmdb_id}.json"
            force = False
            if args.refetch_misses and meta_path.exists():
                try:
                    m = json.loads(meta_path.read_text())
                    if m.get("source_type") == "miss":
                        force = True
                except Exception:
                    force = True
            return fetch_one_candidate(row, imsdb_index, pilots_cache, pilots_lock, force_refetch=force)

        with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
            futures = [ex.submit(worker, row) for row in candidates]
            for fut in concurrent.futures.as_completed(futures):
                m = fut.result()
                metas.append(m)
                done_count += 1
                if m["source_type"] == "imsdb":
                    hit_imsdb += 1
                elif m["source_type"] == "scriptslug":
                    hit_slug += 1
                else:
                    misses += 1
                if done_count % 100 == 0 or done_count == len(candidates):
                    elapsed = time.time() - t0
                    print(
                        f"  Fetched {done_count}/{len(candidates)} "
                        f"(IMSDb={hit_imsdb}, Slug={hit_slug}, Miss={misses}) "
                        f"[{elapsed:.1f}s]",
                        flush=True,
                    )
                    save_tmdb_pilots_cache(pilots_cache)

        save_tmdb_pilots_cache(pilots_cache)
        if args.fetch_only:
            print("Fetch-only complete.")
            return
    else:
        for row in candidates:
            tmdb_id = int(row["tmdb_id"])
            meta_path = RAW_CACHE_DIR / f"{tmdb_id}.json"
            if meta_path.exists():
                metas.append(json.loads(meta_path.read_text(encoding="utf-8")))
            else:
                metas.append({
                    "tmdb_id": tmdb_id,
                    "title": row["title"].strip(),
                    "year": int(row["year"]),
                    "media_type": row["media_type"].strip().lower(),
                    "source_type": "miss",
                    "source_url": None,
                    "raw_file": None,
                })

    # Restore original CSV order
    order_map = {int(r["tmdb_id"]): idx for idx, r in enumerate(candidates)}
    metas.sort(key=lambda m: order_map.get(m["tmdb_id"], 999999))

    # --- PHASE 1.5: FETCH TMDB CREDITS (for wrong-script verification & character redaction) ---
    credits_cache = load_tmdb_credits_cache()
    credits_lock = threading.Lock()
    fetched_metas = [m for m in metas if m["source_type"] != "miss" and m.get("raw_file")]

    if not args.parse_only:
        missing_credits = [m for m in fetched_metas if f"{m['media_type']}:{m['tmdb_id']}" not in credits_cache]
        if missing_credits:
            print(f"Fetching TMDB credits for {len(missing_credits)} fetched entries...", flush=True)
            t_c = time.time()
            c_session = make_session()

            def credit_worker(m):
                return fetch_tmdb_top10_characters(c_session, m["tmdb_id"], m["media_type"], credits_cache, credits_lock)

            with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as ex:
                futs = [ex.submit(credit_worker, m) for m in missing_credits]
                for idx_c, fut in enumerate(concurrent.futures.as_completed(futs), 1):
                    fut.result()
                    if idx_c % 150 == 0 or idx_c == len(missing_credits):
                        print(f"  Credits {idx_c}/{len(missing_credits)} [{time.time() - t_c:.1f}s]", flush=True)
                        save_tmdb_credits_cache(credits_cache)
            save_tmdb_credits_cache(credits_cache)

    # --- PHASE 2 & 3: VERIFY, PARSE & REDACT ---
    print("Verifying, parsing cached scripts, and building redaction lists...")
    common_words, dictionary = load_wordlists()
    refetch_session = make_session() if not args.parse_only else None

    kept_entries = []
    drop_reasons = Counter()
    wrong_script_drops = []
    refetched_ok = []
    fetched_count = 0
    source_counts_fetched = Counter()
    source_counts_kept = Counter()
    media_counts_kept = Counter()

    for m in metas:
        if m["source_type"] == "miss" or not m.get("raw_file"):
            drop_reasons["not_found"] += 1
            continue

        fetched_count += 1
        raw_path = RAW_CACHE_DIR / m["raw_file"]
        if not raw_path.exists():
            drop_reasons["missing_cache_file"] += 1
            continue

        # Wrong-script verification against TMDB credits & title-page year
        char_strings = credits_cache.get(f"{m['media_type']}:{m['tmdb_id']}", [])
        tmdb_char_tokens = extract_character_name_tokens(char_strings)
        match_ok, match_err, full_text = check_script_matches_tmdb(
            raw_path, m["source_type"], m["title"], m["year"], char_strings
        )

        # If an IMSDb script failed verification, try refetching from Script Slug!
        if not match_ok and m["source_type"] == "imsdb" and refetch_session is not None:
            pdf_bytes, slug_url = fetch_scriptslug_pdf(refetch_session, m["title"], m["year"], m["media_type"])
            if pdf_bytes:
                alt_name = f"{m['tmdb_id']}.pdf"
                alt_path = RAW_CACHE_DIR / alt_name
                alt_path.write_bytes(pdf_bytes)
                alt_ok, alt_err, alt_full_text = check_script_matches_tmdb(
                    alt_path, "scriptslug", m["title"], m["year"], char_strings
                )
                if alt_ok:
                    m["source_type"] = "scriptslug"
                    m["source_url"] = slug_url
                    m["raw_file"] = alt_name
                    raw_path = alt_path
                    match_ok = True
                    match_err = None
                    full_text = alt_full_text
                    # Persist updated cache metadata
                    meta_path = RAW_CACHE_DIR / f"{m['tmdb_id']}.json"
                    meta_path.write_text(json.dumps(m, indent=2), encoding="utf-8")
                    refetched_ok.append(f"{m['title']} ({m['year']}) -> Script Slug")

        source_counts_fetched[m["source_type"]] += 1

        if not match_ok:
            reason_key = "wrong_script_year" if (match_err and match_err.startswith("wrong_script_year")) else "wrong_script_credits"
            drop_reasons[reason_key] += 1
            wrong_script_drops.append({
                "title": m["title"],
                "year": m["year"],
                "media_type": m["media_type"],
                "source": m["source_url"],
                "reason": match_err,
            })
            continue

        if m["source_type"] == "imsdb":
            lines, err = extract_lines_from_imsdb(raw_path)
        else:
            lines, err = extract_lines_from_pdf(raw_path, m["title"])

        if err or not lines:
            drop_reasons[err or "extract_failed"] += 1
            continue

        blocks, parse_err = parse_lines_to_blocks(lines, m["title"])
        if parse_err:
            drop_reasons[parse_err] += 1
            continue

        valid, val_err = validate_opening(blocks)
        if not valid:
            drop_reasons[val_err] += 1
            continue
        if is_ocr_garbage(blocks, dictionary):
            drop_reasons["ocr_garbage"] += 1
            continue

        redact = build_redaction_list(
            blocks,
            m["title"],
            common_words,
            dictionary,
            tmdb_char_tokens=tmdb_char_tokens,
            full_script_text=full_text,
        )
        kept_entries.append({
            "tmdb_id": m["tmdb_id"],
            "title": m["title"],
            "year": m["year"],
            "media_type": m["media_type"],
            "answer": m["title"],
            "blocks": blocks,
            "redact": redact,
            "source": m["source_url"],
        })
        source_counts_kept[m["source_type"]] += 1
        media_counts_kept[m["media_type"]] += 1

    # Write output JSON
    OUTPUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(kept_entries, f, indent=2, ensure_ascii=False)

    print(
        f"DONE | Tried: {len(metas)} | Fetched: {fetched_count} | Kept: {len(kept_entries)} "
        f"(movies={media_counts_kept['movie']}, tv={media_counts_kept['tv']})"
    )
    print(f"Refetched via Script Slug: {len(refetched_ok)} | Wrong-script drops: {len(wrong_script_drops)}")
    print(f"Drop reasons: {dict(drop_reasons)}")

    # Write fetch_report.md
    rng = random.Random(42)
    sample = rng.sample(kept_entries, min(10, len(kept_entries)))

    word_counts = [count_blocks_words(e["blocks"]) for e in kept_entries]
    avg_words = sum(word_counts) / len(word_counts) if word_counts else 0
    avg_redacts = sum(len(e["redact"]) for e in kept_entries) / len(kept_entries) if kept_entries else 0

    lines_md = [
        "# Draft Zero First-Page Fetch Report",
        "",
        "## Summary Counts",
        "",
        f"- **Tried**: {len(metas)}",
        f"- **Fetched**: {fetched_count} (IMSDb: {source_counts_fetched['imsdb']}, Script Slug: {source_counts_fetched['scriptslug']})",
        f"- **Kept**: {len(kept_entries)} (IMSDb: {source_counts_kept['imsdb']}, Script Slug: {source_counts_kept['scriptslug']})",
        f"- **Kept by media type**: Movies: {media_counts_kept['movie']}, TV pilots: {media_counts_kept['tv']}",
        f"- **Replaced via Script Slug after wrong-script check**: {len(refetched_ok)}",
        f"- **Average first-page word count**: {avg_words:.1f} words (min: {min(word_counts) if word_counts else 0}, max: {max(word_counts) if word_counts else 0})",
        f"- **Average redaction terms per entry**: {avg_redacts:.1f}",
        "",
        "## Drop Reasons",
        "",
        "| Reason | Count |",
        "| --- | ---: |",
    ]
    for reason, cnt in drop_reasons.most_common():
        lines_md.append(f"| `{reason}` | {cnt} |")

    if wrong_script_drops:
        lines_md.extend([
            "",
            f"## Dropped Wrong-Script Entries ({len(wrong_script_drops)})",
            "",
            "| Title | Year | Type | Reason | Source |",
            "| --- | ---: | --- | --- | --- |",
        ])
        for d in wrong_script_drops:
            lines_md.append(f"| {d['title']} | {d['year']} | {d['media_type']} | `{d['reason']}` | {d['source']} |")

    if refetched_ok:
        lines_md.extend([
            "",
            f"## Refetched via Script Slug ({len(refetched_ok)})",
            "",
        ])
        for item in refetched_ok:
            lines_md.append(f"- {item}")

    lines_md.extend([
        "",
        "## 10 Random Examples (Redacted)",
        "",
    ])

    for idx, entry in enumerate(sample, 1):
        s1_raw = stage_1_text(entry["blocks"])
        s3_raw = stage_3_text(entry["blocks"])
        s1_red = apply_redactions(s1_raw, entry["redact"])
        s3_red = apply_redactions(s3_raw, entry["redact"])
        lines_md.extend([
            f"### {idx}. {entry['title']} ({entry['year']}, {entry['media_type']})",
            f"- **Source**: {entry['source']}",
            f"- **Redacted terms ({len(entry['redact'])})**: {', '.join(entry['redact']) if entry['redact'] else '(none)'}",
            f"- **Stage 1**: {s1_red}",
            f"- **Stage 3**: {s3_red}",
            "",
        ])

    REPORT_MD.write_text("\n".join(lines_md), encoding="utf-8")
    print(f"Wrote {OUTPUT_JSON} and {REPORT_MD}")


if __name__ == "__main__":
    main()
