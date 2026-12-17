# Troped Catalog Audit: Why Staple TV Shows Are Missing

**Scope:** Investigation of `jsons/troped_data.json` (1,701 shows; `dailyLimit = 730`) against `scripts/troped/tropedGenerator.py`, `scripts/troped/tropedDeduper.py`, `scripts/troped/buildTropedData.py`, live TMDB metadata, and 2025 English Wikipedia pageviews (via Wikidata sitelinks + Wikimedia REST API).

---

## Executive Summary & Upstream Pipeline Gap

Before tracing individual titles, one structural finding explains several apparent paradoxes (especially **Rugrats**, **Lizzie McGuire**, **Doug**, **Arthur**, and **Dawson's Creek**):

1. **The intermediate cache files (`troped_full_tmdb.json` and `troped_wiki_summaries.json`) consumed by `buildTropedData.py --from-cache` are not in the repository**, and the catalog in `jsons/troped_data.json` was **not** produced directly from the committed `tropedGenerator.py` (dated Dec 2025) alone.
2. **Empirical reverse-engineering of `jsons/troped_data.json` against all 2,201 English-language scripted TMDB shows from 1980–2015 (`vote_count >= 30`) reveals the exact effective filters used by the un-committed upstream fetch script:**
   - **`Kids` (`10762`) hard 400-vote wall + secondary upstream kids prune:** Across 1980–2015, **0 of 239** `Kids`-tagged shows with `< 400` votes made it into `troped_data.json` (minimum in-catalog `Kids` vote count is `403` for *The Marvelous Misadventures of Flapjack* and `418` for *Kenan & Kel*). Even **above 400 votes**, 12 `Kids` shows are missing (*PAW Patrol*, *Rugrats*, *Peppa Pig*, *Timon and Pumbaa*, *Pucca*, *The Smurfs*, *Sofia the First*, *Inspector Gadget*, *Aaahh!!! Real Monsters*, *¡Mucha Lucha!*, *Mickey Mouse Clubhouse*, *Aladdin*), whereas **0** unexplained non-`Kids` shows are missing in the entire 1980–2015 dataset.
   - **2000–2015 non-`Kids` vote floor:** Effectively `~170` votes (47 shows with `166–199` votes are present, vs. `0` below `166`), close to `tropedGenerator.py`'s `200`-vote rule.
   - **Pre-2000 non-`Kids` vote floor:** Effectively `~66` votes (minimum in-catalog is `66`; `0` of `38` shows in the `50–59` band are present) because the discover pull / `TOTAL_TARGET` cap stopped before reaching `50` votes.
   - **Curated/override exceptions exist upstream:** `buildTropedData.py` references `s.get("is_curated")`, and `Dawson's Creek` (`10766:Soap`) plus several low-vote 2025–2026 titles (*Win or Lose* at 156 votes, *Avatar: Seven Havens* at 225) are present in `troped_data.json` despite violating `tropedGenerator.py`.
   - **Hidden bug in `tropedGenerator.py` (lines 60–63):** `seen_titles.add(title)` executes **before** all genre/vote/keyword filters. If a same-titled reboot or foreign entry appears first and is rejected by a filter, it poisons `seen_titles` and silently drops the canonical original later in the loop.

---

## 1. Trace of Requested Shows Through Every Pipeline Stage

Out of the 36 specific titles checked (plus all *Degrassi* entries), **29 are present** in `jsons/troped_data.json` (note: *Sabrina the Teenage Witch* is present with a comma as `Sabrina, the Teenage Witch`) and **7 (+ 7 additional Degrassi entries) are missing**.

### Missing Shows (Detailed Stage-by-Stage Trace)

| Show | TMDB ID | Year | TMDB Votes | Genres (IDs) | Lang / Country | `tropedGenerator.py` | Upstream `troped_full_tmdb.json` | `buildTropedData.py` | Final Status & Root Cause |
| :--- | :---: | :---: | :---: | :--- | :---: | :--- | :--- | :--- | :--- |
| **Rugrats** | `3022` | 1991 | 793 | Family (10751), Animation (16), Kids (10762), Comedy (35) | `en` / US | **PASS** (page 35; TV-Y7; 387-char clean overview) | **DROPPED** (one of 12 `Kids >= 400` shows excluded upstream) | Listed in `ALL_AGES_ICONS` (dead reference; only icon in set missing from JSON) | **MISSING** — Upstream `Kids (10762)` gate/prune (or title collision with *Rugrats* 2021 `id=124920`, 138 votes, if an earlier popularity-sorted pull hit `seen_titles` before filtering). |
| **Lizzie McGuire** | `4575` | 2001 | 367 | Comedy (35), Kids (10762), Family (10751) | `en` / US | **PASS** (367 >= 200; TV-G; 347-char clean overview) | **DROPPED** (`Kids` < 400 empirical wall) | Never reached | **MISSING** — Undocumented upstream `Kids (10762)` `< 400` vote floor. |
| **Doug** | `384` | 1991 | 265 | Animation (16), Comedy (35), Kids (10762) | `en` / US | **PASS** (265 >= 50; TV-Y7; 112-char clean overview) | **DROPPED** (`Kids` < 400 empirical wall) | Never reached | **MISSING** — Undocumented upstream `Kids (10762)` `< 400` vote floor. |
| **Arthur** | `2153` | 1996 | 196 | Animation (16), Comedy (35), Kids (10762), Family (10751) | `en` / US, CA | **PASS** (196 >= 50; 160-char clean overview) | **DROPPED** (`Kids` < 400 empirical wall) | Never reached | **MISSING** — Undocumented upstream `Kids (10762)` `< 400` vote floor. |
| **As Told by Ginger** | `1760` | 2000 | 109 | Family (10751), Animation (16), Comedy (35), Kids (10762) | `en` / US | **DROPPED** (`2000–2015` vote tier: `109 < 200`) | **DROPPED** (also `< 400` `Kids` wall) | Never reached | **MISSING** — `2000–2015` scripted vote floor (`109 < 200`) + `Kids` `< 400` wall. |
| **Even Stevens** | `3200` | 2000 | 95 | Comedy (35) | `en` / US | **DROPPED** (`2000–2015` vote tier: `95 < 200`) | **DROPPED** (`95 < ~170` effective floor) | Never reached | **MISSING** — `2000–2015` scripted vote floor (`95 < 200`). |
| **Degrassi: The Next Generation** *(TMDB name: `Degrassi`)* | `1948` | 2001 | 115 | Drama (18), Soap (10766) | `en` / CA | **DROPPED** (`STRICT_BANS: 10766 Soap` **and** `2000–2015` vote tier `115 < 200`) | **DROPPED** | Never reached | **MISSING** — Double-killed by `STRICT_BANS: Soap (10766)` and `2000–2015` vote tier (`115 < 200`). |
| **Degrassi: Next Class** | `65152` | 2016 | 79 | Drama (18) | `en` / CA | **DROPPED** (`2016+` vote tier: `79 < 400`) | **DROPPED** | Never reached | **MISSING** — `2016+` vote floor (`79 < 400`). |
| **Degrassi Junior High** | `173` | 1987 | 37 | Drama (18), Soap (10766) | `en` / CA | **DROPPED** (`Soap`, `<2000` vote tier `37 < 50`, empty overview `len=0`) | **DROPPED** | Never reached | **MISSING** — `Soap (10766)`, `< 50` votes, and empty TMDB overview. |
| **Degrassi High** | `4457` | 1989 | 14 | Drama (18), Soap (10766) | `en` / CA | **DROPPED** (`Soap`, `<2000` vote tier `14 < 50`) | **DROPPED** | Never reached | **MISSING** — `Soap (10766)` and `< 50` votes. |
| **The Kids of Degrassi Street** | `995` | 1979 | 10 | Family (10751), Drama (18) | `en` / CA | **DROPPED** (`<2000` vote tier: `10 < 50`) | **DROPPED** | Never reached | **MISSING** — `< 50` votes. |
| **Degrassi: Minis / Talks / Unscripted** | `196516` / `1471` / `2594` | 2006 / 1992 / 2004 | 2 / 3 / 0 | Drama / Documentary / none | `en` / CA | **DROPPED** (votes, Doc/overview purge) | **DROPPED** | Never reached | **MISSING** — Appropriately excluded (minisodes/documentary/unscripted). |

### Present Shows (Confirmed in `jsons/troped_data.json`)

*(Indices `0..729` are in the **Daily Pool**; `730..1700` are **Search-Only / Guessable**.)*

| Show | TMDB ID | Year | TMDB Votes | Genres | Status in `troped_data.json` |
| :--- | :---: | :---: | :---: | :--- | :--- |
| **Malcolm in the Middle** | `2004` | 2000 | 5,080 | Comedy | Present (`#49`, Daily Pool) |
| **Smallville** | `4604` | 2001 | 4,712 | Sci-Fi & Fantasy, Action & Adventure, Drama | Present (`#53`, Daily Pool) |
| **Buffy the Vampire Slayer** | `95` | 1997 | 2,129 | Comedy, Drama, Sci-Fi & Fantasy | Present (`#80`, Daily Pool) |
| **Full House** | `4313` | 1987 | 1,205 | Comedy, Family | Present (`#81`, Daily Pool) |
| **Saved by the Bell** | `4345` | 1989 | 752 | Family, Comedy | Present (`#141`, Daily Pool) |
| **Cheers** | `141` | 1982 | 745 | Comedy | Present (`#144`, Daily Pool) |
| **Sabrina the Teenage Witch** | `605` | 1996 | 1,271 | Comedy, Family, Sci-Fi & Fantasy | Present (`#146`, Daily Pool — titled `Sabrina, the Teenage Witch`) |
| **ER** | `4588` | 1994 | 1,005 | Drama | Present (`#194`, Daily Pool) |
| **Frasier** | `3452` | 1993 | 983 | Comedy, Family | Present (`#201`, Daily Pool) |
| **Freaks and Geeks** | `2382` | 1999 | 973 | Drama, Comedy | Present (`#203`, Daily Pool) |
| **Gilmore Girls** | `4586` | 2000 | 1,361 | Comedy, Drama | Present (`#233`, Daily Pool) |
| **Home Improvement** | `1558` | 1991 | 774 | Comedy | Present (`#255`, Daily Pool) |
| **The Golden Girls** | `1678` | 1985 | 434 | Comedy | Present (`#265`, Daily Pool) |
| **Family Matters** | `2685` | 1989 | 385 | Comedy, Family | Present (`#291`, Daily Pool) |
| **Dawson's Creek** | `2327` | 1998 | 652 | Drama, **Soap (10766)** | Present (`#298`, Daily Pool — only `Soap` show in catalog; rescued by upstream curated override) |
| **The O.C.** | `2673` | 2003 | 1,003 | Drama | Present (`#314`, Daily Pool) |
| **Hey Arnold!** | `537` | 1996 | 1,020 | Animation, Comedy, Drama, Family | Present (`#320`, Daily Pool — note: NOT tagged `Kids` on TMDB, and in `ALL_AGES_ICONS`) |
| **Boy Meets World** | `1777` | 1993 | 604 | Drama, Comedy, Family | Present (`#328`, Daily Pool) |
| **Veronica Mars** | `1432` | 2004 | 755 | Mystery, Drama, Comedy | Present (`#395`, Daily Pool) |
| **Daria** | `2131` | 1997 | 709 | Comedy, Animation | Present (`#434`, Daily Pool) |
| **Zoey 101** | `1778` | 2005 | 1,085 | Comedy | Present (`#455`, Daily Pool) |
| **One Tree Hill** | `269` | 2003 | 647 | Drama | Present (`#460`, Daily Pool) |
| **Hannah Montana** | `4610` | 2006 | 765 | Comedy, Family | Present (`#582`, Daily Pool) |
| **7th Heaven** | `4550` | 1996 | 258 | Family, Drama, Comedy | Present (`#909`, Search-Only) |
| **That's So Raven** | `4602` | 2003 | 303 | Comedy, Sci-Fi & Fantasy | Present (`#1111`, Search-Only) |
| **The Fairly OddParents** | `4630` | 2001 | 1,171 | Animation, Comedy, Sci-Fi & Fantasy, Kids | Present (`#1545`, Search-Only — `Kids >= 400`, demoted by `0.12x` non-icon multiplier) |
| **Recess** | `1546` | 1997 | 552 | Animation, Kids, Comedy | Present (`#1613`, Search-Only — `Kids >= 400`, demoted by `0.12x`) |
| **The Suite Life of Zack & Cody** | `4605` | 2005 | 723 | Comedy, Family, Kids | Present (`#1625`, Search-Only — `Kids >= 400`, demoted by `0.12x`) |
| **Kim Possible** | `2345` | 2002 | 597 | Animation, Action & Adventure, Comedy, Kids | Present (`#1638`, Search-Only — `Kids >= 400`, demoted by `0.12x`) |

---

## 2. Top 60 Missing Notable English-Language Scripted Shows (1980–2015, US/UK/CA/AU)

**Methodology:** Pulled all **2,201** English-language scripted shows from TMDB `/discover/tv` (`1980–2015`, `vote_count >= 30`, excluding Documentary/News/Reality/Talk; retaining Soap), yielding **1,296** missing US/UK/CA/AU shows (excluding intentional `DROP_IDS`/`DROP_TITLES_EXACT` reboots). Enriched a 450-show candidate pool (all missing `>= 110` votes + special-filter misses `>= 50` votes + curated low-vote staples) via TMDB `/tv/{id}?append_to_response=external_ids`, resolved exact English Wikipedia titles via Wikidata `wbgetentities` (445/450 matched), and ranked by **total 2025 English Wikipedia pageviews** (`all-access/user`, Wikimedia REST API). Non-scripted panel/magazine shows (*Would I Lie to You?*, *Reading Rainbow*) were excluded from the scripted ranking below.

| Rank | Title | Year | Network | TMDB Votes | Excluding Filter(s) | 2025 Wiki Pageviews |
| :---: | :--- | :---: | :--- | :---: | :--- | :---: |
| 1 | **The Big C** | 2010 | Showtime | 154 | `VoteTier: 2000–2015 (<200)` | 919,956 |
| 2 | **EastEnders** | 1985 | BBC One | 236 | `STRICT_BANS: Soap (10766)` | 909,298 |
| 3 | **Peppa Pig** | 2004 | Channel 5 | 775 | `KidsGate (>=400, upstream)` | 902,775 |
| 4 | **Teletubbies** | 1997 | BBC Two / PBS Kids | 176 | `KidsFloor (<400)` | 833,655 |
| 5 | **Wolf Hall** | 2015 | BBC One | 158 | `VoteTier: 2000–2015 (<200)` | 782,655 |
| 6 | **PAW Patrol** | 2013 | Nickelodeon | 833 | `KidsGate (>=400, upstream)` | 699,825 |
| 7 | **Big Love** | 2006 | HBO | 157 | `VoteTier: 2000–2015 (<200)` | 695,433 |
| 8 | **Gavin & Stacey** | 2007 | BBC Three | 136 | `VoteTier: 2000–2015 (<200)` | 690,071 |
| 9 | **Grantchester** | 2014 | ITV1 | 156 | `VoteTier: 2000–2015 (<200)` | 636,753 |
| 10 | **My Little Pony: Friendship Is Magic** | 2010 | Hub Network | 794 | `ColonRule (Anim + ':')` | 608,831 |
| 11 | **Neighbours** | 1985 | Network 10 | 64 | `STRICT_BANS: Soap (10766)` | 570,917 |
| 12 | **Thomas & Friends** | 1984 | ITV1 | 167 | `KidsFloor (<400)` | 516,203 |
| 13 | **The Bold and the Beautiful** | 1987 | CBS | 153 | `STRICT_BANS: Soap (10766)` | 496,944 |
| 14 | **Arthur** | 1996 | PBS | 196 | `KidsFloor (<400)` | 494,333 |
| 15 | **Top Boy** | 2011 | Channel 4 | 165 | `VoteTier: 2000–2015 (<200)` | 489,932 |
| 16 | **Foyle's War** | 2002 | ITV1 | 119 | `VoteTier: 2000–2015 (<200)` | 475,843 |
| 17 | **Home and Away** | 1988 | Seven Network | 78 | `STRICT_BANS: Soap (10766)` | 444,194 |
| 18 | **Rugrats** | 1991 | Nickelodeon | 793 | `KidsGate (>=400, upstream)` | 437,749 |
| 19 | **Barney & Friends** | 1992 | PBS Kids | 119 | `KidsFloor (<400)` | 434,676 |
| 20 | **Degrassi** *(The Next Generation)* | 2001 | CTV / Much | 115 | `STRICT_BANS: Soap (10766)`, `VoteTier (<200)` | 426,241 |
| 21 | **George Lopez** | 2002 | ABC | 116 | `VoteTier: 2000–2015 (<200)` | 414,534 |
| 22 | **Doc Martin** | 2004 | ITV1 | 147 | `VoteTier: 2000–2015 (<200)` | 406,921 |
| 23 | **When Calls the Heart** | 2014 | Hallmark Channel | 164 | `VoteTier: 2000–2015 (<200)` | 382,359 |
| 24 | **LazyTown** | 2004 | Nick Jr. | 134 | `VoteTier (<200)`, `KidsFloor (<400)` | 373,453 |
| 25 | **Blue's Clues** | 1996 | Nickelodeon | 275 | `KidsFloor (<400)` | 372,458 |
| 26 | **The Royals** | 2015 | E! | 131 | `VoteTier: 2000–2015 (<200)` | 369,396 |
| 27 | **Shaun the Sheep** | 2007 | BBC One | 303 | `KidsFloor (<400)` | 365,390 |
| 28 | **Felicity** | 1998 | The WB | 99 | `STRICT_BANS: Soap (10766)` | 360,418 |
| 29 | **Pingu** | 1986 | CBeebies | 167 | `KidsFloor (<400)` | 348,533 |
| 30 | **Empire** | 2015 | FOX | 782 | `STRICT_BANS: Soap (10766)` | 344,486 |
| 31 | **Ninjago: Masters of Spinjitzu** | 2012 | Cartoon Network | 810 | `ColonRule (Anim + ':')` | 340,556 |
| 32 | **Hollyoaks** | 1995 | Channel 4 | 71 | `STRICT_BANS: Soap (10766)` | 335,399 |
| 33 | **Sofia the First** | 2013 | Disney Junior | 559 | `KidsGate (>=400, upstream)` | 335,095 |
| 34 | **Reba** | 2001 | The WB | 126 | `VoteTier: 2000–2015 (<200)` | 332,820 |
| 35 | **Lizzie McGuire** | 2001 | Disney Channel | 367 | `KidsFloor (<400)` | 329,954 |
| 36 | **Bob the Builder** | 1999 | BBC One | 135 | `KidsFloor (<400)` | 329,503 |
| 37 | **Dynasty** | 1981 | ABC | 138 | `STRICT_BANS: Soap (10766)` | 321,051 |
| 38 | **Spooks** *(MI-5)* | 2002 | BBC One | 157 | `VoteTier: 2000–2015 (<200)` | 320,712 |
| 39 | **Reno 911!** | 2003 | Comedy Central | 211 | `OverviewKw ("unscripted")` | 314,950 |
| 40 | **Melrose Place** | 1992 | FOX | 203 | `STRICT_BANS: Soap (10766)` | 300,588 |
| 41 | **Designing Women** | 1986 | CBS | 40 | `VoteTier: <2000 (<50)` | 294,663 |
| 42 | **Casualty** | 1986 | BBC One | 88 | `STRICT_BANS: Soap (10766)` | 293,752 |
| 43 | **The Magic School Bus** | 1994 | PBS Kids | 146 | `KidsFloor (<400)` | 284,816 |
| 44 | **The Wild Thornberrys** | 1998 | Nickelodeon | 314 | `KidsFloor (<400)` | 282,980 |
| 45 | **Lilo & Stitch: The Series** | 2003 | ABC / Disney | 671 | `ColonRule (Anim + ':')` | 278,415 |
| 46 | **Captain Planet and the Planeteers** | 1990 | TBS | 275 | `KidsFloor (<400)` | 278,063 |
| 47 | **Mickey Mouse Clubhouse** | 2006 | Disney Junior | 400 | `KidsGate (>=400, upstream)` | 276,079 |
| 48 | **Fraggle Rock** | 1983 | CBC / HBO | 203 | `KidsFloor (<400)` | 275,186 |
| 49 | **The L Word** | 2004 | Showtime | 882 | `STRICT_BANS: Soap (10766)` | 274,605 |
| 50 | **The Backyardigans** | 2004 | Treehouse TV | 126 | `VoteTier (<200)`, `KidsFloor (<400)` | 272,045 |
| 51 | **Life in Pieces** | 2015 | CBS | 154 | `VoteTier: 2000–2015 (<200)` | 268,574 |
| 52 | **The Adventures of Pete & Pete** | 1993 | Nickelodeon | 52 | `KidsFloor (<400)` | 267,345 |
| 53 | **All That** | 1994 | Nickelodeon | 44 | `VoteTier: <2000 (<50)` | 267,150 |
| 54 | **Devious Maids** | 2013 | Lifetime | 156 | `VoteTier: 2000–2015 (<200)` | 264,513 |
| 55 | **Pee-wee's Playhouse** | 1986 | CBS | 60 | `KidsFloor (<400)` | 263,310 |
| 56 | **Moral Orel** | 2005 | Adult Swim | 112 | `VoteTier: 2000–2015 (<200)` | 261,203 |
| 57 | **Total Drama: Revenge of the Island** | 2012 | Teletoon | 60 | `ColonRule (Anim + ':')`, `VoteTier (<200)` | 260,668 |
| 58 | **Codename: Kids Next Door** | 2002 | Cartoon Network | 799 | `ColonRule (Anim + ':')` | 260,652 |
| 59 | **Space Ghost Coast to Coast** | 1994 | Cartoon Network | 126 | `STRICT_BANS: Talk (10767)` | 256,228 |
| 60 | **Octonauts** | 2010 | CBeebies | 62 | `VoteTier (<200)`, `KidsFloor (<400)` | 252,301 |

**Just outside the Top 60 (notable runners-up, 170k–245k views):** *Dora the Explorer* (244k, `KidsFloor`), *Rocko's Modern Life* (242k, `KidsFloor`), *Superman: The Animated Series* (239k, `ColonRule`), *Doug* (233k, `KidsFloor`), *Living Single* (232k, `DiscoverCap <70`), *The Avengers: Earth's Mightiest Heroes* (231k, `ColonRule`), *Clone High* (229k, `VoteTier <200`), *Girlfriends* (214k, `VoteTier <200`), *Hot in Cleveland* (209k, `VoteTier <200`), *Enlightened* (206k, `VoteTier <200`), *Moesha* (201k, `DiscoverCap <70`), *Even Stevens* (201k, `VoteTier <200`), *Sister, Sister* (194k, `KidsFloor`), *The Proud Family* (192k, `VoteTier + KidsFloor`), *The Bernie Mac Show* (183k, `VoteTier <200`), *The Adventures of Jimmy Neutron: Boy Genius* (178k, `ColonRule + Title>40`), *Rocket Power* (177k, `KidsFloor`), *Static Shock* (174k, `KidsFloor`), *Inspector Gadget* (172k, `KidsGate`), *Aaahh!!! Real Monsters* (171k, `KidsGate`), *Ben 10: Alien Force* (168k, `ColonRule`).

---

## 3. Root Cause Summary & Minimal Pipeline Fixes

### Quantitative Breakdown of All 1,338 Missing 1980–2015 English Scripted Shows (`votes >= 30`)

| Primary Exclusion Cause | Count | Share | Examples |
| :--- | :---: | :---: | :--- |
| **`VoteTier: 2000–2015 (<200)`** | 890 | 66.5% | *The Big C*, *Wolf Hall*, *Big Love*, *Gavin & Stacey*, *Top Boy*, *Foyle's War*, *George Lopez*, *Reba*, *Even Stevens*, *Clone High*, *As Told by Ginger*, *The Bernie Mac Show* |
| **`VoteTier: <2000 (<50)`** | 152 | 11.4% | *Designing Women*, *All That*, *Degrassi Junior High*, *Degrassi High* |
| **Empirical `Kids (10762)` `< 400` Floor** | 109 *(263 total)* | 8.1% | *Lizzie McGuire*, *Doug*, *Arthur*, *Rocko's Modern Life*, *Rocket Power*, *The Wild Thornberrys*, *Blue's Clues*, *The Magic School Bus*, *Sister, Sister*, *The Adventures of Pete & Pete* |
| **Animation Colon Rule (`16` + `':'` + `<2000`)** | 55 | 4.1% | *My Little Pony: Friendship Is Magic*, *Codename: Kids Next Door*, *Superman: The Animated Series*, *The Avengers: Earth's Mightiest Heroes*, *Ben 10: Alien Force*, *Jimmy Neutron* |
| **Discover Cap (`<2000`, `50–69` votes)** | 50 | 3.7% | *Living Single* (58), *Moesha* (54), *Pee-wee's Playhouse* (60) |
| **`STRICT_BANS: Soap (10766)`** | 27 | 2.0% | *The L Word* (882), *Empire* (782), *EastEnders* (236), *Melrose Place* (203), *Dynasty* (138), *Degrassi* (115), *Felicity* (99) |
| **`DROP_IDS` / `DROP_TITLES_EXACT`** | 19 | 1.4% | Intentional weak-reboot drops (*Knight Rider 2008*, *V 2009*, *TMNT 2012*) |
| **Upstream `Kids >= 400` Gate** | 12 | 0.9% | *Rugrats* (793), *PAW Patrol* (833), *Peppa Pig* (775), *The Smurfs* (611), *Inspector Gadget* (461), *Aaahh!!! Real Monsters* (450) |
| **Title `> 40` chars / Overview Keyword Purge / Empty Overview** | 24 | 1.8% | *Reno 911!* (`"unscripted"`), *Code Black* (`"documentary"`), *The Muppets* (`"documentary"`), *The Adventures of Jimmy Neutron: Boy Genius* (43 chars) |

### Recommended Minimal Pipeline Changes

1. **Lower scripted vote floors for the guessable catalog (leaving Daily Pool untouched):**
   - `buildTropedData.py` already separates the Daily Pool (`DAILY_LIMIT = 730`, ranked by `daily_prominence_score`) from the guessable catalog. Lowering the fetch floors to **`2000–2015 >= 80`**, **`<2000 >= 30`** (and raising `TOTAL_TARGET` / removing the ~66-vote discover truncation) recovers hundreds of high-recognition UK/US/CA staples (*The Big C*, *Big Love*, *Gavin & Stacey*, *Wolf Hall*, *Top Boy*, *Foyle's War*, *George Lopez*, *Reba*, *Even Stevens*, *As Told by Ginger*, *Clone High*, *Living Single*, *Moesha*, *Designing Women*, *All That*) with zero impact on daily puzzle difficulty.
2. **Remove the undocumented upstream `Kids (10762) >= 400` wall & fix the `Rugrats` drop:**
   - `buildTropedData.py` *already* keeps non-iconic kids shows out of the Daily Pool via `mult *= 0.12` (lines 828–830), so the upstream `400`-vote `Kids` wall is redundant and is solely responsible for dropping *Lizzie McGuire*, *Doug*, *Arthur*, *Rocko's Modern Life*, *Rocket Power*, *The Wild Thornberrys*, *Sister, Sister*, and *The Adventures of Pete & Pete*.
   - Check in the upstream fetch script that generates `troped_full_tmdb.json` and remove whatever rule/prune dropped the 12 `Kids >= 400` shows (especially **Rugrats**, `id=3022`, which is already in `ALL_AGES_ICONS`).
   - In `tropedGenerator.py`, move `seen_titles.add(title)` (lines 60–63) to **after** all filter checks (or dedupe by TMDB `id` / `(title, year)` since `buildTropedData.py` already disambiguates duplicate titles at lines 849–869).
3. **Relax `STRICT_BANS` for `Soap (10766)` when paired with `Drama (18)`:**
   - Allow `10766` if `18 in genre_ids` and `vote_count >= 100` (or via allowlist). This immediately rescues *The L Word* (882), *Empire* (782), *EastEnders* (236), *Melrose Place* (203), *Dynasty* (138), *Degrassi* (115), and *Felicity* (99) — matching the exception already made for *Dawson's Creek*.
4. **Relax the Animation Colon Rule (`16 in genre_ids and ':' in title`):**
   - Lower the bypass threshold from `2000` to `400` votes (or only block obvious franchise spinoff subtitles). This rescues *My Little Pony: Friendship Is Magic* (794), *Codename: Kids Next Door* (799), *The Avengers: Earth's Mightiest Heroes* (809), *Superman: The Animated Series* (403), *Ninjago: Masters of Spinjitzu* (810), *Lilo & Stitch: The Series* (671), and *Ben 10: Alien Force* (1,209).
5. **Narrow the overview keyword purge:**
   - Do not reject scripted shows (`Comedy` or `Drama` without `Documentary`/`Reality`) on substrings `"documentary"` or `"unscripted"` — this eliminates false positives on mockumentaries/improvised comedies like *Reno 911!*, *The Muppets*, and doc-adapted dramas like *Code Black*.
6. **Add a small `CURATED_ALLOWLIST_IDS` (TMDB IDs) to the fetch script:**
   - TMDB systematically under-votes pre-streaming broadcast staples (especially 1980s–90s US network/Black sitcoms, 1990s Nick/Disney, and UK/Canadian hits). A 40–60 ID allowlist guarantees cultural staples (*Rugrats*, *Degrassi*, *Arthur*, *Doug*, *Lizzie McGuire*, *Even Stevens*, *As Told by Ginger*, *Space Ghost Coast to Coast*, *Living Single*, *Designing Women*, *The Adventures of Pete & Pete*, *Gavin & Stacey*, etc.) can never silently regress.
