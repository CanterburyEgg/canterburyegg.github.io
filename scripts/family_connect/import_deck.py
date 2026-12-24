#!/usr/bin/env python3
"""
Import Family Connect .pptx decks from lists/family-connect/ into:
  - jsons/family_connect/<deck-slug>.json
  - jsons/family_connect/index.json
  - img/family_connect/<deck-slug>/*
  - scripts/family_connect/<deck-slug>_review.md

Uses only Python stdlib (zipfile + xml.etree.ElementTree + urllib).
"""

import argparse
import base64
import glob
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PPTX_DIR = ROOT / "lists" / "family-connect"
JSON_DIR = ROOT / "jsons" / "family_connect"
IMG_DIR = ROOT / "img" / "family_connect"
REVIEW_DIR = ROOT / "scripts" / "family_connect"
CACHE_PATH = REVIEW_DIR / "spotify_cache.json"
SPOTIFY_CREDS_PATH = Path.home() / "Documents" / "GitHub" / "melodle" / "spotify-creds.json"

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}

GLYPH_RE = re.compile(r"[\U00013000-\U0001342F]")


def slugify(text: str) -> str:
    s = text.lower()
    s = re.sub(r"[^a-z0-9]+", "-", s).strip("-")
    return s


def clean_text(text: str) -> str:
    # Normalize whitespace inside lines while keeping intentional line breaks collapsed cleanly
    lines = []
    for line in text.splitlines():
        line = re.sub(r"[ \t\u00a0]+", " ", line).strip()
        if line:
            lines.append(line)
    out = " ".join(lines)
    # Fix missing space before opening parenthesis like "The Sign(Ace of BASE)" -> "The Sign (Ace of BASE)"
    # except when it's already preceded by whitespace or punctuation like "("
    out = re.sub(r"([A-Za-z0-9\?!\.\"'’])\(", r"\1 (", out)
    # Fix "=>" spacing like "=>Burn" -> "=> Burn"
    out = re.sub(r"\s*=>\s*", " => ", out)
    out = re.sub(r" {2,}", " ", out).strip()
    return out


BASE_TEXT_COLORS = {"#FFFFFF", "#000000", "#D9D9D9", "#F3F3F3", "#EFEFEF", "#CFE2F3", "#A4C2F4"}


def get_theme_colors(z: zipfile.ZipFile) -> dict[str, str]:
    colors = {}
    for name in z.namelist():
        if name.startswith("ppt/theme/theme") and name.endswith(".xml"):
            root = ET.fromstring(z.read(name))
            cs = root.find(".//a:clrScheme", NS)
            if cs is not None:
                for child in cs:
                    tag = child.tag.split("}")[-1]
                    srgb = child.find("a:srgbClr", NS)
                    sysclr = child.find("a:sysClr", NS)
                    if srgb is not None:
                        colors[tag] = "#" + srgb.attrib["val"].upper()
                    elif sysclr is not None and "lastClr" in sysclr.attrib:
                        colors[tag] = "#" + sysclr.attrib["lastClr"].upper()
            break
    for src, dst in (("lt1", "bg1"), ("dk1", "tx1"), ("lt2", "bg2"), ("dk2", "tx2")):
        if src in colors:
            colors[dst] = colors[src]
    return colors


def resolve_fill_color(fill_el, theme: dict[str, str]) -> str | None:
    if fill_el is None:
        return None
    srgb = fill_el.find("a:srgbClr", NS)
    if srgb is not None:
        return "#" + srgb.attrib["val"].upper()
    sch = fill_el.find("a:schemeClr", NS)
    if sch is not None:
        return theme.get(sch.attrib["val"])
    return None


