"""
buildTropedData.py
Builds jsons/troped_data.json for Troped from TMDB metadata + Wikipedia categories/summaries.

Usage:
  python3 scripts/troped/buildTropedData.py --from-cache /path/to/troped_full_tmdb.json /path/to/troped_wiki_summaries.json
"""

import argparse
import base64
import json
import math
import os
import re
from collections import Counter, defaultdict
import numpy as np
from sklearn.decomposition import PCA
from sentence_transformers import SentenceTransformer

os.environ["HF_HUB_OFFLINE"] = "1"
os.environ["TRANSFORMERS_OFFLINE"] = "1"

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_JSON = os.path.join(REPO_ROOT, "jsons", "troped_data.json")

DAILY_LIMIT = 730
EMB_DIM = 64

# Weak remakes/reboots or redundant entries where the canonical version is already included
DROP_IDS = {
    21034,   # Jersey Shore
    82452,   # Avatar: The Last Airbender (2024 live-action)
    84469,   # Cowboy Bebop (2021 live-action)
    71365,   # Battlestar Galactica (2003 miniseries duplicate)
    239770,  # Doctor Who (2024 Disney+ split duplicate)
    79611,   # Charmed (2018 reboot)
    15830,   # Get Smart (1995)
    15655,   # Knight Rider (2008)
    9894,    # Mission: Impossible (1988)
    1918,    # The Twilight Zone (1985)
    83135,   # The Twilight Zone (2019)
    75893,   # V (1984)
    119243,  # iCarly (2021)
    78903,   # Utopia (2020 US remake)
    1992,    # Star Trek (1973 animated)
    11129,   # S.W.A.T. (1975)
    236,     # The Flash (1990)
    38165,   # ThunderCats (2011)
    41691,   # Merlin (1998)
    19531,   # Salem's Lot (2004)
    107124,  # Animaniacs (2020)
    98178,   # Amazing Stories (2020)
    58928,   # Dracula (2013)
    13862,   # Shōgun (1980)
    21720,   # House of Cards (1990)
    67133,   # MacGyver (2016)
    2388,    # Queer as Folk (1999 UK)
    121,     # Doctor Who (1963) - 2005 revival is canonical Doctor Who
    501,     # Battlestar Galactica (1978)
    3051,    # Lost in Space (1965)
    21567,   # The Outer Limits (1963)
    86382,   # The Stand (2020)
    2397,    # Beauty and the Beast (1987)
    32022,   # Being Human (2011)
    4681,    # Zorro (1957)
    226174,  # Matlock (2024)
    4177,    # Perry Mason (1957)
    21494,   # V (2009)
    51817,   # TMNT (2012)
    # v2 audit: telenovelas / influencer reality the audience won't know
    16286,   # Yo soy Betty, la fea (Ugly Betty is canonical)
    44953,   # El Señor de los Cielos
    5522,    # Doña Bárbara
    130392,  # The D'Amelio Show
    # v2 audit: obscure hub shows that crowd dozens of top 10s
    587,     # Barnaby Jones
    996,     # Spenser: For Hire
    4590,    # The PJs
    4541,    # Total Recall 2070
}

DROP_TITLES_EXACT = {
    "Mums Make Porn", "The Walking Dead: Origins",
    "Jersey Shore", "Long Way Round", "Viva La Bam", "Hotel Hell",
    "Too Hot to Handle", "Kitchen Nightmares",
    "Rebelde", "Dark Desire", "Sin senos sí hay paraíso", "Pasión de Gavilanes",
    "Rosario Tijeras (Mexico)", "El Chavo del Ocho", "The Game of Keys",
    "Locked Up: The Oasis", "La Reina del Sur", "Love Is in the Air",
    "Control Z", "Pablo Escobar: The Drug Lord", "True Beauty",
    "Love Alarm", "Boys Over Flowers", "Guardian: The Lonely and Great God",
    "Locked Up", "MasterChef Australia", "RuPaul's Drag Race All Stars",
    "Yu-Gi-Oh! Capsule Monsters",
}

# Kids/tween shows better kept guessable-only (below DAILY_LIMIT) unless iconic all-ages crossover
ALL_AGES_ICONS = {
    "Avatar: The Last Airbender", "The Legend of Korra", "SpongeBob SquarePants",
    "Gravity Falls", "Adventure Time", "Regular Show", "Over the Garden Wall",
    "Batman: The Animated Series", "Bluey", "Scooby-Doo, Where Are You!",
    "Scooby-Doo! Mystery Incorporated", "Phineas and Ferb", "Rugrats",
    "Hey Arnold!", "The Powerpuff Girls", "Teen Titans", "Steven Universe",
    "The Amazing World of Gumball", "Courage the Cowardly Dog", "Samurai Jack",
    "X-Men", "X-Men '97", "Justice League", "Justice League Unlimited",
    "Animaniacs", "Pinky and the Brain", "The Flintstones", "DuckTales",
    "Dexter's Laboratory", "Pokémon", "Drake & Josh", "iCarly",
}

