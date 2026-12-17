# Troped Catalog v2 Experiment — Before vs. After Comparison

**Play-test URL:** `http://127.0.0.1:8090/troped.html?data=v2` (default `troped.html` remains unchanged on `jsons/troped_data.json`).

## 1. Catalog Size & High-Level Diff

| Metric | Live (v1) | Experiment (v2) | Delta |
| :--- | :---: | :---: | :---: |
| Total guessable shows | 1,701 | 2,463 | +762 (+44.8%) |
| Daily answer pool (`dailyLimit`) | 730 | 730 | 0 (23 swapped) |
| Guess-only shows | 971 | 1,733 | +762 |
| Shows added in v2 | — | **923** | — |
| Shows removed from live | — | **161** | — |
| JSON file size (raw) | 979.8 KB | 1446.0 KB | +466.2 KB |

### Why shows were removed & what lowering the `2016+` floor to 200 would add

- Of the **161** live shows not in v2, **89** are `2016+` scripted shows with `200–399` TMDB votes (e.g., *Abbott Elementary*, *The Righteous Gemstones*, *Reservation Dogs*, *Nobody Wants This*, *A Man on the Inside*, *The Good Fight*, *The Rehearsal*, *Ghosts (UK)*, *Pachinko*, *Tracker*). The remaining **72** are mostly `<200`-vote 2024–2026 titles that were pulled via an upstream popularity/recency pass (e.g., *Win or Lose* at 156 votes, *Avatar: Seven Havens* at 225) or non-competition reality/talk shows.
- **What lowering `>= 2016` from `400` to `200` votes would add:** **362** additional shows (including restoring those 89 live shows, plus ~273 new 2016–2026 shows). Top examples in the `2016+` 200–399 band: *We Are Who We Are* (2020, 399v), *A Good Girl's Guide to Murder* (2024, 397v), *The Residence* (2025, 394v), *Living with Yourself* (2019, 391v), *Alias Grace* (2017, 390v), *Cruel Summer* (2021, 389v), *Our Flag Means Death* (2022, 387v), *Your Friends & Neighbors* (2025, 387v), *Away* (2020, 386v), *Alex Rider* (2020, 384v), *Teenage Bounty Hunters* (2020, 383v), *Dash & Lily* (2020, 383v).

## 2. Breakdown of the 923 v2 Additions

### By Decade

| Decade | Added Shows | Share |
| :--- | :---: | :---: |
| Pre-1980 | 133 | 14.4% |
| 1980s | 110 | 11.9% |
| 1990s | 200 | 21.7% |
| 2000s | 189 | 20.5% |
| 2010s | 252 | 27.3% |
| 2020s | 39 | 4.2% |

### By Format / Genre Bucket

| Bucket | Added Shows | Share |
| :--- | :---: | :---: |
| Kids / Family | 267 | 28.9% |
| Live-Action Drama | 260 | 28.2% |
| Live-Action Comedy | 143 | 15.5% |
| Anime | 62 | 6.7% |
| Live-Action Comedy-Drama | 54 | 5.9% |
| Reality Competition | 48 | 5.2% |
| Live-Action Other (Sci-Fi/Action/Crime) | 45 | 4.9% |
| Sketch & Variety | 23 | 2.5% |
| Adult Animation | 21 | 2.3% |

*Raw Troped format breakdown of additions:* Live-Action: 502, Animation: 241, Anime: 62, Reality Competition: 48, Family Live-Action: 26, Sketch & Variety: 23, Adult Animation: 21.

### By Origin Country (Top 10) & Network (Top 15)

| Country | Added | Share | | Top Networks | Added |
| :--- | :---: | :---: | --- | :--- | :---: |
| US | 586 | 63.5% | | ABC | 103 |
| GB | 172 | 18.6% | | CBS | 84 |
| CA | 70 | 7.6% | | NBC | 76 |
| JP | 63 | 6.8% | | BBC One | 71 |
| AU | 11 | 1.2% | | Syndication | 41 |
| FR | 7 | 0.8% | | ITV1 | 40 |
| DE | 3 | 0.3% | | FOX | 35 |
| MX | 2 | 0.2% | | Nickelodeon | 28 |
| CO | 1 | 0.1% | | Netflix | 26 |
| IN | 1 | 0.1% | | Cartoon Network | 22 |
|  | |  | | Disney Channel | 21 |
|  | |  | | The WB | 19 |
|  | |  | | BBC Two | 18 |
|  | |  | | HBO | 16 |
|  | |  | | AT-X | 14 |

## 3. Daily Answer Pool Changes (Top 730)

- **23 of 730** daily pool slots changed (**96.8%** retained).
- Of the 23 entrants, **22** are brand-new v2 shows (e.g., *Rugrats*, Soap+Drama staples like *The L Word* / *Empire* / *EastEnders* / *Melrose Place* / *Dynasty*, and newly-unblocked animation/classic hits) and **1** were already in live as guess-only and rose into top 730 due to updated TMDB vote counts.
- Of the 23 shows that left the daily pool, **23** remain in v2 as guess-only and **0** were removed from the catalog.