def extract_shape_runs(sp, theme: dict[str, str]) -> list[dict]:
    """Extract formatted runs across paragraphs of a shape, merging adjacent identical styles."""
    raw_runs = []
    paras = sp.findall(".//a:p", NS)
    first_para = True
    for p in paras:
        para_runs = []
        for r in p.findall("a:r", NS):
            t_el = r.find("a:t", NS)
            txt = t_el.text if (t_el is not None and t_el.text) else ""
            if not txt:
                continue
            rpr = r.find("a:rPr", NS)
            fmt = {}
            if rpr is not None:
                col = resolve_fill_color(rpr.find("a:solidFill", NS), theme)
                if col and col not in BASE_TEXT_COLORS:
                    fmt["color"] = col
                hl = resolve_fill_color(rpr.find("a:highlight", NS), theme)
                if hl:
                    fmt["hl"] = hl
                if rpr.attrib.get("b") == "1":
                    fmt["b"] = True
                if rpr.attrib.get("i") == "1":
                    fmt["i"] = True
                if rpr.attrib.get("u") and rpr.attrib.get("u") != "none":
                    fmt["u"] = True
                if rpr.attrib.get("strike") and rpr.attrib.get("strike") != "noStrike":
                    fmt["s"] = True
                bl = int(rpr.attrib.get("baseline", "0"))
                if bl > 0:
                    fmt["sup"] = True
                elif bl < 0:
                    fmt["sub"] = True
            para_runs.append({"text": txt, **fmt})
        if not para_runs:
            continue
        if not first_para:
            raw_runs.append({"text": " "})
        first_para = False
        raw_runs.extend(para_runs)

    # Merge adjacent runs with identical formatting keys
    merged = []
    for run in raw_runs:
        style_key = tuple(sorted((k, v) for k, v in run.items() if k != "text"))
        if merged:
            prev_key = tuple(sorted((k, v) for k, v in merged[-1].items() if k != "text"))
            if style_key == prev_key:
                merged[-1]["text"] += run["text"]
                continue
        merged.append(dict(run))

    # Trim leading/trailing whitespace on first/last runs and normalize NBSP
    for r in merged:
        r["text"] = re.sub(r"[\t\u00a0]+", " ", r["text"])
    if merged:
        merged[0]["text"] = merged[0]["text"].lstrip()
        merged[-1]["text"] = merged[-1]["text"].rstrip()
    merged = [r for r in merged if r["text"]]
    return merged


def normalize_meaningful_runs(runs: list[dict], is_answer: bool = False) -> list[dict] | None:
    """
    Return cleaned runs if the text contains meaningful formatting (color, highlight,
    underline, strike, sup/sub, non-default italic, or mixed bold), else None.
    """
    if not runs:
        return None
    cleaned = [dict(r) for r in runs]
    if is_answer:
        # Answer banners are uniformly italic by slide template default; drop uniform italic
        if all(r.get("i") for r in cleaned):
            for r in cleaned:
                r.pop("i", None)

    has_special = any(
        any(k in r for k in ("color", "hl", "u", "s", "sup", "sub"))
        for r in cleaned
    )
    has_non_eg_italic = any(
        r.get("i") and not re.match(r"^\s*\(e\.g\.?\)\s*$", r["text"], re.IGNORECASE)
        for r in cleaned
    )
    bold_states = {bool(r.get("b")) for r in cleaned if r["text"].strip()}
    has_mixed_bold = len(bold_states) > 1

    if not (has_special or has_non_eg_italic or has_mixed_bold):
        return None

    # If bold is uniform across every run (e.g. colored all-bold clues), drop redundant b:True
    if len(bold_states) == 1 and True in bold_states:
        for r in cleaned:
            r.pop("b", None)
    return cleaned


def format_runs_md(runs: list[dict]) -> str:
    parts = []
    for r in runs:
        t = r["text"]
        if r.get("b"):
            t = f"**{t}**"
        if r.get("i"):
            t = f"*{t}*"
        if r.get("s"):
            t = f"~~{t}~~"
        if r.get("u"):
            t = f"<u>{t}</u>"
        if r.get("sup"):
            t = f"^{t}^"
        if r.get("sub"):
            t = f"~{t}~"
        if r.get("color"):
            t = f"[{r['color']}]{t}[/{r['color']}]"
        if r.get("hl"):
            t = f"[hl:{r['hl']}]{t}[/hl]"
        parts.append(t)
    return "".join(parts)


def extract_shape_text(sp) -> str:
    paras = []
    for p in sp.findall(".//a:p", NS):
        runs = [t.text or "" for t in p.findall(".//a:t", NS)]
        pt = "".join(runs).strip()
        if pt:
            paras.append(pt)
    return clean_text("\n".join(paras))


def get_slide_size(z: zipfile.ZipFile) -> tuple[int, int]:
    pres = ET.fromstring(z.read("ppt/presentation.xml"))
    sz = pres.find(".//p:sldSz", NS)
    if sz is not None:
        return int(sz.attrib["cx"]), int(sz.attrib["cy"])
    return 9144000, 5143500


def get_slide_rels(z: zipfile.ZipFile, slide_num: int) -> dict[str, str]:
    rels_path = f"ppt/slides/_rels/slide{slide_num}.xml.rels"
    if rels_path not in z.namelist():
        return {}
    root = ET.fromstring(z.read(rels_path))
    rels = {}
    for rel in root:
        rid = rel.attrib.get("Id")
        target = rel.attrib.get("Target", "")
        if rid:
            rels[rid] = target
    return rels