# Canonical Trope Taxonomy: (name, group, tier_weight, tmdb_kws, wiki_cat_pats, text_regex_pats)
TROPES = [
    # --- FORMAT & STRUCTURE ---
    ("Sitcom", "Structure", 0.85,
     ["sitcom", "tv comedies", "teen comedy", "family sitcom"],
     ["sitcom", "multi-camera sitcom", "single-camera sitcom", "animated sitcom"],
     [r"\bsitcom\b", r"\bsituation comedy\b"]),
    ("Multi-Camera Sitcom", "Structure", 0.90,
     ["laugh track", "live studio audience"],
     ["multi-camera sitcom"],
     [r"\bmulti-camera\b", r"\blaugh track\b", r"\blive studio audience\b"]),
    ("Single-Camera Sitcom", "Structure", 0.90,
     [],
     ["single-camera sitcom"],
     [r"\bsingle-camera\b"]),
    ("Workplace Comedy", "Structure", 1.15,
     ["workplace comedy", "office comedy"],
     ["workplace comedy"],
     [r"\bworkplace comedy\b", r"\boffice comedy\b", r"\bworkplace sitcom\b"]),
    ("Mockumentary", "Structure", 1.25,
     ["mockumentary", "pseudo-documentary", "talking head"],
     ["mockumentary"],
     [r"\bmockumentary\b", r"\bdocumentary crew\b", r"\bdocumentary-style\b"]),
    ("Anthology", "Structure", 1.20,
     ["anthology", "horror anthology", "sci-fi anthology"],
     ["anthology television"],
     [r"\banthology series\b", r"\bstand-alone episodes\b", r"\bself-contained episodes\b", r"\bseasonal anthology\b"]),
    ("Miniseries", "Structure", 0.60,
     ["miniseries", "limited series"],
     ["miniseries"],
     [r"\bminiseries\b", r"\blimited series\b"]),
    ("Police Procedural", "Structure", 1.10,
     ["police procedural", "procedural", "forensic", "forensic science", "csi", "crime scene"],
     ["police procedural"],
     [r"\bpolice procedural\b", r"\bcrime procedural\b", r"\bcase of the week\b", r"\bforensic\b"]),
    ("Serialized Drama", "Structure", 0.65,
     ["serial drama", "cliffhanger"],
     ["serial drama television"],
     [r"\bserialized\b"]),
    ("Nonlinear Narrative", "Structure", 1.05,
     ["flashback", "nonlinear", "nonlinear timeline", "multiple timelines", "flash forward"],
     ["nonlinear narrative"],
     [r"\bflashbacks?\b", r"\bnonlinear\b", r"\bmultiple timelines\b"]),
    ("Meta & Fourth-Wall", "Structure", 1.15,
     ["breaking the fourth wall", "fourth wall", "meta", "self-referential", "metafiction"],
     ["metafictional television", "self-reflexive television"],
     [r"\bfourth wall\b", r"\bmetafiction", r"\bself-referential\b"]),
    ("Sketch & Variety", "Structure", 1.25,
     ["sketch comedy", "variety show", "improv", "hidden camera", "prank"],
     ["sketch comedy", "variety television"],
     [r"\bsketch comedy\b", r"\bvariety show\b"]),
    ("Satire & Parody", "Structure", 1.05,
     ["satire", "satirical", "social satire", "political satire", "parody", "spoof", "farce"],
     ["satirical television", "parody television"],
     [r"\bsatir(?:e|ical|izes)\b", r"\bparod(?:y|ies)\b"]),
    ("Reality Competition", "Structure", 1.30,
     ["reality competition", "survival competition", "cooking competition", "singing competition", "dance competition", "baking competition", "talent show"],
     ["reality competition", "cooking competition", "singing competition"],
     [r"\breality competition\b", r"\bcontestants compete\b", r"\beliminated each week\b", r"\bvoted off\b"]),
    ("Game & Quiz Show", "Structure", 1.30,
     ["game show", "quiz show", "trivia"],
     ["game show", "quiz show"],
     [r"\bgame show\b", r"\bquiz show\b"]),
    ("Adult Animation", "Structure", 1.10,
     ["adult animation", "adult humor"],
     ["adult animated"],
     [r"\badult animated\b", r"\badult animation\b"]),
    ("Animated Sitcom", "Structure", 1.15,
     ["animated sitcom"],
     ["animated sitcom"],
     [r"\banimated sitcom\b"]),
    ("Anime", "Structure", 1.10,
     ["anime", "shounen", "seinen", "shojo", "isekai", "based on manga"],
     ["anime series", "anime and manga", "crunchyroll anime"],
     [r"\banime\b"]),

    # --- SUBGENRES & TONE ---
    ("Dark Comedy", "Tone", 1.05,
     ["dark comedy", "black comedy", "gallows humor", "macabre"],
     ["black comedy television"],
     [r"\bdark comedy\b", r"\bblack comedy\b", r"\bdarkly comic\b"]),
    ("Comedy-Drama", "Tone", 0.75,
     ["dramedy", "comedy drama", "tragicomedy"],
     ["comedy-drama television"],
     [r"\bcomedy-drama\b", r"\bdramedy\b"]),
    ("Surreal & Absurdist", "Tone", 1.10,
     ["surreal", "surrealism", "absurd", "absurdist", "bizarre", "offbeat", "weird"],
     ["surreal comedy"],
     [r"\bsurreal(?:ist|ism)?\b", r"\babsurdist\b"]),
    ("Slapstick Comedy", "Tone", 1.00,
     ["slapstick", "slapstick comedy", "crude humor", "gross-out"],
     ["slapstick comedy"],
     [r"\bslapstick\b"]),
    ("Romantic Comedy", "Tone", 1.05,
     ["romantic comedy", "rom-com", "romcom"],
     ["romantic comedy television"],
     [r"\bromantic comedy\b"]),
    ("Crime Drama", "Tone", 0.85,
     ["crime", "crime drama", "criminal"],
     ["crime drama television", "crime television"],
     [r"\bcrime drama\b"]),
    ("Thriller & Suspense", "Tone", 0.90,
     ["thriller", "suspense", "hostage", "ticking clock", "cat and mouse"],
     ["thriller television"],
     [r"\bthriller\b", r"\bhostage\b"]),
    ("Crime Thriller", "Tone", 0.95,
     ["crime thriller", "manhunt", "cat and mouse"],
     ["crime thriller television"],
     [r"\bcrime thriller\b"]),
    ("Psychological Thriller", "Tone", 1.10,
     ["psychological thriller", "psychological", "psychological horror", "psychological drama", "mind games", "paranoia", "mindfuck", "unreliable narrator"],
     ["psychological thriller", "psychological television"],
     [r"\bpsychological thriller\b", r"\bparanoia\b", r"\bunreliable narrator\b"]),
    ("Neo-Noir & Gritty", "Tone", 1.00,
     ["neo-noir", "noir", "film noir", "gritty", "hardboiled"],
     ["neo-noir television"],
     [r"\bneo-noir\b", r"\bnoir\b", r"\bhardboiled\b"]),
    ("Horror", "Tone", 1.00,
     ["horror", "supernatural horror", "psychological horror", "teen horror", "slasher", "gore", "body horror", "folk horror", "terrifying"],
     ["horror television", "horror drama"],
     [r"\bhorror\b"]),
    ("Comedy Horror", "Tone", 1.15,
     ["comedy horror", "horror comedy"],
     ["comedy horror television"],
     [r"\bcomedy horror\b", r"\bhorror comedy\b"]),
    ("Gothic Horror", "Tone", 1.15,
     ["gothic", "gothic horror", "victorian horror"],
     ["gothic horror"],
     [r"\bgothic horror\b", r"\bgothic\b"]),
    ("Science Fiction", "Tone", 0.95,
     ["science fiction", "sci-fi", "social sci-fi", "cyber thriller", "hard sci-fi", "speculative fiction", "future", "distant future"],
     ["science fiction television", "science fiction drama"],
     [r"\bscience fiction\b", r"\bsci-fi\b"]),
    ("Sci-Fi Comedy", "Tone", 1.10,
     ["sci-fi comedy"],
     ["science fiction comedy"],
     [r"\bscience fiction comedy\b", r"\bcomic science fiction\b"]),
    ("High Fantasy", "Tone", 1.15,
     ["fantasy world", "high fantasy", "sword and sorcery", "epic fantasy", "medieval fantasy", "dragon", "kingdom"],
     ["high fantasy television", "epic television"],
     [r"\bhigh fantasy\b", r"\bepic fantasy\b", r"\bfantasy realm\b", r"\bkingdoms?\b"]),
    ("Dark Fantasy", "Tone", 1.05,
     ["dark fantasy"],
     ["dark fantasy television"],
     [r"\bdark fantasy\b"]),
    ("Urban Fantasy", "Tone", 1.10,
     ["urban fantasy"],
     ["urban fantasy television", "occult detective fiction"],
     [r"\burban fantasy\b"]),
    ("Fantasy Comedy", "Tone", 1.05,
     ["fantasy comedy"],
     ["fantasy comedy television"],
     [r"\bfantasy comedy\b"]),
    ("Supernatural", "Tone", 0.95,
     ["supernatural", "paranormal", "paranormal phenomena", "occult", "supernatural power", "psychic", "curse"],
     ["supernatural television"],
     [r"\bsupernatural\b", r"\bparanormal\b", r"\boccult\b"]),
    ("Mystery", "Tone", 0.85,
     ["mystery", "whodunit", "enigma", "secrets", "riddle"],
     ["mystery television"],
     [r"\bmystery\b"]),
    ("Murder Mystery", "Tone", 1.10,
     ["murder mystery", "murder investigation", "murder", "homicide", "whodunit", "cold case"],
     ["about murder"],
     [r"\bmurder mystery\b", r"\bwhodunit\b", r"\binvestigates? (?:a |the )?murder\b"]),
    ("Western & Frontier", "Tone", 1.15,
     ["wild west", "western", "cowboy", "frontier", "gunslinger", "outlaw", "ranch"],
     ["western (genre) television"],
     [r"\bwestern television\b", r"\bwild west\b", r"\bfrontier\b", r"\branching\b"]),
    ("Neo-Western", "Tone", 1.20,
     ["neo-western", "modern western"],
     ["contemporary western television"],
     [r"\bneo-western\b", r"\bcontemporary western\b"]),
    ("Historical & Period Piece", "Tone", 1.05,
     ["period drama", "historical drama", "historical", "period piece", "costume drama", "historical fiction", "monarchy", "royalty"],
     ["historical television", "historical drama television", "costume drama"],
     [r"\bperiod drama\b", r"\bhistorical drama\b", r"\bperiod piece\b", r"\bcostume drama\b"]),
    ("War & Military", "Tone", 1.10,
     ["military", "world war ii", "world war i", "war", "soldier", "army", "navy", "combat", "special forces", "veteran"],
     ["military television", "world war ii television", "war television"],
     [r"\bworld war ii\b", r"\bmilitary\b", r"\bsoldiers?\b"]),
    ("Musical", "Tone", 1.20,
     ["musical", "singing", "band", "rock band", "pop star", "music industry"],
     ["musical comedy", "music television", "musical television"],
     [r"\bmusical comedy\b", r"\bmusical drama\b", r"\bmusical television\b"]),
    ("Feel-Good & Heartfelt", "Tone", 0.95,
     ["heartfelt", "heartwarming", "optimist", "feel-good", "wholesome", "nice guy"],
     [],
     [r"\bheartwarming\b", r"\bfeel-good\b"]),
    ("Action Comedy", "Tone", 1.00,
     ["action comedy", "buddy cop"],
     ["action comedy television", "police comedy television"],
     [r"\baction comedy\b", r"\bpolice comedy\b", r"\bbuddy cop\b"]),
    ("Crime Comedy", "Tone", 1.10,
     ["crime comedy"],
     ["crime comedy television"],
     [r"\bcrime comedy\b"]),
    ("Political Satire", "Tone", 1.15,
     ["political satire", "political comedy"],
     ["political comedy television"],
     [r"\bpolitical satire\b", r"\bpolitical comedy\b"]),

    # --- SETTINGS & WORLDS ---
    ("Workplace & Office", "Setting", 1.00,
     ["workplace", "office", "boss", "employer employee relationship", "office politics", "office romance", "coworker", "small business"],
     ["workplace drama", "workplace comedy", "workplace television", "office work in popular culture"],
     [r"\bworkplace\b", r"\boffice\b"]),
    ("Workplace Drama", "Setting", 1.15,
     ["workplace politics", "workplace harassment"],
     ["workplace drama", "workplace television"],
     [r"\bworkplace drama\b"]),
    ("Corporate & Business", "Setting", 1.20,
     ["corporate", "corporation", "advertising agency", "advertising", "marketing", "executive", "businessman", "media tycoon", "media empire", "hedge fund", "wall street", "tech industry", "startup", "finance", "conglomerate", "family business"],
     ["about advertising", "about businesspeople", "about corporations", "about finance"],
     [r"\badvertising agency\b", r"\bmedia empire\b", r"\bhedge fund\b", r"\bconglomerate\b", r"\bwall street\b", r"\btech startup\b"]),
    ("Hospital & Medical", "Setting", 1.25,
     ["hospital", "medical drama", "doctor", "medicine", "nurse", "surgeon", "emergency room", "medical", "patient", "diagnosis", "medical ethics", "surgical operation"],
     ["medical drama television", "medical television"],
     [r"\bhospital\b", r"\bmedical drama\b", r"\bsurgeons?\b", r"\bemergency room\b"]),
    ("First Responders", "Setting", 1.25,
     ["firefighter", "fire brigade", "paramedic", "emergency services", "lifeguard", "rescue", "coast guard", "first responder", "fire department"],
     ["firefighting", "lifeguards", "emergency services"],
     [r"\bfirefighters?\b", r"\bfirehouse\b", r"\bfire station\b", r"\bparamedics?\b", r"\blifeguards?\b", r"\bfirst responders?\b"]),
    ("Police & Detectives", "Setting", 1.05,
     ["police", "detective", "police detective", "homicide detective", "female detective", "cop", "lapd", "nypd", "sheriff", "law enforcement", "police officer", "police precinct", "investigation", "criminal investigation", "crime investigation"],
     ["detective television", "police procedural", "new york city police department", "los angeles police department"],
     [r"\bdetective\b", r"\bpolice department\b", r"\bprecinct\b", r"\bsheriff\b"]),
    ("Private Eye & Consultant", "Setting", 1.15,
     ["private investigator", "private detective", "criminal consultant", "amateur detective", "sleuth"],
     ["private detective", "amateur sleuth"],
     [r"\bprivate investigator\b", r"\bprivate detective\b", r"\bconsultant\b", r"\bamateur sleuth\b"]),
    ("Courtroom & Legal", "Setting", 1.25,
     ["lawyer", "legal drama", "criminal lawyer", "crooked lawyer", "law firm", "attorney", "courtroom", "prosecutor", "judge", "trial", "defense attorney"],
     ["legal drama", "legal television", "about lawyers", "about prosecutors"],
     [r"\blaw firm\b", r"\blegal drama\b", r"\bcourtroom\b", r"\battorney\b", r"\bprosecutor\b"]),
    ("High School & Teen", "Setting", 1.05,
     ["high school", "teen drama", "teen comedy", "teenager", "teenage girl", "teenage boy", "teenage romance", "school", "prom", "boarding school", "school life"],
     ["high school television", "teen drama", "teen sitcom", "about teenagers", "teen television", "middle school television"],
     [r"\bhigh school students?\b", r"\bteen drama\b", r"\bteenagers?\b"]),
    ("College & Campus", "Setting", 1.15,
     ["college", "university", "community college", "campus", "fraternity", "professor"],
     ["college television"],
     [r"\bcommunity college\b", r"\bcollege students?\b", r"\buniversity students?\b", r"\bcollege campus\b"]),
    ("Small Town Secrets", "Setting", 1.15,
     ["small town", "rural", "village", "suburban secrets", "small town mystery"],
     ["set in small towns", "set in maine"],
     [r"\bsmall town\b", r"\bsmall-town\b", r"\bsleepy town\b", r"\brural town\b"]),
    ("Prison & Incarceration", "Setting", 1.25,
     ["prison", "inmate", "prison break", "prison guard", "women's prison", "jail"],
     ["prison television"],
     [r"\bprison\b", r"\binmates?\b", r"\bpenitentiary\b"]),
    ("Outer Space & Spaceships", "Setting", 1.20,
     ["space", "space travel", "space opera", "spacecraft", "starship", "spaceship", "space station", "astronaut", "galactic", "space adventure", "space western"],
     ["space adventure", "space opera", "set on fictional planets", "space western"],
     [r"\bspaceship\b", r"\bstarship\b", r"\bouter space\b", r"\bspace station\b", r"\bastronauts?\b", r"\bspace opera\b"]),
    ("Post-Apocalyptic", "Setting", 1.20,
     ["post-apocalyptic future", "post-apocalyptic", "apocalypse", "end of the world", "wasteland", "nuclear war", "aftermath"],
     ["post-apocalyptic television", "apocalyptic television"],
     [r"\bpost-apocalyptic\b", r"\bapocalypse\b", r"\bapocalyptic\b"]),
    ("Dystopian Society", "Setting", 1.20,
     ["dystopia", "totalitarianism", "totalitarian", "surveillance", "police state", "authoritarian", "oppression", "fascism", "underground bunker", "silo"],
     ["dystopian television"],
     [r"\bdystopi(?:a|an)\b", r"\btotalitarian\b"]),
    ("Alternate History", "Setting", 1.15,
     ["alternate history", "alternative history", "alternate timeline"],
     ["alternate history television"],
     [r"\balternate history\b", r"\balternative history\b"]),
    ("Island & Stranded", "Setting", 1.25,
     ["island", "desert island", "marooned", "shipwreck", "airplane crash", "stranded", "castaway"],
     ["set on fictional islands", "robinsonades", "being lost from home"],
     [r"\bstranded on (?:a |an )?(?:mysterious |remote |desert )?island\b", r"\bplane crash\b"]),
    ("Kitchen & Culinary", "Setting", 1.30,
     ["chef", "restaurant", "cooking", "culinary arts", "fine dining", "food industry", "kitchen", "baking", "cooking competition", "baking competition", "bakery"],
     ["about chefs", "set in restaurants", "cooking television", "works about cooking"],
     [r"\b(?:head |celebrity |award-winning |young )?chef\b", r"\bsandwich shop\b", r"\bculinary\b", r"\bbaking competition\b"]),
    ("Showbiz & Hollywood", "Setting", 1.20,
     ["show business", "hollywood", "hollywood star", "actor", "actress", "stand-up comedian", "television producer", "film industry", "movie studio", "late night"],
     ["about show business", "about television"],
     [r"\bshow business\b", r"\bstand-up comedian\b", r"\btelevision studio\b", r"\bbehind the scenes\b", r"\bhollywood\b"]),
    ("Newsroom & Journalism", "Setting", 1.20,
     ["journalist", "journalism", "newspaper", "reporter", "news anchor", "newsroom", "media", "radio station", "podcast", "podcaster"],
     ["about journalism"],
     [r"\bjournalis(?:t|m)\b", r"\bnewsroom\b", r"\breporter\b", r"\btrue crime podcast\b"]),
    ("Sports World", "Setting", 1.25,
     ["sports", "football (soccer)", "professional sports", "coaching", "athlete", "basketball", "baseball", "wrestling", "boxing", "karate", "martial arts tournament", "american football", "team owner", "premier league"],
     ["sports television"],
     [r"\bcoach(?:ing|es)?\b.*\bteam\b", r"\bsports\b", r"\bfootball team\b", r"\bsoccer\b", r"\bwrestling\b"]),
    ("Haunted House", "Setting", 1.20,
     ["haunted house", "haunting", "mansion", "cursed house"],
     ["haunted house"],
     [r"\bhaunted house\b", r"\bhaunting\b"]),
    ("Hotels & Resorts", "Setting", 1.20,
     ["hotel", "resort", "motel", "inn", "luxury resort", "cruise ship"],
     ["set in hotels", "about hotels"],
     [r"\bhotel (?:manager|owner|staff|guests)\b", r"\bluxury resort\b", r"\bmotel\b"]),
    ("Pirates & Nautical", "Setting", 1.25,
     ["pirate", "pirates", "ship", "treasure", "treasure hunt", "sailor", "submarine", "sailing", "shipwreck", "naval"],
     ["series about pirates", "manga about pirates", "nautical", "set on ships", "pirate television"],
     [r"\bpirates?\b", r"\bhigh seas\b", r"\btreasure hunt\b", r"\bship's crew\b"]),
    ("Steampunk & Retro-Future", "Setting", 1.20,
     ["steampunk", "retrofuturism", "clockwork"],
     ["steampunk television"],
     [r"\bsteampunk\b"]),
    ("Cyberpunk & Tech", "Setting", 1.20,
     ["cyberpunk", "hacker", "hacking", "technology", "virtual reality", "simulation", "near future", "tech industry", "silicon valley", "startup", "big tech"],
     ["cyberpunk television"],
     [r"\bcyberpunk\b", r"\bhacker\b", r"\bvirtual reality\b", r"\btech startup\b", r"\bsilicon valley\b"]),

    # --- CHARACTERS & RELATIONSHIPS ---
    ("Antihero Lead", "Characters", 1.15,
     ["anti hero", "anti-hero", "villain protagonist", "moral conflict", "fall from grace", "corruption of innocence", "narcissism", "psychopath", "sociopath", "ruthless", "misanthrophy", "cynicism"],
     ["villain protagonists"],
     [r"\bantihero\b", r"\banti-hero\b", r"\bmorally ambiguous\b", r"\bvillain protagonist\b"]),
    ("Eccentric Genius", "Characters", 1.15,
     ["tortured genius", "genius", "savant", "eccentric", "obsessive", "boy genius", "child prodigy", "prodigy", "autism", "brilliant"],
     ["autism in american television"],
     [r"\beccentric\b", r"\bbrilliant but\b", r"\bgenius\b", r"\bprodigy\b", r"\bsavant\b"]),
    ("Dysfunctional Family", "Characters", 1.05,
     ["dysfunctional family", "family conflict", "patriarch", "toxic family", "evil mother", "estranged"],
     ["dysfunctional families"],
     [r"\bdysfunctional family\b", r"\bfamily empire\b", r"\bpatriarch\b"]),
    ("Family Drama", "Characters", 0.85,
     ["family", "family relationships", "family drama", "family business", "big family", "marriage", "husband wife relationship", "parent child relationship", "father son relationship", "father daughter relationship", "mother daughter relationship", "single mother", "single father", "adoption"],
     ["about families", "family saga", "about marriage", "single parent families"],
     [r"\bfamily drama\b", r"\bfamily business\b", r"\bfamily saga\b"]),
    ("Siblings", "Characters", 0.90,
     ["sibling relationship", "sibling", "brother", "brothers", "brother brother relationship", "sister", "brother against brother", "twins", "death of brother"],
     ["about siblings", "about brothers", "about sisters", "about twins"],
     [r"\bsiblings?\b", r"\btwins?\b"]),
    ("Friend Group & Hangout", "Characters", 1.05,
     ["group of friends", "roommates", "best friends", "friendship", "friends", "female friendship", "male friendship", "cafe", "bar", "pub", "apartment", "apartment building", "young adult"],
     ["about friendship"],
     [r"\bgroup of friends\b", r"\broommates?\b", r"\bbest friends\b"]),
    ("Coming of Age", "Characters", 1.05,
     ["coming of age", "adolescence", "growing up", "first love", "rites of passage", "self-discovery"],
     ["coming-of-age television"],
     [r"\bcoming-of-age\b", r"\bcoming of age\b"]),
    ("Found Family & Misfits", "Characters", 1.10,
     ["chosen family", "found family", "misfit", "misfits", "outcast", "underdog", "ragtag", "orphans", "orphan"],
     ["about orphans"],
     [r"\bfound family\b", r"\bchosen family\b", r"\bmisfits?\b", r"\bragtag\b", r"\bunderdogs?\b"]),
    ("Royalty & Monarchy", "Characters", 1.25,
     ["royal family", "monarchy", "king", "queen", "prince", "princess", "dynasty", "royalty", "throne"],
     ["about monarchy", "about royalty", "british monarchy"],
     [r"\broyal family\b", r"\bmonarchy\b", r"\bqueen elizabeth\b", r"\bking henry\b", r"\bthrone\b"]),
    ("Bounty Hunters & Mercenaries", "Characters", 1.25,
     ["bounty hunter", "mercenary", "hired gun", "gunslinger"],
     ["about bounty hunters", "about mercenaries"],
     [r"\bbounty hunters?\b", r"\bmercenar(?:y|ies)\b"]),
    ("Writers & Artists", "Characters", 1.15,
     ["writer", "author", "novelist", "playwright", "artist", "painter", "composer"],
     ["about writers", "about authors"],
     [r"\bnovelist\b", r"\bplaywright\b"]),
    ("Fish Out of Water", "Characters", 1.15,
     ["fish out of water", "american abroad", "culture clash", "new in town", "stranger in a strange land"],
     [],
     [r"\bfish out of water\b", r"\bculture clash\b"]),
    ("Romance & Love Triangle", "Characters", 0.85,
     ["love triangle", "romance", "will they won't they", "unrequited love", "searching for love", "dating", "romantic", "forbidden love"],
     ["romantic drama", "romance television", "about couples"],
     [r"\blove triangle\b", r"\bromance\b", r"\bon-again, off-again\b"]),
    ("Wealth & Upper Class", "Characters", 1.15,
     ["wealth", "rich", "billionaire", "media tycoon", "media empire", "aristocracy", "high society", "upper class", "privilege", "inheritance", "succession", "luxury", "resort"],
     ["portrayals of the upper class"],
     [r"\bbillionaire\b", r"\bwealthy\b", r"\baristocra", r"\bupper class\b", r"\bhigh society\b", r"\bmedia empire\b"]),
    ("Working Class", "Characters", 1.10,
     ["working class", "middle class", "poverty", "blue collar", "financial struggle", "broke"],
     ["portrayals of the working class"],
     [r"\bworking-class\b", r"\bworking class\b", r"\bblue-collar\b", r"\bmiddle-class\b"]),
    ("Talking Animals", "Characters", 1.20,
     ["anthropomorphism", "talking animal", "talking dog", "animal", "cartoon animal"],
     ["talking animals", "animated television series about dogs"],
     [r"\banthropomorphic\b", r"\btalking animals?\b"]),
    ("Duos & Odd Couples", "Characters", 1.00,
     ["odd couple", "buddy", "partner", "dynamic duo", "partners"],
     ["television duos"],
     [r"\bodd couple\b", r"\bunlikely duo\b", r"\bunlikely pair\b"]),
    ("Secret Identity", "Characters", 1.15,
     ["secret identity", "double life", "alter ego", "undercover", "hidden identity", "impostor", "con artist"],
     [],
     [r"\bsecret identity\b", r"\bdouble life\b", r"\bundercover\b"]),

    # --- PLOT ENGINES & CLASSIC TROPES ---
    ("Superheroes", "Tropes", 1.20,
     ["superhero", "superhero team", "teen superhero", "vigilante", "masked vigilante", "supervillain", "super villain", "marvel cinematic universe (mcu)", "dc comics"],
     ["superhero television", "superheroine", "vigilante television", "superhero comedy"],
     [r"\bsuperhero(?:es)?\b", r"\bvigilante\b", r"\bsupervillain\b"]),
    ("Superpowers", "Tropes", 1.05,
     ["super power", "superhuman", "mutant", "genetic mutation", "psychic power", "telekinesis", "telepathy", "shapeshifting", "immortality", "super strength"],
     ["about shapeshifting"],
     [r"\bsuperpowers?\b", r"\bsuperhuman\b", r"\bmutants?\b", r"\btelekin"]),
    ("Mad Science & Experiments", "Tropes", 1.15,
     ["mad scientist", "human experimentation", "experiment", "scientific experiment", "genetic engineering", "cloning", "laboratory", "genetic mutation"],
     ["about cloning", "mad scientists"],
     [r"\bmad scientist\b", r"\bgenetic experiment\b", r"\bsecret experiment\b", r"\bhuman experimentation\b"]),
    ("Mythology & Gods", "Tropes", 1.25,
     ["god", "goddess", "greek mythology", "norse mythology", "mythology", "demigod", "deity", "olympus"],
     ["mythology", "about gods"],
     [r"\bgreek mythology\b", r"\bnorse mythology\b", r"\bdemigod\b", r"\bmythological\b"]),
    ("Fairy Tales & Folklore", "Tropes", 1.20,
     ["fairy tale", "folklore", "fable", "fairy", "goblin", "enchantment", "mermaid", "siren"],
     ["fairy tale", "folklore", "about mermaids"],
     [r"\bfairy tales?\b", r"\bfolklore\b", r"\bmermaids?\b"]),
    ("Fugitives & On the Run", "Tropes", 1.20,
     ["on the run", "fugitive", "framed", "escaped prisoner", "ex-con", "wrongly accused", "wanted man"],
     ["about fugitives", "escapes"],
     [r"\bon the run\b", r"\bfugitive\b", r"\bwrongly accused\b", r"\bframed for\b"]),
    ("Rivalry & Ambition", "Tropes", 1.05,
     ["rivalry", "rival", "ambition", "bitter rival"],
     ["about rivalry"],
     [r"\brivalry\b", r"\brivals?\b"]),
    ("Race & Social Issues", "Tropes", 1.05,
     ["racism", "civil rights", "racial tension", "segregation", "slavery", "police brutality", "racial discrimination"],
     ["racism in television", "about racism", "civil rights"],
     [r"\bcivil rights\b", r"\bracial tension\b", r"\bsegregation\b"]),
    ("Time Travel", "Tropes", 1.25,
     ["time travel", "time machine", "time loop", "time traveler", "temporal"],
     ["about time travel"],
     [r"\btime travel", r"\btime loop\b", r"\btime-travel"]),
    ("Parallel Worlds", "Tropes", 1.20,
     ["parallel world", "parallel universe", "multiverse", "alternate reality", "alternative reality", "alternate dimension", "portal"],
     ["parallel universes"],
     [r"\bparallel (?:world|universe|dimension)", r"\bmultiverse\b", r"\balternate reality\b"]),
    ("Aliens", "Tropes", 1.15,
     ["alien", "alien invasion", "alien planet", "extraterrestrial", "extraterrestrial technology", "ufo", "first contact"],
     ["extraterrestrial life", "alien invasions", "alien visitations"],
     [r"\bextraterrestrial\b", r"\baliens?\b", r"\balien invasion\b"]),
    ("AI & Robots", "Tropes", 1.20,
     ["artificial intelligence (a.i.)", "artificial intelligence", "robot", "android", "cyborg", "killer robot", "machine", "synthetic human"],
     ["artificial intelligence", "androids in television", "about robots"],
     [r"\bartificial intelligence\b", r"\bandroids?\b", r"\brobots?\b", r"\bcyborgs?\b"]),
    ("Magic & Witchcraft", "Tropes", 1.15,
     ["magic", "witch", "witchcraft", "wizard", "sorcerer", "spell", "coven", "fairy"],
     ["about witchcraft", "about magic (supernatural)", "about wizards"],
     [r"\bwitch(?:es|craft)?\b", r"\bwizard(?:s|ry)?\b", r"\bmagical\b", r"\bsorcer"]),
    ("Vampires", "Tropes", 1.25,
     ["vampire", "vampire hunter", "vampire slayer"],
     ["vampires in television"],
     [r"\bvampires?\b"]),
    ("Zombies & Outbreak", "Tropes", 1.25,
     ["zombie", "zombie apocalypse", "undead", "viral outbreak", "pandemic", "plague", "infection", "virus"],
     ["zombies in television", "viral outbreaks"],
     [r"\bzombies?\b", r"\bviral outbreak\b", r"\bpandemic\b", r"\binfected\b"]),
    ("Ghosts & Afterlife", "Tropes", 1.20,
     ["ghost", "afterlife", "spirit", "medium", "resurrection", "reincarnation", "heaven", "hell", "purgatory"],
     ["about ghosts"],
     [r"\bghosts?\b", r"\bafterlife\b", r"\bhaunted\b"]),
    ("Demons & Angels", "Tropes", 1.20,
     ["demon", "devil", "angel", "satan", "exorcism", "possession", "biblical", "apocalypse"],
     ["demons in television", "angels in television", "about the devil"],
     [r"\bdemons?\b", r"\bangels?\b", r"\bexorcis"]),
    ("Monsters & Creatures", "Tropes", 1.10,
     ["monster", "werewolf", "mythical creature", "kaiju", "creature", "cryptid", "vampire", "shapeshifter"],
     ["about monsters", "about werewolves"],
     [r"\bmonsters?\b", r"\bwerewol(?:f|ves)\b", r"\bkaiju\b"]),
    ("Espionage & Spies", "Tropes", 1.20,
     ["spy", "spy thriller", "secret agent", "undercover agent", "espionage", "central intelligence agency (cia)", "cia", "mi6", "kgb", "cold war", "intelligence agency", "assassin", "hitman", "political assassination"],
     ["spy television", "spy thriller", "spy drama", "central intelligence agency"],
     [r"\bespionage\b", r"\bsecret agent\b", r"\b(?:cia|mi6|kgb)\b", r"\bspies\b", r"\bassassin\b"]),
    ("Conspiracy & Secret Orgs", "Tropes", 1.15,
     ["conspiracy", "government conspiracy", "secret organization", "secret society", "cover-up", "shadow government", "experiment", "mind control"],
     ["conspiracy theories"],
     [r"\bconspirac(?:y|ies)\b", r"\bsecret organization\b", r"\bcover-up\b", r"\bshadowy\b"]),
    ("FBI & Federal Agents", "Tropes", 1.10,
     ["fbi", "fbi agent", "dea agent", "federal agent", "special agent", "counterterrorism", "terrorism"],
     ["federal bureau of investigation", "about terrorism"],
     [r"\bfbi\b", r"\bfederal agent\b", r"\bcounterterrorism\b"]),
    ("Organized Crime & Mafia", "Tropes", 1.20,
     ["organized crime", "mafia", "mob", "gangster", "gang", "crime family", "yakuza", "crime boss", "criminal underworld", "hitman", "money laundering"],
     ["about organized crime"],
     [r"\borganized crime\b", r"\bmafia\b", r"\bmob boss\b", r"\bgangster\b", r"\bcrime family\b", r"\bmoney laundering\b"]),
    ("Drug Trade & Cartels", "Tropes", 1.25,
     ["drug dealer", "drug lord", "cartel", "mexican cartel", "drugs", "meth lab", "crystal meth", "methamphetamine", "cocaine", "drug trafficking", "narcotics", "drug trade"],
     ["mexican drug cartels", "illegal drug trade", "about drugs"],
     [r"\bdrug cartel\b", r"\bdrug trade\b", r"\bdrug empire\b", r"\bdrug lord\b", r"\bcartels?\b", r"\bmeth\b"]),
    ("Serial Killers", "Tropes", 1.20,
     ["serial killer", "serial murder", "cannibal", "profiler", "stalker", "stalkers"],
     ["about serial killers"],
     [r"\bserial killer\b", r"\bfbi profiler\b"]),
    ("Heists & Con Artists", "Tropes", 1.20,
     ["heist", "robbery", "con artist", "scam", "fraud", "white collar criminal", "thief", "burglar", "bank robbery", "grifter"],
     ["heist"],
     [r"\bheist\b", r"\bcon artist\b", r"\bwhite-collar\b", r"\bmaster thief\b"]),
    ("Revenge Arc", "Tropes", 1.05,
     ["revenge", "vengeance", "vendetta", "retribution"],
     ["about revenge"],
     [r"\brevenge\b", r"\bvengeance\b", r"\baveng(?:e|ing)\b"]),
    ("Survival Stakes", "Tropes", 1.10,
     ["survival", "survival skills", "wilderness", "sole survivor", "disaster", "trapped"],
     ["disaster television"],
     [r"\bfight for survival\b", r"\bwilderness survival\b", r"\bsurvivors? of\b"]),
    ("Deadly Games & Class Critique", "Tropes", 1.30,
     ["death game", "fictional game show", "battle royale", "blood sport", "capitalism", "class divide", "social inequality"],
     ["criticism of capitalism", "battle royale"],
     [r"\bdeadly (?:games?|competitions?|contests?)\b", r"\bdeath game\b", r"\bsurvival game\b", r"\bchildren's games\b.*\bdeadly\b"]),
    ("Missing Person", "Tropes", 1.15,
     ["disappearance", "missing person", "kidnapping", "abduction", "vanished", "missing child"],
     ["about missing people"],
     [r"\bdisappearance\b", r"\bmissing (?:boy|girl|woman|man|person|child)\b", r"\bkidnap"]),
    ("Cults & Religion", "Tropes", 1.15,
     ["cult", "religion", "religious", "priest", "church", "faith", "sect"],
     ["about cults", "religious drama"],
     [r"\bcult\b", r"\breligious\b"]),
    ("Politics & Power", "Tropes", 1.15,
     ["politics", "political", "political intrigue", "politician", "president", "white house", "election", "senator", "parliament", "corruption", "intrigue", "power struggle", "diplomacy"],
     ["political television", "political drama", "political comedy"],
     [r"\bwhite house\b", r"\bpolitical\b", r"\bpower struggle\b", r"\belection\b"]),
    ("Mental Health & Grief", "Tropes", 1.05,
     ["grief", "loss of loved one", "depression", "suicide", "panic attack", "group therapy", "therapy", "therapist", "mental health", "trauma", "ptsd", "widow", "death of parent"],
     ["about grief", "about mental health", "about widowhood", "post-traumatic stress disorder"],
     [r"\bgrief\b", r"\bdepression\b", r"\bmental health\b", r"\btherapist\b", r"\btrauma\b"]),
    ("Addiction & Recovery", "Tropes", 1.10,
     ["drug addiction", "drug addict", "drug abuse", "alcoholism", "addiction", "rehab", "sobriety", "opioid"],
     ["about alcohol abuse"],
     [r"\baddiction\b", r"\balcoholi(?:sm|c)\b", r"\brehab\b"]),
    ("Martial Arts & Combat", "Tropes", 1.15,
     ["martial arts", "karate", "samurai", "ninja", "kung fu", "sword fight", "tournament", "gladiator", "viking"],
     ["martial arts television"],
     [r"\bmartial arts\b", r"\bsamurai\b", r"\bkarate\b", r"\bdojo\b", r"\bvikings?\b"]),
    ("Betrayal & Infidelity", "Tropes", 0.90,
     ["betrayal", "infidelity", "affair", "adultery", "scandal", "blackmail"],
     ["about adultery"],
     [r"\baffair\b", r"\binfidelity\b", r"\bblackmail\b"]),
    ("Bullying & Cliques", "Tropes", 1.00,
     ["bullying", "clique", "popular girl", "social dynamics", "social media", "gossip"],
     ["about bullying"],
     [r"\bbullying\b", r"\bclique\b"]),

    # --- TIER 3: LOCALE / ERA-SETTING / ADAPTATION SOURCE ---
    ("New York City", "Locale", 0.35,
     ["new york city", "manhattan, new york city", "brooklyn, new york city", "queens, new york city", "bronx, new york city", "madison avenue"],
     ["set in new york city", "set in manhattan", "set in brooklyn"],
     [r"\bnew york city\b", r"\bmanhattan\b", r"\bbrooklyn\b"]),
    ("Los Angeles & California", "Locale", 0.35,
     ["los angeles, california", "california", "san francisco, california", "beverly hills", "orange county"],
     ["set in los angeles", "set in san francisco"],
     [r"\blos angeles\b", r"\bcalifornia\b", r"\bsan francisco\b"]),
    ("Chicago & Midwest", "Locale", 0.40,
     ["chicago, illinois", "indiana, usa", "minnesota", "wisconsin", "ohio", "midwest"],
     ["set in chicago"],
     [r"\bchicago\b", r"\bindiana\b", r"\bminnesota\b"]),
    ("London & Britain", "Locale", 0.45,
     ["london, england", "england", "united kingdom", "british", "scotland", "wales", "victorian england", "northern ireland", "ireland"],
     ["set in london", "set in england", "set in scotland"],
     [r"\blondon\b", r"\bengland\b", r"\bscotland\b"]),
    ("Washington D.C.", "Locale", 0.55,
     ["washington dc, usa", "washington, d.c."],
     ["set in washington, d.c."],
     [r"\bwashington, d\.c\.\b"]),
    ("American South & Southwest", "Locale", 0.45,
     ["texas", "new mexico", "albuquerque, new mexico", "southern usa", "atlanta", "georgia", "florida", "miami", "miami, florida", "louisiana", "new orleans", "alabama", "kentucky"],
     ["set in texas", "set in new mexico", "set in atlanta", "set in miami", "set in florida"],
     [r"\bnew mexico\b", r"\balbuquerque\b", r"\btexas\b", r"\bnew orleans\b", r"\bmiami\b"]),
    ("1920s-40s Period", "Era", 0.65,
     ["1920s", "1930s", "1940s", "prohibition", "great depression", "roaring twenties"],
     ["set in the 1920s", "set in the 1930s", "set in the 1940s"],
     [r"\bset in (?:the )?(?:1920s|1930s|1940s)\b", r"\bprohibition era\b"]),
    ("1950s-60s Period", "Era", 0.65,
     ["1950s", "1960s"],
     ["set in the 1950s", "set in the 1960s"],
     [r"\bset in (?:the )?(?:1950s|1960s)\b"]),
    ("1970s-80s Period", "Era", 0.65,
     ["1970s", "1980s"],
     ["set in the 1970s", "set in the 1980s"],
     [r"\bset in (?:the )?(?:1970s|1980s)\b"]),
    ("1990s Period", "Era", 0.60,
     ["1990s"],
     ["set in the 1990s"],
     [r"\bset in (?:the )?1990s\b"]),
    ("19th Century & Earlier", "Era", 0.70,
     ["19th century", "18th century", "victorian", "medieval", "ancient rome", "middle ages", "regency", "renaissance", "feudal japan", "edo period"],
     ["set in the 19th century", "set in the 18th century", "victorian", "medieval"],
     [r"\b19th century\b", r"\bvictorian\b", r"\bmedieval\b", r"\bfeudal japan\b", r"\bregency\b"]),
    ("Book Adaptation", "Source", 0.30,
     ["based on novel or book", "based on young adult novel", "based on novel", "based on short story"],
     ["based on american novels", "based on british novels", "based on novels", "based on non-fiction books", "works by stephen king"],
     [r"\bbased on (?:the )?(?:\d{4} )?(?:novel|book|novels|short story)\b"]),
    ("Comic Book Adaptation", "Source", 0.55,
     ["based on comic", "based on graphic novel", "based on manga", "marvel comics", "dc comics"],
     ["based on american comics", "based on dc comics", "based on marvel comics", "based on image comics", "based on manga"],
     [r"\bbased on (?:the )?(?:marvel|dc|comic book|graphic novel|manga)\b"]),
    ("Video Game Adaptation", "Source", 0.60,
     ["based on video game"],
     ["based on video games"],
     [r"\bbased on (?:the )?video game\b"]),
    ("Based on a True Story", "Source", 0.65,
     ["based on true story", "biography", "biographical", "true crime", "historical figure"],
     ["based on actual events", "biographical series"],
     [r"\bbased on (?:a )?true (?:story|events)\b", r"\btrue crime\b", r"\bbiographical\b"]),
    ("Franchise & Spinoff", "Source", 0.30,
     ["spin off", "prequel", "sequel", "remake", "based on movie", "based on tv series"],
     ["television spinoffs", "prequel television", "sequel television", "live action television shows based on films"],
     [r"\bspin-off\b", r"\bspinoff\b", r"\bprequel\b"]),
    ("Black-and-White Classic", "Era", 0.65,
     ["black and white"],
     ["black-and-white"],
     [r"\bblack-and-white\b"]),
    ("LGBTQ+ Themes", "Characters", 0.25,
     ["lgbt", "gay theme", "lesbian", "queer", "drag queen", "transgender"],
     ["lgbtq-related", "lesbian-related", "gay-related", "bisexuality-related", "transgender-related"],
     []),
    ("Black-Led Series", "Characters", 0.35,
     ["african american", "black family"],
     ["black sitcoms", "black television series"],
     []),
    # --- Added by the v2 hand audit; assigned only via troped_corrections.json "tropes" overrides ---
    ("Adventure & Treasure Hunting", "Tropes", 1.05, [], [], []),
    ("Animals & Wildlife", "Setting", 1.00, [], [], []),
    ("Cars & Racing", "Setting", 1.10, [], [], []),
    ("Dating & Matchmaking", "Structure", 1.15, [], [], []),
    ("Educational", "Structure", 1.05, [], [], []),
    ("Elementary School", "Setting", 1.05, [], [], []),
    ("Fashion & Style", "Setting", 1.05, [], [], []),
    ("Hidden Camera & Pranks", "Structure", 1.15, [], [], []),
    ("Mecha & Giant Robots", "Tropes", 1.15, [], [], []),
    ("Panel Show & Improv", "Structure", 1.15, [], [], []),
    ("Puppets", "Structure", 1.10, [], [], []),
    ("Singing & Talent Competition", "Structure", 1.15, [], [], []),
    ("Soap Opera", "Structure", 1.10, [], [], []),
    ("Plane Crash", "Tropes", 1.20, [], [], []),
    ("Aviation & Airlines", "Setting", 1.10, [], [], []),
    ("Dinosaurs", "Tropes", 1.20, [], [], []),
    ("Hitmen & Assassins", "Tropes", 1.15, [], [], []),
    ("Mystery Box", "Structure", 1.15, [], [], []),
    ("Radio & Broadcasting", "Setting", 1.10, [], [], []),
    ("Therapy & Psychiatrists", "Setting", 1.10, [], [], []),
    ("Time Loop", "Tropes", 1.20, [], [], []),
    ("Vigilantes", "Tropes", 1.10, [], [], []),
]

