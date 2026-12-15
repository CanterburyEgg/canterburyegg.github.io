# Draft Zero First-Page Fetch Report

## Summary Counts

- **Tried**: 1500
- **Fetched**: 728 (IMSDb: 317, Script Slug: 411)
- **Kept**: 502 (IMSDb: 227, Script Slug: 275)
- **Kept by media type**: Movies: 437, TV pilots: 65
- **Replaced via Script Slug after wrong-script check**: 0
- **Average first-page word count**: 256.6 words (min: 195, max: 391)
- **Average redaction terms per entry**: 7.3

## Drop Reasons

| Reason | Count |
| --- | ---: |
| `not_found` | 772 |
| `first_sentence_under_4_words` | 110 |
| `truncated_first_sentence` | 64 |
| `wrong_script_year` | 30 |
| `wrong_script_credits` | 18 |
| `fewer_than_2_non_heading_blocks` | 2 |
| `ocr_garbage` | 1 |
| `too_short` | 1 |

## Dropped Wrong-Script Entries (48)

| Title | Year | Type | Reason | Source |
| --- | ---: | --- | --- | --- |
| Forrest Gump | 1994 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/forrest-gump-1994.pdf |
| Mad Max: Fury Road | 2015 | movie | `wrong_script_year (title_page=2002, release=2015)` | https://assets.scriptslug.com/live/pdf/scripts/mad-max-fury-road-2015.pdf |
| The Lion King | 1994 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/the-lion-king-1994.pdf |
| The Revenant | 2015 | movie | `wrong_script_year (title_page=2010, release=2015)` | https://assets.scriptslug.com/live/pdf/scripts/the-revenant-2015.pdf |
| Arrival | 2016 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/arrival-2016.pdf |
| Now You See Me | 2013 | movie | `wrong_script_year (title_page=2009, release=2013)` | https://assets.scriptslug.com/live/pdf/scripts/now-you-see-me-2013.pdf |
| Alien | 1979 | movie | `wrong_script_credits` | https://imsdb.com/scripts/Alien.html |
| The Hateful Eight | 2015 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/the-hateful-eight-2014.pdf |
| Toy Story 2 | 1999 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/toy-story-2-1999.pdf |
| Pirates of the Caribbean: Dead Men Tell No Tales | 2017 | movie | `wrong_script_year (title_page=2013, release=2017)` | https://assets.scriptslug.com/live/pdf/scripts/pirates-of-the-caribbean-dead-men-tell-no-tales-2017.pdf |
| E.T. the Extra-Terrestrial | 1982 | movie | `wrong_script_year (title_page=1931, release=1982)` | https://assets.scriptslug.com/live/pdf/scripts/e-t-the-extra-terrestrial-1982.pdf |
| Full Metal Jacket | 1987 | movie | `wrong_script_year (title_page=1967, release=1987)` | https://assets.scriptslug.com/live/pdf/scripts/full-metal-jacket-1987.pdf |
| Men in Black 3 | 2012 | movie | `wrong_script_credits` | https://imsdb.com/scripts/Men-in-Black-3.html |
| Aladdin | 2019 | movie | `wrong_script_year (title_page=1992, release=2019)` | https://imsdb.com/scripts/Aladdin.html |
| Bird Box | 2018 | movie | `wrong_script_year (title_page=2014, release=2018)` | https://assets.scriptslug.com/live/pdf/scripts/bird-box-2018.pdf |
| Jojo Rabbit | 2019 | movie | `wrong_script_year (title_page=2012, release=2019)` | https://assets.scriptslug.com/live/pdf/scripts/jojo-rabbit-2019.pdf |
| Million Dollar Baby | 2004 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/million-dollar-baby-2004.pdf |
| The Pianist | 2002 | movie | `wrong_script_year (title_page=1998, release=2002)` | https://imsdb.com/scripts/Pianist,-The.html |
| Twelve Monkeys | 1995 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/twelve-monkeys-1995.pdf |
| Source Code | 2011 | movie | `wrong_script_year (title_page=2007, release=2011)` | https://imsdb.com/scripts/Source-Code.html |
| Fargo | 1996 | movie | `wrong_script_year (title_page=1987, release=1996)` | https://assets.scriptslug.com/live/pdf/scripts/fargo-1996.pdf |
| Argo | 2012 | movie | `wrong_script_year (title_page=2007, release=2012)` | https://assets.scriptslug.com/live/pdf/scripts/argo-2012.pdf |
| Bad Boys for Life | 2020 | movie | `wrong_script_year (title_page=2014, release=2020)` | https://assets.scriptslug.com/live/pdf/scripts/bad-boys-for-life-2020.pdf |
| The Nice Guys | 2016 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/the-nice-guys-2016.pdf |
| Black Mirror | 2011 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/black-mirror-101-the-national-anthem-2011.pdf |
| Prison Break | 2005 | tv | `wrong_script_year (title_page=2016, release=2005)` | https://assets.scriptslug.com/live/pdf/scripts/prison-break-101-pilot-2005.pdf |
| Good Omens | 2019 | tv | `wrong_script_year (title_page=2015, release=2019)` | https://assets.scriptslug.com/live/pdf/scripts/good-omens-101-in-the-beginning-2019.pdf |
| Parks and Recreation | 2009 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/parks-and-recreation-101-pilot-2009.pdf |
| Ash vs Evil Dead | 2015 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/ash-vs-evil-dead-101-el-jefe.pdf |
| Arrested Development | 2003 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/arrested-development-101-pilot-2003.pdf |
| Life | 2017 | movie | `wrong_script_year (title_page=1999, release=2017)` | https://imsdb.com/scripts/Life.html |
| Hugo | 2011 | movie | `wrong_script_year (title_page=2007, release=2011)` | https://assets.scriptslug.com/live/pdf/scripts/hugo-2011.pdf |
| Warcraft | 2016 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/warcraft-2016.pdf |
| Gangs of New York | 2002 | movie | `wrong_script_year (title_page=1993, release=2002)` | https://imsdb.com/scripts/Gangs-of-New-York.html |
| Mulan | 2020 | movie | `wrong_script_year (title_page=1998, release=2020)` | https://imsdb.com/scripts/Mulan.html |
| Resident Evil | 2002 | movie | `wrong_script_year (title_page=1998, release=2002)` | https://imsdb.com/scripts/Resident-Evil.html |
| First Blood | 1982 | movie | `wrong_script_year (title_page=1975, release=1982)` | https://assets.scriptslug.com/live/pdf/scripts/first-blood-1982.pdf |
| Ghostbusters | 2016 | movie | `wrong_script_year (title_page=1988, release=2016)` | https://imsdb.com/scripts/Ghostbusters.html |
| Alien³ | 1992 | movie | `wrong_script_year (title_page=1976, release=1992)` | https://imsdb.com/scripts/Alien.html |
| The Lone Ranger | 2013 | movie | `wrong_script_year (title_page=2009, release=2013)` | https://assets.scriptslug.com/live/pdf/scripts/the-lone-ranger-2013.pdf |
| Once Upon a Time in America | 1984 | movie | `wrong_script_year (title_page=1933, release=1984)` | https://assets.scriptslug.com/live/pdf/scripts/once-upon-a-time-in-america-1984.pdf |
| Transcendence | 2014 | movie | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/transcendence-2014.pdf |
| Gemini Man | 2019 | movie | `wrong_script_year (title_page=2007, release=2019)` | https://assets.scriptslug.com/live/pdf/scripts/gemini-man-2019.pdf |
| Uncut Gems | 2019 | movie | `wrong_script_year (title_page=2015, release=2019)` | https://assets.scriptslug.com/live/pdf/scripts/uncut-gems-2019.pdf |
| Geostorm | 2017 | movie | `wrong_script_year (title_page=2012, release=2017)` | https://assets.scriptslug.com/live/pdf/scripts/geostorm-2017.pdf |
| Rocketman | 2019 | movie | `wrong_script_year (title_page=2014, release=2019)` | https://assets.scriptslug.com/live/pdf/scripts/rocketman-2019.pdf |
| The White Lotus | 2021 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/the-white-lotus-101-arrivals-2021.pdf |
| ER | 1994 | tv | `wrong_script_credits` | https://assets.scriptslug.com/live/pdf/scripts/er-101-24-hours-1994.pdf |