def get_slide_elements(root, cx: int, cy: int, theme: dict[str, str]):
    """Return all in-bounds text shapes and pictures with (z, tag, x, y, w, h, text_or_rid, runs)."""
    tree = root.find(".//p:spTree", NS)
    if tree is None:
        return []
    elems = []
    for z_idx, el in enumerate(tree):
        tag = el.tag.split("}")[-1]
        if tag not in ("sp", "pic"):
            continue
        off = el.find(".//p:spPr/a:xfrm/a:off", NS)
        ext = el.find(".//p:spPr/a:xfrm/a:ext", NS)
        if off is None:
            continue
        x = int(off.attrib["x"])
        y = int(off.attrib["y"])
        w = int(ext.attrib["cx"]) if ext is not None else 0
        h = int(ext.attrib["cy"]) if ext is not None else 0
        # Filter out shapes completely outside slide bounds
        if x + w <= 0 or y + h <= 0 or x >= cx or y >= cy:
            continue
        if tag == "sp":
            txt = extract_shape_text(el)
            if not txt:
                continue
            runs = extract_shape_runs(el, theme)
            elems.append({"z": z_idx, "tag": "sp", "x": x, "y": y, "w": w, "h": h, "text": txt, "runs": runs})
        else:
            blip = el.find(".//a:blip", NS)
            rid = blip.attrib.get(f"{{{NS['r']}}}embed") if blip is not None else None
            if rid:
                elems.append({"z": z_idx, "tag": "pic", "x": x, "y": y, "w": w, "h": h, "rid": rid})
    return elems


def get_slide_title(elems) -> str:
    # Title is the top-most text shape (y < 1000000), highest z if overlapped
    top = [e for e in elems if e["tag"] == "sp" and e["y"] < 1000000]
    if not top:
        return ""
    top.sort(key=lambda e: (e["y"], -e["z"]))
    return top[0]["text"]


def parse_board_slide(elems) -> list[dict]:
    """Parse glyph + name pairs from a Round board slide."""
    glyph_els = []
    name_els = []
    for e in elems:
        if e["tag"] != "sp" or e["y"] < 1000000:
            continue
        if GLYPH_RE.search(e["text"]) and len(e["text"]) <= 4:
            glyph_els.append(e)
        else:
            name_els.append(e)

    # Deduplicate overlapping glyphs/names by snapping to grid (highest z wins)
    def dedup(items):
        buckets = {}
        for it in sorted(items, key=lambda d: d["z"]):
            key = (round(it["x"] / 400000), round(it["y"] / 400000))
            buckets[key] = it
        return list(buckets.values())

    glyph_els = dedup(glyph_els)
    name_els = dedup(name_els)

    # Sort glyphs by row (y bucket) then x
    glyph_els.sort(key=lambda e: (round(e["y"] / 800000), e["x"]))
    board = []
    for g in glyph_els:
        gx = g["x"] + g["w"] / 2
        gy = g["y"] + g["h"]
        # Find nearest name label directly below this glyph
        best_name = ""
        best_dist = 1e18
        for n in name_els:
            nx = n["x"] + n["w"] / 2
            ny = n["y"]
            if ny >= g["y"] and abs(nx - gx) < 900000:
                dist = abs(ny - gy) + abs(nx - gx)
                if dist < best_dist:
                    best_dist = dist
                    best_name = n["text"]
        board.append({"glyph": g["text"].strip(), "name": best_name.strip()})
    return board


def extract_2x2_slots(elems, min_y: int, cx: int, cy: int):
    """
    Extract the 4 clue slots in reading order (top-left, top-right, bottom-left, bottom-right).
    Overlapping shapes at the same slot are resolved by highest z-index (topmost painted element).
    """
    mid_x = cx / 2
    # On solution slides clues are at y ~ 1.89M and 3.37M (midpoint ~2.63M).
    # On pre-solution slides clues are at y ~ 1.51M and 3.16M (midpoint ~2.33M).
    mid_y = (min_y + cy) / 2
    if min_y >= 1650000:
        mid_y = 2650000
    else:
        mid_y = 2350000

    slots = {}
    for e in sorted(elems, key=lambda d: d["z"]):
        if e["y"] < min_y:
            continue
        cx_e = e["x"] + e["w"] / 2
        cy_e = e["y"] + e["h"] / 2
        row = 0 if cy_e < mid_y else 1
        col = 0 if cx_e < mid_x else 1
        slots[(row, col)] = e
    return [slots.get((r, c)) for r in (0, 1) for c in (0, 1)]