FORMAT_KEYS = ["live_scripted", "adult_anim", "kids_anim", "anime", "reality_comp", "sketch", "kids_live", "preschool", "reality_doc"]
FORMAT_LABELS = ["Live-Action", "Adult Animation", "Animation", "Anime", "Reality Competition", "Sketch & Variety", "Family Live-Action", "Preschool", "Reality"]

FMT_COMPAT_DICT = {
    ("live_scripted", "live_scripted"): 1.0,
    ("live_scripted", "adult_anim"): 0.35,
    ("live_scripted", "sketch"): 0.45,
    ("live_scripted", "kids_live"): 0.35,
    ("live_scripted", "anime"): 0.20,
    ("live_scripted", "kids_anim"): 0.05,
    ("live_scripted", "reality_comp"): 0.0,
    ("adult_anim", "adult_anim"): 1.0,
    ("adult_anim", "kids_anim"): 0.25,
    ("adult_anim", "anime"): 0.40,
    ("adult_anim", "sketch"): 0.35,
    ("kids_anim", "kids_anim"): 1.0,
    ("kids_anim", "kids_live"): 0.45,
    ("kids_anim", "anime"): 0.35,
    ("kids_live", "kids_live"): 1.0,
    ("anime", "anime"): 1.0,
    ("reality_comp", "reality_comp"): 1.0,
    ("sketch", "sketch"): 1.0,
    # Preschool cartoons should mostly match each other, not all-ages animation
    ("preschool", "preschool"): 1.0,
    ("preschool", "kids_live"): 0.50,
    ("preschool", "kids_anim"): 0.20,
    ("preschool", "anime"): 0.05,
    # Docu-reality (Deadliest Catch, Real Housewives) vs competitions
    ("reality_doc", "reality_doc"): 1.0,
    ("reality_doc", "reality_comp"): 0.35,
    ("reality_doc", "sketch"): 0.15,
    ("reality_doc", "live_scripted"): 0.05,
}

