# Troped v2 Catalog — Neighbor Movement Audit

Audit of how the experimental v2 catalog (`jsons/troped_data_v2.json`, 2,463 shows) shifts show-similarity rankings relative to live v1 (`jsons/troped_data.json`, 1,701 shows), using an exact Python port of `troped.html`'s client-side scoring (`computeRankingsForTarget`: tropes/IDF, DNA, cowatch, CSLS embeddings, and hub penalty).

## Executive Summary

### Overall Catalog Shift (1,540 Shared Shows)
- **All shared shows (1,540):** median of per-show median Top-25 rank shift = **+3.0** (mean **+4.71**), average **2.67** v2-only shows entering each show's Top 10.
- **Animated shows (267):** median shift = **+7.0** (mean **+10.67**), average **4.39** v2-only shows entering Top 10. Animation moved more than **3×** as much as live-action because 28.9% of v2's 923 additions are Kids/Family shows.
- **Live-action shows (1,273):** median shift = **+2.0** (mean **+3.46**), average **2.31** v2-only shows entering Top 10.

### Audited Top-30 Movers: Verdict Tally
Across the **30** biggest well-known movers (15 Animated + 15 Live-Action; preferring v2 Daily Pool `#1–#730`, plus *Bluey* at `#791` which dropped from v1 `#543`), **184** v2-only shows entered their Top 10 neighbors (`#2–#11`):

| Cohort | New Top-10 Neighbors | GOOD | QUESTIONABLE | BAD |
| :--- | :---: | :---: | :---: | :---: |
| **Animated (15 shows)** | 81 | **38** (46.9%) | **18** (22.2%) | **25** (30.9%) |
| **Live-Action (15 shows)** | 103 | **75** (72.8%) | **14** (13.6%) | **14** (13.6%) |
| **Total (30 shows)** | **184** | **113** (61.4%) | **32** (17.4%) | **39** (21.2%) |

**Key takeaway:** **113 of 184 (61.4%)** new Top-10 neighbors are genuine upgrades (72.8% in Live-Action, 46.9% in Animation). v2 filled major genre holes in classic Westerns (*Bonanza* 9/9 GOOD, *Little House* 5/7 GOOD), British period drama (*Pride and Prejudice* 8/8 GOOD, *Downton Abbey* 6/7 GOOD), sketch comedy (*SNL* 6/7 GOOD, *The Muppet Show* 5/6 GOOD), teen/family sitcoms (*Hannah Montana* 6/7 GOOD, *Taxi* 5/5 GOOD), and preschool/classic animation (*Bluey* 6/9 GOOD, *Scooby-Doo* 6/6 GOOD, *Teen Titans* 5/5 GOOD). The **39 BAD** verdicts (**21.2%**, heavily concentrated in Animation at **30.9%** vs Live-Action at **13.6%**) cluster tightly around **4 fixable root causes**.

### Systematic Patterns & Offending Added Shows