### Entered Daily Pool (23 shows)

| New Rank | Title | Year | TMDB Votes | Source |
| :---: | :--- | :---: | :---: | :--- |
| #43 | Yo soy Betty, la fea | 1999 | 3627 | New in v2 |
| #60 | Drawn Together | 2004 | 1391 | New in v2 |
| #101 | Top Gear | 2002 | 958 | New in v2 |
| #123 | El Señor de los Cielos | 2013 | 3797 | New in v2 |
| #184 | Whose Line Is It Anyway? (US) | 1998 | 391 | New in v2 |
| #267 | The D'Amelio Show | 2021 | 686 | New in v2 |
| #340 | Rugrats | 1991 | 793 | New in v2 |
| #356 | Sesame Street | 1969 | 307 | New in v2 |
| #419 | Dallas | 1978 | 265 | New in v2 |
| #470 | Super Dragon Ball Heroes | 2018 | 3167 | New in v2 |
| #480 | Shadow Hunter | 2005 | 923 | New in v2 |
| #499 | The L Word | 2004 | 882 | New in v2 |
| #562 | Doña Bárbara | 2008 | 760 | New in v2 |
| #620 | The Young and the Restless | 1973 | 171 | New in v2 |
| #642 | EastEnders | 1985 | 236 | New in v2 |
| #660 | Deadliest Catch | 2005 | 183 | New in v2 |
| #673 | Days of Our Lives | 1965 | 159 | New in v2 |
| #675 | High School DxD | 2012 | 2099 | New in v2 |
| #694 | Dynasty | 2017 | 916 | New in v2 |
| #698 | VisionQuest | 2026 | 652 | Rose from live #732 |
| #707 | Empire | 2015 | 782 | New in v2 |
| #713 | DARLING in the FRANXX | 2018 | 1968 | New in v2 |
| #721 | Record of Ragnarok | 2021 | 1939 | New in v2 |

### Left Daily Pool (23 shows)

| Old Rank | Title | Year | TMDB Votes | Status in v2 |
| :---: | :--- | :---: | :---: | :--- |
| #525 | The Jeffersons | 1975 | 136 | Guess-Only (#764) |
| #534 | Shrinking | 2023 | 792 | Guess-Only (#779) |
| #537 | Unbreakable Kimmy Schmidt | 2015 | 674 | Guess-Only (#790) |
| #543 | Bluey | 2018 | 772 | Guess-Only (#791) |
| #548 | Dancing with the Stars | 2005 | 145 | Guess-Only (#801) |
| #562 | Scandal | 2012 | 637 | Guess-Only (#816) |
| #574 | Halt and Catch Fire | 2014 | 621 | Guess-Only (#830) |
| #577 | Peep Show | 2003 | 476 | Guess-Only (#831) |
| #588 | Chappelle's Show | 2003 | 462 | Guess-Only (#852) |
| #589 | The Challenge | 1998 | 82 | Guess-Only (#855) |
| #610 | RIPLEY | 2024 | 466 | Guess-Only (#888) |
| #615 | The Studio | 2025 | 471 | Guess-Only (#881) |
| #616 | POSE | 2018 | 646 | Guess-Only (#892) |
| #618 | Veep | 2012 | 566 | Guess-Only (#890) |
| #627 | Sanford and Son | 1972 | 105 | Guess-Only (#913) |
| #646 | Project Runway | 2004 | 116 | Guess-Only (#931) |
| #666 | Line of Duty | 2012 | 518 | Guess-Only (#947) |
| #668 | Poker Face | 2023 | 586 | Guess-Only (#960) |
| #671 | Dopesick | 2021 | 594 | Guess-Only (#948) |
| #698 | The Diplomat | 2023 | 563 | Guess-Only (#980) |
| #699 | The Mary Tyler Moore Show | 1970 | 93 | Guess-Only (#986) |
| #700 | Girls | 2012 | 478 | Guess-Only (#993) |
| #723 | Ghosts (US) | 2021 | 531 | Guess-Only (#1011) |

## 4. Status of All 36 Staples from `missing_shows_report.md`

**Result:** **36/36** staples are now present in v2 (**24** in Daily Pool, **12** Guess-Only).