def fmt_sim_val(a, b):
    if a == b:
        return 1.0
    return FMT_COMPAT_DICT.get((a, b), FMT_COMPAT_DICT.get((b, a), 0.0))

FMT_COMPAT_MATRIX = [[round(fmt_sim_val(a, b), 2) for b in FORMAT_KEYS] for a in FORMAT_KEYS]

# Multiplicative audience gate on the final score. Format compat alone is too small a slice of
# the score to keep preschool cartoons out of all-ages animation top 10s.
FMT_GATE_DICT = {
    ("preschool", "kids_anim"): 0.90,
    ("preschool", "adult_anim"): 0.85,
    ("preschool", "anime"): 0.85,
}

def fmt_gate_val(a, b):
    return FMT_GATE_DICT.get((a, b), FMT_GATE_DICT.get((b, a), 1.0))

FMT_GATE_MATRIX = [[round(fmt_gate_val(a, b), 2) for b in FORMAT_KEYS] for a in FORMAT_KEYS]

def scrub_title(text, title):
    if not text:
        return ""
    t_clean = re.sub(r"\s*\([^)]+\)\s*$", "", title).strip()
    out = re.sub(re.escape(t_clean), " the series ", text, flags=re.I)
    if ":" in t_clean:
        prefix = t_clean.split(":")[0].strip()
        if len(prefix) >= 4:
            out = re.sub(re.escape(prefix), " the series ", out, flags=re.I)
    return out