def parse_music_clue(raw_text: str) -> dict:
    """
    Parse e.g. 'The Sign (Ace of BASE)' or '(e.g.) Closer to Fine (INDIGO Girls)'
    into {title, artist, eg, displayText}.
    """
    text = raw_text.strip()
    eg = False
    m_eg = re.match(r"^\(e\.g\.?\)\s*", text, re.IGNORECASE)
    if m_eg:
        eg = True
        text = text[m_eg.end():].strip()

    # Last parenthesized group is the artist
    m = re.match(r"^(.*?)\s*\(([^()]+)\)\s*$", text)
    if m:
        title = m.group(1).strip()
        artist = m.group(2).strip()
    else:
        title = text
        artist = ""
    return {"title": title, "artist": artist, "eg": eg, "displayText": raw_text.strip()}


# --- Spotify Preview Lookup ---

class SpotifyClient:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.token = None
        self.cache = {}
        if CACHE_PATH.exists():
            try:
                self.cache = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
            except Exception:
                self.cache = {}
        if self.enabled:
            self._authenticate()

    def _authenticate(self):
        if not SPOTIFY_CREDS_PATH.exists():
            print(f"[spotify] Creds not found at {SPOTIFY_CREDS_PATH}; skipping previews.", file=sys.stderr)
            self.enabled = False
            return
        try:
            creds = json.loads(SPOTIFY_CREDS_PATH.read_text(encoding="utf-8"))
            auth = base64.b64encode(f"{creds['client_id']}:{creds['client_secret']}".encode()).decode()
            req = urllib.request.Request(
                "https://accounts.spotify.com/api/token",
                data=b"grant_type=client_credentials",
                headers={
                    "Authorization": f"Basic {auth}",
                    "Content-Type": "application/x-www-form-urlencoded",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                self.token = data.get("access_token")
        except Exception as e:
            print(f"[spotify] Auth failed ({e}); skipping previews.", file=sys.stderr)
            self.enabled = False

    def save_cache(self):
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        CACHE_PATH.write_text(json.dumps(self.cache, indent=2, ensure_ascii=False), encoding="utf-8")

    def _fetch_embed_preview(self, track_id: str) -> str:
        url = f"https://open.spotify.com/embed/track/{track_id}"
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                html = resp.read().decode("utf-8", errors="ignore")
            m = re.search(r"https://p\.scdn\.co/mp3-preview/[A-Za-z0-9_\-\.?=&%]+", html)
            if m:
                return m.group(0).replace("\\u0026", "&")
        except Exception as e:
            print(f"[spotify] Embed fetch failed for {track_id}: {e}", file=sys.stderr)
        return ""

    def lookup(self, title: str, artist: str) -> str:
        key = f"{title} || {artist}".lower().strip()
        if key in self.cache:
            return self.cache[key].get("preview", "")
        if not self.enabled or not self.token:
            return ""

        # Clean up query slightly (strip ALL-CAPS hints only matters for display; Spotify is case-insensitive)
        queries = []
        clean_title = re.sub(r"[’‘]", "'", title)
        clean_artist = re.sub(r"[’‘]", "'", artist)
        if clean_artist:
            queries.append(f"track:{clean_title} artist:{clean_artist}")
            queries.append(f"{clean_title} {clean_artist}")
        else:
            queries.append(clean_title)

        preview_url = ""
        matched_id = ""
        matched_name = ""

        for q in queries:
            url = "https://api.spotify.com/v1/search?" + urllib.parse.urlencode({"q": q, "type": "track", "limit": 5})
            req = urllib.request.Request(url, headers={"Authorization": f"Bearer {self.token}"})
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                items = data.get("tracks", {}).get("items", [])
                if not items:
                    continue
                for tr in items:
                    matched_id = tr["id"]
                    matched_name = f"{tr['name']} - {', '.join(a['name'] for a in tr.get('artists', []))}"
                    if tr.get("preview_url"):
                        preview_url = tr["preview_url"]
                        break
                    embed_prev = self._fetch_embed_preview(matched_id)
                    if embed_prev:
                        preview_url = embed_prev
                        break
                if preview_url:
                    break
            except Exception as e:
                print(f"[spotify] Search failed for {q!r}: {e}", file=sys.stderr)

        self.cache[key] = {"preview": preview_url, "track_id": matched_id, "matched": matched_name}
        self.save_cache()
        return preview_url


def save_image(z: zipfile.ZipFile, rels: dict, rid: str, slug: str, prefix: str) -> str:
    target = rels.get(rid, "")
    if not target:
        return ""
    media_path = "ppt/" + target.lstrip("./")
    media_path = os.path.normpath(media_path).replace("\\", "/")
    if media_path not in z.namelist():
        # Try relative to ppt/slides/
        media_path = os.path.normpath("ppt/slides/" + target).replace("\\", "/")
    if media_path not in z.namelist():
        return ""
    data = z.read(media_path)
    ext = Path(media_path).suffix.lower() or ".png"
    out_dir = IMG_DIR / slug
    out_dir.mkdir(parents=True, exist_ok=True)
    short_hash = hashlib.sha1(data).hexdigest()[:8]
    fname = f"{prefix}_{short_hash}{ext}"
    out_path = out_dir / fname
    out_path.write_bytes(data)
    return f"img/family_connect/{slug}/{fname}"


def parse_wall_solution(elems) -> list[dict]:
    """
    Parse a 4-row x 5-column solved Wall slide (4 items + 1 category answer per row).
    Highest z-index wins at each (row, col) slot.
    """
    # Row y centers: ~1.35M, 2.18M, 3.02M, 3.86M -> bucket thresholds at 1.77M, 2.60M, 3.44M
    # Col x starts: ~337k, 2.02M, 3.71M, 5.40M, 7.24M -> thresholds at 1.2M, 2.9M, 4.6M, 6.4M
    def get_row(y):
        if y < 1770000: return 0
        if y < 2600000: return 1
        if y < 3440000: return 2
        return 3

    def get_col(x):
        if x < 1200000: return 0
        if x < 2900000: return 1
        if x < 4600000: return 2
        if x < 6400000: return 3
        return 4

    grid = {}
    for e in sorted(elems, key=lambda d: d["z"]):
        if e["tag"] != "sp" or e["y"] < 1000000:
            continue
        r = get_row(e["y"])
        c = get_col(e["x"])
        grid[(r, c)] = e["text"]

    groups = []
    for r in range(4):
        items = [grid.get((r, c), "") for c in range(4)]
        ans = grid.get((r, 4), "")
        if any(items):
            groups.append({"answer": ans, "items": items})
    return groups


def parse_deck(pptx_path: Path, spotify: SpotifyClient) -> tuple[dict, dict]:
    title = pptx_path.stem
    slug = slugify(title)
    stats = {
        "slug": slug,
        "title": title,
        "rounds": [],
        "images": 0,
        "music_total": 0,
        "music_found": 0,
        "music_missing": [],
        "warnings": [],
    }

    with zipfile.ZipFile(pptx_path) as z:
        cx, cy = get_slide_size(z)
        theme = get_theme_colors(z)
        slide_files = sorted(
            [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)],
            key=lambda s: int(re.search(r"(\d+)", s).group(1)),
        )
        slides_data = []
        for sf in slide_files:
            num = int(re.search(r"(\d+)", sf).group(1))
            root = ET.fromstring(z.read(sf))
            elems = get_slide_elements(root, cx, cy, theme)
            stitle = get_slide_title(elems)
            slides_data.append({"num": num, "elems": elems, "title": stitle})

        rounds = []
        current_round = None
        wall_slides_by_key = {}

        def ensure_round(rtype: str, label: str, board: list):
            nonlocal current_round
            r = {"type": rtype, "label": label, "board": board, "questions": []}
            rounds.append(r)
            current_round = r

        for idx, sd in enumerate(slides_data):
            stitle = sd["title"]
            if not stitle:
                continue

            # Round opener slide
            m_round = re.match(r"^Round\s+\d+\s*:\s*(.+)$", stitle, re.IGNORECASE)
            if m_round:
                rname = m_round.group(1).strip()
                rlow = rname.lower()
                board = parse_board_slide(sd["elems"])
                if "connection" in rlow and board:
                    ensure_round("connections", rname, board)
                elif "sequence" in rlow and board:
                    ensure_round("sequences", rname, board)
                elif "wall" in rlow:
                    ensure_round("wall", "The Wall", board)
                else:
                    # Unhandled or reference-only round (e.g. Forbidden Mash-Ups or external wall links)
                    current_round = None
                continue

            # Connections or Sequences Solution slide
            if "(Solution)" in stitle:
                m_q = re.match(r"^(Connections|Sequences)\s*:\s*(.+?)\s*\(Solution\)", stitle, re.IGNORECASE)
                if not m_q:
                    continue
                qtype = m_q.group(1).lower()
                qheader = m_q.group(2).strip()
                gm = GLYPH_RE.search(qheader)
                glyph = gm.group(0) if gm else ""
                name = GLYPH_RE.sub("", qheader).strip()

                if current_round is None or current_round["type"] != qtype:
                    ensure_round(qtype, qtype.title(), [])

                # Answer banner: y between 1000000 and 1750000, highest z
                ans_cands = [e for e in sd["elems"] if e["tag"] == "sp" and 1000000 <= e["y"] < 1750000]
                ans_cands.sort(key=lambda e: e["z"])
                ans_el = ans_cands[-1] if ans_cands else None
                answer = ans_el["text"] if ans_el else ""
                answer_runs = normalize_meaningful_runs(ans_el["runs"], is_answer=True) if ans_el else None

                sol_slots = extract_2x2_slots(sd["elems"], min_y=1650000, cx=cx, cy=cy)
                prev_slots = [None, None, None, None]
                if idx > 0:
                    prev_slots = extract_2x2_slots(slides_data[idx - 1]["elems"], min_y=1100000, cx=cx, cy=cy)

                # Detect music question (pre-solution slide has ♫ or ♪)
                is_music = any(
                    ps is not None and ps["tag"] == "sp" and ("♫" in ps["text"] or "♪" in ps["text"])
                    for ps in prev_slots
                )

                rels = get_slide_rels(z, sd["num"])
                q_num = len(current_round["questions"]) + 1
                r_num = len(rounds)
                clues = []

                for ci in range(4):
                    se = sol_slots[ci]
                    pe = prev_slots[ci]
                    if se is None:
                        clues.append({"text": ""})
                        stats["warnings"].append(f"Slide {sd['num']} ({stitle}): missing clue {ci+1}")
                        continue

                    if se["tag"] == "pic":
                        img_rel = save_image(z, rels, se["rid"], slug, f"r{r_num}_q{q_num}_c{ci+1}")
                        if img_rel:
                            stats["images"] += 1
                            clues.append({"image": img_rel})
                        else:
                            clues.append({"text": "[Missing image]"})
                            stats["warnings"].append(f"Slide {sd['num']}: missing image rid {se['rid']}")
                    elif is_music:
                        parsed = parse_music_clue(se["text"])
                        stats["music_total"] += 1
                        preview = spotify.lookup(parsed["title"], parsed["artist"])
                        if preview:
                            stats["music_found"] += 1
                        else:
                            stats["music_missing"].append(f"{parsed['title']} ({parsed['artist']})")
                        clue_obj = {
                            "audio": {
                                "title": parsed["title"],
                                "artist": parsed["artist"],
                                "preview": preview,
                            }
                        }
                        if parsed["eg"]:
                            clue_obj["eg"] = True
                        sol_runs = normalize_meaningful_runs(se["runs"])
                        if sol_runs:
                            clue_obj["solutionRuns"] = sol_runs
                        clues.append(clue_obj)
                    else:
                        sol_txt = se["text"]
                        sol_runs = normalize_meaningful_runs(se["runs"])
                        prev_txt = pe["text"] if (pe is not None and pe["tag"] == "sp") else ""
                        prev_runs = normalize_meaningful_runs(pe["runs"]) if (pe is not None and pe["tag"] == "sp") else None
                        if qtype == "sequences" and ci == 3:
                            clue_obj = {"text": sol_txt}
                            if sol_runs:
                                clue_obj["runs"] = sol_runs
                            clues.append(clue_obj)
                        elif prev_txt and prev_txt != "?" and prev_txt != sol_txt:
                            clue_obj = {"text": prev_txt, "solutionText": sol_txt}
                            if prev_runs:
                                clue_obj["runs"] = prev_runs
                            if sol_runs:
                                clue_obj["solutionRuns"] = sol_runs
                            clues.append(clue_obj)
                        else:
                            clue_obj = {"text": sol_txt}
                            chosen_runs = prev_runs if prev_runs else sol_runs
                            if chosen_runs:
                                clue_obj["runs"] = chosen_runs
                            clues.append(clue_obj)

                q_obj = {
                    "glyph": glyph,
                    "name": name,
                    "clues": clues,
                    "answer": answer,
                }
                if answer_runs:
                    q_obj["answerRuns"] = answer_runs
                if is_music:
                    q_obj["isMusic"] = True
                current_round["questions"].append(q_obj)
                continue

            # Wall slides: Wall N: Name Glyph (keep the LAST slide for each wall as the full solution)
            m_wall = re.match(r"^Wall\s+(\d+)\s*:\s*(.+)$", stitle, re.IGNORECASE)
            if m_wall and current_round is not None and current_round["type"] == "wall":
                w_idx = int(m_wall.group(1))
                wheader = m_wall.group(2).strip()
                gm = GLYPH_RE.search(wheader)
                glyph = gm.group(0) if gm else ""
                name = GLYPH_RE.sub("", wheader).strip()
                wall_slides_by_key[(len(rounds) - 1, w_idx)] = {
                    "glyph": glyph,
                    "name": name,
                    "elems": sd["elems"],
                    "num": sd["num"],
                }

        # Finalize wall questions from the last slide of each wall
        for (r_idx, w_idx), wdata in sorted(wall_slides_by_key.items()):
            groups = parse_wall_solution(wdata["elems"])
            if len(groups) == 4:
                rounds[r_idx]["questions"].append({
                    "glyph": wdata["glyph"],
                    "name": wdata["name"],
                    "groups": groups,
                })
            else:
                stats["warnings"].append(f"Wall {w_idx} (Slide {wdata['num']}): parsed {len(groups)} groups")

    # Filter out empty rounds and disambiguate duplicate round labels (e.g. 2023 Edition has 2 sets)
    rounds = [r for r in rounds if r["questions"]]
    type_counts = {}
    for r in rounds:
        type_counts[r["type"]] = type_counts.get(r["type"], 0) + 1
    seen = {}
    for r in rounds:
        t = r["type"]
        seen[t] = seen.get(t, 0) + 1
        base = {"connections": "Connections", "sequences": "Sequences", "wall": "The Wall"}.get(t, r["label"])
        r["label"] = f"{base} {seen[t]}" if type_counts[t] > 1 else base
        stats["rounds"].append((r["label"], r["type"], len(r["questions"])))

    deck = {"title": title, "slug": slug, "rounds": rounds}
    return deck, stats


def write_review(deck: dict, stats: dict):
    lines = [f"# {deck['title']} Review", ""]
    lines.append(f"- Images extracted: {stats['images']}")
    lines.append(f"- Music clues: {stats['music_found']}/{stats['music_total']} previews found")
    if stats["warnings"]:
        lines.append("- Warnings:")
        for w in stats["warnings"]:
            lines.append(f"  - {w}")
    lines.append("")

    for r in deck["rounds"]:
        lines.append(f"## {r['label']} ({r['type']}, {len(r['questions'])} questions)")
        lines.append("")
        for i, q in enumerate(r["questions"], 1):
            lines.append(f"### {i}. {q['glyph']} {q['name']}")
            if r["type"] == "wall":
                for gi, g in enumerate(q["groups"], 1):
                    lines.append(f"- Group {gi}: **{g['answer']}** -> {', '.join(g['items'])}")
            else:
                for ci, c in enumerate(q["clues"], 1):
                    if "image" in c:
                        lines.append(f"- Clue {ci}: [Image] `{c['image']}`")
                    elif "audio" in c:
                        a = c["audio"]
                        status = "preview OK" if a.get("preview") else "NO PREVIEW"
                        fmt_note = f" | formatted: {format_runs_md(c['solutionRuns'])}" if c.get("solutionRuns") else ""
                        lines.append(f"- Clue {ci}: [Audio: {status}] {a['title']} ({a['artist']}){fmt_note}")
                    else:
                        main_disp = format_runs_md(c["runs"]) if c.get("runs") else c["text"]
                        if "solutionText" in c:
                            sol_disp = format_runs_md(c["solutionRuns"]) if c.get("solutionRuns") else c["solutionText"]
                            extra = f" *(solution: {sol_disp})*"
                        else:
                            extra = ""
                        lines.append(f"- Clue {ci}: {main_disp}{extra}")
                ans_disp = format_runs_md(q["answerRuns"]) if q.get("answerRuns") else q["answer"]
                lines.append(f"- **Answer:** {ans_disp}")
            lines.append("")

    out_path = REVIEW_DIR / f"{deck['slug']}_review.md"
    out_path.write_text("\n".join(lines), encoding="utf-8")


# Deck display names: one hieroglyph plus its plain name per deck, kept in deck_names.json so re-imports never
# rename existing decks. New decks take the next unused pair. Glyphs used on question boards are left out.
DECK_NAME_POOL = [
    ("Ankh", "𓋹"), ("Scarab", "𓆣"), ("Lotus", "𓆸"), ("Reed", "𓇋"), ("Star", "𓇼"), ("Sun Disk", "𓇳"),
    ("Eye of Horus", "𓂀"), ("Owl", "𓅓"), ("Cat", "𓃠"), ("Bee", "𓆤"), ("Cobra", "𓆗"), ("Feather", "𓆄"),
    ("Lion", "𓃭"), ("Moon", "𓇹"), ("Fish", "𓆛"), ("House", "𓉐"), ("Pyramid", "𓉴"), ("Water", "𓈗"),
    ("Crown", "𓋑"), ("Throne", "𓊨"), ("Sky", "𓇯"), ("Mountain", "𓈋"), ("Basket", "𓎡"), ("Bread", "𓏏"),
    ("Hand", "𓂧"), ("Jackal", "𓃢"), ("Duckling", "𓅷"), ("Swallow", "𓅨"), ("Beetle", "𓆢"), ("Lizard", "𓆈"),
    ("Frog", "𓆏"), ("Hare", "𓃹"), ("Elephant", "𓃰"), ("Giraffe", "𓃱"), ("Ram", "𓃝"), ("Papyrus", "𓇅"),
    ("Flower", "𓇗"), ("Tree", "𓆭"), ("Shrine", "𓉲"), ("Obelisk", "𓉾"),
]
DECK_NAMES_PATH = JSON_DIR / "deck_names.json"


def occasion_from_title(title: str) -> str:
    m = re.match(r"^(.+?)\s*\((.+?)\)\s*$", title)
    if m:
        return m.group(2).strip()
    if re.match(r"^family\s+connect$", title.strip(), re.I):
        return "Original Edition"
    return title.strip()


def assign_deck_names(decks: list[dict]) -> dict:
    names = json.loads(DECK_NAMES_PATH.read_text(encoding="utf-8")) if DECK_NAMES_PATH.exists() else {}
    used = {v["glyph"] for v in names.values()}
    for d in decks:
        if d["slug"] in names:
            continue
        name, glyph = next(((n, g) for n, g in DECK_NAME_POOL if g not in used), (d["title"], "𓋹"))
        names[d["slug"]] = {"name": name, "glyph": glyph, "occasion": occasion_from_title(d["title"])}
        used.add(glyph)
    DECK_NAMES_PATH.write_text(json.dumps(names, indent=1, ensure_ascii=False), encoding="utf-8")
    return names


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-spotify", action="store_true", help="Skip Spotify preview lookup")
    args = parser.parse_args()

    JSON_DIR.mkdir(parents=True, exist_ok=True)
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    REVIEW_DIR.mkdir(parents=True, exist_ok=True)

    spotify = SpotifyClient(enabled=not args.no_spotify)
    pptx_files = sorted(PPTX_DIR.glob("*.pptx"))
    if not pptx_files:
        print(f"No .pptx files found in {PPTX_DIR}", file=sys.stderr)
        sys.exit(1)

    index_entries = []
    all_stats = []

    parsed = []
    for p in pptx_files:
        print(f"Importing {p.name}...")
        parsed.append(parse_deck(p, spotify))
    names = assign_deck_names([deck for deck, _ in parsed])

    for deck, stats in parsed:
        deck.update(names[deck["slug"]])
        out_json = JSON_DIR / f"{deck['slug']}.json"
        out_json.write_text(json.dumps(deck, indent=2, ensure_ascii=False), encoding="utf-8")
        write_review(deck, stats)
        index_entries.append({
            "slug": deck["slug"],
            "title": deck["title"],
            "name": deck["name"],
            "glyph": deck["glyph"],
            "occasion": deck["occasion"],
            "file": f"jsons/family_connect/{deck['slug']}.json",
            "rounds": [{"type": r["type"], "label": r["label"], "count": len(r["questions"])} for r in deck["rounds"]],
        })
        all_stats.append(stats)

    # Keep decks built from text sources (build_text_deck.py); they have no slides to re-import from.
    index_path = JSON_DIR / "index.json"
    if index_path.exists():
        built = {e["slug"] for e in index_entries}
        for e in json.loads(index_path.read_text(encoding="utf-8")).get("decks", []):
            f = ROOT / e["file"]
            if e["slug"] not in built and f.exists() and json.loads(f.read_text(encoding="utf-8")).get("source") == "text":
                index_entries.append(e)
    index_path.write_text(json.dumps({"decks": index_entries}, indent=2, ensure_ascii=False), encoding="utf-8")

    print("\n=== IMPORT SUMMARY ===")
    total_img = 0
    total_mus = 0
    total_found = 0
    for st in all_stats:
        r_str = ", ".join(f"{lbl}: {cnt}" for lbl, _, cnt in st["rounds"])
        print(f"- {st['title']} ({st['slug']}): {r_str} | imgs={st['images']} | audio={st['music_found']}/{st['music_total']}")
        if st["music_missing"]:
            print(f"    Missing previews: {st['music_missing']}")
        if st["warnings"]:
            print(f"    Warnings: {st['warnings']}")
        total_img += st["images"]
        total_mus += st["music_total"]
        total_found += st["music_found"]
    print(f"TOTAL: {len(all_stats)} decks, {total_img} images, {total_found}/{total_mus} audio previews.")


if __name__ == "__main__":
    main()