| Show | TMDB ID | Year | Votes | Live (v1) | Experiment (v2) |
| :--- | :---: | :---: | :---: | :--- | :--- |
| Rugrats | `3022` | 1991 | 793 | **MISSING** | **Daily (#340)** |
| Lizzie McGuire | `4575` | 2001 | 367 | **MISSING** | Guess-Only (#2247) |
| Doug | `384` | 1991 | 265 | **MISSING** | Guess-Only (#2216) |
| Arthur | `2153` | 1996 | 196 | **MISSING** | Guess-Only (#2266) |
| As Told by Ginger | `1760` | 2000 | 109 | **MISSING** | Guess-Only (#2394) |
| Even Stevens | `3200` | 2000 | 95 | **MISSING** | Guess-Only (#1921) |
| Degrassi: The Next Generation *(TMDB: Degrassi)* | `1948` | 2001 | 115 | **MISSING** | Guess-Only (#1797) |
| Malcolm in the Middle | `2004` | 2000 | 5080 | Daily (#50) | **Daily (#56)** |
| Smallville | `4604` | 2001 | 4713 | Daily (#54) | **Daily (#64)** |
| Buffy the Vampire Slayer | `95` | 1997 | 2130 | Daily (#81) | **Daily (#98)** |
| Full House | `4313` | 1987 | 1205 | Daily (#82) | **Daily (#99)** |
| Saved by the Bell | `4345` | 1989 | 752 | Daily (#142) | **Daily (#192)** |
| Cheers | `141` | 1982 | 745 | Daily (#145) | **Daily (#193)** |
| Sabrina, the Teenage Witch | `605` | 1996 | 1271 | Daily (#147) | **Daily (#199)** |
| ER | `4588` | 1994 | 1005 | Daily (#195) | **Daily (#266)** |
| Frasier | `3452` | 1993 | 983 | Daily (#202) | **Daily (#274)** |
| Freaks and Geeks | `2382` | 1999 | 973 | Daily (#204) | **Daily (#276)** |
| Gilmore Girls | `4586` | 2000 | 1362 | Daily (#234) | **Daily (#317)** |
| Home Improvement | `1558` | 1991 | 774 | Daily (#256) | **Daily (#350)** |
| The Golden Girls | `1678` | 1985 | 434 | Daily (#266) | **Daily (#360)** |
| Family Matters | `2685` | 1989 | 385 | Daily (#292) | **Daily (#410)** |
| Dawson's Creek | `2327` | 1998 | 652 | Daily (#299) | **Daily (#427)** |
| The O.C. | `2673` | 2003 | 1004 | Daily (#315) | **Daily (#449)** |
| Hey Arnold! | `537` | 1996 | 1020 | Daily (#321) | **Daily (#260)** |
| Boy Meets World | `1777` | 1993 | 604 | Daily (#329) | **Daily (#465)** |
| Veronica Mars | `1432` | 2004 | 756 | Daily (#396) | **Daily (#566)** |
| Daria | `2131` | 1997 | 709 | Daily (#435) | **Daily (#385)** |
| Zoey 101 | `1778` | 2005 | 1085 | Daily (#456) | **Daily (#406)** |
| One Tree Hill | `269` | 2003 | 648 | Daily (#461) | **Daily (#656)** |
| Hannah Montana | `4610` | 2006 | 765 | Daily (#583) | **Daily (#560)** |
| 7th Heaven | `4550` | 1996 | 258 | Guess-Only (#910) | Guess-Only (#921) |
| That's So Raven | `4602` | 2003 | 303 | Guess-Only (#1112) | Guess-Only (#1121) |
| The Fairly OddParents | `4630` | 2001 | 1172 | Guess-Only (#1546) | Guess-Only (#1649) |
| Recess | `1546` | 1997 | 552 | Guess-Only (#1614) | Guess-Only (#1853) |
| The Suite Life of Zack & Cody | `4605` | 2005 | 723 | Guess-Only (#1626) | Guess-Only (#1975) |
| Kim Possible | `2345` | 2002 | 597 | Guess-Only (#1639) | Guess-Only (#2084) |

## 5. Rank Inflation Under PLAIN Ranks (25 Well-Known Secrets)

Across all 25 secrets (catalog grew by **+44.8%**, from 1,701 to 2,463):

- **Overall median rank shift of old Top-25 neighbors:** **+2.0 ranks** (mean of per-secret medians: **+4.4**, range: `-1.5` to `+47.0`).
- **Average new v2-only shows entering the Top 10:** **1.84 / 10**.

### Summary Table (25 Secrets)

| Secret Show | Median Shift (Old Top-25) | New v2 Shows in Top 10 | Old #2 -> v2 Rank |
| :--- | :---: | :---: | :--- |
| **The Walking Dead** | +0.0 | 0/10 | The Walking Dead: Dead City (#2 -> #2) |
| **Friends** | +4.0 | 1/10 | Will & Grace (#2 -> #2) |
| **Breaking Bad** | +0.0 | 0/10 | Better Call Saul (#2 -> #2) |
| **The Office (US)** | +7.0 | 4/10 | The Office (UK) (#2 -> #3) |
| **Grey's Anatomy** | +3.0 | 1/10 | The Pitt (#2 -> #2) |
| **Gilmore Girls** | +2.0 | 2/10 | Dawson's Creek (#2 -> #2) |
| **Stranger Things** | +0.0 | 0/10 | Hemlock Grove (#2 -> #3) |
| **The Simpsons** | +2.0 | 1/10 | King of the Hill (#2 -> #2) |
| **Game of Thrones** | +0.0 | 0/10 | House of the Dragon (#2 -> #2) |
| **Buffy the Vampire Slayer** | +3.0 | 2/10 | Angel (#2 -> #2) |
| **Lost** | -1.0 | 0/10 | La Brea (#2 -> #3) |
| **SpongeBob SquarePants** | +12.0 | 3/10 | The Looney Tunes Show (#2 -> #2) |
| **Sex and the City** | +2.5 | 2/10 | You're the Worst (#2 -> #2) |
| **The Sopranos** | +1.0 | 1/10 | Barry (#2 -> #2) |
| **Avatar: The Last Airbender** | +14.0 | 3/10 | The Legend of Korra (#2 -> #2) |
| **Parks and Recreation** | +4.0 | 3/10 | Veep (#2 -> #5) |
| **Seinfeld** | +2.0 | 2/10 | Louie (#2 -> #2) |
| **Doctor Who** | +2.0 | 1/10 | Star Trek: Enterprise (#2 -> #2) |
| **Euphoria** | -1.0 | 1/10 | 13 Reasons Why (#2 -> #2) |
| **Succession** | +1.0 | 2/10 | Shameless (UK) (#2 -> #2) |
| **Supernatural** | +1.0 | 1/10 | Angel (#2 -> #2) |
| **Glee** | +3.0 | 2/10 | Awkward. (#2 -> #2) |
| **The Crown** | +4.0 | 3/10 | Reign (#2 -> #2) |
| **Bluey** | +47.0 | 9/10 | Tiny Toon Adventures (#2 -> #5) |
| **Ted Lasso** | -1.5 | 2/10 | Running Point (#2 -> removed) |

### Detailed Top-10 Comparisons per Secret

#### The Walking Dead *(median old Top-25 shift: +0.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | The Walking Dead: Dead City *(#2 -> #2)* | The Walking Dead: Dead City |
| #3 | Fear the Walking Dead *(#3 -> #4)* | The Walking Dead: World Beyond |
| #4 | The Walking Dead: World Beyond *(#4 -> #3)* | Fear the Walking Dead |
| #5 | Black Summer *(#5 -> #5)* | Black Summer |
| #6 | The Walking Dead: Daryl Dixon *(#6 -> #6)* | The Walking Dead: Daryl Dixon |
| #7 | Z Nation *(#7 -> #7)* | Z Nation |
| #8 | The Last of Us *(#8 -> #9)* | The Walking Dead: The Ones Who Live |
| #9 | The Walking Dead: The Ones Who Live *(#9 -> #8)* | The Last of Us |
| #10 | Resident Evil *(#10 -> #10)* | Resident Evil |
| #11 | All of Us Are Dead *(#11 -> #11)* | All of Us Are Dead |

#### Friends *(median old Top-25 shift: +4.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Will & Grace *(#2 -> #2)* | Will & Grace |
| #3 | How I Met Your Mother *(#3 -> #3)* | How I Met Your Mother |
| #4 | Rules of Engagement *(#4 -> #4)* | Rules of Engagement |
| #5 | The Big Bang Theory *(#5 -> #6)* | Living Single `*` |
| #6 | New Girl *(#6 -> #7)* | The Big Bang Theory |
| #7 | Coupling *(#7 -> #9)* | New Girl |
| #8 | Mad About You *(#8 -> #8)* | Mad About You |
| #9 | Faking It *(#9 -> #10)* | Coupling |
| #10 | Sex and the City *(#10 -> #11)* | Faking It |
| #11 | The King of Queens *(#11 -> #13)* | Sex and the City |

#### Breaking Bad *(median old Top-25 shift: +0.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Better Call Saul *(#2 -> #2)* | Better Call Saul |
| #3 | Sons of Anarchy *(#3 -> #3)* | Sons of Anarchy |
| #4 | Narcos *(#4 -> #4)* | Narcos |
| #5 | Landman *(#5 -> #5)* | Landman |
| #6 | Justified *(#6 -> #6)* | Justified |
| #7 | Snowfall *(#7 -> #7)* | Snowfall |
| #8 | Yellowstone *(#8 -> #8)* | Yellowstone |
| #9 | Animal Kingdom *(#9 -> #10)* | Dutton Ranch |
| #10 | Weeds *(#10 -> #11)* | Animal Kingdom |
| #11 | Dutton Ranch *(#11 -> #9)* | Weeds |

#### The Office (US) *(median old Top-25 shift: +7.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | The Office (UK) *(#2 -> #3)* | Parks and Recreation |
| #3 | Abbott Elementary *(#3 -> removed)* | The Office (UK) |
| #4 | Parks and Recreation *(#4 -> #2)* | Derek |
| #5 | Nathan for You *(#5 -> removed)* | The Muppets `*` |
| #6 | Derek *(#6 -> #4)* | Outsourced `*` |
| #7 | The IT Crowd *(#7 -> #7)* | The IT Crowd |
| #8 | Better Off Ted *(#8 -> #9)* | Reno 911! `*` |
| #9 | The Drew Carey Show *(#9 -> #12)* | Better Off Ted |
| #10 | Modern Family *(#10 -> #17)* | Come Fly with Me `*` |
| #11 | 30 Rock *(#11 -> #14)* | Superstore |

#### Grey's Anatomy *(median old Top-25 shift: +3.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | The Pitt *(#2 -> #2)* | The Pitt |
| #3 | Private Practice *(#3 -> #3)* | Private Practice |
| #4 | Nip/Tuck *(#4 -> #4)* | Nip/Tuck |
| #5 | ER *(#5 -> #5)* | ER |
| #6 | Chicago Med *(#6 -> #8)* | St. Elsewhere |
| #7 | New Amsterdam *(#7 -> #9)* | Code Black `*` |
| #8 | St. Elsewhere *(#8 -> #6)* | Chicago Med |
| #9 | The Good Doctor *(#9 -> #10)* | New Amsterdam (2018) |
| #10 | Masters of Sex *(#10 -> #11)* | The Good Doctor |
| #11 | Hart of Dixie *(#11 -> #14)* | Masters of Sex |

#### Gilmore Girls *(median old Top-25 shift: +2.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Dawson's Creek *(#2 -> #2)* | Dawson's Creek |
| #3 | Switched at Birth *(#3 -> #3)* | Switched at Birth |
| #4 | Glee *(#4 -> #5)* | Greek `*` |
| #5 | My So-Called Life *(#5 -> #7)* | Glee |
| #6 | Off Campus *(#6 -> #8)* | Road to Avonlea `*` |
| #7 | Awkward. *(#7 -> #11)* | My So-Called Life |
| #8 | Normal People *(#8 -> #10)* | Off Campus |
| #9 | BEEF *(#9 -> #12)* | My Life with the Walter Boys |
| #10 | One Day *(#10 -> removed)* | Normal People |
| #11 | Hart of Dixie *(#11 -> #15)* | Awkward. |

#### Stranger Things *(median old Top-25 shift: +0.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Hemlock Grove *(#2 -> #3)* | Locke & Key |
| #3 | Locke & Key *(#3 -> #2)* | Hemlock Grove |
| #4 | Wednesday *(#4 -> #4)* | Wednesday |
| #5 | Lovecraft Country *(#5 -> #5)* | Lovecraft Country |
| #6 | The Order *(#6 -> #11)* | Dark |
| #7 | FROM *(#7 -> #8)* | Shadowhunters |
| #8 | Dark *(#8 -> #6)* | FROM |
| #9 | The Mist *(#9 -> #9)* | The Mist |
| #10 | Shadowhunters *(#10 -> #7)* | Carrie |
| #11 | Carrie *(#11 -> #10)* | The Order |

#### The Simpsons *(median old Top-25 shift: +2.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | King of the Hill *(#2 -> #2)* | King of the Hill |
| #3 | Family Guy *(#3 -> #3)* | Family Guy |
| #4 | The Critic *(#4 -> #6)* | The Cleveland Show |
| #5 | The Cleveland Show *(#5 -> #4)* | South Park |
| #6 | South Park *(#6 -> #5)* | The Critic |
| #7 | F is for Family *(#7 -> #11)* | The Oblongs `*` |
| #8 | Daria *(#8 -> #8)* | Daria |
| #9 | Duckman *(#9 -> #10)* | Close Enough |
| #10 | Close Enough *(#10 -> #9)* | Duckman |
| #11 | Futurama *(#11 -> #12)* | F is for Family |

#### Game of Thrones *(median old Top-25 shift: +0.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | House of the Dragon *(#2 -> #2)* | House of the Dragon |
| #3 | The Witcher: Blood Origin *(#3 -> #3)* | The Witcher: Blood Origin |
| #4 | Shadow and Bone *(#4 -> #4)* | Shadow and Bone |
| #5 | The Witcher *(#5 -> #5)* | The Witcher |
| #6 | A Knight of the Seven Kingdoms *(#6 -> #6)* | A Knight of the Seven Kingdoms |
| #7 | Vikings *(#7 -> #7)* | Vikings |
| #8 | Camelot *(#8 -> #8)* | Camelot |
| #9 | Versailles *(#9 -> #9)* | Versailles |
| #10 | Legend of the Seeker *(#10 -> #10)* | Legend of the Seeker |
| #11 | The Lord of the Rings: The Rings of Power *(#11 -> #22)* | His Dark Materials |

#### Buffy the Vampire Slayer *(median old Top-25 shift: +3.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Angel *(#2 -> #2)* | Angel |
| #3 | Charmed *(#3 -> #3)* | Charmed |
| #4 | Being Human *(#4 -> #4)* | Being Human |
| #5 | The Magicians *(#5 -> #6)* | Big Wolf on Campus `*` |
| #6 | Van Helsing *(#6 -> #8)* | The Magicians |
| #7 | A Discovery of Witches *(#7 -> #10)* | My Babysitter's a Vampire `*` |
| #8 | Shadowhunters *(#8 -> #9)* | Van Helsing |
| #9 | Legacies *(#9 -> #11)* | Shadowhunters |
| #10 | Supernatural *(#10 -> #13)* | A Discovery of Witches |
| #11 | Penny Dreadful *(#11 -> #14)* | Legacies |

#### Lost *(median old Top-25 shift: -1.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | La Brea *(#2 -> #3)* | The Wilds |
| #3 | The Wilds *(#3 -> #2)* | La Brea |
| #4 | Yellowjackets *(#4 -> #4)* | Yellowjackets |
| #5 | Lord of the Flies *(#5 -> removed)* | FROM |
| #6 | We Were Liars *(#6 -> removed)* | Manifest |
| #7 | FROM *(#7 -> #5)* | Harper's Island |
| #8 | Manifest *(#8 -> #6)* | The Time Tunnel |
| #9 | The Time Tunnel *(#9 -> #8)* | Terra Nova |
| #10 | Harper's Island *(#10 -> #7)* | Widow's Bay |
| #11 | Terra Nova *(#11 -> #9)* | Arrow |

#### SpongeBob SquarePants *(median old Top-25 shift: +12.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | The Looney Tunes Show *(#2 -> #2)* | The Looney Tunes Show |
| #3 | Animaniacs *(#3 -> #4)* | Rocko's Modern Life `*` |
| #4 | The Ren & Stimpy Show *(#4 -> #5)* | Animaniacs |
| #5 | CatDog *(#5 -> #7)* | The Ren & Stimpy Show |
| #6 | Taz-Mania *(#6 -> #6)* | Taz-Mania |
| #7 | Alvin and the Chipmunks *(#7 -> #10)* | CatDog |
| #8 | Cow and Chicken *(#8 -> #17)* | Top Cat `*` |
| #9 | The Amazing World of Gumball *(#9 -> #11)* | Blue's Clues `*` |
| #10 | Tiny Toon Adventures *(#10 -> #20)* | Alvin and the Chipmunks |
| #11 | We Bare Bears *(#11 -> #21)* | The Amazing World of Gumball |

#### Sex and the City *(median old Top-25 shift: +2.5)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | You're the Worst *(#2 -> #2)* | You're the Worst |
| #3 | Master of None *(#3 -> #3)* | Master of None |
| #4 | Coupling *(#4 -> #4)* | Coupling |
| #5 | Younger *(#5 -> #5)* | Younger |
| #6 | Emily in Paris *(#6 -> #8)* | And Just Like That… |
| #7 | And Just Like That… *(#7 -> #6)* | Hello Ladies `*` |
| #8 | New Girl *(#8 -> #10)* | Emily in Paris |
| #9 | Cougar Town *(#9 -> #11)* | Man Seeking Woman `*` |
| #10 | Faking It *(#10 -> #12)* | New Girl |
| #11 | Lovesick *(#11 -> #13)* | Cougar Town |

#### The Sopranos *(median old Top-25 shift: +1.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Barry *(#2 -> #2)* | Barry |
| #3 | Snowfall *(#3 -> #4)* | The Last Don `*` |
| #4 | Boardwalk Empire *(#4 -> #5)* | Snowfall |
| #5 | Mayans M.C. *(#5 -> #8)* | Boardwalk Empire |
| #6 | The Penguin *(#6 -> #6)* | The Penguin |
| #7 | Ozark *(#7 -> #9)* | Breaking Bad |
| #8 | Breaking Bad *(#8 -> #7)* | Mayans M.C. |
| #9 | Miami Vice *(#9 -> #13)* | Ozark |
| #10 | Black Rabbit *(#10 -> removed)* | MobLand |
| #11 | Oz *(#11 -> #11)* | Oz |

#### Avatar: The Last Airbender *(median old Top-25 shift: +14.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | The Legend of Korra *(#2 -> #2)* | The Legend of Korra |
| #3 | Jackie Chan Adventures *(#3 -> #3)* | Jackie Chan Adventures |
| #4 | The Dragon Prince *(#4 -> #4)* | The Dragon Prince |
| #5 | Avatar: Seven Havens *(#5 -> removed)* | Xiaolin Showdown `*` |
| #6 | The Owl House *(#6 -> #6)* | The Owl House |
| #7 | Steven Universe *(#7 -> #8)* | American Dragon: Jake Long `*` |
| #8 | Power Rangers *(#8 -> #11)* | Steven Universe |
| #9 | Star vs. the Forces of Evil *(#9 -> #10)* | The Karate Kid `*` |
| #10 | Danny Phantom *(#10 -> #16)* | Star vs. the Forces of Evil |
| #11 | She-Ra and the Princesses of Power *(#11 -> #17)* | Power Rangers |

#### Parks and Recreation *(median old Top-25 shift: +4.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Veep *(#2 -> #5)* | The Office (US) |
| #3 | The Thick of It *(#3 -> #7)* | Spin City |
| #4 | Spin City *(#4 -> #3)* | Yes Minister |
| #5 | The Office (US) *(#5 -> #2)* | Veep |
| #6 | Yes Minister *(#6 -> #4)* | Yes, Prime Minister |
| #7 | Abbott Elementary *(#7 -> removed)* | The Thick of It |
| #8 | Yes, Prime Minister *(#8 -> #6)* | The New Statesman `*` |
| #9 | The Brink *(#9 -> #12)* | The Office (UK) |
| #10 | Derek *(#10 -> #19)* | The Muppets `*` |
| #11 | Space Force *(#11 -> #15)* | Benson `*` |

#### Seinfeld *(median old Top-25 shift: +2.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Louie *(#2 -> #2)* | Louie |
| #3 | Home Improvement *(#3 -> #4)* | Filthy Rich & Catflap `*` |
| #4 | Curb Your Enthusiasm *(#4 -> #5)* | Home Improvement |
| #5 | Extras *(#5 -> #6)* | Curb Your Enthusiasm |
| #6 | I'm Alan Partridge *(#6 -> #7)* | Extras |
| #7 | Night Court *(#7 -> #8)* | I'm Alan Partridge |
| #8 | Everybody Loves Raymond *(#8 -> #10)* | Night Court |
| #9 | Joey *(#9 -> #11)* | Cybill `*` |
| #10 | Martin *(#10 -> #12)* | Everybody Loves Raymond |
| #11 | Becker *(#11 -> #15)* | Joey |

#### Doctor Who *(median old Top-25 shift: +2.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Star Trek: Enterprise *(#2 -> #2)* | Star Trek: Enterprise |
| #3 | Buck Rogers in the 25th Century *(#3 -> #5)* | The Sarah Jane Adventures `*` |
| #4 | Star Trek: Voyager *(#4 -> #4)* | Star Trek: Voyager |
| #5 | Babylon 5 *(#5 -> #6)* | Buck Rogers in the 25th Century |
| #6 | The Invaders *(#6 -> #8)* | Babylon 5 |
| #7 | Quantum Leap *(#7 -> #9)* | Star Trek: The Next Generation |
| #8 | Star Trek: The Next Generation *(#8 -> #7)* | The Invaders |
| #9 | The Time Tunnel *(#9 -> #10)* | Quantum Leap |
| #10 | Galactica 1980 *(#10 -> #11)* | The Time Tunnel |
| #11 | Star Trek: Discovery *(#11 -> #13)* | Galactica 1980 |

#### Euphoria *(median old Top-25 shift: -1.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | 13 Reasons Why *(#2 -> #2)* | 13 Reasons Why |
| #3 | Skins *(#3 -> #3)* | Skins |
| #4 | The Body *(#4 -> removed)* | The Queen's Gambit |
| #5 | The Queen's Gambit *(#5 -> #4)* | Mr. Robot |
| #6 | Mr. Robot *(#6 -> #5)* | Looking for Alaska |
| #7 | Looking for Alaska *(#7 -> #6)* | Queen of the South |
| #8 | Dopesick *(#8 -> #8)* | Dopesick |
| #9 | Queen of the South *(#9 -> #7)* | Degrassi `*` |
| #10 | Baby Reindeer *(#10 -> #10)* | Baby Reindeer |
| #11 | We Were Liars *(#11 -> removed)* | Sex Education |

#### Succession *(median old Top-25 shift: +1.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Shameless (UK) *(#2 -> #2)* | Shameless (UK) |
| #3 | Six Feet Under *(#3 -> #15)* | Club de Cuervos |
| #4 | Club de Cuervos *(#4 -> #3)* | Two and a Half Men |
| #5 | The Righteous Gemstones *(#5 -> removed)* | Years and Years |
| #6 | The Regime *(#6 -> removed)* | Billions |
| #7 | Years and Years *(#7 -> #5)* | The Brink |
| #8 | Billions *(#8 -> #6)* | Spin City |
| #9 | Two and a Half Men *(#9 -> #4)* | Veep |
| #10 | The Brink *(#10 -> #7)* | Benson `*` |
| #11 | Spin City *(#11 -> #8)* | Dynasty `*` |

#### Supernatural *(median old Top-25 shift: +1.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Angel *(#2 -> #2)* | Angel |
| #3 | Constantine *(#3 -> #3)* | Constantine |
| #4 | The Sandman *(#4 -> #5)* | The Fades `*` |
| #5 | Being Human *(#5 -> #6)* | The Sandman |
| #6 | Charmed *(#6 -> #7)* | Being Human |
| #7 | The Vampire Diaries *(#7 -> #9)* | Charmed |
| #8 | Preacher *(#8 -> #11)* | Shadowhunters |
| #9 | American Horror Story *(#9 -> #10)* | The Vampire Diaries |
| #10 | Shadowhunters *(#10 -> #8)* | American Horror Story |
| #11 | Grimm *(#11 -> #14)* | Preacher |

#### Glee *(median old Top-25 shift: +3.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Awkward. *(#2 -> #2)* | Awkward. |
| #3 | High School Musical: The Musical: The Series *(#3 -> #4)* | Greek `*` |
| #4 | XO, Kitty *(#4 -> #5)* | High School Musical: The Musical: The Series |
| #5 | Gossip Girl *(#5 -> #7)* | XO, Kitty |
| #6 | Love, Victor *(#6 -> #8)* | Popular `*` |
| #7 | Crazy Ex-Girlfriend *(#7 -> #12)* | Gossip Girl |
| #8 | Gilmore Girls *(#8 -> #10)* | Love, Victor |
| #9 | Heartstopper *(#9 -> #9)* | Heartstopper |
| #10 | My So-Called Life *(#10 -> #13)* | Gilmore Girls |
| #11 | Dawson's Creek *(#11 -> #11)* | Dawson's Creek |

#### The Crown *(median old Top-25 shift: +4.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Reign *(#2 -> #2)* | Reign |
| #3 | The White Queen *(#3 -> #3)* | The White Queen |
| #4 | Tut *(#4 -> #4)* | Tut |
| #5 | Versailles *(#5 -> #5)* | Versailles |
| #6 | The Tudors *(#6 -> #7)* | The Bastard Executioner `*` |
| #7 | The Spanish Princess *(#7 -> #8)* | The Tudors |
| #8 | The Pillars of the Earth *(#8 -> #28)* | The Spanish Princess |
| #9 | The Last Kingdom *(#9 -> #10)* | Elizabeth I `*` |
| #10 | John Adams *(#10 -> #12)* | The Last Kingdom |
| #11 | The Great *(#11 -> #13)* | The Royals `*` |

#### Bluey *(median old Top-25 shift: +47.0)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Tiny Toon Adventures *(#2 -> #5)* | Franklin `*` |
| #3 | Taz-Mania *(#3 -> #12)* | Rugrats `*` |
| #4 | We Bare Bears *(#4 -> #25)* | Blue's Clues `*` |
| #5 | The Penguins of Madagascar *(#5 -> #33)* | Tiny Toon Adventures |
| #6 | CatDog *(#6 -> #30)* | Arthur `*` |
| #7 | Babar *(#7 -> #23)* | The Busy World of Richard Scarry `*` |
| #8 | DuckTales *(#8 -> #40)* | Pixie and Dixie and Mr. Jinks `*` |
| #9 | Dug Days *(#9 -> #39)* | As Told by Ginger `*` |
| #10 | Animaniacs *(#10 -> #43)* | The Adventures of Puss in Boots `*` |
| #11 | Garfield and Friends *(#11 -> #67)* | Goof Troop `*` |

#### Ted Lasso *(median old Top-25 shift: -1.5)*

| Rank | Old Top 10 (with v2 rank) | v2 Top 10 (`*` = new in v2) |
| :---: | :--- | :--- |
| #2 | Running Point *(#2 -> removed)* | Eastbound & Down |
| #3 | Eastbound & Down *(#3 -> #2)* | The League |
| #4 | The League *(#4 -> #3)* | Ballers |
| #5 | Stick *(#5 -> removed)* | Sports Night |
| #6 | Ballers *(#6 -> #4)* | Blue Mountain State |
| #7 | Sports Night *(#7 -> #5)* | Coach |
| #8 | Blue Mountain State *(#8 -> #6)* | Bella and the Bulldogs |
| #9 | Chad Powers *(#9 -> removed)* | Hung |
| #10 | Coach *(#10 -> #7)* | Auf Wiedersehen, Pet `*` |
| #11 | Bella and the Bulldogs *(#11 -> #8)* | Go On `*` |

## 6. Recognizability Check: 15 Random v2-Only Shows

*(Sampled with `random.Random(42)` from the 923 v2-only additions; 2025 English Wikipedia pageviews via Wikimedia REST API.)*

| # | Title | Year | Network | Format | TMDB Votes | 2025 Wiki Pageviews |
| :---: | :--- | :---: | :--- | :--- | :---: | :---: |
| 1 | **Breaking In** | 2011 | FOX | Live-Action | 82 | 30,103 |
| 2 | **Sex, Love & Goop** | 2021 | Netflix | Reality Competition | 90 | n/a |
| 3 | **TONIKAWA: Over the Moon for You** | 2020 | TOKYO MX | Anime | 1578 | 112,300 |
| 4 | **Sonic Underground** | 1999 | TF1 | Animation | 159 | 130,410 |
| 5 | **Lewis** | 2007 | ITV1 | Live-Action | 128 | 237,908 |
| 6 | **What's Happening!!** | 1976 | ABC | Live-Action | 34 | 229,992 |
| 7 | **Robin Hood** | 2006 | BBC One | Live-Action | 143 | 128,931 |
| 8 | **Doraemon** | 1979 | tv asahi | Anime | 628 | 77,630 |
| 9 | **Bobby's World** | 1990 | FOX | Animation | 176 | 102,177 |
| 10 | **The Rifleman** | 1958 | ABC | Live-Action | 55 | 234,554 |
| 11 | **Cosby** | 1996 | CBS | Live-Action | 34 | 162,509 |
| 12 | **Star Wars: Droids** | 1985 | ABC | Animation | 96 | 66,750 |
| 13 | **KaBlam!** | 1996 | Nickelodeon | Animation | 37 | 83,360 |
| 14 | **The Brittas Empire** | 1991 | BBC One | Live-Action | 49 | 52,098 |
| 15 | **Flipper** | 1964 | NBC | Live-Action | 59 | 119,453 |