def normalize_wiki_cats(cats):
    normed = []
    for c in cats:
        cl = c.lower()
        cl = re.sub(r"^(19[5-9]0s|20[0-2]0s)\s+", "", cl)
        cl = re.sub(r"^(american|british|canadian|australian|japanese|south korean|spanish|french|german|irish|new zealand|mexican)\s+", "", cl)
        normed.append(cl)
    return normed

# Preschool cartoons Wikipedia doesn't file under "preschool" (TMDB's TV-Y rating is too noisy to use)
PRESCHOOL_EXTRA = {
    "Muppet Babies", "The Care Bears", "The Berenstain Bears", "Caillou", "Max & Ruby",
    "Teletubbies", "Little Einsteins", "Arthur's Baby", "Babar",
}

def classify_format(s, w_cats_norm):
    genres = set(s["genres"])
    lang = s["original_language"]
    cr = s["content_rating"]
    cat_blob = " | ".join(w_cats_norm)
    if lang == "ja" and "Animation" in genres:
        return "anime"
    if "Animation" not in genres and ("Reality" in genres or "reality competition" in cat_blob or "game show" in cat_blob):
        kw_blob = " | ".join(s["keywords"]).lower()
        is_comp = (
            any(x in cat_blob for x in ("competition", "game show", "talent show", "dating")) or
            any(x in kw_blob for x in ("competition", "game show", "talent", "contest"))
        )
        return "reality_comp" if is_comp else "reality_doc"
    if "Animation" in genres:
        is_adult = (
            "adult animated" in cat_blob or
            "adult animation" in s["keywords"] or
            cr in ("TV-MA", "18", "18+", "15") or
            (cr == "TV-14" and "Kids" not in genres and "children's" not in cat_blob)
        )
        if is_adult:
            return "adult_anim"
        if "preschool" in cat_blob or s["title"] in PRESCHOOL_EXTRA:
            return "preschool"
        return "kids_anim"
    if "sketch comedy" in cat_blob or "sketch comedy" in s["keywords"] or "variety television" in cat_blob:
        return "sketch"
    if "Kids" in genres and cr in ("TV-Y", "TV-Y7", "TV-G", "G"):
        return "kids_live"
    return "live_scripted"