## 10 Random Examples (Redacted)

### 1. Mission: Impossible II (2000, movie)
- **Source**: https://imsdb.com/scripts/Mission-Impossible-II.html
- **Redacted terms (4)**: European, Nekhorvich, Vladimir, X-Ray
- **Stage 1**: A WORN SATCHEL (MOVING - DAY) is being carried by a world weary middle █████ wearing a black armband.
- **Stage 3**: A WORN SATCHEL (MOVING - DAY) is being carried by a world weary middle █████ wearing a black armband. █████ █████ exits a gleaming building, pausing for a moment, under a motto clearly visible above his head, 'Where the future is now'. He checks the time.

### 2. The Silence of the Lambs (1991, movie)
- **Source**: https://imsdb.com/scripts/Silence-of-the-Lambs.html
- **Redacted terms (4)**: Clarice, FBI, Kevlar, Starling
- **Stage 1**: A woman's face BACKS INTO SHOT, her head resting against grimy wallpaper.
- **Stage 3**: A woman's face BACKS INTO SHOT, her head resting against grimy wallpaper. She is tense, sweaty, wide-eyed with concentration. This is █████ █████, mid-20's, trim, very pretty. She wears █████ body armor over a navy windbreaker, khaki pants. Her thick hair is piled under a navy baseball cap. A revolver, clutched in her right hand, hovers by her ear. She raises a speedloader, in her left hand, locks it into her cylinder, twists and reloads.

