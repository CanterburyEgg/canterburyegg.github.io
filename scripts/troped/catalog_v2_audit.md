# Troped v2 Catalog Audit & Proposed Corrections

**Audited catalog:** `jsons/troped_data_v2.json` (2,463 shows; top 730 = Daily Answer Pool, #731–#2,463 = Guess-Only).
**Fame signals used:** 2025 English Wikipedia article pageviews (`all-access/user`, Wikimedia REST API via Wikidata/enwiki sitelinks, cached in `scripts/troped/.cache/wiki_pageviews_2025.json`, 2,939 titles) + TMDB vote counts + US/UK mainstream adult cultural footprint.
**Calibration benchmark:** *Sweet Tooth* (2021, #386 in v2 answer pool, 1,698 TMDB votes, 280,827 Wikipedia pageviews in 2025) serves as the bar for a surprising daily answer.
**Machine-readable proposal:** `scripts/troped/catalog_v2_corrections.json` (not yet applied).

## Summary Counts

| Table | Scope | Rows | Proposed Actions |
| :--- | :--- | :---: | :--- |
| **A. Should Be In (Missing)** | A1: 2016+ 400-vote floor (74) + A2: Other eras/filters (59) | **133** | `40` add to Answer Pool, `93` add to Guess-Only |
| **B. Shouldn't Be In (Remove)** | Telenovelas, non-comp reality, docs, web shorts, TV movies, dupes | **64** | `64` remove (`10` currently in Answer Pool) |
| **C. Answer Pool Too Obscure** | Bottom 65 of 730 (excluding Table B removals) | **65** | `55` demote to Guess-Only, `10` keep |
| **D. Guess-Only -> Answer Pool** | Iconic sitcoms, dramas, reality comps, and 90s/2000s kids staples | **77** | `77` promote to Answer Pool |

> **Note on Wikipedia redirect fixes:** 16 shows in v2 had cached Wikipedia titles pointing to disambiguation pages or secondary redirects (e.g., *The Rookie*, *Little House on the Prairie*, *Evil*, *Scrubs*, *Hacks*, *Shrinking*, *One-Punch Man*, *My Hero Academia*). Their canonical TV-series 2025 pageviews were fetched and used here so they are not misclassified.

## A. Should Be In, Currently Missing

### A1. 2016+ Scripted Shows Dropped by the 400-Vote Floor (74 shows)

| Title | Year | Network / Country | TMDB Votes | 2025 Wiki PV | Current Status | Proposed Action | One-Line Reason |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| Abbott Elementary (`125935`) | 2021 | ABC (US) | 378 | 1,842,151 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Multi-Emmy-winning ABC flagship sitcom; clearest omission in the catalog. |
| The Righteous Gemstones (`82782`) | 2019 | HBO (US) | 344 | 3,389,642 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | 4-season HBO flagship comedy from Danny McBride with massive cultural reach. |
| The Gilded Age (`81723`) | 2022 | HBO (US) | 316 | 3,347,151 | Missing (2016+ floor) | **Add (Answer Pool)** | Major HBO Sunday prestige drama from Julian Fellowes. |
| Nobody Wants This (`250923`) | 2024 | Netflix (US) | 337 | 1,710,096 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Breakout Netflix rom-com hit starring Kristen Bell and Adam Brody. |
| Georgie & Mandy's First Marriage (`243875`) | 2024 | CBS (US) | 298 | 2,580,073 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Top-rated CBS broadcast sitcom and Young Sheldon spinoff. |
| The Residence (`242054`) | 2025 | Netflix (US) | 394 | 3,013,772 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | High-profile Shondaland White House murder-mystery hit on Netflix. |
| Your Friends & Neighbors (`241609`) | 2025 | Apple TV (US) | 387 | 2,003,414 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Jon Hamm flagship Apple TV+ drama. |
| A Man on the Inside (`245312`) | 2024 | Netflix (US) | 273 | 1,266,507 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Ted Danson and Mike Schur Netflix comedy hit. |
| Tracker (`211288`) | 2024 | CBS (US) | 362 | 1,272,538 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Most-watched scripted broadcast drama on US network TV. |
| Reservation Dogs (`95215`) | 2021 | Hulu (US) | 346 | 507,813 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Emmy-nominated FX/Hulu comedy-drama landmark. |
| Insecure (`67883`) | 2016 | HBO (US) | 237 | 286,335 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | 5-season HBO flagship comedy created by and starring Issa Rae. |
| Industry (`90812`) | 2020 | HBO (GB) | 293 | 985,373 | Missing (2016+ floor) | **Add (Answer Pool)** | Breakout HBO Sunday-night finance drama. |
| The Good Fight (`69158`) | 2017 | CBS All Access (US) | 362 | 740,719 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | 6-season prestige legal drama continuing The Good Wife. |
| Jury Duty (`222023`) | 2023 | Amazon Freevee (US) | 292 | 405,924 | Missing (2016+ floor) | **Add (Answer Pool)** | Viral Emmy-nominated mockumentary comedy with James Marsden. |
| The Perfect Couple (`220564`) | 2024 | Netflix (US) | 377 | 1,182,044 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Nicole Kidman Netflix murder-mystery hit. |
| Sirens (`246992`) | 2025 | Netflix (US) | 223 | 3,772,005 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Julianne Moore and Meghann Fahy Netflix limited-series hit. |
| Good American Family (`207411`) | 2025 | Hulu (US) | 277 | 4,400,855 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Viral Ellen Pompeo Hulu true-crime limited series. |
| The Four Seasons (`243316`) | 2025 | Netflix (US) | 212 | 1,057,619 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Tina Fey and Steve Carell Netflix comedy hit. |
| Bad Sisters (`199318`) | 2022 | Apple TV (GB) | 326 | 900,275 | Missing (2016+ floor) | **Add (Answer Pool)** | BAFTA-winning, Emmy-nominated Apple TV+ dark comedy. |
| Pachinko (`110382`) | 2022 | Apple TV (US) | 284 | 609,694 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Peabody-winning Apple TV+ prestige generational drama. |
| One Day (`240667`) | 2024 | Netflix (GB/US) | 352 | 691,502 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | Global Netflix romance limited-series phenomenon. |
| Letterkenny (`65798`) | 2016 | Crave (CA) | 225 | 600,929 | Missing (in v1; 2016+ floor) | **Add (Answer Pool)** | 12-season cult comedy staple widely streamed on Hulu. |
| Will Trent (`208569`) | 2023 | ABC (US) | 229 | 1,014,152 | Missing (2016+ floor) | **Add (Answer Pool)** | Hit ABC broadcast crime procedural. |
| Dark Winds (`128904`) | 2022 | AMC (US) | 231 | 1,635,064 | Missing (2016+ floor) | **Add (Answer Pool)** | Hit AMC Navajo crime thriller with 1.6M+ Wikipedia views. |
| Ghosts (`17174`) | 2019 | BBC One (GB) | 291 | 831,187 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Original BBC sitcom that inspired the CBS hit; borderline for US adults. |
| Our Flag Means Death (`109939`) | 2022 | HBO Max (US) | 387 | 329,710 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Cult HBO Max pirate comedy with strong US streaming following. |
| PEN15 (`85702`) | 2019 | Hulu (US) | 341 | 306,688 | Missing (2016+ floor) | Add (Guess-Only) | Emmy-nominated Hulu middle-school cringey comedy. |
| DAVE (`97084`) | 2020 | FXX (US) | 206 | 282,253 | Missing (2016+ floor) | Add (Guess-Only) | Hit FXX Lil Dicky music comedy. |
| Vice Principals (`65150`) | 2016 | HBO (US) | 315 | 530,576 | Missing (2016+ floor) | Add (Guess-Only) | Danny McBride and Walton Goggins HBO dark comedy. |
| Better Things (`66859`) | 2016 | FX (US) | 206 | 524,837 | Missing (2016+ floor) | Add (Guess-Only) | Peabody-winning 5-season FX comedy-drama from Pamela Adlon. |
| Platonic (`112211`) | 2023 | Apple TV (US) | 244 | 575,933 | Missing (2016+ floor) | Add (Guess-Only) | Seth Rogen and Rose Byrne Apple TV+ comedy. |
| Bad Monkey (`130853`) | 2024 | Apple TV (US) | 254 | 437,307 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Vince Vaughn Apple TV+ Florida crime comedy from Bill Lawrence. |
| The Afterparty (`106454`) | 2022 | Apple TV (US) | 253 | 256,747 | Missing (2016+ floor) | Add (Guess-Only) | Genre-bending Apple TV+ murder-mystery comedy. |
| Daisy Jones & the Six (`95555`) | 2023 | Prime Video (US) | 232 | 602,492 | Missing (2016+ floor) | Add (Guess-Only) | Emmy-nominated Prime Video 1970s rock-band limited series. |
| Pam & Tommy (`114925`) | 2022 | Hulu (US) | 330 | 302,763 | Missing (2016+ floor) | Add (Guess-Only) | High-profile Hulu limited series starring Lily James and Sebastian Stan. |
| The Staircase (`122196`) | 2022 | HBO Max (US) | 312 | 525,436 | Missing (2016+ floor) | Add (Guess-Only) | Colin Firth and Toni Collette HBO Max true-crime drama. |
| WeCrashed (`117821`) | 2022 | Apple TV (US) | 244 | 563,239 | Missing (2016+ floor) | Add (Guess-Only) | Jared Leto and Anne Hathaway Apple TV+ WeWork drama. |
| The Offer (`114068`) | 2022 | Paramount+ (US) | 302 | 489,219 | Missing (2016+ floor) | Add (Guess-Only) | Paramount+ limited series on the making of The Godfather. |
| We Own This City (`125949`) | 2022 | HBO (US) | 308 | 373,952 | Missing (2016+ floor) | Add (Guess-Only) | David Simon HBO Baltimore police drama. |
| Escape at Dannemora (`72039`) | 2018 | Showtime (US) | 310 | 436,702 | Missing (2016+ floor) | Add (Guess-Only) | Ben Stiller Showtime prison-break miniseries. |
| The Plot Against America (`83870`) | 2020 | HBO (US) | 221 | 237,806 | Missing (2016+ floor) | Add (Guess-Only) | David Simon HBO alternate-history miniseries. |
| Disclaimer (`147050`) | 2024 | Apple TV (GB) | 349 | 764,050 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Alfonso Cuaron and Cate Blanchett Apple TV+ thriller. |
| A Good Girl's Guide to Murder (`218342`) | 2024 | BBC Three (GB) | 396 | 599,381 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Popular YA mystery series on BBC/Netflix. |
| Cruel Summer (`98201`) | 2021 | Freeform (US) | 389 | 346,443 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Breakout Freeform YA mystery anthology. |
| Tell Me Lies (`130464`) | 2022 | Hulu (US) | 257 | 844,856 | Missing (2016+ floor) | Add (Guess-Only) | Hit Hulu toxic-romance college drama. |
| The Idol (`135251`) | 2023 | HBO (US) | 350 | 624,047 | Missing (2016+ floor) | Add (Guess-Only) | Notorious HBO music-industry drama from Sam Levinson. |
| Law & Order: Organized Crime (`106158`) | 2021 | NBC (US) | 317 | 615,510 | Missing (2016+ floor) | Add (Guess-Only) | Christopher Meloni Law & Order NBC spinoff. |
| Bosch: Legacy (`153657`) | 2022 | Prime Video (US) | 301 | 1,027,814 | Missing (2016+ floor) | Add (Guess-Only) | Direct continuation of Prime Video flagship crime drama Bosch. |
| The Agency (`219971`) | 2024 | Paramount+ (US) | 330 | 1,375,118 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Michael Fassbender Paramount+ spy thriller. |
| Common Side Effects (`228878`) | 2025 | Adult Swim (US) | 381 | 1,176,622 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Acclaimed Adult Swim animated pharma-conspiracy thriller. |
| Pantheon (`195339`) | 2022 | Netflix (US) | 322 | 812,256 | Missing (2016+ floor) | Add (Guess-Only) | Critically acclaimed animated sci-fi drama on Netflix. |
| My Adventures with Superman (`125928`) | 2023 | Adult Swim (US) | 289 | 435,152 | Missing (2016+ floor) | Add (Guess-Only) | Popular Adult Swim animated Superman series. |
| Your Friendly Neighborhood Spider-Man (`138503`) | 2025 | Disney+ (US) | 319 | 1,628,794 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Disney+ animated Marvel Spider-Man series. |
| A.P. Bio (`71737`) | 2018 | NBC (US) | 216 | 373,275 | Missing (2016+ floor) | Add (Guess-Only) | 4-season Glenn Howerton NBC/Peacock sitcom. |
| The Mick (`66551`) | 2017 | FOX (US) | 284 | 255,444 | Missing (2016+ floor) | Add (Guess-Only) | Kaitlin Olson FOX comedy with cult following. |
| The Kominsky Method (`81290`) | 2018 | Netflix (US) | 381 | 251,651 | Missing (2016+ floor) | Add (Guess-Only) | Golden Globe-winning Michael Douglas Netflix comedy. |
| Miracle Workers (`78950`) | 2019 | TBS (US) | 363 | 278,457 | Missing (2016+ floor) | Add (Guess-Only) | 4-season Daniel Radcliffe TBS anthology comedy. |
| The Ranch (`65493`) | 2016 | Netflix (US) | 311 | 275,625 | Missing (2016+ floor) | Add (Guess-Only) | 8-part Ashton Kutcher Netflix multi-cam sitcom. |
| How I Met Your Father (`124010`) | 2022 | Hulu (US) | 309 | 429,860 | Missing (2016+ floor) | Add (Guess-Only) | Hilary Duff Hulu sequel to How I Met Your Mother. |
| That '90s Show (`135959`) | 2023 | Netflix (US) | 243 | 427,561 | Missing (2016+ floor) | Add (Guess-Only) | Netflix sequel sitcom to That '70s Show. |
| Bel-Air (`107365`) | 2022 | Peacock (US) | 303 | 528,343 | Missing (2016+ floor) | Add (Guess-Only) | Peacock dramatic reimagining of The Fresh Prince of Bel-Air. |
| The Equalizer (`95205`) | 2021 | CBS (US) | 342 | 595,287 | Missing (2016+ floor) | Add (Guess-Only) | Queen Latifah CBS action-crime reboot. |
| Velma (`126725`) | 2023 | HBO Max (US) | 380 | 321,208 | Missing (2016+ floor) | Add (Guess-Only) | Widely discussed HBO Max adult animated Scooby-Doo spinoff. |
| Fellow Travelers (`216089`) | 2023 | Showtime (US) | 220 | 472,080 | Missing (2016+ floor) | Add (Guess-Only) | Emmy-nominated Matt Bomer Showtime historical drama. |
| A Murder at the End of the World (`134095`) | 2023 | Hulu (US) | 323 | 337,068 | Missing (2016+ floor) | Add (Guess-Only) | Brit Marling and Zal Batmanglij FX/Hulu tech whodunit. |
| The Chi (`72071`) | 2018 | Showtime (US) | 229 | 499,364 | Missing (2016+ floor) | Add (Guess-Only) | Long-running Lena Waithe Showtime Chicago drama. |
| Sweet Magnolias (`102904`) | 2020 | Netflix (US) | 281 | 610,415 | Missing (2016+ floor) | Add (Guess-Only) | Popular Netflix small-town Southern drama. |
| Cross (`213306`) | 2024 | Prime Video (US) | 360 | 537,936 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Prime Video Alex Cross crime thriller. |
| School Spirits (`208397`) | 2023 | Paramount+ (US) | 300 | 767,624 | Missing (2016+ floor) | Add (Guess-Only) | Popular Paramount+ supernatural teen mystery. |
| The Beast in Me (`250504`) | 2025 | Netflix (US) | 355 | 2,614,446 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Claire Danes and Matthew Rhys Netflix thriller. |
| Black Rabbit (`249039`) | 2025 | Netflix (GB/US) | 253 | 1,905,749 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Jason Bateman and Jude Law Netflix crime thriller. |
| Chief of War (`196890`) | 2025 | Apple TV (US) | 285 | 1,512,269 | Missing (in v1; 2016+ floor) | Add (Guess-Only) | Jason Momoa Apple TV+ Hawaiian historical epic. |
| CSI: Vegas (`122194`) | 2021 | CBS (US) | 329 | 244,202 | Missing (2016+ floor) | Add (Guess-Only) | CBS revival of the flagship CSI franchise. |
| DuckTales (`72350`) | 2017 | Disney Channel (US) | 343 | 224,991 | Missing (2016+ floor) | Add (Guess-Only) | Acclaimed Disney Channel DuckTales reboot. |

### A2. Other Notable Missing Shows of Any Era (59 shows)

| Title | Year | Network / Country | TMDB Votes | 2025 Wiki PV | Current Status | Proposed Action | One-Line Reason |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| Nathan for You (`58957`) | 2013 | Comedy Central (US) | 360 | 360,217 | Missing (dropped from v1) | **Add (Answer Pool)** | Cult Comedy Central classic dropped only due to TMDB Documentary tag. |
| The Rehearsal (`204284`) | 2022 | HBO (US) | 313 | 1,479,707 | Missing (dropped from v1) | **Add (Answer Pool)** | Acclaimed Nathan Fielder HBO comedy dropped by Documentary tag. |
| I Think You Should Leave with Tim Robinson (`88728`) | 2019 | Netflix (US) | 191 | 504,661 | Missing (dropped from v1) | **Add (Answer Pool)** | Iconic Netflix sketch comedy dropped by 400-vote floor (191v). |
| Matlock (`226174`) | 2024 | CBS (US) | 179 | 1,954,299 | Missing (below floor / filter) | **Add (Answer Pool)** | Breakout Kathy Bates CBS legal drama hit (179v, 1.95M pv). |
| Shark Tank (`30703`) | 2009 | ABC (US) | 148 | 714,762 | Missing (filter rejected) | **Add (Answer Pool)** | Iconic ABC business-pitch competition missed by reality keyword filter. |
| Love Is Blind (`99353`) | 2020 | Netflix (US) | 122 | 146,129 | Missing (filter rejected) | **Add (Answer Pool)** | Flagship Netflix dating competition missed by reality keyword filter. |
| American Ninja Warrior (`37913`) | 2009 | NBC (US) | 80 | 236,333 | Missing (dropped from v1) | **Add (Answer Pool)** | Mainstream NBC athletic competition dropped in v2. |
| General Hospital (`987`) | 1963 | ABC (US) | 222 | 650,765 | Missing (filter rejected) | **Add (Answer Pool)** | Longest-running US soap opera (missed because TMDB omits Drama tag). |
| The Odd Couple (`1809`) | 1970 | ABC (US) | 71 | 157,558 | Missing (dropped from v1) | **Add (Answer Pool)** | Classic 1970s ABC sitcom present in v1 but dropped in v2. |
| Elsbeth (`226285`) | 2024 | CBS (US) | 150 | 1,232,110 | Missing (dropped from v1) | **Add (Answer Pool)** | Hit CBS Good Wife spinoff mystery procedural (1.23M pv). |
| St. Denis Medical (`251941`) | 2024 | NBC (US) | 69 | 674,940 | Missing (below floor / filter) | **Add (Answer Pool)** | Breakout NBC hospital mockumentary sitcom from Justin Spitzer. |
| The Conners (`80550`) | 2018 | ABC (US) | 132 | 751,127 | Missing (below floor / filter) | **Add (Answer Pool)** | 7-season ABC Roseanne continuation sitcom. |
| Kim's Convenience (`68106`) | 2016 | CBC Television (CA) | 198 | 335,720 | Missing (below floor / filter) | **Add (Answer Pool)** | Beloved 5-season CBC/Netflix sitcom (198v, just under 200). |
| Running Point (`244623`) | 2025 | Netflix (US) | 175 | 1,430,995 | Missing (dropped from v1) | **Add (Answer Pool)** | Kate Hudson and Mindy Kaling Netflix sports comedy hit. |
| Dying for Sex (`241405`) | 2025 | Hulu (US) | 141 | 1,279,454 | Missing (dropped from v1) | **Add (Answer Pool)** | Michelle Williams FX/Hulu Emmy-buzz limited series. |
| House of Guinness (`250988`) | 2025 | Netflix (GB) | 175 | 2,814,537 | Missing (dropped from v1) | **Add (Answer Pool)** | Steven Knight Netflix historical drama (2.81M pv). |
| Felicity (`2822`) | 1998 | The WB (US) | 99 | 360,418 | Missing (filter rejected) | Add (Guess-Only) | J.J. Abrams WB drama missed by 1 vote on Soap+Drama >= 100 floor (99v). |
| Soap (`3295`) | 1977 | ABC (US) | 72 | 253,719 | Missing (filter rejected) | Add (Guess-Only) | Classic 1970s ABC soap-opera parody sitcom blocked by Soap genre tag. |
| Coronation Street (`291`) | 1960 | ITV1 (GB) | 123 | 834,793 | Missing (filter rejected) | Add (Guess-Only) | World's longest-running TV soap opera; UK cultural institution. |
| Space Ghost Coast to Coast (`2798`) | 1994 | Cartoon Network (US) | 126 | 256,228 | Missing (below floor / filter) | Add (Guess-Only) | Foundational Adult Swim animated comedy blocked by Talk genre tag. |
| Girlfriends (`2398`) | 2000 | UPN (US) | 50 | 214,186 | Missing (below floor / filter) | Add (Guess-Only) | 8-season UPN/CW sitcom staple missed by 2000-2015 floor (50v). |
| Somebody Somewhere (`106308`) | 2022 | HBO (US) | 87 | 549,104 | Missing (dropped from v1) | Add (Guess-Only) | Peabody-winning HBO comedy dropped from v1 (87v). |
| The Other Two (`85519`) | 2019 | Comedy Central (US) | 82 | 164,111 | Missing (below floor / filter) | Add (Guess-Only) | Acclaimed 3-season showbiz satire comedy on Comedy Central/Max. |
| Search Party (`67697`) | 2016 | TBS (US) | 157 | 211,995 | Missing (below floor / filter) | Add (Guess-Only) | 5-season TBS/HBO Max dark mystery comedy. |
| Ramy (`87382`) | 2019 | Hulu (US) | 159 | 231,939 | Missing (below floor / filter) | Add (Guess-Only) | Golden Globe-winning Hulu comedy-drama. |
| Girls5eva (`100350`) | 2021 | Netflix (US) | 69 | 153,190 | Missing (below floor / filter) | Add (Guess-Only) | Tina Fey-produced musical sitcom on Peacock/Netflix. |
| Palm Royale (`157367`) | 2024 | Apple TV (US) | 87 | 479,671 | Missing (below floor / filter) | Add (Guess-Only) | Kristen Wiig Apple TV+ Palm Beach period comedy. |
| English Teacher (`258902`) | 2024 | FX (US) | 71 | 469,029 | Missing (below floor / filter) | Add (Guess-Only) | Acclaimed FX high-school workplace comedy. |
| Loot (`197449`) | 2022 | Apple TV (US) | 195 | 388,614 | Missing (below floor / filter) | Add (Guess-Only) | Maya Rudolph Apple TV+ billionaire sitcom. |
| The Neighborhood (`81144`) | 2018 | CBS (US) | 192 | 641,751 | Missing (below floor / filter) | Add (Guess-Only) | Long-running Cedric the Entertainer CBS broadcast sitcom. |
| American Housewife (`67117`) | 2016 | ABC (US) | 190 | 564,033 | Missing (below floor / filter) | Add (Guess-Only) | 5-season ABC family sitcom. |
| Shoresy (`158756`) | 2022 | Crave (CA) | 79 | 701,742 | Missing (below floor / filter) | Add (Guess-Only) | Hit Letterkenny hockey spinoff on Hulu. |
| The Woman in the House Across the Street from the Girl in the Window (`111838`) | 2022 | Netflix (US) | 576 | 579,809 | Missing (filter rejected) | Add (Guess-Only) | Kristen Bell Netflix parody thriller blocked only by 55-char title limit. |
| Adventure Time: Fionna and Cake (`131378`) | 2023 | Max (US) | 365 | 631,645 | Missing (filter rejected) | Add (Guess-Only) | Acclaimed Max Adventure Time spinoff blocked by animation colon rule. |
| Batman: Caped Crusader (`125909`) | 2024 | Prime Video (US) | 306 | 367,390 | Missing (dropped from v1) | Add (Guess-Only) | Bruce Timm Batman animated series dropped from v1 by colon rule. |
| Batman: The Brave and the Bold (`15804`) | 2008 | Cartoon Network (US) | 297 | 224,358 | Missing (dropped from v1) | Add (Guess-Only) | Beloved Cartoon Network Batman series dropped from v1 by colon rule. |
| Castlevania: Nocturne (`123548`) | 2023 | Netflix (US) | 319 | 746,528 | Missing (filter rejected) | Add (Guess-Only) | Netflix Castlevania spinoff blocked by animation colon rule. |
| Beast Wars: Transformers (`958`) | 1996 | YTV (CA) | 337 | 135,249 | Missing (filter rejected) | Add (Guess-Only) | Iconic 1990s CGI Transformers series blocked by animation colon rule. |
| She-Ra: Princess of Power (`14755`) | 1985 | Syndication (US) | 230 | 98,519 | Missing (filter rejected) | Add (Guess-Only) | Classic 1980s cartoon blocked by animation colon rule. |
| Iron Chef (`4594`) | 1993 | Food Network (JP) | 26 | 207,489 | Missing (dropped from v1) | Add (Guess-Only) | Iconic Food Network/Fuji TV culinary competition dropped from v1. |
| Love Island (`66636`) | 2015 | ITV2 (GB) | 146 | 867,381 | Missing (filter rejected) | Add (Guess-Only) | Massive UK dating competition franchise missed by reality keyword filter. |
| Love Island USA (`90521`) | 2019 | CBS (US) | 185 | 13,363 | Missing (filter rejected) | Add (Guess-Only) | Breakout US dating competition hit on Peacock. |
| Legends of the Hidden Temple (`363`) | 1993 | Nickelodeon (US) | 33 | 129,489 | Missing (below floor / filter) | Add (Guess-Only) | Iconic 1990s Nickelodeon kids game show staple. |
| Double Dare (`4058`) | 1986 | Nickelodeon (US) | 20 | 81,273 | Missing (below floor / filter) | Add (Guess-Only) | Flagship 1980s/90s Nickelodeon kids game show. |
| Bill Nye the Science Guy (`3483`) | 1993 | PBS (US) | 99 | 146,020 | Missing (below floor / filter) | Add (Guess-Only) | Iconic 1990s PBS kids science staple blocked by Documentary tag. |
| Yu Yu Hakusho (`30669`) | 1992 | Fuji TV (JP) | 531 | 25,363 | Missing (dropped from v1) | Add (Guess-Only) | Classic 1990s Toonami anime dropped from v1 (531 < 600). |
| TRIGUN (`26453`) | 1998 | TV Tokyo (JP) | 525 | 0 | Missing (dropped from v1) | Add (Guess-Only) | Classic Adult Swim space-western anime dropped from v1 (525 < 600). |
| FLCL (`5895`) | 2000 | Adult Swim (JP/US) | 452 | 333,234 | Missing (dropped from v1) | Add (Guess-Only) | Iconic Adult Swim cult anime dropped from v1 (452 < 600). |
| Kill la Kill (`60728`) | 2013 | MBS (JP) | 576 | 221,627 | Missing (dropped from v1) | Add (Guess-Only) | Major Trigger action anime dropped from v1 (576 < 600). |
| Psycho-Pass (`43865`) | 2012 | Fuji TV (JP) | 511 | 255,887 | Missing (dropped from v1) | Add (Guess-Only) | Acclaimed cyberpunk anime dropped from v1 (511 < 600). |
| Puella Magi Madoka Magica (`39218`) | 2011 | MBS (JP) | 403 | 437,376 | Missing (dropped from v1) | Add (Guess-Only) | Landmark magical-girl deconstruction anime dropped from v1 (403 < 600). |
| Chad Powers (`247168`) | 2025 | Hulu (US) | 154 | 1,558,810 | Missing (dropped from v1) | Add (Guess-Only) | Glen Powell Hulu college-football comedy. |
| Stick (`248830`) | 2025 | Apple TV (US) | 159 | 1,224,201 | Missing (dropped from v1) | Add (Guess-Only) | Owen Wilson Apple TV+ golf comedy. |
| Ludwig (`243360`) | 2024 | BBC One (GB) | 173 | 814,451 | Missing (dropped from v1) | Add (Guess-Only) | David Mitchell hit BBC puzzle-mystery comedy. |
| Fisk (`121040`) | 2021 | ABC TV (AU) | 61 | 270,107 | Missing (below floor / filter) | Add (Guess-Only) | Breakout Australian Netflix legal sitcom. |
| Colin from Accounts (`203614`) | 2022 | Binge (AU) | 128 | 230,931 | Missing (below floor / filter) | Add (Guess-Only) | Acclaimed Australian rom-com series on Paramount+. |
| Salute Your Shorts (`440`) | 1991 | Nickelodeon (US) | 23 | 79,913 | Missing (below floor / filter) | Add (Guess-Only) | Beloved 1990s Nickelodeon summer-camp sitcom. |
| Yes, Dear (`4599`) | 2000 | CBS (US) | 51 | 127,340 | Missing (below floor / filter) | Add (Guess-Only) | 6-season CBS broadcast family sitcom. |
| Chicago Hope (`6467`) | 1994 | CBS (US) | 83 | 142,176 | Missing (filter rejected) | Add (Guess-Only) | 6-season CBS medical drama blocked by Soap >= 100 floor (83v). |

## B. Shouldn't Be In at All (64 shows)

| Title | Year | Network / Country | TMDB Votes | 2025 Wiki PV | Current Status | Proposed Action | One-Line Reason |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| Yo soy Betty, la fea (`16286`) | 1999 | RCN (CO) | 3,627 | 154,889 | Answer Pool (#43) | **Remove** | Colombian telenovela; US audience knows Ugly Betty (already in catalog). |
| El Señor de los Cielos (`44953`) | 2013 | Telemundo (US) | 3,797 | 114,915 | Answer Pool (#123) | **Remove** | Spanish-language Telemundo narco-telenovela; not mainstream US English TV. |
| Doña Bárbara (`5522`) | 2008 | Telemundo (US) | 760 | 20,635 | Answer Pool (#562) | **Remove** | Spanish-language Telemundo telenovela mislabeled English on TMDB. |
| Storm Over Paradise (`15354`) | 2007 | Las Estrellas (MX) | 159 | 10,437 | Guess-Only (#1554) | **Remove** | Mexican telenovela (Tormenta en el paraiso) mislabeled English on TMDB. |
| The D'Amelio Show (`130392`) | 2021 | Hulu (US) | 686 | 18,165 | Answer Pool (#267) | **Remove** | TikTok influencer docu-reality (18k views); slipped into answer pool. |
| Shadow Hunter (`12313`) | 2005 | Space (CA) | 923 | 2,395 | Answer Pool (#480) | **Remove** | Obscure Canadian ghost-hunting doc (2.4k views); TMDB vote-confused with Shadowhunters. |
| Deadliest Catch (`2612`) | 2005 | Discovery (US) | 183 | 378,761 | Answer Pool (#660) | **Remove** | Discovery docu-reality series, not a competition show. |
| The Oscars (`27023`) | 1953 | ABC (US) | 91 | 3,349,878 | Guess-Only (#999) | **Remove** | Annual live awards telecast, not a TV series. |
| WWE Saturday Night's Main Event (`477`) | 1985 | NBC (US) | 47 | 2,433,344 | Guess-Only (#1705) | **Remove** | Pro wrestling sports special, not a scripted TV series. |
| Judge Judy (`3940`) | 1996 | Syndication (US) | 101 | 856,699 | Guess-Only (#1544) | **Remove** | Daytime courtroom arbitration reality mislabeled Crime on TMDB. |
| The Real Housewives of Atlanta (`17380`) | 2008 | Bravo (US) | 132 | 598,567 | Guess-Only (#853) | **Remove** | Non-competition Bravo docu-reality; violates competition-only reality rule. |
| The Real Housewives of Beverly Hills (`32390`) | 2010 | Bravo (US) | 112 | 930,122 | Guess-Only (#1130) | **Remove** | Non-competition Bravo docu-reality; violates competition-only reality rule. |
| The Real Housewives of New York City (`14808`) | 2008 | Bravo (US) | 67 | 531,093 | Guess-Only (#1315) | **Remove** | Non-competition Bravo docu-reality; violates competition-only reality rule. |
| Dance Moms (`40026`) | 2011 | Lifetime (US) | 121 | 343,899 | Guess-Only (#1066) | **Remove** | Non-competition Lifetime docu-reality. |
| 28 Days Haunted (`210922`) | 2022 | Netflix (US) | 114 | 4,538 | Guess-Only (#1237) | **Remove** | Paranormal docu-reality with broken Wikipedia match (Aaron Sagers). |
| Man v. Food (`8519`) | 2008 | Travel Channel (US) | 73 | 120,979 | Guess-Only (#1262) | **Remove** | Food travelogue reality, not a competition series. |
| River Monsters (`18150`) | 2009 | Animal Planet (GB/US) | 73 | 221,148 | Guess-Only (#1263) | **Remove** | Wildlife documentary series on Animal Planet. |
| Teen Mom OG (`31559`) | 2009 | MTV (US) | 72 | 232,322 | Guess-Only (#1270) | **Remove** | Non-competition MTV docu-reality. |
| Sex, Love & Goop (`134367`) | 2021 | Netflix (US) | 90 | 0 | Guess-Only (#1387) | **Remove** | Gwyneth Paltrow wellness talk/docuseries. |
| The Osbournes (`499`) | 2002 | MTV (US) | 60 | 634,378 | Guess-Only (#1388) | **Remove** | Celebrity family docu-reality, not competition. |
| Brain Games (`54315`) | 2011 | National Geographic (US) | 78 | 23,513 | Guess-Only (#1391) | **Remove** | National Geographic science documentary series. |
| Survivorman (`4437`) | 2005 | OLN (CA) | 56 | 45,145 | Guess-Only (#1432) | **Remove** | Survival documentary series. |
| Extreme Makeover: Home Edition (`721`) | 2003 | ABC (US) | 55 | 171,235 | Guess-Only (#1445) | **Remove** | Home renovation reality, not a competition show. |
| Street Outlaws (`61019`) | 2013 | Discovery (US) | 67 | 46,841 | Guess-Only (#1485) | **Remove** | Discovery automotive docu-reality. |
| Selena + Chef (`106978`) | 2020 | HBO Max (US) | 71 | 40,548 | Guess-Only (#1531) | **Remove** | Celebrity cooking show, not a competition series. |
| Undercover Boss (`33297`) | 2010 | CBS (US) | 53 | 44,425 | Guess-Only (#1639) | **Remove** | Corporate docu-reality, not a competition series. |
| RuPaul's Drag Race: UNTUCKED (`38409`) | 2010 | MTV (US) | 52 | 35,786 | Guess-Only (#1659) | **Remove** | Behind-the-scenes Drag Race aftershow companion. |
| American Restoration (`34015`) | 2010 | History (US) | 50 | 72,146 | Guess-Only (#1688) | **Remove** | History Channel restoration docu-reality. |
| Geordie Shore (`39416`) | 2011 | MTV (GB) | 50 | 225,346 | Guess-Only (#1689) | **Remove** | UK MTV docu-reality (Jersey Shore spinoff). |
| Cooking with Paris (`129024`) | 2021 | Netflix (US) | 57 | 5,971 | Guess-Only (#1695) | **Remove** | 6-episode celebrity cooking reality (6k views). |
| Undercover Billionaire (`91987`) | 2019 | Discovery (US) | 54 | 43,663 | Guess-Only (#1743) | **Remove** | Non-competition Discovery business reality. |
| We're Here (`95791`) | 2020 | HBO (US) | 50 | 34,642 | Guess-Only (#1788) | **Remove** | HBO drag makeover docu-reality. |
| Good Mythical Morning (`65701`) | 2012 | Netflix (US) | 101 | 499,428 | Guess-Only (#2046) | **Remove** | Daily YouTube talk/variety show mislabeled Netflix; wiki points to Rhett & Link. |
| Super Dragon Ball Heroes (`80020`) | 2018 | Fuji TV (JP) | 3,167 | 196,365 | Answer Pool (#470) | **Remove** | 8-minute arcade-game promotional web anime shorts in the daily pool. |
| Happy Tree Friends (`1126`) | 2000 | YouTube (US) | 675 | 283,633 | Answer Pool (#630) | **Remove** | 2-minute YouTube Flash gore web shorts, not a TV series. |
| Halo 4: Forward Unto Dawn (`56295`) | 2012 | YouTube (US) | 830 | 74,184 | Answer Pool (#670) | **Remove** | 15-minute YouTube video-game promo web series in the daily pool. |
| Halo: The Fall of Reach (`77184`) | 2015 | US | 480 | 70,099 | Guess-Only (#991) | **Remove** | Direct-to-video animated Halo movie split into 3 parts. |
| Halo: Nightfall (`61634`) | 2014 | Xbox Live (US) | 100 | 982,524 | Guess-Only (#2053) | **Remove** | Xbox Live video-game tie-in web shorts. |
| Battlestar Galactica: Blood & Chrome (`33240`) | 2012 | YouTube (US/CA) | 221 | 58,172 | Guess-Only (#1517) | **Remove** | Unsold BSG pilot released as YouTube webisodes. |
| Assassin's Creed: Lineage (`40137`) | 2009 | YouTube (CA) | 139 | 51,927 | Guess-Only (#1660) | **Remove** | Three 12-minute YouTube video-game promo short films. |
| Street Fighter: Assassin's Fist (`61873`) | 2014 | YouTube (GB) | 148 | 55,323 | Guess-Only (#1810) | **Remove** | YouTube martial-arts video-game web series. |
| Vixen (`62125`) | 2015 | CW seed (US) | 136 | 64,171 | Guess-Only (#1866) | **Remove** | 5-minute CW Seed animated web shorts. |
| Mortal Kombat: Legacy (`61579`) | 2011 | YouTube (CA/US) | 131 | 76,451 | Guess-Only (#1886) | **Remove** | YouTube video-game promotional web shorts. |
| Video Game High School (`61491`) | 2012 | YouTube (US) | 92 | 72,629 | Guess-Only (#2091) | **Remove** | Niche YouTube web series. |
| Barbie: Life in the Dreamhouse (`61838`) | 2012 | YouTube (US) | 444 | 73,200 | Guess-Only (#2256) | **Remove** | 3-minute YouTube CGI toy promo web shorts. |
| Scooby-Doo! Behind the Scenes (`105696`) | 1998 | Cartoon Network (US) | 37 | 634,430 | Guess-Only (#2455) | **Remove** | 2-minute Cartoon Network interstitial bumpers, not a TV series. |
| Miss Marple: The Body in the Library (`76459`) | 1984 | BBC One (GB) | 53 | 31,163 | Guess-Only (#1601) | **Remove** | Individual Miss Marple TV movie episode, not a standalone series. |
| Miss Marple: Nemesis (`47730`) | 1987 | BBC One (GB) | 50 | 7,298 | Guess-Only (#1655) | **Remove** | Individual Miss Marple TV movie with broken Wikipedia match (Peter Tilbury). |
| Miss Marple: A Pocketful of Rye (`76463`) | 1985 | BBC One (GB) | 46 | 15,437 | Guess-Only (#1717) | **Remove** | Individual Miss Marple TV movie with broken Wikipedia match (Frank Mills). |
| Miss Marple: Sleeping Murder (`76469`) | 1987 | BBC One (GB) | 46 | 30,235 | Guess-Only (#1718) | **Remove** | Individual Miss Marple TV movie with broken Wikipedia match (Jean Heywood). |
| Miss Marple: At Bertram's Hotel (`76468`) | 1987 | BBC One (GB) | 44 | 9,778 | Guess-Only (#1755) | **Remove** | Individual Miss Marple TV movie with broken Wikipedia match (Preston Lockwood). |
| Miss Marple: The Moving Finger (`76461`) | 1985 | BBC One (GB) | 40 | 16,321 | Guess-Only (#1816) | **Remove** | Individual Miss Marple TV movie with broken Wikipedia match (Hilary Mason). |
| Miss Marple: A Murder Is Announced (`76462`) | 1985 | BBC One (GB) | 38 | 36,694 | Guess-Only (#1850) | **Remove** | Individual Miss Marple TV movie episode, not a standalone series. |
| High School DxD (`45950`) | 2012 | AT-X (JP) | 2,099 | 391,525 | Answer Pool (#675) | **Remove** | Explicit ecchi fanservice anime in the daily answer pool. |
| Redo of Healer (`99071`) | 2021 | AT-X (JP) | 1,076 | 503,551 | Guess-Only (#1072) | **Remove** | Explicit ecchi revenge anime inappropriate for a mainstream TV game. |
| Saint Seiya: Soul of Gold (`62428`) | 2015 | Bandai Channel (JP) | 777 | 15,251 | Guess-Only (#1318) | **Remove** | Obscure toy-promo ONA anime (15k views). |
| Saint Seiya: The Lost Canvas (`61389`) | 2009 | JP | 678 | 1,246 | Guess-Only (#1409) | **Remove** | Direct-to-video anime OVA with broken Wikipedia match (Sugarless manga). |
| Marco Polo (1982) (`6479`) | 1982 | Rai 1 (IN/IT) | 31 | 13,870 | Guess-Only (#1974) | **Remove** | Obscure 1982 Italian miniseries (31v, 14k pv) colliding with Marco Polo (2014). |
| New Amsterdam (2008) (`1144`) | 2008 | FOX (?) | 83 | 50,607 | Guess-Only (#2016) | **Remove** | 8-episode cancelled 2008 FOX show colliding with NBC's New Amsterdam (2018). |
| Alice (2009) (`33466`) | 2009 | Showcase (CA) | 144 | 91,167 | Guess-Only (#1621) | **Remove** | 2-part Syfy miniseries colliding with classic 1976 sitcom Alice. |
| The Prisoner (US) (`31319`) | 2009 | AMC (US) | 107 | 44,574 | Guess-Only (#1846) | **Remove** | Forgotten 2009 AMC flop remake colliding with 1967 classic The Prisoner. |
| The Richie Rich/Scooby-Doo Show and Scrappy Too! (`1071`) | 1980 | ABC (US) | 36 | 10,997 | Guess-Only (#2398) | **Remove** | Saturday-morning Scooby-Doo/Richie Rich compilation block (11k views). |
| The Scooby-Doo/Dynomutt Hour (`2150`) | 1976 | ABC (US) | 175 | 15,757 | Guess-Only (#2005) | **Remove** | Saturday-morning Scooby-Doo/Dynomutt compilation block (16k views). |
| Vehicle Force Voltron (`95477`) | 1984 | Syndication (US) | 38 | 241,964 | Guess-Only (#2396) | **Remove** | Obscure secondary Voltron dub colliding with Voltron. |

## C. In the Answer Pool, Ranked Bottom 65 by Pageviews & Cultural Bar

*(Excludes the 10 answer-pool entries already marked for full removal in Table B. Includes 5 notable low-recognition answer-pool outliers above the raw bottom 60: *DARLING in the FRANXX*, *War of the Worlds (2019)*, *Siren*, *Record of Ragnarok*, and benchmark *Sweet Tooth*.)*

| Title | Year | Network / Country | TMDB Votes | 2025 Wiki PV | Current Status | Proposed Action | One-Line Reason |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| Carrie (`288673`) | 2026 | Prime Video (CA/US) | 670 | 40 | Answer Pool (#681) | **Demote (Guess-Only)** | Brand-new 2026 Prime Video adaptation with near-zero 2025 awareness. |
| Dutton Ranch (`299167`) | 2026 | Paramount Network (US) | 683 | 240 | Answer Pool (#667) | **Demote (Guess-Only)** | Brand-new 2026 Yellowstone spinoff; too new for daily answer pool. |
| I Am Not an Animal (`100`) | 2004 | BBC Two (GB) | 788 | 5,241 | Answer Pool (#544) | **Demote (Guess-Only)** | 6-episode 2004 BBC Two animated sitcom (5.2k views); virtually unknown in US. |
| Widow's Bay (`270476`) | 2026 | Apple TV (US) | 658 | 15,015 | Answer Pool (#690) | **Demote (Guess-Only)** | Brand-new 2026 Apple TV+ series (15k views); too new for daily pool. |
| Off Campus (`273240`) | 2026 | Prime Video (US) | 941 | 21,363 | Answer Pool (#502) | **Demote (Guess-Only)** | Brand-new 2026 Prime Video romance (21k views); too new for daily pool. |
| The Storyteller (`5303`) | 1988 | NBC (GB) | 247 | 30,465 | Answer Pool (#614) | **Demote (Guess-Only)** | 9-episode 1988 Jim Henson folklore anthology (30k views); too obscure. |
| Mortal Kombat: Conquest (`237`) | 1998 | TNT (US) | 359 | 66,441 | Answer Pool (#730) | **Demote (Guess-Only)** | 1-season 1998 syndicated Mortal Kombat tie-in (66k views). |
| Project Blue Book (`79649`) | 2019 | History (US) | 1,157 | 67,682 | Answer Pool (#555) | **Demote (Guess-Only)** | 2-season History Channel UFO drama (68k views); niche cable series. |
| The Bible (`43899`) | 2013 | History (US) | 952 | 92,263 | Answer Pool (#588) | **Demote (Guess-Only)** | History Channel religious miniseries (92k views); weak daily puzzle. |
| The Untouchables (`2774`) | 1959 | ABC (US) | 145 | 93,027 | Answer Pool (#722) | Keep (Answer Pool) | Classic 1959 gangster drama; iconic TV title despite modest modern Wikipedia traffic. |
| FlashForward (`19092`) | 2009 | ABC (US) | 584 | 95,330 | Answer Pool (#718) | **Demote (Guess-Only)** | 1-season 2009 ABC sci-fi flop (95k views). |
| Freddy's Nightmares (`4346`) | 1988 | Syndication (US) | 224 | 100,316 | Answer Pool (#678) | **Demote (Guess-Only)** | Syndicated 1988 horror tie-in anthology (100k views). |
| Celebrity Deathmatch (`2423`) | 1998 | MTV2 (US) | 417 | 104,529 | Answer Pool (#635) | Keep (Answer Pool) | Iconic 1990s MTV claymation pop-culture staple. |
| Voyage to the Bottom of the Sea (`321`) | 1964 | ABC (US) | 146 | 105,319 | Answer Pool (#719) | **Demote (Guess-Only)** | 1960s Irwin Allen submarine sci-fi (105k views); niche for modern players. |
| Selena: The Series (`97180`) | 2020 | Netflix (US) | 1,585 | 106,065 | Answer Pool (#420) | **Demote (Guess-Only)** | 2-season Netflix bio-drama (106k views); far less known than the 1997 film. |
| Friday the 13th: The Series (`2263`) | 1987 | Syndication (CA/US) | 239 | 106,455 | Answer Pool (#634) | **Demote (Guess-Only)** | Syndicated 1987 horror series unrelated to the film franchise (106k views). |
| The Time Tunnel (`103`) | 1966 | ABC (US) | 212 | 106,640 | Answer Pool (#514) | **Demote (Guess-Only)** | 1-season 1966 sci-fi series (107k views); niche classic. |
| Mr. Pickles (`61593`) | 2014 | Adult Swim (US) | 884 | 112,996 | Answer Pool (#625) | **Demote (Guess-Only)** | Niche Adult Swim shock-gore cartoon (113k views). |
| Dr. Horrible's Sing-Along Blog (`5739`) | 2008 | Hulu (US) | 583 | 113,345 | Answer Pool (#720) | **Demote (Guess-Only)** | 42-minute 2008 web musical; cult favorite but niche as a daily TV answer. |
| Amazing Stories (`1026`) | 1985 | NBC (US) | 238 | 113,924 | Answer Pool (#638) | **Demote (Guess-Only)** | 1980s Spielberg anthology (114k views); overshadowed by Twilight Zone/Black Mirror. |
| Final Space (`74387`) | 2018 | Adult Swim (US/CA) | 1,020 | 119,508 | Answer Pool (#623) | **Demote (Guess-Only)** | Cancelled TBS/Adult Swim animated space opera (120k views). |
| The Benny Hill Show (`3002`) | 1969 | ITV1 (GB) | 190 | 125,720 | Answer Pool (#563) | Keep (Answer Pool) | Iconic British slapstick comedy widely syndicated in the US. |
| Swamp Thing (`79240`) | 2019 | DC Universe (US) | 1,100 | 128,755 | Answer Pool (#583) | **Demote (Guess-Only)** | Cancelled after 1 episode aired on DC Universe (129k views). |
| Cursed (`83125`) | 2020 | Netflix (GB) | 1,015 | 137,094 | Answer Pool (#627) | **Demote (Guess-Only)** | 1-season Netflix Arthurian fantasy flop (137k views). |
| The 4400 (`1481`) | 2004 | USA Network (US) | 782 | 139,980 | Answer Pool (#548) | **Demote (Guess-Only)** | Mid-2000s USA Network sci-fi (140k views); cult cable only. |
| The Mist (`68315`) | 2017 | Spike (US) | 882 | 140,257 | Answer Pool (#716) | **Demote (Guess-Only)** | 1-season Spike TV Stephen King flop (140k views). |
| Wonder Woman (`4331`) | 1975 | CBS (US) | 509 | 141,696 | Answer Pool (#198) | Keep (Answer Pool) | Lynda Carter's iconic 1970s superhero classic; Wikipedia views understate recognition. |
| The Order (`82104`) | 2019 | Netflix (US) | 961 | 147,308 | Answer Pool (#659) | **Demote (Guess-Only)** | 2-season Netflix YA supernatural series (147k views). |
| The Purge (`80213`) | 2018 | USA Network (US) | 3,437 | 148,515 | Answer Pool (#172) | **Demote (Guess-Only)** | 2-season USA Network movie tie-in inflated to #172 by TMDB votes (149k views). |
| VisionQuest (`213375`) | 2026 | Disney+ (US) | 652 | 152,914 | Answer Pool (#698) | **Demote (Guess-Only)** | Brand-new 2026 Disney+ Marvel series (153k views); too new for daily pool. |
| The Odyssey (`9687`) | 1997 | NBC (GB/US) | 914 | 153,130 | Answer Pool (#292) | **Demote (Guess-Only)** | 1997 2-part NBC TV miniseries (153k views); weak daily answer. |
| Spaced (`745`) | 1999 | Channel 4 (GB) | 540 | 153,414 | Answer Pool (#506) | **Demote (Guess-Only)** | Cult UK Channel 4 sitcom (153k views); beloved by cinephiles but niche in US. |
| Black Books (`903`) | 2000 | Channel 4 (GB) | 672 | 153,749 | Answer Pool (#632) | **Demote (Guess-Only)** | Cult UK Channel 4 sitcom (154k views); niche for mainstream US audience. |
| Insatiable (`80743`) | 2018 | Netflix (US) | 1,725 | 154,823 | Answer Pool (#380) | **Demote (Guess-Only)** | 2-season Netflix teen dark comedy (155k views); largely forgotten. |
| Jericho (`365`) | 2006 | CBS (US) | 599 | 156,339 | Answer Pool (#709) | **Demote (Guess-Only)** | Cult 2-season CBS post-apocalyptic drama (156k views). |
| Hanna (`54155`) | 2019 | Prime Video (US) | 928 | 158,279 | Answer Pool (#686) | **Demote (Guess-Only)** | Prime Video movie-adaptation action series (158k views). |
| Continuum (`43020`) | 2012 | Showcase (CA) | 1,004 | 158,658 | Answer Pool (#556) | **Demote (Guess-Only)** | Canadian Syfy time-travel drama (159k views); niche cable sci-fi. |
| Salem's Lot (`16118`) | 1979 | CBS (US) | 566 | 161,510 | Answer Pool (#175) | **Demote (Guess-Only)** | 1979 2-part TV miniseries (162k views); better known as a movie/book. |
| The Shannara Chronicles (`64122`) | 2016 | MTV (US) | 1,072 | 163,413 | Answer Pool (#596) | **Demote (Guess-Only)** | 2-season MTV fantasy series (163k views); niche YA cable. |
| Storm of the Century (`5028`) | 1999 | ABC (US) | 362 | 168,377 | Answer Pool (#724) | **Demote (Guess-Only)** | 1999 3-part ABC Stephen King miniseries (168k views). |
| Constantine (`60743`) | 2014 | NBC (US) | 1,688 | 168,941 | Answer Pool (#331) | **Demote (Guess-Only)** | 1-season NBC DC flop inflated to #331 by TMDB votes (169k views). |
| The Bionic Woman (`2275`) | 1976 | ABC (US) | 290 | 172,610 | Answer Pool (#377) | Keep (Answer Pool) | Classic 1970s US sci-fi staple (Six Million Dollar Man spinoff). |
| Medium (`36`) | 2005 | NBC (US) | 603 | 179,539 | Answer Pool (#703) | Keep (Answer Pool) | 7-season Emmy-winning NBC drama starring Patricia Arquette. |
| The Acolyte (`114479`) | 2024 | Disney+ (US) | 960 | 180,860 | Answer Pool (#490) | Keep (Answer Pool) | Major live-action Star Wars Disney+ series. |
| Ahsoka (`114461`) | 2023 | Disney+ (US) | 1,389 | 182,631 | Answer Pool (#479) | Keep (Answer Pool) | Flagship live-action Star Wars Disney+ series. |
| Terra Nova (`32754`) | 2011 | FOX (US) | 943 | 183,504 | Answer Pool (#592) | **Demote (Guess-Only)** | 1-season 2011 FOX dinosaur flop (184k views). |
| Jesus of Nazareth (`19649`) | 1977 | NBC (GB/IT) | 579 | 185,820 | Answer Pool (#166) | **Demote (Guess-Only)** | 1977 religious TV miniseries (186k views); atypical daily TV answer. |
| I Am Not Okay with This (`90260`) | 2020 | Netflix (US) | 2,041 | 187,042 | Answer Pool (#318) | **Demote (Guess-Only)** | 1-season Netflix YA series inflated to #318 by TMDB votes (187k views). |
| Sherlock Holmes (`799`) | 1984 | ITV1 (GB) | 280 | 187,234 | Answer Pool (#547) | **Demote (Guess-Only)** | 1984 ITV Jeremy Brett Sherlock Holmes (187k views); niche vs BBC Sherlock. |
| The Stand (`9045`) | 1994 | ABC (US) | 552 | 187,919 | Answer Pool (#497) | Keep (Answer Pool) | Iconic 1994 Stephen King network TV miniseries event. |
| Love, Victor (`97186`) | 2020 | Hulu (US) | 1,683 | 188,731 | Answer Pool (#388) | **Demote (Guess-Only)** | 3-season Hulu YA rom-com (189k views); below mainstream adult awareness. |
| The Shining (`1867`) | 1997 | ABC (US) | 368 | 191,474 | Answer Pool (#715) | **Demote (Guess-Only)** | 1997 ABC miniseries remake (191k views); overshadowed by Kubrick film. |
| DuckTales (`720`) | 1987 | Syndication (US) | 784 | 194,432 | Answer Pool (#183) | Keep (Answer Pool) | Iconic 1987 Disney Afternoon cartoon staple for US adults. |
| Dark Matter (2015) (`62425`) | 2015 | Syfy (CA) | 913 | 195,793 | Answer Pool (#610) | **Demote (Guess-Only)** | Canadian Syfy space show (196k views); easily confused with Apple TV's Dark Matter (2024). |
| V (`14141`) | 1983 | NBC (US) | 1,017 | 196,938 | Answer Pool (#125) | **Demote (Guess-Only)** | 1983 NBC sci-fi miniseries (197k views); niche retro cult. |
| Buck Rogers in the 25th Century (`2443`) | 1979 | NBC (US) | 156 | 197,111 | Answer Pool (#682) | **Demote (Guess-Only)** | 1979 space opera (197k views); dated retro sci-fi. |
| Ash vs Evil Dead (`62264`) | 2015 | STARZ (US) | 1,843 | 198,008 | Answer Pool (#304) | **Demote (Guess-Only)** | Cult Starz horror-comedy spinoff (198k views); niche cable. |
| Eureka (`4620`) | 2006 | Syfy (US) | 766 | 199,339 | Answer Pool (#559) | **Demote (Guess-Only)** | Syfy sci-fi dramedy (199k views); niche cable. |
| Marvel's Agent Carter (`61550`) | 2015 | ABC (US) | 2,103 | 202,763 | Answer Pool (#265) | **Demote (Guess-Only)** | 2-season ABC Marvel spinoff inflated to #265 by TMDB votes (203k views); niche MCU tie-in. |
| Warrior Nun (`87689`) | 2020 | Netflix (CA) | 1,361 | 203,064 | Answer Pool (#484) | **Demote (Guess-Only)** | 2-season Netflix fantasy (203k views); niche streaming fandom. |
| DARLING in the FRANXX (`76121`) | 2018 | TOKYO MX (JP) | 1,968 | 230,847 | Answer Pool (#713) | **Demote (Guess-Only)** | Niche mecha anime (231k views); poor fit for mainstream US daily pool. |
| War of the Worlds (2019) (`86374`) | 2019 | Canal+ (FR) | 954 | 235,800 | Answer Pool (#671) | **Demote (Guess-Only)** | French Canal+ sci-fi adaptation (236k views); obscure in US. |
| Siren (`71886`) | 2018 | Freeform (US) | 3,444 | 248,579 | Answer Pool (#170) | **Demote (Guess-Only)** | Freeform mermaid drama inflated to #170 by TMDB votes (249k views). |
| Record of Ragnarok (`114868`) | 2021 | Netflix (JP) | 1,939 | 490,579 | Answer Pool (#721) | **Demote (Guess-Only)** | Niche Netflix tournament anime (491k pv, #721); poor fit for US daily pool. |
| Sweet Tooth (`103768`) | 2021 | Netflix (US) | 1,698 | 280,827 | Answer Pool (#386) | **Demote (Guess-Only)** | Netflix comic adaptation (281k views); explicit user benchmark for surprising answer. |

## D. Guess-Only, Should Be Answer-Pool (77 shows)

| Title | Year | Network / Country | TMDB Votes | 2025 Wiki PV | Current Status | Proposed Action | One-Line Reason |
| :--- | :---: | :--- | :---: | :---: | :--- | :--- | :--- |
| Hacks (`124101`) | 2021 | HBO Max (US) | 425 | 2,189,031 | Guess-Only (#1174) | **Promote (Answer Pool)** | Multi-Emmy-winning HBO/Max flagship comedy (2.19M pv); stuck at #1174. |
| Shrinking (`136311`) | 2023 | Apple TV (US) | 792 | 1,814,942 | Guess-Only (#779) | **Promote (Answer Pool)** | Harrison Ford and Jason Segel Apple TV+ hit (1.81M pv); pushed out of pool in v2. |
| Scrubs (`4556`) | 2001 | ABC (US) | 350 | 931,676 | Guess-Only (#1019) | **Promote (Answer Pool)** | Iconic 9-season NBC/ABC sitcom (932k pv); stuck at #1019 due to low TMDB votes. |
| The Studio (`247767`) | 2025 | Apple TV (US) | 471 | 2,646,663 | Guess-Only (#881) | **Promote (Answer Pool)** | Seth Rogen Apple TV+ Hollywood satire hit (2.65M pv); pushed out in v2. |
| The Diplomat (`203857`) | 2023 | Netflix (US) | 563 | 2,664,747 | Guess-Only (#980) | **Promote (Answer Pool)** | Keri Russell Netflix political thriller hit (2.66M pv); pushed out in v2. |
| Poker Face (`120998`) | 2023 | Peacock (US) | 586 | 2,097,111 | Guess-Only (#960) | **Promote (Answer Pool)** | Natasha Lyonne and Rian Johnson Peacock hit (2.10M pv); pushed out in v2. |
| Ghosts (`126027`) | 2021 | CBS (US) | 531 | 2,067,171 | Guess-Only (#1011) | **Promote (Answer Pool)** | Top-rated CBS broadcast comedy hit (2.07M pv); pushed out in v2. |
| Paradise (`245927`) | 2025 | Hulu (US) | 606 | 6,006,788 | Guess-Only (#736) | **Promote (Answer Pool)** | Breakout Sterling K. Brown Hulu thriller (6.01M pv); #736, just missed cutoff. |
| Veep (`2947`) | 2012 | HBO (US) | 566 | 554,403 | Guess-Only (#890) | **Promote (Answer Pool)** | 7-season HBO comedy masterpiece with 17 Emmys (554k pv); pushed out in v2. |
| Chappelle's Show (`713`) | 2003 | Comedy Central (US) | 462 | 180,136 | Guess-Only (#852) | **Promote (Answer Pool)** | One of the most iconic sketch comedies in TV history; pushed out in v2. |
| Key & Peele (`43082`) | 2012 | Comedy Central (US) | 271 | 469,938 | Guess-Only (#1395) | **Promote (Answer Pool)** | Iconic Comedy Central sketch comedy staple (470k pv). |
| Scandal (`39269`) | 2012 | ABC (US) | 637 | 900,295 | Guess-Only (#816) | **Promote (Answer Pool)** | Shonda Rhimes ABC Thursday-night juggernaut (900k pv); pushed out in v2. |
| Girls (`42282`) | 2012 | HBO (US) | 478 | 880,535 | Guess-Only (#993) | **Promote (Answer Pool)** | Defining 2010s HBO comedy-drama (881k pv); pushed out in v2. |
| Unbreakable Kimmy Schmidt (`61671`) | 2015 | Netflix (US) | 674 | 350,924 | Guess-Only (#790) | **Promote (Answer Pool)** | Flagship Netflix comedy from Tina Fey (351k pv); pushed out in v2. |
| Friday Night Lights (`4278`) | 2006 | NBC (US) | 349 | 593,473 | Guess-Only (#1021) | **Promote (Answer Pool)** | Beloved NBC football drama classic (593k pv). |
| Parenthood (`21762`) | 2010 | NBC (US) | 200 | 1,012,499 | Guess-Only (#1580) | **Promote (Answer Pool)** | 6-season NBC family drama staple (1.01M pv). |
| Mom (`49011`) | 2013 | CBS (US) | 666 | 1,045,725 | Guess-Only (#798) | **Promote (Answer Pool)** | 8-season Chuck Lorre CBS sitcom hit (1.05M pv). |
| Snowfall (`71694`) | 2017 | FX (US) | 849 | 1,015,976 | Guess-Only (#734) | **Promote (Answer Pool)** | 6-season John Singleton FX crime drama hit (1.02M pv); #734, just missed cutoff. |
| The Lincoln Lawyer (`116799`) | 2022 | Netflix (US) | 606 | 1,468,741 | Guess-Only (#934) | **Promote (Answer Pool)** | Major Netflix legal drama hit (1.47M pv). |
| Mayor of Kingstown (`97951`) | 2021 | Paramount+ (US) | 726 | 1,601,684 | Guess-Only (#823) | **Promote (Answer Pool)** | Jeremy Renner Paramount+ Taylor Sheridan hit (1.60M pv). |
| Interview with the Vampire (`128098`) | 2022 | AMC (US) | 466 | 1,224,779 | Guess-Only (#1097) | **Promote (Answer Pool)** | Acclaimed AMC Anne Rice prestige horror drama (1.22M pv). |
| Smiling Friends (`126506`) | 2020 | Adult Swim (US) | 503 | 1,191,557 | Guess-Only (#1044) | **Promote (Answer Pool)** | Breakout Adult Swim animated comedy phenomenon (1.19M pv). |
| And Just Like That… (`116450`) | 2021 | HBO Max (US) | 562 | 1,808,830 | Guess-Only (#982) | **Promote (Answer Pool)** | High-profile HBO Max Sex and the City revival (1.81M pv). |
| Virgin River (`88324`) | 2019 | Netflix (US) | 626 | 971,895 | Guess-Only (#917) | **Promote (Answer Pool)** | Long-running Netflix comfort-drama juggernaut (972k pv). |
| Derry Girls (`76148`) | 2018 | Channel 4 (GB) | 471 | 910,228 | Guess-Only (#1083) | **Promote (Answer Pool)** | Beloved Channel 4/Netflix Northern Ireland sitcom (910k pv). |
| Nurse Jackie (`18053`) | 2009 | Showtime (US) | 272 | 781,448 | Guess-Only (#1215) | **Promote (Answer Pool)** | 7-season Edie Falco Emmy-winning Showtime dramedy (781k pv). |
| Big Love (`4392`) | 2006 | HBO (US) | 157 | 695,433 | Guess-Only (#1558) | **Promote (Answer Pool)** | 5-season HBO flagship drama starring Bill Paxton (695k pv). |
| The Boondocks (`2604`) | 2005 | Adult Swim (US) | 541 | 659,500 | Guess-Only (#768) | **Promote (Answer Pool)** | Iconic Adult Swim animated satire (660k pv). |
| Eastbound & Down (`8624`) | 2009 | HBO (US) | 384 | 607,807 | Guess-Only (#970) | **Promote (Answer Pool)** | Cult HBO Danny McBride baseball comedy (608k pv). |
| Reno 911! (`2187`) | 2003 | Comedy Central (US) | 211 | 314,950 | Guess-Only (#1385) | **Promote (Answer Pool)** | Iconic Comedy Central mockumentary cop sitcom (315k pv). |
| Broad City (`60839`) | 2014 | Comedy Central (US) | 264 | 285,189 | Guess-Only (#1411) | **Promote (Answer Pool)** | Defining 2010s Comedy Central NYC sitcom (285k pv). |
| Fresh Off the Boat (`61692`) | 2015 | ABC (US) | 313 | 572,617 | Guess-Only (#1299) | **Promote (Answer Pool)** | 6-season ABC family sitcom (573k pv). |
| The Goldbergs (`49009`) | 2013 | ABC (US) | 387 | 536,969 | Guess-Only (#1143) | **Promote (Answer Pool)** | 10-season ABC 1980s family sitcom (537k pv). |
| George Lopez (`3308`) | 2002 | ABC (US) | 116 | 414,534 | Guess-Only (#1791) | **Promote (Answer Pool)** | 6-season ABC family sitcom staple in syndication (415k pv). |
| Reba (`654`) | 2001 | The WB (US) | 126 | 332,820 | Guess-Only (#1740) | **Promote (Answer Pool)** | 6-season Reba McEntire sitcom staple in syndication (333k pv). |
| Ugly Betty (`4626`) | 2006 | ABC (US) | 305 | 424,342 | Guess-Only (#1117) | **Promote (Answer Pool)** | Emmy-winning ABC comedy-drama hit (424k pv). |
| The Jeffersons (`1964`) | 1975 | CBS (US) | 136 | 350,868 | Guess-Only (#764) | **Promote (Answer Pool)** | Iconic 11-season CBS sitcom classic (351k pv); pushed out in v2. |
| Sanford and Son (`2586`) | 1972 | NBC (US) | 105 | 330,141 | Guess-Only (#913) | **Promote (Answer Pool)** | Iconic 1970s NBC sitcom classic (330k pv); pushed out in v2. |
| The Mary Tyler Moore Show (`2962`) | 1970 | CBS (US) | 93 | 335,156 | Guess-Only (#986) | **Promote (Answer Pool)** | Landmark 1970s CBS sitcom classic (335k pv); pushed out in v2. |
| The Beverly Hillbillies (`1930`) | 1962 | CBS (US) | 141 | 502,602 | Guess-Only (#739) | **Promote (Answer Pool)** | Classic 1960s CBS sitcom (503k pv); #739, just missed cutoff. |
| Gunsmoke (`3713`) | 1955 | CBS (US) | 121 | 497,126 | Guess-Only (#824) | **Promote (Answer Pool)** | 20-season CBS Western legend (497k pv). |
| Leave It to Beaver (`5133`) | 1957 | ABC (US) | 93 | 482,733 | Guess-Only (#987) | **Promote (Answer Pool)** | Archetypal 1950s American family sitcom (483k pv). |
| The Dick Van Dyke Show (`2132`) | 1961 | CBS (US) | 116 | 402,710 | Guess-Only (#850) | **Promote (Answer Pool)** | Landmark 1960s CBS sitcom classic (403k pv). |
| Laverne & Shirley (`3033`) | 1976 | ABC (US) | 78 | 420,511 | Guess-Only (#1095) | **Promote (Answer Pool)** | Iconic 8-season ABC Happy Days spinoff sitcom (421k pv). |
| A Different World (`115`) | 1987 | NBC (US) | 82 | 415,515 | Guess-Only (#1334) | **Promote (Answer Pool)** | Landmark 6-season NBC Cosby Show spinoff sitcom (416k pv). |
| Matlock (`2093`) | 1986 | NBC (US) | 144 | 505,534 | Guess-Only (#937) | **Promote (Answer Pool)** | Iconic 9-season Andy Griffith legal drama (506k pv). |
| NYPD Blue (`194`) | 1993 | ABC (US) | 191 | 373,413 | Guess-Only (#1115) | **Promote (Answer Pool)** | 12-season Emmy-winning ABC police drama landmark (373k pv). |
| Northern Exposure (`4396`) | 1990 | CBS (US) | 217 | 546,373 | Guess-Only (#1024) | **Promote (Answer Pool)** | Emmy-winning 1990s CBS Alaskan dramedy classic (546k pv). |
| Night Court (`162`) | 1984 | NBC (US) | 152 | 350,765 | Guess-Only (#902) | **Promote (Answer Pool)** | Iconic 9-season NBC courtroom sitcom (351k pv). |
| 7th Heaven (`4550`) | 1996 | The WB (US) | 258 | 517,808 | Guess-Only (#921) | **Promote (Answer Pool)** | 11-season WB family drama staple (518k pv). |
| Dancing with the Stars (`1508`) | 2005 | ABC (US) | 145 | 1,825,810 | Guess-Only (#801) | **Promote (Answer Pool)** | 30+ season ABC ballroom competition staple (1.83M pv); pushed out in v2. |
| The Traitors (`215943`) | 2023 | NBC (US) | 77 | 1,698,770 | Guess-Only (#1486) | **Promote (Answer Pool)** | Emmy-winning Peacock/NBC reality competition phenomenon (1.70M pv). |
| The Great British Bake Off (`34549`) | 2010 | BBC One (GB) | 109 | 1,322,290 | Guess-Only (#1161) | **Promote (Answer Pool)** | Beloved global baking competition staple on Netflix/BBC (1.32M pv). |
| The Masked Singer (`84910`) | 2019 | FOX (US) | 127 | 884,496 | Guess-Only (#1146) | **Promote (Answer Pool)** | Major FOX broadcast singing competition hit (884k pv). |
| The Challenge (`62`) | 1998 | MTV (US) | 82 | 829,425 | Guess-Only (#855) | **Promote (Answer Pool)** | 40-season MTV reality competition institution (829k pv); pushed out in v2. |
| Project Runway (`1685`) | 2004 | Lifetime (US) | 116 | 570,057 | Guess-Only (#931) | **Promote (Answer Pool)** | Iconic fashion design competition (570k pv); pushed out in v2. |
| Top Chef (`41822`) | 2006 | Bravo (US) | 74 | 397,904 | Guess-Only (#1252) | **Promote (Answer Pool)** | Emmy-winning Bravo culinary competition flagship (398k pv). |
| Bluey (`82728`) | 2018 | ABC Kids (AU) | 772 | 1,334,243 | Guess-Only (#791) | **Promote (Answer Pool)** | Global animated family phenomenon (1.33M pv); pushed out in v2. |
| Peppa Pig (`12225`) | 2004 | 5 (GB) | 775 | 902,775 | Guess-Only (#1927) | **Promote (Answer Pool)** | Ubiquitous preschool phenomenon every adult knows (903k pv). |
| Teletubbies (`1682`) | 1997 | PBS Kids (GB) | 176 | 833,655 | Guess-Only (#2281) | **Promote (Answer Pool)** | Iconic late-1990s pop-culture kids staple (834k pv). |
| Power Rangers (`2328`) | 1993 | ABC (US) | 880 | 729,278 | Guess-Only (#1518) | **Promote (Answer Pool)** | Iconic 1990s superhero kids phenomenon (729k pv). |
| PAW Patrol (`57532`) | 2013 | Nickelodeon (US) | 833 | 699,825 | Guess-Only (#2055) | **Promote (Answer Pool)** | Dominant modern kids franchise every parent/adult knows (700k pv). |
| Arthur (`2153`) | 1996 | PBS (US/CA) | 196 | 494,333 | Guess-Only (#2266) | **Promote (Answer Pool)** | 25-season PBS Kids staple iconic for 90s/2000s adults (494k pv). |
| The Fairly OddParents (`4630`) | 2001 | Nickelodeon (CA/US) | 1,172 | 450,177 | Guess-Only (#1649) | **Promote (Answer Pool)** | Flagship Nickelodeon cartoon (1,172 votes, 450k pv); crushed to #1649 by 0.12x kids penalty. |
| Barney & Friends (`4887`) | 1992 | PBS Kids (US) | 119 | 434,676 | Guess-Only (#2318) | **Promote (Answer Pool)** | Iconic 1990s PBS purple dinosaur staple (435k pv). |
| The Ren & Stimpy Show (`504`) | 1991 | Nickelodeon (CA/US) | 550 | 430,391 | Guess-Only (#1859) | **Promote (Answer Pool)** | Groundbreaking 1990s Nickelodeon animation landmark (430k pv). |
| Degrassi (`1948`) | 2001 | Much  (CA) | 115 | 426,241 | Guess-Only (#1797) | **Promote (Answer Pool)** | Iconic 14-season teen drama staple (Degrassi: The Next Generation, 426k pv). |
| Wizards of Waverly Place (`3498`) | 2007 | Disney Channel (US) | 1,235 | 390,680 | Guess-Only (#1602) | **Promote (Answer Pool)** | Selena Gomez Disney Channel flagship (1,235 votes, 391k pv); crushed to #1602. |
| The Suite Life of Zack & Cody (`4605`) | 2005 | Disney Channel (US) | 723 | 379,250 | Guess-Only (#1975) | **Promote (Answer Pool)** | Iconic Disney Channel twin sitcom (723 votes, 379k pv); crushed to #1975. |
| Blue's Clues (`10821`) | 1996 | Nickelodeon (US) | 275 | 372,458 | Guess-Only (#2201) | **Promote (Answer Pool)** | Iconic 1990s Nickelodeon preschool staple (372k pv). |
| Lizzie McGuire (`4575`) | 2001 | Disney Channel (US) | 367 | 329,954 | Guess-Only (#2247) | **Promote (Answer Pool)** | Hilary Duff Disney Channel cultural touchstone (330k pv); crushed to #2247. |
| Kim Possible (`2345`) | 2002 | Disney Channel (US) | 597 | 311,894 | Guess-Only (#2084) | **Promote (Answer Pool)** | Iconic Disney Channel animated spy series (597 votes, 312k pv); crushed to #2084. |
| The Magic School Bus (`7248`) | 1994 | PBS Kids (CA/US) | 146 | 284,816 | Guess-Only (#2300) | **Promote (Answer Pool)** | Iconic 1990s PBS Kids science cartoon (285k pv). |
| Recess (`1546`) | 1997 | ABC (US) | 552 | 262,417 | Guess-Only (#1853) | **Promote (Answer Pool)** | Beloved Disney One Saturday Morning staple (552 votes, 262k pv); crushed to #1853. |
| That's So Raven (`4602`) | 2003 | Disney Channel (US) | 303 | 260,772 | Guess-Only (#1121) | **Promote (Answer Pool)** | Iconic Disney Channel sitcom starring Raven-Symone (261k pv). |
| Dora the Explorer (`79`) | 2000 | Nickelodeon (US) | 357 | 244,153 | Guess-Only (#2248) | **Promote (Answer Pool)** | Ubiquitous Nickelodeon bilingual preschool icon (244k pv). |
| Doug (`384`) | 1991 | ABC (US) | 265 | 233,372 | Guess-Only (#2216) | **Promote (Answer Pool)** | Foundational 1990s Nicktoon staple (233k pv); crushed to #2216. |