def infer_runtime_bucket(s, fmt, trope_names):
    rts = [x for x in (s.get("episode_run_time") or []) if x and x > 0]
    if rts:
        avg = sum(rts) / len(rts)
        return 1 if avg <= 36 else 0  # 1 = half_hour, 0 = hour_long
    if fmt in ("adult_anim", "kids_anim", "anime", "preschool"):
        return 1
    if "Sitcom" in trope_names or "Workplace Comedy" in trope_names or "Mockumentary" in trope_names or "Animated Sitcom" in trope_names:
        return 1
    if "Comedy" in s["genres"] and "Drama" not in s["genres"] and "Crime" not in s["genres"] and "Sci-Fi & Fantasy" not in s["genres"]:
        return 1
    return 0

def rating_score(cr, fmt):
    if cr in ("TV-MA", "18", "18+", "NC-17", "R"):
        return 1.0
    if cr in ("TV-14", "15", "14+", "M", "12"):
        return 0.65
    if cr in ("TV-PG", "PG"):
        return 0.35
    if cr in ("TV-G", "TV-Y7", "TV-Y", "G", "U"):
        return 0.05
    if fmt in ("kids_anim", "preschool"):
        return 0.10
    if fmt == "adult_anim":
        return 0.85
    return 0.55

ANIME_CLASSIC_ICONS = {
    "Sailor Moon", "Yu-Gi-Oh! Duel Monsters", "Digimon: Digital Monsters",
}

CORRECTIONS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "troped_corrections.json")
try:
    with open(CORRECTIONS_PATH) as _f:
        _corr = json.load(_f)
except FileNotFoundError:
    _corr = {}
REMOVE_IDS = {r["tmdb_id"] for r in _corr.get("remove", [])}
PROMOTE_IDS = {r["tmdb_id"] for r in _corr.get("promote", [])} | {
    r["tmdb_id"] for r in _corr.get("add", []) if r.get("pool") == "answer"}
DEMOTE_IDS = {r["tmdb_id"] for r in _corr.get("demote", [])}
# Per-show tag overrides from the hand audit: {tmdb_id: {"major": [...], "minor": [...]}}
TROPE_OVERRIDES = {int(k): v for k, v in _corr.get("tropes", {}).items()}
TROPE_INDEX = {t[0]: ti for ti, t in enumerate(TROPES)}
# Franchise / sibling-show families from the hand audit (lists of tmdb ids)
FAMILIES = [f["ids"] for f in _corr.get("families", [])]
# Final score weights: trope, DNA, co-watch, premise embedding, then the "link" signals
COMP_W = (0.48, 0.26, 0.16, 0.22)
LINK_W = (0.25, 0.08, 0.15)  # same family (scaled down for big families), same network (rarer counts more), shared creator
# Per secret show: its best franchise sibling keeps full score, the 2nd gets x0.85, the rest x0.65
FAM_STEPS = (1.0, 0.85, 0.65)
# US/Canadian vs other-country pairs get scaled down (the audience is American)
ORIGIN_GATE = 0.90
DOMESTIC = {"US", "CA"}
TROPE_LEVEL_W = (0.7, 1.0, 1.3)  # minor x minor, major x minor, major x major
OVERRIDE_ADDED_STRENGTH = 0.9

# Explicit hand-picked answer pool (tmdb ids). When present it replaces the prominence heuristics entirely.
POOL_IDS = set(_corr.get("pool", []))
if POOL_IDS:
    DAILY_LIMIT = len(POOL_IDS)
SCHEDULE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "troped_schedule.json")

def daily_prominence_score(s, fmt):
    if POOL_IDS:
        return (1e9 if s["id"] in POOL_IDS else 0) + (s["vote_count"] or 0)
    # Hand audit overrides: promoted shows always make the answer pool, demoted never do
    if s["id"] in PROMOTE_IDS:
        return 1e9 + (s["vote_count"] or 0)
    if s["id"] in DEMOTE_IDS:
        return -1.0 + (s["vote_count"] or 0) * 1e-9
    yr = int((s["first_air_date"] or "2015")[:4])
    v = s["vote_count"] or 0
    if fmt == "anime":
        # Anime TMDB votes aren't suppressed by age like old US TV; skip 80s/90s era boost so niche older anime stay search-only
        mult = 1.0 if s["title"] in ANIME_CLASSIC_ICONS else 0.45
    else:
        if yr < 1980: mult = 6.0
        elif yr < 1990: mult = 4.2
        elif yr < 2000: mult = 2.4
        elif yr < 2010: mult = 1.5
        elif yr < 2016: mult = 1.15
        elif yr >= 2024: mult = 1.4
        else: mult = 1.0

        if fmt in ("reality_comp", "reality_doc"):
            mult *= 3.5
        elif fmt in ("kids_anim", "kids_live", "preschool") and s["title"] not in ALL_AGES_ICONS:
            # Keep non-iconic kids/tween shows in guessable catalog rather than daily answer pool
            mult *= 0.12

    if s.get("is_curated"):
        mult *= 1.65
    return v * mult

def build_schedule(out_shows, show_dna):
    """Pinned daily schedule: day N -> catalog index. The id list lives in troped_schedule.json so later data
    fixes never reshuffle answers. Created once (seeded shuffle that spaces out animation and franchise siblings)."""
    import random
    id_to_i = {s["id"]: i for i, s in enumerate(out_shows)}
    if os.path.exists(SCHEDULE_PATH):
        ids = json.load(open(SCHEDULE_PATH))["ids"]
    else:
        pool = [s["id"] for s in out_shows[:DAILY_LIMIT]]
        rng = random.Random(int.from_bytes(os.urandom(8), "big"))
        rng.shuffle(pool)
        anim = {s["id"] for s in out_shows if s["f"] in (1, 2, 3, 7)}
        fam = {s["id"]: {out_shows[j]["id"] for j, _ in s.get("fm", [])} for s in out_shows}
        ids = []
        rest = pool[:]
        while rest:
            for k, x in enumerate(rest):
                recent = ids[-7:]
                if ids and x in anim and ids[-1] in anim:
                    continue
                if any(r in fam.get(x, ()) for r in recent):
                    continue
                ids.append(rest.pop(k))
                break
            else:
                ids.append(rest.pop(0))
        json.dump({"start": "2026-12-01", "ids": ids}, open(SCHEDULE_PATH, "w"), indent=0)
    missing = [x for x in ids if x not in id_to_i]
    if missing:
        print(f"WARNING: {len(missing)} scheduled shows are no longer in the catalog: {missing[:10]}")
    return [id_to_i.get(x, -1) for x in ids]