### 3. Avengers: Endgame (2019, movie)
- **Source**: https://imsdb.com/scripts/Avengers-Endgame.html
- **Redacted terms (9)**: Barton, Benatar, Clint, Hawkeye, Laura, Lila, Nathaniel, Stark, Tony
- **Stage 1**: Okay, you see where you're going?
- **Stage 3**: █████ █████ (O.S.): Okay, you see where you're going? Let's work on how to get there.

### 4. Extraction (2020, movie)
- **Source**: https://assets.scriptslug.com/live/pdf/scripts/extraction-2020.pdf
- **Redacted terms (8)**: Bangladesh, Dhaka, Kamal, Rake, Soldiers, Toyota, Tyler, VW
- **Stage 1**: AERIAL SHOTS sweeping over the city, and her dirty rivers packed with boats.
- **Stage 3**: AERIAL SHOTS sweeping over the city, and her dirty rivers packed with boats.

### 5. Casino Royale (2006, movie)
- **Source**: https://assets.scriptslug.com/live/pdf/scripts/casino-royale-2006.pdf
- **Redacted terms (9)**: Ahore, Bond, British, Crioket, Dryden, Juickly, OFFi, Pakistan, Prague
- **Stage 1**: Snow on the ground.
- **Stage 3**: Snow on the ground. It's the middle of the night. A car pulls up outside the ultra-modern building. █████ gets out and moves inside.

### 6. Kung Fu Panda (2008, movie)
- **Source**: https://imsdb.com/scripts/Kung-Fu-Panda.html
- **Redacted terms (9)**: Bunny, Cat, Gator, Grateful, Kablooey, Kung, Manchu, Shashabooey, Smitten
- **Stage 1**: A MYSTERIOUS WARRIOR treks across the rugged landscape.
- **Stage 3**: A MYSTERIOUS WARRIOR treks across the rugged landscape.

### 7. American Beauty (1999, movie)
- **Source**: https://imsdb.com/scripts/American-Beauty.html
- **Redacted terms (6)**: America, Burnham, Fitts, Jane, Lester, Ricky
- **Stage 1**: On VIDEO: █████ █████ lays in bed, wearing a tank top.
- **Stage 3**: On VIDEO: █████ █████ lays in bed, wearing a tank top. She's sixteen, with dark, intense eyes.

### 8. Eternal Sunshine of the Spotless Mind (2004, movie)
- **Source**: https://imsdb.com/scripts/Eternal-Sunshine-of-the-Spotless-Mind.html
- **Redacted terms (1)**: House-Knopf-Taschen
- **Stage 1**: It's grand and modern.
- **Stage 3**: It's grand and modern. Random █████ is etched on the wall in large gold letters. An old woman enters carrying a tattered manuscript, maybe a thousand pages. She seems haunted, hollow-eyed, sickly. The young receptionist, dressed in a shiny, stretchy one-piece pantsuit, looks up.

### 9. Onward (2020, movie)
- **Source**: https://imsdb.com/scripts/Onward.html
- **Redacted terms (5)**: Boombastia, Brave, Infernar, Thundasir, Voltar
- **Stage 1**: Long ago, the world was full of wonder!
- **Stage 3**: DAD (V.O.): Long ago, the world was full of wonder!

### 10. The Imitation Game (2014, movie)
- **Source**: https://assets.scriptslug.com/live/pdf/scripts/the-imitation-game-2014.pdf
- **Redacted terms (4)**: Alan, Good, Manchester, Turing
- **Stage 1**: Are you paying attention?
- **Stage 3**: █████ █████ (V.O.): Are you paying attention?