1. **Preschool / young-kids cartoons bleeding into older-kids & all-ages animation (15+ BAD verdicts in the top 30).**
   - `Animation` is a single format bucket with no preschool tier, and newly added preschool shows have very sparse trope vectors (`Musical`, `Siblings`, `Talking Animals`). Any all-ages or older-kids cartoon sharing 1–2 of those tags gets swarmed.
   - **Worst offenders:** *Dragon Tales* (**3 BAD**: *DuckTales* #3, *Over the Garden Wall* #6, *Phineas and Ferb* #7), *Alvinnn!!! and The Chipmunks* (**2 BAD**: *Over the Garden Wall* #5, *Animaniacs* #10), *Johnny Test* (**2 BAD** + 1 Q: *DuckTales* #2, *Adventure Time* #7, *Pinky and the Brain* #2), *2 Stupid Dogs* (**2 BAD**: *DuckTales* #4, *Pinky and the Brain* #8), *Blue's Clues* (**1 BAD** in top 30: *Animaniacs* #8; also *SpongeBob* #9), *Mickey Mouse Clubhouse* (*Phineas and Ferb* #6), *Muppet Babies* (*Over the Garden Wall* #8), *The Busy World of Richard Scarry* (*DuckTales* #5).
2. **Non-competition reality / docu-reality misclassified as `Reality Competition` (6 BAD verdicts).**
   - Because v2 maps nearly all reality/docu-reality additions into the `Reality Competition` format and gives them the single `Reality Competition` trope, they flood actual competition/comedy-reality shows like *Impractical Jokers* (5/7 BAD) and *RuPaul's Drag Race*.
   - **Worst offenders:** *American Restoration*, *Survivorman*, *The Osbournes*, *28 Days Haunted*, *The Real Housewives of New York City*, *RuPaul's Drag Race: UNTUCKED* (as a neighbor to *Impractical Jokers*), and *Drawn Together* (adult cartoon misclassified as `Reality Competition`, landing #11 on *South Park*).
3. **Generic `Miniseries` + `Historical & Period Piece` + `Book Adaptation` collisions (3 BAD verdicts on *Roots*).**
   - Adding a wave of BBC Victorian Dickens miniseries (*Little Dorrit*, *Great Expectations*, *David Copperfield*) improved British period dramas (*Pride and Prejudice*, *Downton Abbey*), but crowded *Roots* (#6, #9, #10) because all share the same three broad structural tropes.
4. **Catalog-wide v2 "Hub" shows & Soap/Telenovela leakage (across all 1,540 shared shows).**
   - Several v2-only additions act as cross-genre hubs appearing in 14–20 Top-10s across the full catalog:
     - **Sci-Fi/Procedural hubs:** *Total Recall 2070* (**20** Top-10s, 10 daily: *Altered Carbon* #2, *Person of Interest* #3, *Black Mirror* #4, *Devs* #4), *Barnaby Jones* (**15** Top-10s, 7 daily: *Poirot* #8, *Veronica Mars* #9), *Spenser: For Hire* (**14** Top-10s, 6 daily: *Poirot* #7, *Sherlock Holmes* #6, *High Potential* #9).
     - **Adult Animation hubs:** *Squidbillies* (**18** Top-10s, 9 daily: *South Park* #5, *Family Guy* #7, *Daria* #7), *The PJs* (**17** Top-10s, 5 daily: *Bob's Burgers* #2, *Archer* #10), *Moral Orel* (**15** Top-10s, 8 daily: *BoJack Horseman* #2, *Archer* #7).
     - **Soap / Telenovela leakage (49 Top-10 appearances catalog-wide):** *El Señor de los Cielos* (10x: *Ozark* #6, *The Penguin* #6, *MobLand* #8), *The Young and the Restless* (3x daily, low `hubPen=0.463`: *Gossip Girl* #7, *The O.C.* #11, *Maid* #11), *The Bold and the Beautiful* (*This Is Us* #6), *Dark Shadows* (8x: *The Addams Family* #4, *Wednesday* #7).
   - *(Note on *Billions*: it showed a +18.0 median shift with 0/10 v2-only neighbors because its own trope tags gained `Thriller & Suspense` and `Crime Thriller` in v2, not because of new catalog additions. It was therefore excluded from the Live-Action top-15 movement audit.)*

### Candidates to Remove, Reclassify, or Down-Weight

| Added Show (v2) | BAD in Top 30 | Global Top-10s (1,540) | Issue / Recommended Action |
| :--- | :---: | :---: | :--- |
| **Dragon Tales** (1999) | 3 | 5 (3 daily) | Preschool show with 3 generic tropes (`Musical`, `Siblings`, `Talking Animals`). Split preschool out of `Animation` or remove. |
| **Johnny Test** (2005) | 2 (+1 Q) | 5 (4 daily) | Generic flash-cartoon tags pull it to #2 on *DuckTales* & *Pinky and the Brain*, #7 on *Adventure Time*. Down-weight or enrich tropes. |
| **Alvinnn!!! and The Chipmunks** (2015) | 2 | 6 (2 daily) | Sparse `Musical` + `Siblings` tags pull it into *Over the Garden Wall* (#5) & *Animaniacs* (#10). Remove or down-weight. |
| **2 Stupid Dogs** (1993) | 2 | 2 (2 daily) | Only 2 tropes (including noisy `Private Eye & Consultant`); lands on *DuckTales* (#4) & *Pinky and the Brain* (#8). Fix tropes or remove. |
| **American Restoration / Survivorman / The Osbournes / 28 Days Haunted / RHONY** | 4 (+1 Q) | 1 each | Non-competition docu-reality misclassified as `Reality Competition`. Remove from catalog or split into a non-competition format. |
| **Spenser: For Hire** (1985) & **Barnaby Jones** (1973) | 2 (1 each) | 14 / 15 | 70s/80s US PI hubs crowding British period mysteries (*Poirot* #7/#8) & modern detective shows. Down-weight or raise hub penalty. |
| **Total Recall 2070** (1999) | — | **20** (10 daily) | Biggest v2 hub overall; 1-season Canadian sci-fi cop show crowding *Altered Carbon* (#2), *Black Mirror* (#4), *Devs* (#4). Remove or down-weight. |
| **Blue's Clues** (1996) & **Mickey Mouse Clubhouse** (2006) | 2 (1 each) | 3 / 1 | Toddler shows with 2 tropes (`Musical`, `Talking Animals`) leaking into *Animaniacs* (#8), *SpongeBob* (#9), *Phineas and Ferb* (#6). Add Preschool format/tag. |
| **El Señor de los Cielos** (2013) & **The Young and the Restless** (1973) | — | 10 / 3 | Telenovela/daytime soaps crowding *Ozark* (#6), *The Penguin* (#6), *Gossip Girl* (#7), *Maid* (#11). Exclude daytime soaps/telenovelas or add Soap format penalty. |

## Summary Table: All 30 Audited Shows

| # | Show | Bucket | v2 Rank | Med. Shift (Top 25) | New in Top 10 | GOOD | QUEST. | BAD |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| 1 | **Bluey** | Anim | #791 | +47.0 | 9/10 | 6 | 1 | 2 |
| 2 | **Pinky and the Brain** | Anim | #344 | +26.0 | 7/10 | 2 | 2 | 3 |
| 3 | **DuckTales** | Anim | #183 | +25.0 | 7/10 | 0 | 2 | 5 |
| 4 | **Steven Universe** | Anim | #404 | +24.0 | 5/10 | 2 | 2 | 1 |
| 5 | **Over the Garden Wall** | Anim | #295 | +22.0 | 5/10 | 1 | 1 | 3 |
| 6 | **Scooby-Doo, Where Are You!** | Anim | #92 | +20.0 | 6/10 | 6 | 0 | 0 |
| 7 | **X-Men** | Anim | #168 | +18.0 | 6/10 | 3 | 3 | 0 |
| 8 | **Phineas and Ferb** | Anim | #391 | +18.0 | 4/10 | 1 | 1 | 2 |
| 9 | **Animaniacs** | Anim | #335 | +18.0 | 3/10 | 1 | 0 | 2 |
| 10 | **Teen Titans** | Anim | #311 | +16.0 | 5/10 | 5 | 0 | 0 |
| 11 | **The Flintstones** | Anim | #77 | +15.0 | 5/10 | 3 | 2 | 0 |
| 12 | **Regular Show** | Anim | #233 | +14.0 | 6/10 | 1 | 2 | 3 |
| 13 | **The Powerpuff Girls** | Anim | #246 | +14.0 | 6/10 | 3 | 2 | 1 |
| 14 | **Adventure Time** | Anim | #148 | +14.0 | 4/10 | 2 | 0 | 2 |
| 15 | **Avatar: The Last Airbender** | Anim | #53 | +14.0 | 3/10 | 2 | 0 | 1 |
| 16 | **Impractical Jokers** | Live | #373 | +27.0 | 7/10 | 1 | 1 | 5 |
| 17 | **Little House on the Prairie** | Live | #74 | +19.0 | 7/10 | 5 | 2 | 0 |
| 18 | **RuPaul's Drag Race** | Live | #414 | +19.0 | 5/10 | 3 | 1 | 1 |
| 19 | **Bonanza** | Live | #195 | +17.5 | 9/10 | 9 | 0 | 0 |
| 20 | **Pride and Prejudice** | Live | #469 | +17.5 | 8/10 | 8 | 0 | 0 |
| 21 | **The Muppet Show** | Live | #287 | +16.0 | 6/10 | 5 | 1 | 0 |
| 22 | **Dinosaurs** | Live | #232 | +14.0 | 8/10 | 3 | 3 | 2 |
| 23 | **Roots** | Live | #432 | +13.0 | 7/10 | 2 | 2 | 3 |
| 24 | **Hannah Montana** | Live | #560 | +13.0 | 7/10 | 6 | 1 | 0 |
| 25 | **Agatha Christie's Poirot** | Live | #241 | +13.0 | 6/10 | 4 | 0 | 2 |
| 26 | **Taxi** | Live | #554 | +13.0 | 5/10 | 5 | 0 | 0 |
| 27 | **Dr. Quinn, Medicine Woman** | Live | #538 | +12.5 | 7/10 | 6 | 1 | 0 |
| 28 | **The Brady Bunch** | Live | #613 | +12.5 | 7/10 | 6 | 0 | 1 |
| 29 | **Saturday Night Live** | Live | #176 | +12.0 | 7/10 | 6 | 1 | 0 |
| 30 | **Downton Abbey** | Live | #448 | +11.0 | 7/10 | 6 | 1 | 0 |

## Part 1: 15 Animated Shows

### Bluey (2018, Animation, v2 #791) — Median Shift: +47.0 | New in Top 10: 9/10 *(G:6 / Q:1 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Tiny Toon Adventures *(→ #5)* | **Franklin** *(v2)* | **GOOD** — Gentle, heartwarming preschool talking-animal family series; dead-on audience and tone match. |
| #3 | Taz-Mania *(→ #12)* | **Rugrats** *(v2)* | **GOOD** — Family-centered kids cartoon told from young children's perspective. |
| #4 | We Bare Bears *(→ #25)* | **Blue's Clues** *(v2)* | **GOOD** — Iconic preschool series aimed at the exact same age group. |
| #5 | The Penguins of Madagascar *(→ #33)* | Tiny Toon Adventures *(was #2)* | — |
| #6 | CatDog *(→ #30)* | **Arthur** *(v2)* | **GOOD** — Warm, slice-of-life talking-animal family/school cartoon for young kids. |
| #7 | Babar *(→ #23)* | **The Busy World of Richard Scarry** *(v2)* | **GOOD** — Gentle preschool anthropomorphic-animal series; strong audience/tone match. |
| #8 | DuckTales *(→ #40)* | **Pixie and Dixie and Mr. Jinks** *(v2)* | **QUESTIONABLE** — 1958 Hanna-Barbera cat-and-mouse slapstick shorts; shares Talking Animals, but very different tone/era. |
| #9 | Dug Days *(→ #39)* | **As Told by Ginger** *(v2)* | **BAD** — Preteen/middle-school social-angst drama; wrong age bracket and tone for a preschool show (matched on Family Drama + Friend Group). |
| #10 | Animaniacs *(→ #43)* | **The Adventures of Puss in Boots** *(v2)* | **BAD** — Swashbuckling fantasy action-adventure; only shares Talking Animals. |
| #11 | Garfield and Friends *(→ #67)* | **Goof Troop** *(v2)* | **GOOD** — Lighthearted 90s suburban talking-animal family sitcom cartoon. |

### Pinky and the Brain (1995, Animation, v2 #344) — Median Shift: +26.0 | New in Top 10: 7/10 *(G:2 / Q:2 / B:3)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | The Ren & Stimpy Show *(→ #5)* | **Johnny Test** *(v2)* | **QUESTIONABLE** — Shares mad-science/talking-dog comedy, but frenetic 2000s flash humor vs dry WB satire. |
| #3 | Inside Job *(→ #7)* | **Dastardly and Muttley in Their Flying Machines** *(v2)* | **GOOD** — Classic bumbling-villain-and-sidekick cartoon duo whose schemes always backfire. |
| #4 | The Amazing World of Gumball *(→ #9)* | **Pinky, Elmyra & The Brain** *(v2)* | **GOOD** — Direct spinoff of the same show. |
| #5 | DuckTales *(→ #16)* | The Ren & Stimpy Show *(was #2)* | — |
| #6 | Cow and Chicken *(→ #23)* | **Brandy & Mr. Whiskers** *(v2)* | **BAD** — Disney Channel odd-couple jungle sitcom for younger kids; lacks satire/mad-science DNA. |
| #7 | Courage the Cowardly Dog *(→ #33)* | Inside Job *(was #3)* | — |
| #8 | Animaniacs *(→ #17)* | **2 Stupid Dogs** *(v2)* | **BAD** — Broad slapstick dog duo; only shares Talking Animals (plus a noisy Private Eye tag). |
| #9 | Tiny Toon Adventures *(→ #24)* | The Amazing World of Gumball *(was #4)* | — |
| #10 | CatDog *(→ #40)* | **Disney's House of Mouse** *(v2)* | **BAD** — Disney cartoon-short framing show at a nightclub; completely different premise and tone. |
| #11 | Sonic Prime *(→ #22)* | **Droopy, Master Detective** *(v2)* | **QUESTIONABLE** — 90s satirical talking-animal spinoff, though slighter noir parody rather than sci-fi world-domination. |

### DuckTales (1987, Animation, v2 #183) — Median Shift: +25.0 | New in Top 10: 7/10 *(G:0 / Q:2 / B:5)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Darkwing Duck *(→ #6)* | **Johnny Test** *(v2)* | **BAD** — Loud 2000s suburban sci-fi comedy; none of DuckTales' globe-trotting adventure (matched on Siblings + Talking Animals). |
| #3 | We Bare Bears *(→ #9)* | **Dragon Tales** *(v2)* | **BAD** — Preschool educational fantasy; completely wrong age group and tone (matched on Siblings + Talking Animals). |
| #4 | The Ren & Stimpy Show *(→ #12)* | **2 Stupid Dogs** *(v2)* | **BAD** — Absurdist slapstick shorts; only shares Talking Animals. |
| #5 | Chip 'n' Dale Rescue Rangers *(→ #13)* | **The Busy World of Richard Scarry** *(v2)* | **BAD** — Gentle preschool storybook cartoon; completely wrong audience for an adventure serial. |
| #6 | Babar *(→ #22)* | Darkwing Duck *(was #2)* | — |
| #7 | The Marvelous Misadventures of Flapjack *(→ #16)* | **Super Mario World** *(v2)* | **QUESTIONABLE** — Early-90s kids adventure cartoon, but cheap video-game comedy rather than Disney adventure. |
| #8 | The Charlie Brown and Snoopy Show *(→ #11)* | **Disney's House of Mouse** *(v2)* | **QUESTIONABLE** — Same Disney duck/mouse universe, but a clip-show comedy rather than an adventure series. |
| #9 | Taz-Mania *(→ #20)* | We Bare Bears *(was #3)* | — |
| #10 | The Penguins of Madagascar *(→ #27)* | **The Garfield Show** *(v2)* | **BAD** — Low-stakes CGI domestic slapstick; only shares Talking Animals + Comic Book Adaptation. |
| #11 | The Amazing World of Gumball *(→ #25)* | The Charlie Brown and Snoopy Show *(was #8)* | — |

### Steven Universe (2013, Animation, v2 #404) — Median Shift: +24.0 | New in Top 10: 5/10 *(G:2 / Q:2 / B:1)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Steven Universe Future *(→ #2)* | Steven Universe Future *(was #2)* | — |
| #3 | She-Ra and the Princesses of Power *(→ #3)* | She-Ra and the Princesses of Power *(was #3)* | — |
| #4 | Teen Titans Go! *(→ #11)* | Gravity Falls *(was #6)* | — |
| #5 | Avatar: The Last Airbender *(→ #6)* | **Adventure Time: Distant Lands** *(v2)* | **GOOD** — Same Cartoon Network creative lineage (Rebecca Sugar), serialized emotional fantasy + LGBTQ+ themes. |
| #6 | Gravity Falls *(→ #4)* | Avatar: The Last Airbender *(was #5)* | — |
| #7 | Julie and the Phantoms *(→ #15)* | **My Little Pony: Friendship Is Magic** *(v2)* | **GOOD** — Musical, empathy-driven magical fantasy with strong all-ages/fandom overlap. |
| #8 | The Owl House *(→ #17)* | **Lilo & Stitch: The Series** *(v2)* | **QUESTIONABLE** — Shares aliens/found-family vibe, though episodic monster-of-the-week Disney fare vs serialized arc. |
| #9 | The Legend of Korra *(→ #16)* | **The Adventures of Jimmy Neutron: Boy Genius** *(v2)* | **QUESTIONABLE** — Shares Sci-Fi Comedy + Aliens, but goofy Nickelodeon boy-genius sitcom with none of the emotional/musical tone. |
| #10 | I Am Groot *(→ #34)* | **Packages from Planet X** *(v2)* | **BAD** — Obscure, disposable Disney XD slapstick cartoon; matched only on generic Sci-Fi Comedy + Aliens. |
| #11 | Over the Garden Wall *(→ #36)* | Teen Titans Go! *(was #4)* | — |

### Over the Garden Wall (2014, Animation, v2 #295) — Median Shift: +22.0 | New in Top 10: 5/10 *(G:1 / Q:1 / B:3)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Gravity Falls *(→ #3)* | **Count Duckula** *(v2)* | **QUESTIONABLE** — Shares spooky/gothic horror-comedy animation, though broad British slapstick vs melancholic folk-horror fable. |
| #3 | The Adventures of Super Mario Bros. 3 *(→ #10)* | Gravity Falls *(was #2)* | — |
| #4 | Alvin and the Chipmunks *(→ #7)* | **Tales from the Cryptkeeper** *(v2)* | **GOOD** — Kids spooky/macabre horror anthology animation; strong genre and mood bridge. |
| #5 | Phineas and Ferb *(→ #16)* | **Alvinnn!!! and The Chipmunks** *(v2)* | **BAD** — Bright CGI pop-music kids sitcom; total tonal whiplash (matched only on Musical + Siblings). |
| #6 | Scooby-Doo, Where Are You! *(→ #9)* | **Dragon Tales** *(v2)* | **BAD** — Preschool PBS fantasy; completely wrong age group and tone (matched only on Musical + Siblings). |
| #7 | Steven Universe *(→ #19)* | Alvin and the Chipmunks *(was #4)* | — |
| #8 | Hazbin Hotel *(→ #11)* | **Muppet Babies** *(v2)* | **BAD** — Preschool nursery-imagination cartoon; matched solely on Musical. |
| #9 | The Little Mermaid *(→ #31)* | Scooby-Doo, Where Are You! *(was #6)* | — |
| #10 | Courage the Cowardly Dog *(→ #13)* | The Adventures of Super Mario Bros. 3 *(was #3)* | — |
| #11 | The Looney Tunes Show *(→ #47)* | Hazbin Hotel *(was #8)* | — |

### Scooby-Doo, Where Are You! (1969, Animation, v2 #92) — Median Shift: +20.0 | New in Top 10: 6/10 *(G:6 / Q:0 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | The 13 Ghosts of Scooby-Doo *(→ #2)* | The 13 Ghosts of Scooby-Doo *(was #2)* | — |
| #3 | Scooby-Doo! Mystery Incorporated *(→ #3)* | Scooby-Doo! Mystery Incorporated *(was #3)* | — |
| #4 | What's New, Scooby-Doo? *(→ #4)* | What's New, Scooby-Doo? *(was #4)* | — |
| #5 | Courage the Cowardly Dog *(→ #13)* | **A Pup Named Scooby-Doo** *(v2)* | **GOOD** — Direct franchise spinoff. |
| #6 | The Sylvester & Tweety Mysteries *(→ #16)* | **The New Scooby and Scrappy-Doo Show** *(v2)* | **GOOD** — Direct franchise spinoff. |
| #7 | Chip 'n' Dale Rescue Rangers *(→ #27)* | **The New Scooby-Doo Movies** *(v2)* | **GOOD** — Direct franchise sequel. |
| #8 | Ghosts (US) *(→ #11)* | **Casper and the Angels** *(v2)* | **GOOD** — Hanna-Barbera spooky-comedy mystery cartoon from the exact same studio/era. |
| #9 | Danny Phantom *(→ #17)* | **The Spooktacular New Adventures of Casper** *(v2)* | **GOOD** — Kid-friendly ghost/horror-comedy cartoon. |
| #10 | The Scooby-Doo/Dynomutt Hour *(→ #22)* | **Scooby-Doo and Scrappy-Doo** *(v2)* | **GOOD** — Direct franchise spinoff. |
| #11 | Beetlejuice *(→ #20)* | Ghosts *(was #8)* | — |

### X-Men (1992, Animation, v2 #168) — Median Shift: +18.0 | New in Top 10: 6/10 *(G:3 / Q:3 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Ben 10 *(→ #5)* | **Street Sharks** *(v2)* | **QUESTIONABLE** — 90s mutant-hero action cartoon (TMNT clone), though campy toy-commercial fluff; #2 is far too high. |
| #3 | X-Men: Evolution *(→ #3)* | X-Men: Evolution *(was #3)* | — |
| #4 | Wolverine and the X-Men *(→ #4)* | Wolverine and the X-Men *(was #4)* | — |
| #5 | Spider-Man *(→ #9)* | Ben 10 *(was #2)* | — |
| #6 | Justice League *(→ #13)* | **Fantastic Four** *(v2)* | **GOOD** — 1990s Marvel animated superhero team series from the exact same era. |
| #7 | Batman Beyond *(→ #14)* | **Aquaman** *(v2)* | **QUESTIONABLE** — 1967 Filmation DC superhero shorts; same comic-book DNA, but very dated campy tone. |
| #8 | Teen Titans *(→ #15)* | **Superman** *(v2)* | **GOOD** — Classic late-80s Ruby-Spears superhero cartoon. |
| #9 | Spider-Man: The New Animated Series *(→ #25)* | Spider-Man *(was #5)* | — |
| #10 | Teen Titans Go! *(→ #22)* | **The New Adventures of Batman** *(v2)* | **QUESTIONABLE** — 1977 Filmation campy Batman cartoon; superhero match, but notable tone/era gap. |
| #11 | Teenage Mutant Ninja Turtles *(→ #28)* | **Spider-Man Unlimited** *(v2)* | **GOOD** — Late-90s Fox Kids Marvel animated superhero series. |

### Phineas and Ferb (2007, Animation, v2 #391) — Median Shift: +18.0 | New in Top 10: 4/10 *(G:1 / Q:1 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | The Amazing World of Gumball *(→ #3)* | **Uncle Grandpa** *(v2)* | **QUESTIONABLE** — Shares Meta & Fourth-Wall + Surreal & Absurdist, though chaotic non-sequitur humor vs structured musical comedy. |
| #3 | Animaniacs *(→ #4)* | The Amazing World of Gumball *(was #2)* | — |
| #4 | Ed, Edd n Eddy *(→ #5)* | Animaniacs *(was #3)* | — |
| #5 | The Cuphead Show! *(→ #10)* | Ed, Edd n Eddy *(was #4)* | — |
| #6 | Alvin and the Chipmunks *(→ #11)* | **Mickey Mouse Clubhouse** *(v2)* | **BAD** — Literal toddler/preschool educational show; matched solely on Musical. |
| #7 | The Angry Beavers *(→ #9)* | **Dragon Tales** *(v2)* | **BAD** — Preschool PBS fantasy; completely wrong age group (matched on Musical + Siblings). |
| #8 | The Adventures of Super Mario Bros. 3 *(→ #26)* | **Codename: Kids Next Door** *(v2)* | **GOOD** — Inventive kids cartoon built around kid-engineered gadgets and comedic espionage. |
| #9 | SpongeBob SquarePants *(→ #18)* | The Angry Beavers *(was #7)* | — |
| #10 | Over the Garden Wall *(→ #30)* | The Cuphead Show! *(was #5)* | — |
| #11 | Chowder *(→ #17)* | Alvin and the Chipmunks *(was #6)* | — |

### Animaniacs (1993, Animation, v2 #335) — Median Shift: +18.0 | New in Top 10: 3/10 *(G:1 / Q:0 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Tiny Toon Adventures *(→ #2)* | Tiny Toon Adventures *(was #2)* | — |
| #3 | SpongeBob SquarePants *(→ #5)* | **The Bullwinkle Show** *(v2)* | **GOOD** — Spiritual ancestor of Animaniacs: meta, satirical, fourth-wall-breaking variety cartoon. |
| #4 | The Cuphead Show! *(→ #4)* | The Cuphead Show! *(was #4)* | — |
| #5 | CatDog *(→ #6)* | SpongeBob SquarePants *(was #3)* | — |
| #6 | Phineas and Ferb *(→ #7)* | CatDog *(was #5)* | — |
| #7 | The Amazing World of Gumball *(→ #9)* | Phineas and Ferb *(was #6)* | — |
| #8 | The Angry Beavers *(→ #11)* | **Blue's Clues** *(v2)* | **BAD** — Interactive toddler preschool show; total audience/tone mismatch with sharp satire (matched on Musical + Talking Animals). |
| #9 | Alvin and the Chipmunks *(→ #15)* | The Amazing World of Gumball *(was #7)* | — |
| #10 | Taz-Mania *(→ #29)* | **Alvinnn!!! and The Chipmunks** *(v2)* | **BAD** — Generic modern CGI kids sitcom; lacks Animaniacs' meta/variety/satire edge (matched on Musical + Siblings). |
| #11 | Garfield and Friends *(→ #26)* | The Angry Beavers *(was #8)* | — |

### Teen Titans (2003, Animation, v2 #311) — Median Shift: +16.0 | New in Top 10: 5/10 *(G:5 / Q:0 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Teen Titans Go! *(→ #3)* | **Marvel's Guardians of the Galaxy** *(v2)* | **GOOD** — Animated superhero team action-comedy series. |
| #3 | Batman: The Brave and the Bold *(→ removed)* | Teen Titans Go! *(was #2)* | — |
| #4 | Justice League *(→ #5)* | Marvel's Avengers *(was #5)* | — |
| #5 | Marvel's Avengers *(→ #4)* | Justice League *(was #4)* | — |
| #6 | I Am Groot *(→ #9)* | **My Life as a Teenage Robot** *(v2)* | **GOOD** — Same early-2000s era animated teen-superhero action-comedy. |
| #7 | Teenage Mutant Ninja Turtles *(→ #11)* | **Marvel's Hulk and the Agents of S.M.A.S.H.** *(v2)* | **GOOD** — Animated superhero team action-comedy. |
| #8 | Batman Beyond *(→ #12)* | **Ben 10: Ultimate Alien** *(v2)* | **GOOD** — Cartoon Network teen-superhero action serial from the same audience/era. |
| #9 | Generator Rex *(→ #14)* | I Am Groot *(was #6)* | — |
| #10 | Marvel's Ultimate Spider-Man *(→ #26)* | **Ben 10: Alien Force** *(v2)* | **GOOD** — Cartoon Network teen-superhero action serial (direct sibling show in CN's lineup). |
| #11 | Defenders of the Earth *(→ #22)* | Teenage Mutant Ninja Turtles *(was #7)* | — |

### The Flintstones (1960, Animation, v2 #77) — Median Shift: +15.0 | New in Top 10: 5/10 *(G:3 / Q:2 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Hey Arnold! *(→ #5)* | **Rugrats** *(v2)* | **QUESTIONABLE** — Iconic animated family sitcom, though toddler-POV 90s Nicktoon vs 1960 primetime sitcom parody. |
| #3 | The Looney Tunes Show *(→ #3)* | The Looney Tunes Show *(was #3)* | — |
| #4 | The Jetsons *(→ #6)* | **Goof Troop** *(v2)* | **GOOD** — Classic animated suburban family sitcom with goofy dad/neighbor dynamics. |
| #5 | All Grown Up! *(→ #10)* | Hey Arnold! *(was #2)* | — |
| #6 | Johnny Bravo *(→ #9)* | The Jetsons *(was #4)* | — |
| #7 | SpongeBob SquarePants *(→ #16)* | **Top Cat** *(v2)* | **GOOD** — 1961 Hanna-Barbera primetime animated sitcom aired the very next year. |
| #8 | Foster's Home for Imaginary Friends *(→ #23)* | **Pepper Ann** *(v2)* | **QUESTIONABLE** — 90s tween school-comedy animated sitcom; different demographic and premise. |
| #9 | Taz-Mania *(→ #20)* | Johnny Bravo *(was #6)* | — |
| #10 | Monsters at Work *(→ #22)* | All Grown Up! *(was #5)* | — |
| #11 | We Bare Bears *(→ #25)* | **Life with Louie** *(v2)* | **GOOD** — Animated family sitcom centered on a loud working-class dad and suburban family. |

### Regular Show (2010, Animation, v2 #233) — Median Shift: +14.0 | New in Top 10: 6/10 *(G:1 / Q:2 / B:3)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | CatDog *(→ #4)* | **Loonatics Unleashed** *(v2)* | **BAD** — Grimdark 2772-set superhero action reboot of Looney Tunes; totally wrong genre and vibe at #2. |
| #3 | The Angry Beavers *(→ #6)* | Futurama *(was #7)* | — |
| #4 | Cow and Chicken *(→ #5)* | CatDog *(was #2)* | — |
| #5 | Dilbert *(→ #12)* | Cow and Chicken *(was #4)* | — |
| #6 | Courage the Cowardly Dog *(→ #13)* | The Angry Beavers *(was #3)* | — |
| #7 | Futurama *(→ #3)* | **Wander Over Yonder** *(v2)* | **QUESTIONABLE** — Surreal sci-fi cartoon comedy, though relentlessly wholesome/younger-skewing vs Regular Show's slacker edge. |
| #8 | We Bare Bears *(→ #22)* | **The Adventures of Jimmy Neutron: Boy Genius** *(v2)* | **QUESTIONABLE** — Sci-fi comedy cartoon, but kid-inventor Nicktoon rather than surreal twenty-something hangout comedy. |
| #9 | The Ren & Stimpy Show *(→ #14)* | **I Am Weasel** *(v2)* | **GOOD** — Absurdist Cartoon Network surreal comedy with talking-animal duo energy. |
| #10 | Brickleberry *(→ #21)* | **Adventures of Sonic the Hedgehog** *(v2)* | **BAD** — 90s young-kids slapstick video-game cartoon; completely different audience and humor. |
| #11 | What's New, Scooby-Doo? *(→ #35)* | **Pac-Man and the Ghostly Adventures** *(v2)* | **BAD** — Young-kids CGI video-game tie-in; matched only on generic Sci-Fi Comedy + Ghosts & Afterlife. |

### The Powerpuff Girls (1998, Animation, v2 #246) — Median Shift: +14.0 | New in Top 10: 6/10 *(G:3 / Q:2 / B:1)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Danny Phantom *(→ #5)* | **The Adventures of Batman** *(v2)* | **QUESTIONABLE** — 1968 Filmation superhero cartoon; shares superhero DNA, but #2 is too high for a very different tone/era. |
| #3 | Kim Possible *(→ #7)* | **Freakazoid!** *(v2)* | **GOOD** — Zany, self-aware 90s superhero comedy cartoon. |
| #4 | The Thundermans *(→ #6)* | **The Mask: Animated Series** *(v2)* | **GOOD** — Wild, hyper-energetic 90s superhero comedy cartoon. |
| #5 | X-Men: Evolution *(→ #10)* | Danny Phantom *(was #2)* | — |
| #6 | Ben 10 *(→ #20)* | The Thundermans *(was #4)* | — |
| #7 | Teenage Mutant Ninja Turtles *(→ #23)* | Kim Possible *(was #3)* | — |
| #8 | Wolverine and the X-Men *(→ #16)* | **The New Adventures of Batman** *(v2)* | **QUESTIONABLE** — 1977 Filmation Batman; dated superhero match. |
| #9 | The All-New Super Friends Hour *(→ #17)* | **Static Shock** *(v2)* | **GOOD** — Same-era WB/CN kids superhero animated series. |
| #10 | Henry Danger *(→ #19)* | X-Men: Evolution *(was #5)* | — |
| #11 | X-Men *(→ #24)* | **Street Sharks** *(v2)* | **BAD** — 90s mutant-action toy commercial; matched mainly on Siblings + Superheroes with none of Powerpuff Girls' wit. |

### Adventure Time (2010, Animation, v2 #148) — Median Shift: +14.0 | New in Top 10: 4/10 *(G:2 / Q:0 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Courage the Cowardly Dog *(→ #3)* | **Adventure Time: Distant Lands** *(v2)* | **GOOD** — Direct sequel/spinoff miniseries. |
| #3 | The Marvelous Misadventures of Flapjack *(→ #4)* | Courage the Cowardly Dog *(was #2)* | — |
| #4 | Cow and Chicken *(→ #5)* | The Marvelous Misadventures of Flapjack *(was #3)* | — |
| #5 | ThunderCats *(→ #16)* | Cow and Chicken *(was #4)* | — |
| #6 | Animaniacs *(→ #10)* | **Scooby's All-Stars** *(v2)* | **BAD** — 1977 Hanna-Barbera Saturday-morning variety block; matched on Talking Animals + monster tags, total era/tone mismatch. |
| #7 | CatDog *(→ #14)* | **Johnny Test** *(v2)* | **BAD** — Loud, formulaic suburban flash-cartoon; completely different vibe from Adventure Time's surreal post-apocalyptic fantasy. |
| #8 | JoJo's Bizarre Adventure *(→ #9)* | Buffy the Vampire Slayer *(was #11)* | — |
| #9 | Gravity Falls *(→ #17)* | JoJo's Bizarre Adventure *(was #8)* | — |
| #10 | The Ren & Stimpy Show *(→ #24)* | Animaniacs *(was #6)* | — |
| #11 | Buffy the Vampire Slayer *(→ #8)* | **Uncle Grandpa** *(v2)* | **GOOD** — Contemporary Cartoon Network surreal/absurdist comedy with overlapping creative sensibility. |

### Avatar: The Last Airbender (2005, Animation, v2 #53) — Median Shift: +14.0 | New in Top 10: 3/10 *(G:2 / Q:0 / B:1)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | The Legend of Korra *(→ #2)* | The Legend of Korra *(was #2)* | — |
| #3 | Jackie Chan Adventures *(→ #3)* | Jackie Chan Adventures *(was #3)* | — |
| #4 | The Dragon Prince *(→ #4)* | The Dragon Prince *(was #4)* | — |
| #5 | Avatar: Seven Havens *(→ removed)* | **Xiaolin Showdown** *(v2)* | **GOOD** — Early-2000s kids martial-arts-and-magic quest cartoon; very close genre/era match. |
| #6 | The Owl House *(→ #6)* | The Owl House *(was #6)* | — |
| #7 | Steven Universe *(→ #8)* | **American Dragon: Jake Long** *(v2)* | **GOOD** — 2005 magical martial-arts coming-of-age cartoon; strong audience and genre match. |
| #8 | Power Rangers *(→ #11)* | Steven Universe *(was #7)* | — |
| #9 | Star vs. the Forces of Evil *(→ #10)* | **The Karate Kid** *(v2)* | **BAD** — Obscure 13-episode 1989 Saturday-morning movie tie-in; matched solely on Martial Arts & Combat. |
| #10 | Danny Phantom *(→ #16)* | Star vs. the Forces of Evil *(was #9)* | — |
| #11 | She-Ra and the Princesses of Power *(→ #17)* | Power Rangers *(was #8)* | — |

## Part 2: 15 Live-Action Shows

### Impractical Jokers (2011, Reality Competition, v2 #373) — Median Shift: +27.0 | New in Top 10: 7/10 *(G:1 / Q:1 / B:5)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | America's Got Talent *(→ #2)* | America's Got Talent *(was #2)* | — |
| #3 | RuPaul's Drag Race *(→ #5)* | **Whose Line Is It Anyway? (US)** *(v2)* | **GOOD** — Improv comedy game/variety show; very similar comedic energy and format. |
| #4 | Project Runway *(→ #8)* | **Lip Sync Battle** *(v2)* | **QUESTIONABLE** — Lighthearted celebrity comedy-competition; closer than most, though stage-performance show vs hidden-camera pranks. |
| #5 | Dancing with the Stars *(→ #12)* | RuPaul's Drag Race *(was #3)* | — |
| #6 | America's Next Top Model *(→ #14)* | **American Restoration** *(v2)* | **BAD** — History Channel antique-restoration docu-reality; misclassified as Reality Competition, completely unrelated to prank comedy. |
| #7 | So You Think You Can Dance *(→ #17)* | **RuPaul's Drag Race: UNTUCKED** *(v2)* | **BAD** — Backstage drag-competition drama aftershow; misclassified as Reality Competition, zero tonal overlap. |
| #8 | The Voice *(→ #20)* | Project Runway *(was #4)* | — |
| #9 | Iron Chef *(→ removed)* | **The Voice UK** *(v2)* | **BAD** — Earnest British singing competition; zero overlap with an American prank-comedy show. |
| #10 | Big Brother *(→ #32)* | **Survivorman** *(v2)* | **BAD** — Solo Canadian wilderness survival documentary; misclassified as Reality Competition, total mismatch. |
| #11 | The X Factor *(→ #22)* | **The Osbournes** *(v2)* | **BAD** — Celebrity family docusoap; misclassified as Reality Competition, different genre/format. |

### Little House on the Prairie (1974, Live-Action, v2 #74) — Median Shift: +19.0 | New in Top 10: 7/10 *(G:5 / Q:2 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Bonanza *(→ #7)* | **The Big Valley** *(v2)* | **GOOD** — Classic 1960s family-centered Western drama. |
| #3 | 1883 *(→ #8)* | **Wagon Train** *(v2)* | **GOOD** — Classic NBC frontier/pioneer family Western. |
| #4 | Dr. Quinn, Medicine Woman *(→ #9)* | **The Virginian** *(v2)* | **GOOD** — Classic NBC 19th-century Western drama. |
| #5 | Lonesome Dove *(→ #15)* | **Alias Smith and Jones** *(v2)* | **QUESTIONABLE** — Lighthearted 1970s outlaw-buddy Western; shares frontier era, but outlaw caper vs wholesome family drama. |
| #6 | Gunsmoke *(→ #17)* | **Rawhide** *(v2)* | **GOOD** — Classic 19th-century frontier Western drama. |
| #7 | Deadwood *(→ #16)* | Bonanza *(was #2)* | — |
| #8 | Hell on Wheels *(→ #19)* | 1883 *(was #3)* | — |
| #9 | Zorro *(→ #21)* | Dr. Quinn, Medicine Woman *(was #4)* | — |
| #10 | Broken Trail *(→ #23)* | **Centennial** *(v2)* | **GOOD** — Epic 1970s NBC pioneer/frontier family miniseries adapted from a novel. |
| #11 | The Madison *(→ removed)* | **Have Gun, Will Travel** *(v2)* | **QUESTIONABLE** — Episodic hired-gunfighter Western; grittier/more cynical than Little House's family warmth. |

### RuPaul's Drag Race (2009, Reality Competition, v2 #414) — Median Shift: +19.0 | New in Top 10: 5/10 *(G:3 / Q:1 / B:1)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Big Brother *(→ #9)* | **RuPaul's Drag Race: UNTUCKED** *(v2)* | **GOOD** — Official companion backstage series. |
| #3 | Project Runway *(→ #6)* | **The Voice UK** *(v2)* | **GOOD** — Major reality performance competition. |
| #4 | The Circle *(→ #4)* | The Circle *(was #4)* | — |
| #5 | America's Next Top Model *(→ #5)* | America's Next Top Model *(was #5)* | — |
| #6 | Dancing with the Stars *(→ #10)* | Project Runway *(was #3)* | — |
| #7 | The Voice *(→ #18)* | **The Real Housewives of New York City** *(v2)* | **QUESTIONABLE** — Shares camp/drama/Bravo-adjacent fandom, though docusoap misclassified as Reality Competition. |
| #8 | Ink Master *(→ #20)* | **We're Here** *(v2)* | **GOOD** — HBO drag-queen reality series starring former Drag Race queens. |
| #9 | America's Got Talent *(→ #22)* | Big Brother (US) *(was #2)* | — |
| #10 | So You Think You Can Dance *(→ #21)* | Dancing with the Stars *(was #6)* | — |
| #11 | Squid Game: The Challenge *(→ #30)* | **28 Days Haunted** *(v2)* | **BAD** — Netflix paranormal ghost-hunting show misclassified as Reality Competition; total tonal mismatch. |

### Bonanza (1959, Live-Action, v2 #195) — Median Shift: +17.5 | New in Top 10: 9/10 *(G:9 / Q:0 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Little House on the Prairie *(→ #4)* | **The Rifleman** *(v2)* | **GOOD** — Classic late-50s father-and-son frontier Western. |
| #3 | Gunsmoke *(→ #15)* | **Centennial** *(v2)* | **GOOD** — Sweeping NBC frontier Western saga. |
| #4 | Dr. Quinn, Medicine Woman *(→ #16)* | Little House on the Prairie *(was #2)* | — |
| #5 | Broken Trail *(→ #12)* | **The Big Valley** *(v2)* | **GOOD** — Wealthy ranching-family Western; closest structural twin to Bonanza. |
| #6 | Lonesome Dove *(→ #18)* | **Into the West** *(v2)* | **GOOD** — 19th-century American frontier Western miniseries. |
| #7 | The Madison *(→ removed)* | **The Virginian** *(v2)* | **GOOD** — Classic NBC ranching Western from the exact same era. |
| #8 | 1883 *(→ #20)* | **Rawhide** *(v2)* | **GOOD** — Classic 1959 Western drama. |
| #9 | Zorro *(→ #23)* | **Wagon Train** *(v2)* | **GOOD** — Classic NBC frontier Western. |
| #10 | Kung Fu *(→ #26)* | **Have Gun, Will Travel** *(v2)* | **GOOD** — Classic late-50s CBS Western. |
| #11 | Hell on Wheels *(→ #31)* | **Wanted: Dead or Alive** *(v2)* | **GOOD** — Classic late-50s CBS Western. |

### Pride and Prejudice (1995, Live-Action, v2 #469) — Median Shift: +17.5 | New in Top 10: 8/10 *(G:8 / Q:0 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | North & South *(→ #5)* | **Sense and Sensibility** *(v2)* | **GOOD** — BBC Jane Austen period romance miniseries. |
| #3 | Poldark *(→ #7)* | **Emma** *(v2)* | **GOOD** — BBC Jane Austen period romance miniseries. |
| #4 | Brideshead Revisited *(→ #18)* | **Death Comes to Pemberley** *(v2)* | **GOOD** — Direct BBC sequel to Pride and Prejudice. |
| #5 | Bridgerton *(→ #17)* | North & South *(was #2)* | — |
| #6 | Queen Charlotte: A Bridgerton Story *(→ #16)* | **Wuthering Heights** *(v2)* | **GOOD** — British 19th-century literary romance miniseries. |
| #7 | Outlander *(→ #19)* | Poldark *(was #3)* | — |
| #8 | Joan of Arc *(→ #20)* | **Wives and Daughters** *(v2)* | **GOOD** — BBC 19th-century literary romance miniseries (Elizabeth Gaskell). |
| #9 | Lessons in Chemistry *(→ #25)* | **The Tenant of Wildfell Hall** *(v2)* | **GOOD** — BBC 19th-century Bronte literary romance miniseries. |
| #10 | Mildred Pierce *(→ #26)* | **The Paradise** *(v2)* | **GOOD** — BBC 19th-century British period romance drama. |
| #11 | House of Guinness *(→ removed)* | **David Copperfield** *(v2)* | **GOOD** — BBC 19th-century literary period miniseries. |

### The Muppet Show (1976, Sketch & Variety, v2 #287) — Median Shift: +16.0 | New in Top 10: 6/10 *(G:5 / Q:1 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Sonny with a Chance *(→ #3)* | **Muppets Tonight** *(v2)* | **GOOD** — Direct Muppets variety-show sequel. |
| #3 | The Carol Burnett Show *(→ #7)* | Sonny with a Chance *(was #2)* | — |
| #4 | Monty Python's Flying Circus *(→ #8)* | **The Amanda Show** *(v2)* | **GOOD** — Family/kids sketch-comedy variety show. |
| #5 | In Living Color *(→ #9)* | **Sesame Street** *(v2)* | **GOOD** — Jim Henson's flagship Muppet variety/sketch series. |
| #6 | 30 Rock *(→ #14)* | **All That** *(v2)* | **GOOD** — Family/kids sketch-comedy variety show. |
| #7 | The Kids in the Hall *(→ #21)* | The Carol Burnett Show *(was #3)* | — |
| #8 | Portlandia *(→ #19)* | Monty Python's Flying Circus *(was #4)* | — |
| #9 | The Benny Hill Show *(→ #18)* | In Living Color *(was #5)* | — |
| #10 | Key & Peele *(→ #23)* | **Second City Television** *(v2)* | **GOOD** — Classic 1976 backstage-TV-parody sketch show from the exact same year. |
| #11 | Mr. Show with Bob and David *(→ #24)* | **The Red Green Show** *(v2)* | **QUESTIONABLE** — Canadian folksy sketch/variety comedy; same format, though rural DIY humor vs Muppet variety. |

### Dinosaurs (1991, Live-Action, v2 #232) — Median Shift: +14.0 | New in Top 10: 8/10 *(G:3 / Q:3 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Sabrina, the Teenage Witch *(→ #12)* | **Mister Ed** *(v2)* | **GOOD** — Classic talking-animal family sitcom. |
| #3 | Leave It to Beaver *(→ #5)* | **Dog with a Blog** *(v2)* | **QUESTIONABLE** — Talking-animal family sitcom, though Disney Channel tween comedy vs Dinosaurs' satirical sitcom. |
| #4 | DuckTales *(→ #18)* | **Harry and the Hendersons** *(v2)* | **GOOD** — 1991 family sitcom starring a costumed creature (Bigfoot); dead-on era and premise match. |
| #5 | The Amazing World of Gumball *(→ #19)* | Leave It to Beaver *(was #3)* | — |
| #6 | The Ren & Stimpy Show *(→ #24)* | **The Muppets** *(v2)* | **GOOD** — Jim Henson satirical puppet sitcom (same studio/sensibility). |
| #7 | Better Off Ted *(→ #9)* | **My Three Sons** *(v2)* | **QUESTIONABLE** — Classic 1960s earnest family sitcom; shares Single-Camera Sitcom + Family Drama but no satire/creature hook. |
| #8 | The Munsters *(→ #21)* | **Droopy, Master Detective** *(v2)* | **BAD** — Animated kids detective cartoon; wrong format and genre (matched on Satire & Parody + Talking Animals). |
| #9 | Get Smart *(→ #16)* | Better Off Ted *(was #7)* | — |
| #10 | The Beverly Hillbillies *(→ #23)* | **The Partridge Family** *(v2)* | **QUESTIONABLE** — 1970s musical family sitcom; misses Dinosaurs' creature/satire core. |
| #11 | The Office (US) *(→ #14)* | **Father Knows Best** *(v2)* | **BAD** — Earnest 1950s idealized-family sitcom; literally what Dinosaurs parodied, with no fantasy/satire overlap. |

### Roots (1977, Live-Action, v2 #432) — Median Shift: +13.0 | New in Top 10: 7/10 *(G:2 / Q:2 / B:3)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | North and South *(→ #5)* | **The Kennedys** *(v2)* | **QUESTIONABLE** — Historical American political miniseries; #2 is too high for a glossy political biopic next to a slavery epic. |
| #3 | Shaka Zulu *(→ #4)* | **Roots: The Next Generations** *(v2)* | **GOOD** — Direct sequel miniseries. |
| #4 | Joan of Arc *(→ #7)* | Shaka Zulu *(was #3)* | — |
| #5 | House of Guinness *(→ removed)* | North and South *(was #2)* | — |
| #6 | East of Eden *(→ removed)* | **Little Dorrit** *(v2)* | **BAD** — BBC Victorian Dickens adaptation; totally different subject/tone (generic Miniseries + Historical + Book Adaptation collision). |
| #7 | Masada *(→ #17)* | Joan of Arc *(was #4)* | — |
| #8 | Parenthood *(→ #32)* | **This Is England '90** *(v2)* | **QUESTIONABLE** — Gritty British working-class miniseries on race/social issues, though 1990s skinhead drama vs 18th/19th-century slavery epic. |
| #9 | The Spanish Princess *(→ #25)* | **Great Expectations** *(v2)* | **BAD** — BBC Victorian Dickens adaptation; generic literary-miniseries collision. |
| #10 | Pride and Prejudice *(→ #42)* | **David Copperfield** *(v2)* | **BAD** — BBC Victorian Dickens adaptation; generic literary-miniseries collision. |
| #11 | Downton Abbey *(→ #21)* | **True Women** *(v2)* | **GOOD** — 19th-century American historical epic miniseries spanning frontier/Civil War era and social issues. |

### Hannah Montana (2006, Live-Action, v2 #560) — Median Shift: +13.0 | New in Top 10: 7/10 *(G:6 / Q:1 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Victorious *(→ #2)* | Victorious *(was #2)* | — |
| #3 | I'm in the Band *(→ #6)* | **A.N.T. Farm** *(v2)* | **GOOD** — Disney Channel teen musical sitcom. |
| #4 | Julie and the Phantoms *(→ #11)* | **JONAS L.A.** *(v2)* | **GOOD** — Disney Channel teen pop-star sitcom. |
| #5 | Big Time Rush *(→ #12)* | **California Dreams** *(v2)* | **GOOD** — Teen sitcom about a high school band. |
| #6 | High School Musical: The Musical: The Series *(→ #16)* | I'm in the Band *(was #3)* | — |
| #7 | Flight of the Conchords *(→ #18)* | **Austin & Ally** *(v2)* | **GOOD** — Disney Channel teen pop-star musical sitcom. |
| #8 | Girl Meets World *(→ #17)* | **The Monkees** *(v2)* | **QUESTIONABLE** — Classic pop-band sitcom; shares Sitcom + Musical, though 1960s surreal comedy vs 2000s Disney teen sitcom. |
| #9 | Ned's Declassified School Survival Guide *(→ #22)* | **Shake It Up** *(v2)* | **GOOD** — Disney Channel teen music/dance sitcom. |
| #10 | That '70s Show *(→ #21)* | **The Partridge Family** *(v2)* | **GOOD** — Classic family pop-band musical sitcom. |
| #11 | Bella and the Bulldogs *(→ #20)* | Julie and the Phantoms *(was #4)* | — |

### Agatha Christie's Poirot (1989, Live-Action, v2 #241) — Median Shift: +13.0 | New in Top 10: 6/10 *(G:4 / Q:0 / B:2)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Miss Fisher's Murder Mysteries *(→ #2)* | Miss Fisher's Murder Mysteries *(was #2)* | — |
| #3 | Sherlock Holmes *(→ #4)* | **Father Brown** *(v2)* | **GOOD** — Cozy British period murder-mystery series; near-perfect match. |
| #4 | Agatha Christie's Seven Dials *(→ removed)* | Sherlock Holmes *(was #3)* | — |
| #5 | Murdoch Mysteries *(→ #9)* | **Agatha Christie's Marple** *(v2)* | **GOOD** — Same author, same network (ITV), same cozy British period murder-mystery formula. |
| #6 | Endeavour *(→ #10)* | **Miss Marple: The Body in the Library** *(v2)* | **GOOD** — Classic BBC Agatha Christie period mystery. |
| #7 | Magnum, P.I. *(→ #14)* | **Spenser: For Hire** *(v2)* | **BAD** — 1980s Boston hardboiled PI action drama; wrong tone/subgenre for cozy 1930s British whodunits (14x global hub). |
| #8 | High Potential *(→ #13)* | **Barnaby Jones** *(v2)* | **BAD** — 1970s California private-eye procedural; wrong tone/era/country (15x global hub). |
| #9 | Midsomer Murders *(→ #21)* | Murdoch Mysteries *(was #5)* | — |
| #10 | The Rockford Files *(→ #32)* | Endeavour *(was #6)* | — |
| #11 | Homicide: Life on the Street *(→ #20)* | **Cadfael** *(v2)* | **GOOD** — ITV British historical murder-mystery series adapted from novels. |

### Taxi (1978, Live-Action, v2 #554) — Median Shift: +13.0 | New in Top 10: 5/10 *(G:5 / Q:0 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | The Bob Newhart Show *(→ #2)* | The Bob Newhart Show *(was #2)* | — |
| #3 | Just Shoot Me! *(→ #3)* | Just Shoot Me! *(was #3)* | — |
| #4 | The Drew Carey Show *(→ #8)* | **The Steve Harvey Show** *(v2)* | **GOOD** — Multi-camera workplace sitcom. |
| #5 | Wings *(→ #6)* | **The Norm Show** *(v2)* | **GOOD** — Multi-camera workplace sitcom set in a gritty city office. |
| #6 | The Mary Tyler Moore Show *(→ #9)* | Wings *(was #5)* | — |
| #7 | Night Court *(→ #12)* | **Alice (1976)** *(v2)* | **GOOD** — Iconic late-70s blue-collar multi-camera workplace sitcom; dead-on match. |
| #8 | Becker *(→ #13)* | The Drew Carey Show *(was #4)* | — |
| #9 | Spin City *(→ #15)* | The Mary Tyler Moore Show *(was #6)* | — |
| #10 | NewsRadio *(→ #16)* | **Barney Miller** *(v2)* | **GOOD** — Landmark 1970s NYC multi-camera workplace sitcom; one of Taxi's closest peers in TV history. |
| #11 | Murphy Brown *(→ #20)* | **Designing Women** *(v2)* | **GOOD** — Classic 1980s multi-camera workplace ensemble sitcom. |

### Dr. Quinn, Medicine Woman (1993, Live-Action, v2 #538) — Median Shift: +12.5 | New in Top 10: 7/10 *(G:6 / Q:1 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Deadwood *(→ #2)* | Deadwood *(was #2)* | — |
| #3 | Little House on the Prairie *(→ #3)* | Little House on the Prairie *(was #3)* | — |
| #4 | Bonanza *(→ #8)* | **Wagon Train** *(v2)* | **GOOD** — Classic 19th-century frontier Western drama. |
| #5 | 1883 *(→ #12)* | **Into the West** *(v2)* | **GOOD** — 19th-century American frontier drama. |
| #6 | Gunsmoke *(→ #17)* | **Centennial** *(v2)* | **GOOD** — Colorado frontier historical Western (same setting). |
| #7 | The Resident *(→ #14)* | **The Big Valley** *(v2)* | **GOOD** — Family-focused 19th-century Western drama with strong female lead. |
| #8 | Lonesome Dove *(→ #19)* | Bonanza *(was #4)* | — |
| #9 | Call the Midwife *(→ #16)* | **Alias Smith and Jones** *(v2)* | **QUESTIONABLE** — Lighthearted outlaw-buddy Western; misses Dr. Quinn's heartfelt medical/family-drama feel. |
| #10 | Everwood *(→ #20)* | **Rawhide** *(v2)* | **GOOD** — Classic 19th-century frontier Western drama. |
| #11 | Hell on Wheels *(→ #21)* | **The Virginian** *(v2)* | **GOOD** — Classic 19th-century frontier Western drama. |

### The Brady Bunch (1969, Live-Action, v2 #613) — Median Shift: +12.5 | New in Top 10: 7/10 *(G:6 / Q:0 / B:1)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Who's the Boss? *(→ #6)* | **My Three Sons** *(v2)* | **GOOD** — Classic 1960s single-camera suburban family sitcom (widowed parent raising kids). |
| #3 | One Day at a Time *(→ #9)* | **Life in Pieces** *(v2)* | **GOOD** — Single-camera California large-family sitcom. |
| #4 | black-ish *(→ #11)* | **Mama's Family** *(v2)* | **GOOD** — Broad, classic network family sitcom. |
| #5 | Suburgatory *(→ #14)* | **Even Stevens** *(v2)* | **GOOD** — Single-camera California sibling/family sitcom. |
| #6 | The Goldbergs *(→ #15)* | Who's the Boss? *(was #2)* | — |
| #7 | Fuller House *(→ #12)* | **The Bernie Mac Show** *(v2)* | **GOOD** — Single-camera California extended-family sitcom. |
| #8 | Happy Endings *(→ #16)* | **Here's Lucy** *(v2)* | **GOOD** — Late-60s California family sitcom (widowed mom raising kids). |
| #9 | Last Man Standing *(→ #20)* | One Day at a Time *(was #3)* | — |
| #10 | 8 Simple Rules *(→ #23)* | **Go On** *(v2)* | **BAD** — 2012 Matthew Perry grief-support-group sitcom for adults; wrong premise/tone (matched on Mental Health & Grief + LA). |
| #11 | Roseanne *(→ #17)* | black-ish *(was #4)* | — |

### Saturday Night Live (1975, Sketch & Variety, v2 #176) — Median Shift: +12.0 | New in Top 10: 7/10 *(G:6 / Q:1 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Key & Peele *(→ #7)* | **This Hour Has 22 Minutes** *(v2)* | **GOOD** — Long-running Canadian political satire & sketch news show. |
| #3 | A Bit of Fry & Laurie *(→ #8)* | **Spitting Image** *(v2)* | **GOOD** — Iconic British political satire sketch show. |
| #4 | The Kids in the Hall *(→ #9)* | **Second City Television** *(v2)* | **GOOD** — Legendary 1970s sketch comedy institution (direct SNL peer/talent pipeline). |
| #5 | Little Britain *(→ #43)* | **The Ben Stiller Show** *(v2)* | **GOOD** — American 90s sketch-parody comedy show. |
| #6 | Monty Python's Flying Circus *(→ #15)* | **The Red Green Show** *(v2)* | **QUESTIONABLE** — Folksy Canadian sketch/variety show; same format, but gentle rural humor vs SNL's topical satire. |
| #7 | The Young Ones *(→ #12)* | Key & Peele *(was #2)* | — |
| #8 | Spin City *(→ #13)* | A Bit of Fry & Laurie *(was #3)* | — |
| #9 | 30 Rock *(→ #19)* | The Kids in the Hall *(was #4)* | — |
| #10 | Yes Minister *(→ #21)* | **That Mitchell and Webb Look** *(v2)* | **GOOD** — Sharp British sketch comedy show. |
| #11 | MADtv *(→ #26)* | **Big Train** *(v2)* | **GOOD** — Surreal British sketch comedy show. |

### Downton Abbey (2010, Live-Action, v2 #448) — Median Shift: +11.0 | New in Top 10: 7/10 *(G:6 / Q:1 / B:0)*

| Rank | Old Top 10 (v1 → v2 rank) | New Top 10 (v2) | Verdict (v2-only additions) |
| :---: | :--- | :--- | :--- |
| #2 | Jeeves and Wooster *(→ #9)* | **Upstairs, Downstairs** *(v2)* | **GOOD** — The original British aristocratic-house/servants period drama that directly inspired Downton Abbey. |
| #3 | Brideshead Revisited *(→ #8)* | **David Copperfield** *(v2)* | **GOOD** — British period literary drama miniseries. |
| #4 | Call the Midwife *(→ #13)* | **The Paradise** *(v2)* | **GOOD** — 2012 BBC British period drama about class, romance, and workplace hierarchy. |
| #5 | The Pillars of the Earth *(→ #7)* | **Little Dorrit** *(v2)* | **GOOD** — British period drama exploring wealth, class, and family secrets. |
| #6 | North & South *(→ #14)* | **Wuthering Heights** *(v2)* | **GOOD** — ITV British period drama on wealth/estate/romance. |
| #7 | Agatha Christie's Seven Dials *(→ removed)* | The Pillars of the Earth *(was #5)* | — |
| #8 | Poldark *(→ #18)* | Brideshead Revisited *(was #3)* | — |
| #9 | Camelot *(→ #21)* | Jeeves and Wooster *(was #2)* | — |
| #10 | Spartacus *(→ #20)* | **Jane Eyre** *(v2)* | **GOOD** — BBC British period estate drama. |
| #11 | Houdini *(→ #25)* | **The Hollow Crown** *(v2)* | **QUESTIONABLE** — BBC Shakespearean royal-history plays; shares British period drama, but medieval war/verse tragedy vs Edwardian drama. |