def build(tmdb_path, wiki_path, out_json=OUT_JSON):
    with open(tmdb_path) as f:
        raw_shows = json.load(f)
    with open(wiki_path) as f:
        wiki_map = json.load(f)

    # 1. Filter & disambiguate titles
    shows = []
    for s in raw_shows:
        if s["id"] in DROP_IDS or s["id"] in REMOVE_IDS or s["title"] in DROP_TITLES_EXACT or "porn" in s["title"].lower():
            continue
        shows.append(s)

    by_norm = defaultdict(list)
    for s in shows:
        norm = "".join(c for c in s["title"].lower() if c.isalnum())
        by_norm[norm].append(s)

    for norm, grp in by_norm.items():
        if len(grp) > 1:
            if len(grp) == 2 and (
                ("US" in grp[0]["origin_country"] and "GB" in grp[1]["origin_country"]) or
                ("GB" in grp[0]["origin_country"] and "US" in grp[1]["origin_country"])
            ):
                for s in grp:
                    tag = "US" if "US" in s["origin_country"] else "UK"
                    s["title"] = f"{s['title']} ({tag})"
            elif norm == "onepiece":
                for s in grp:
                    s["title"] = "One Piece (Anime)" if s["original_language"] == "ja" else "One Piece (2023)"
            else:
                for s in grp:
                    yr = s["first_air_date"][:4] or "?"
                    s["title"] = f"{s['title']} ({yr})"

    # Pre-classify format so we can sort cleanly by era-adjusted prominence (0..DAILY_LIMIT-1 = Daily Pool)
    for s in shows:
        w = wiki_map.get(str(s["id"]), {})
        w_cats_norm = normalize_wiki_cats(w.get("categories", []))
        s["_w_cats_norm"] = w_cats_norm
        s["_w_extract"] = w.get("extract", "")
        s["_fmt"] = classify_format(s, w_cats_norm)
        s["_prom"] = daily_prominence_score(s, s["_fmt"])

    shows.sort(key=lambda x: (-x["_prom"], -x["vote_count"], x["id"]))
    N = len(shows)
    print(f"Final catalog size: {N} shows (Daily Pool: top {DAILY_LIMIT})")

    # 2. Extract tropes, subgenres, DNA, and clean premise cards
    N_TROPES = len(TROPES)
    compiled_tropes = [
        (name, grp, tw, set(tkws), [p.lower() for p in wpats], [re.compile(p, re.I) for p in tpats])
        for name, grp, tw, tkws, wpats, tpats in TROPES
    ]

    trope_mat = np.zeros((N, N_TROPES), dtype=np.float32)
    major_mat = np.zeros((N, N_TROPES), dtype=np.float32)
    show_trope_pairs = []  # list of (tp_ids, tp_weights_int)
    show_dna = []
    clean_texts = []

    for i, s in enumerate(shows):
        w_cats_norm = s["_w_cats_norm"]
        w_lead = scrub_title(s["_w_extract"][:900], s["title"])
        ov_clean = scrub_title(s["overview"], s["title"])
        text_blob = f"{w_lead} {ov_clean}"
        tmdb_kws = set(s["keywords"])
        fmt = s["_fmt"]
        try:
            yr_num = int((s["first_air_date"] or "2010")[:4])
        except Exception:
            yr_num = 2010

        matched_names = set()
        tp_ids = []
        tp_wts = []
        scored_names = []
        for ti, (tname, tgrp, tw, tkws, wpats, tpats) in enumerate(compiled_tropes):
            hit_tmdb = bool(tmdb_kws & tkws)
            hit_wiki = any(any(wp in wc for wc in w_cats_norm) for wp in wpats)
            hit_text = any(rx.search(text_blob) for rx in tpats) if tpats else False

            if tname == "Anime" and fmt == "anime":
                hit_tmdb = True
            if tname == "Adult Animation" and fmt == "adult_anim":
                hit_wiki = True
            if tname == "Reality Competition":
                if fmt != "reality_comp" and s["title"] != "Total Drama Island":
                    hit_tmdb = hit_wiki = hit_text = False
                elif "game show" not in " ".join(w_cats_norm) and "game show" not in tmdb_kws:
                    hit_wiki = True
            if tname == "Game & Quiz Show" and fmt != "reality_comp" and s["title"] != "Whose Line Is It Anyway?":
                hit_tmdb = hit_wiki = hit_text = False
            # Retrospective period pieces only (don't tag a show set contemporarily as a period piece)
            if tname == "1950s-60s Period" and yr_num < 1975:
                hit_tmdb = hit_wiki = hit_text = False
            if tname == "1970s-80s Period" and yr_num < 1995:
                hit_tmdb = hit_wiki = hit_text = False
            if tname == "1990s Period" and yr_num < 2008:
                hit_tmdb = hit_wiki = hit_text = False

            strength = 0.0
            if hit_tmdb and hit_wiki:
                strength = 1.25
            elif hit_tmdb or hit_wiki:
                strength = 1.0
            elif hit_text:
                strength = 0.70

            if strength > 0:
                w_val = round(strength * tw, 2)
                trope_mat[i, ti] = w_val
                matched_names.add(tname)
                tp_ids.append(ti)
                tp_wts.append(int(round(w_val * 100)))
                scored_names.append((strength, tname))

        # Hand-audited tags: replace the scraped set, and weight each show's defining (major) tropes up
        ov = TROPE_OVERRIDES.get(s["id"])
        if ov:
            auto = {TROPES[ti][0]: (tp_wts[k] / 100.0) / TROPES[ti][2] for k, ti in enumerate(tp_ids)}
            trope_mat[i, :] = 0
            matched_names, tp_ids, tp_wts, scored_names = set(), [], [], []
            for level in ("major", "minor"):
                for tname in ov.get(level, []):
                    ti = TROPE_INDEX.get(tname)
                    if ti is None or tname in matched_names:
                        continue
                    base = auto.get(tname, OVERRIDE_ADDED_STRENGTH)
                    strength = max(base, 1.0) if level == "major" else base
                    if level == "major":
                        major_mat[i, ti] = 1.0
                    w_val = round(strength * TROPES[ti][2], 2)
                    trope_mat[i, ti] = w_val
                    matched_names.add(tname)
                    tp_ids.append(ti)
                    tp_wts.append(int(round(w_val * 100)))
                    scored_names.append((strength, tname))

        show_trope_pairs.append((tp_ids, tp_wts))

        # Clean subgenres
        subgenres = set()
        gset = set(s["genres"])
        if "Comedy" in gset: subgenres.add("Comedy")
        if "Drama" in gset: subgenres.add("Drama")
        if "Crime" in gset or "Crime Drama" in matched_names or "Police Procedural" in matched_names: subgenres.add("Crime")
        if "Mystery" in gset or "Mystery" in matched_names or "Murder Mystery" in matched_names: subgenres.add("Mystery")
        if "Action & Adventure" in gset: subgenres.add("Action")
        if "Animation" in gset: subgenres.add("Animation")
        if "Reality" in gset or fmt == "reality_comp": subgenres.add("Reality")
        if "Western" in gset or "Western & Frontier" in matched_names: subgenres.add("Western")
        if "War & Politics" in gset or "War & Military" in matched_names or "Politics & Power" in matched_names: subgenres.add("WarPolitics")
        if "Family" in gset or "Kids" in gset: subgenres.add("Family")
        if matched_names & {"Science Fiction", "Outer Space & Spaceships", "Time Travel", "AI & Robots", "Dystopian Society", "Aliens", "Cyberpunk & Tech"}:
            subgenres.add("SciFi")
        if matched_names & {"High Fantasy", "Dark Fantasy", "Urban Fantasy", "Magic & Witchcraft", "Fantasy Comedy", "Mythology & Gods", "Fairy Tales & Folklore"}:
            subgenres.add("Fantasy")
        if "Superheroes" in matched_names:
            subgenres.add("Superhero")
        if matched_names & {"Horror", "Comedy Horror", "Gothic Horror", "Vampires", "Zombies & Outbreak"}:
            subgenres.add("Horror")
        if matched_names & {"Thriller & Suspense", "Psychological Thriller", "Crime Thriller", "Espionage & Spies"}:
            subgenres.add("Thriller")
        if matched_names & {"Supernatural", "Ghosts & Afterlife", "Demons & Angels"}:
            subgenres.add("Supernatural")
        if matched_names & {"Romantic Comedy", "Romance & Love Triangle"}:
            subgenres.add("Romance")
        if "Sci-Fi & Fantasy" in gset and not (subgenres & {"SciFi", "Fantasy", "Superhero", "Supernatural", "Horror"}):
            subgenres.add("Speculative")

        try:
            year = int((s["first_air_date"] or "2010")[:4])
        except Exception:
            year = 2010

        rt_bucket = infer_runtime_bucket(s, fmt, matched_names)
        rat = rating_score(s["content_rating"], fmt)
        countries = sorted(set(s.get("origin_country") or []))
        creators = [c.strip() for c in (s.get("created_by") or []) if c.strip()]

        show_dna.append({
            "fmt_idx": FORMAT_KEYS.index(fmt),
            "subgenres": sorted(subgenres),
            "rt": rt_bucket,
            "rat_int": int(round(rat * 100)),
            "year": year,
            "countries": countries,
            "creators": creators,
        })

        top_t_names = [nm for _, nm in sorted(scored_names, reverse=True)[:12]]
        clean_card = f"Format: {fmt.replace('_', ' ')}. Genres: {', '.join(sorted(subgenres))}. Themes: {', '.join(top_t_names)}. Premise: {ov_clean[:350]} {w_lead[:350]}"
        clean_texts.append(clean_card)

    # 3. Compute exact component matrices matching JS client math 1-to-1!

    # Component 1: Trope TF-IDF (BM25-style pivoted norm b=0.65 to prevent sparse-stub inflation & multi-tag dilution)
    df = (trope_mat > 0).sum(axis=0)
    trope_idf = np.round(np.log((N + 1.0) / (df + 1.0)) + 0.5, 3).astype(np.float32)
    trope_tfidf = trope_mat * trope_idf[None, :]
    t_raw_norms = np.linalg.norm(trope_tfidf, axis=1)
    trope_med_norm = round(float(np.median(t_raw_norms[t_raw_norms > 0])), 4)
    trope_norm_b = 0.45
    t_norms = ((1.0 - trope_norm_b) * trope_med_norm + trope_norm_b * t_raw_norms).astype(np.float32)[:, None]
    t_norms[t_norms == 0] = 1.0
    # Major/minor level weights, symmetric: major x major, major x minor (either way), minor x minor
    lw_mm, lw_x, lw_MM = TROPE_LEVEL_W
    eff_raw = np.sqrt((trope_tfidf ** 2 * (lw_mm + (lw_MM - lw_mm) * major_mat)).sum(axis=1))
    eff_med = float(np.median(eff_raw[eff_raw > 0]))
    eff_norms = ((1.0 - trope_norm_b) * eff_med + trope_norm_b * eff_raw).astype(np.float32)[:, None]
    eff_norms[eff_norms == 0] = 1.0
    tu = trope_tfidf / eff_norms
    tm = tu * major_mat
    sim_trope = lw_mm * (tu @ tu.T) + (lw_x - lw_mm) * (tm @ tu.T + tu @ tm.T) + (lw_MM - 2 * lw_x + lw_mm) * (tm @ tm.T)
    sim_trope = np.clip(sim_trope, 0.0, 1.0)

    # Component 2: Show DNA
    all_sg = sorted({g for d in show_dna for g in d["subgenres"]})
    sg2i = {g: idx for idx, g in enumerate(all_sg)}
    sg_mat = np.zeros((N, len(all_sg)), dtype=np.float32)
    for i, d in enumerate(show_dna):
        for g in d["subgenres"]:
            sg_mat[i, sg2i[g]] = 1.0
    sg_idf = np.round(np.log((N + 1.0) / (sg_mat.sum(axis=0) + 1.0)) + 0.5, 3).astype(np.float32)
    sg_tfidf = sg_mat * sg_idf[None, :]
    sg_norms = np.linalg.norm(sg_tfidf, axis=1, keepdims=True)
    sg_norms[sg_norms == 0] = 1.0
    sim_subgenre = (sg_tfidf / sg_norms) @ (sg_tfidf / sg_norms).T

    years = np.array([d["year"] for d in show_dna], dtype=np.float32)
    ratings = np.array([d["rat_int"] / 100.0 for d in show_dna], dtype=np.float32)
    runtimes = np.array([float(d["rt"]) for d in show_dna], dtype=np.float32)

    sim_year = np.exp(-np.abs(years[:, None] - years[None, :]) / 24.0)
    sim_rating = 1.0 - np.abs(ratings[:, None] - ratings[None, :])
    sim_runtime = 1.0 - np.abs(runtimes[:, None] - runtimes[None, :])

    # Creators appearing in >=2 shows (for similarity + explanation)
    creator_counts = Counter()
    for d in show_dna:
        for c in set(x.lower() for x in d["creators"]):
            creator_counts[c] += 1
    shared_creator_names = {}
    for d in show_dna:
        for c in d["creators"]:
            cl = c.lower()
            if creator_counts[cl] >= 2 and cl not in shared_creator_names:
                shared_creator_names[cl] = c
    creator_list = sorted(shared_creator_names.values())
    cr2i = {c.lower(): idx for idx, c in enumerate(creator_list)}
    show_cr_ids = []
    for d in show_dna:
        cids = sorted({cr2i[c.lower()] for c in d["creators"] if c.lower() in cr2i})
        show_cr_ids.append(cids)

    fmt_arr = np.array(FMT_COMPAT_MATRIX, dtype=np.float32)
    f_idxs = np.array([d["fmt_idx"] for d in show_dna], dtype=np.int32)
    sim_fmt = fmt_arr[f_idxs[:, None], f_idxs[None, :]]

    sim_origin = np.zeros((N, N), dtype=np.float32)
    sim_creator = np.zeros((N, N), dtype=np.float32)
    c_sets = [set(d["countries"]) for d in show_dna]
    cr_sets = [set(cids) for cids in show_cr_ids]
    for i in range(N):
        ci, cri = c_sets[i], cr_sets[i]
        for j in range(i, N):
            if ci and c_sets[j]:
                ov = len(ci & c_sets[j]) / len(ci | c_sets[j])
                sim_origin[i, j] = sim_origin[j, i] = ov
            if cri and cr_sets[j] and (cri & cr_sets[j]):
                sim_creator[i, j] = sim_creator[j, i] = 1.0

    sim_dna = (
        0.42 * sim_subgenre +
        0.26 * sim_fmt +
        0.12 * sim_runtime +
        0.10 * sim_rating +
        0.07 * sim_year +
        0.03 * sim_origin
    )

    # Component 3: Co-Watch Graph (compact: keep rec IDs appearing in >=2 shows so 2-hop dot product is exact & tiny!)
    id_to_idx = {s["id"]: i for i, s in enumerate(shows)}
    raw_rec_sets = []
    rec_raw_df = Counter()
    for i, s in enumerate(shows):
        rset = set(s.get("recommendations", []))
        rset.add(s["id"])
        raw_rec_sets.append(rset)
        for rid in rset:
            rec_raw_df[rid] += 1

    # Only rec IDs with df >= 2 can EVER contribute to a 2-hop overlap between two distinct shows!
    kept_rec_ids = sorted(rid for rid, cnt in rec_raw_df.items() if cnt >= 2)
    rec2i = {rid: idx for idx, rid in enumerate(kept_rec_ids)}
    M = len(kept_rec_ids)
    rec_idf = np.round(np.array([math.log((N + 1.0) / (rec_raw_df[rid] + 1.0)) + 0.5 for rid in kept_rec_ids], dtype=np.float32), 3)

    show_rec_compact = []
    rec_mat = np.zeros((N, M), dtype=np.float32)
    for i, rset in enumerate(raw_rec_sets):
        rids = sorted(rec2i[r] for r in rset if r in rec2i)
        show_rec_compact.append(rids)
        for r in rids:
            rec_mat[i, r] = rec_idf[r]
    r_norms = np.linalg.norm(rec_mat, axis=1, keepdims=True)
    r_norms[r_norms == 0] = 1.0
    rec_unit = rec_mat / r_norms
    sim_rec_2hop = rec_unit @ rec_unit.T

    # 1-hop in-catalog recommendations
    sim_rec_1hop = np.zeros((N, N), dtype=np.float32)
    show_r1_list = []
    for i, s in enumerate(shows):
        entries = []
        seen_j = set()
        for pos, rid in enumerate(s.get("recommendations", [])):
            j = id_to_idx.get(rid)
            if j is not None and j != i and j not in seen_j:
                seen_j.add(j)
                w = round(1.0 - 0.03 * pos, 2)
                sim_rec_1hop[i, j] = w
                entries.append([j, int(round(w * 100))])
        show_r1_list.append(entries)

    mutual_1hop = np.minimum(sim_rec_1hop, sim_rec_1hop.T)
    oneway_1hop = np.maximum(sim_rec_1hop, sim_rec_1hop.T)
    sim_rec_dir = 0.65 * mutual_1hop + 0.35 * oneway_1hop
    sim_cowatch_raw = np.clip(0.55 * sim_rec_dir + 0.45 * np.minimum(1.0, sim_rec_2hop * 2.5) + 0.35 * sim_creator, 0.0, 1.0)
    sim_cowatch = sim_cowatch_raw * (0.35 + 0.65 * np.maximum(sim_trope, sim_dna))

    # Component 4: Title-Free Clean Premise Embedding (PCA-64 + int8 quantization + CSLS!)
    print("Encoding title-free premise cards with local all-MiniLM-L6-v2...")
    model = SentenceTransformer("all-MiniLM-L6-v2", local_files_only=True)
    emb384 = model.encode(clean_texts, show_progress_bar=False, normalize_embeddings=True)
    emb_c = emb384 - emb384.mean(axis=0, keepdims=True)

    # Full 384d reference (for fidelity check)
    emb384_unit = emb_c / np.linalg.norm(emb_c, axis=1, keepdims=True)
    sim_emb384_raw = emb384_unit @ emb384_unit.T
    np.fill_diagonal(sim_emb384_raw, -1.0)
    rk384 = np.sort(sim_emb384_raw, axis=1)[:, -10:].mean(axis=1)
    csls384 = 2.0 * sim_emb384_raw - rk384[:, None] - rk384[None, :]
    p5_384, p99_384 = np.percentile(csls384[np.triu_indices(N, 1)], [5, 99.5])
    sim_emb_ref = np.clip((csls384 - p5_384) / (p99_384 - p5_384), 0.0, 1.0)
    np.fill_diagonal(sim_emb_ref, 1.0)

    # Compact 64d PCA + int8 quantized (exact client representation!)
    pca = PCA(n_components=EMB_DIM, random_state=42)
    emb64 = pca.fit_transform(emb_c).astype(np.float32)
    emb64 = emb64 / np.linalg.norm(emb64, axis=1, keepdims=True)
    # Quantize per-row to int8 [-127..127], scaling by max abs of each vector (row norm is ~1, max abs ~0.35-0.55)
    # Even simpler: uniform scale = max_abs(emb64) so cosine dot product needs NO per-row scale factor!
    max_abs = float(np.max(np.abs(emb64)))
    emb_i8 = np.clip(np.round(emb64 / max_abs * 127.0), -127, 127).astype(np.int8)
    # Compute exact cosine using the quantized int8 vectors so client matches Python to floating-point precision!
    emb_q = emb_i8.astype(np.float32)
    emb_q = emb_q / np.linalg.norm(emb_q, axis=1, keepdims=True)
    sim_emb_raw = emb_q @ emb_q.T
    np.fill_diagonal(sim_emb_raw, -1.0)
    emb_rk = np.round(np.sort(sim_emb_raw, axis=1)[:, -10:].mean(axis=1), 4).astype(np.float32)
    sim_emb_csls = 2.0 * sim_emb_raw - emb_rk[:, None] - emb_rk[None, :]
    emb_p5, emb_p99 = [round(float(x), 4) for x in np.percentile(sim_emb_csls[np.triu_indices(N, 1)], [5, 99.5])]
    sim_emb = np.clip((sim_emb_csls - emb_p5) / (emb_p99 - emb_p5), 0.0, 1.0)
    np.fill_diagonal(sim_emb, 1.0)

    # Final hybrid score + gentle hubness penalty
    fmt_gate = np.array(FMT_GATE_MATRIX, dtype=np.float32)[f_idxs][:, f_idxs]
    dom = np.array([bool(set(d["countries"]) & DOMESTIC) for d in show_dna])
    fmt_gate = fmt_gate * np.where(dom[:, None] != dom[None, :], ORIGIN_GATE, 1.0).astype(np.float32)
    # Link signals: franchise family, network, creator
    id_to_i = {s["id"]: i for i, s in enumerate(shows)}
    sim_fam = np.zeros((N, N), dtype=np.float32)
    for fam in FAMILIES:
        ids = [id_to_i[x] for x in fam if x in id_to_i]
        if len(ids) < 2:
            continue
        w = min(1.0, 6.0 / len(ids))
        for a in ids:
            for b in ids:
                if a != b:
                    sim_fam[a, b] = max(sim_fam[a, b], w)
    nets = [s["networks"][0] if s.get("networks") else "" for s in shows]
    net_count = Counter(n for n in nets if n)
    net_w = {n: round(float(1.0 / np.log2(2 + c / 20.0)), 4) for n, c in net_count.items()}
    sim_net = np.zeros((N, N), dtype=np.float32)
    by_net = defaultdict(list)
    for i, n in enumerate(nets):
        if n:
            by_net[n].append(i)
    for n, L in by_net.items():
        sim_net[np.ix_(L, L)] = net_w[n]
    np.fill_diagonal(sim_net, 0.0)
    cr_link = sim_creator.copy()
    np.fill_diagonal(cr_link, 0.0)
    sim_link = LINK_W[0] * sim_fam + LINK_W[1] * sim_net + LINK_W[2] * cr_link

    wt_, wd_, wc_, we_ = COMP_W
    sim_total = (wt_ * sim_trope + wd_ * sim_dna + wc_ * sim_cowatch + we_ * sim_emb + sim_link) * fmt_gate
    sim_total_ref = (wt_ * sim_trope + wd_ * sim_dna + wc_ * sim_cowatch + we_ * sim_emb_ref + sim_link) * fmt_gate

    np.fill_diagonal(sim_total, -999.0)
    hub_pen = np.round(np.sort(sim_total, axis=1)[:, -15:].mean(axis=1), 4).astype(np.float32)
    sim_final = sim_total - 0.15 * (hub_pen[:, None] + hub_pen[None, :])
    np.fill_diagonal(sim_final, 999.0)

    np.fill_diagonal(sim_total_ref, -999.0)
    hub_pen_ref = np.sort(sim_total_ref, axis=1)[:, -15:].mean(axis=1)
    sim_final_ref = sim_total_ref - 0.15 * (hub_pen_ref[:, None] + hub_pen_ref[None, :])
    np.fill_diagonal(sim_final_ref, 999.0)

    # Verify fidelity of PCA-64 int8 vs full 384d!
    iu = np.triu_indices(N, 1)
    corr = float(np.corrcoef(sim_final[iu], sim_final_ref[iu])[0, 1])
    top10_overlap = []
    for i in range(N):
        t10_q = set(np.argsort(-sim_final[i])[1:11])
        t10_r = set(np.argsort(-sim_final_ref[i])[1:11])
        top10_overlap.append(len(t10_q & t10_r) / 10.0)
    print(f"PCA-{EMB_DIM} int8 fidelity vs 384d: Pearson r = {corr:.5f}, avg Top-10 overlap = {np.mean(top10_overlap)*100:.1f}%")

    # 4. Export compact JSON
    emb_b64 = base64.b64encode(emb_i8.tobytes()).decode("ascii")
    out_shows = []
    for i, s in enumerate(shows):
        d = show_dna[i]
        tp_ids, tp_wts = show_trope_pairs[i]
        net = s["networks"][0] if s.get("networks") else ""
        # Short display genres (up to 3)
        gn = s["genres"][:3]
        cast = s.get("cast", [])[:3]
        out_shows.append({
            "id": s["id"],
            "t": s["title"],
            "y": d["year"],
            "s": s.get("number_of_seasons") or 0,
            "n": net,
            "gn": gn,
            "ca": cast,
            "f": d["fmt_idx"],
            "rt": d["rt"],
            "r": d["rat_int"],
            "co": d["countries"][:2],
            "sg": [sg2i[g] for g in d["subgenres"]],
            "cr": show_cr_ids[i],
            "tp": tp_ids,
            "tw": tp_wts,
            "mj": [int(ti) for ti in tp_ids if major_mat[i, ti] > 0],
            "rc": show_rec_compact[i],
            "r1": show_r1_list[i],
            "fm": [[int(j), int(round(float(sim_fam[i, j]) * 100))] for j in np.nonzero(sim_fam[i])[0]],
        })

    payload = {
        "v": 2,
        "dailyLimit": DAILY_LIMIT,
        "schedule": build_schedule(out_shows, show_dna),
        "tropes": [t[0] for t in TROPES],
        "tropeGroups": [t[1] for t in TROPES],
        "tropeIdf": [round(float(x), 3) for x in trope_idf],
        "tropeMedNorm": trope_med_norm,
        "tropeNormB": trope_norm_b,
        "formats": FORMAT_LABELS,
        "fmtCompat": FMT_COMPAT_MATRIX,
        "fmtGate": FMT_GATE_MATRIX,
        "levelW": list(TROPE_LEVEL_W),
        "compW": list(COMP_W),
        "linkW": list(LINK_W),
        "originGate": ORIGIN_GATE,
        "famSteps": list(FAM_STEPS),
        "domestic": sorted(DOMESTIC),
        "netW": net_w,
        "effMedNorm": round(eff_med, 4),
        "subgenres": all_sg,
        "sgIdf": [round(float(x), 3) for x in sg_idf],
        "creators": creator_list,
        "recIdf": [round(float(x), 3) for x in rec_idf],
        "embDim": EMB_DIM,
        "embP5": emb_p5,
        "embP99": emb_p99,
        "embB64": emb_b64,
        "embRk": [round(float(x), 4) for x in emb_rk],
        "hubPen": [round(float(x), 4) for x in hub_pen],
        "shows": out_shows,
    }

    with open(out_json, "w") as f:
        json.dump(payload, f, separators=(",", ":"), ensure_ascii=False)

    size_kb = os.path.getsize(out_json) / 1024.0
    print(f"Wrote {out_json} ({size_kb:.1f} KB raw, {size_kb/1024:.2f} MB)")

    # Print sample daily puzzles (Day 1..15) using prime stride 499 + offset
    print("\nSample Daily Puzzles (formula: ((day - 1) * 499 + 19) % 730):")
    for day in range(1, 16):
        idx = ((day - 1) * 499 + 19) % DAILY_LIMIT
        sh = out_shows[idx]
        t_sample = [TROPES[ti][0] for ti in sh["tp"][:4]]
        print(f"  Day #{day:2d} -> [{idx:3d}] {sh['t']:<32} ({sh['y']}, {sh['n'] or '?'}) tropes={t_sample}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-cache", nargs=2, metavar=("TMDB_JSON", "WIKI_JSON"), required=True)
    parser.add_argument("--out", default=OUT_JSON, help="Output JSON path (default: jsons/troped_data.json)")
    args = parser.parse_args()
    build(args.from_cache[0], args.from_cache[1], out_json=args.out)
