"""
Extensions and TMDB-cache extractors for Hollywood Connections (puzzleFactory_new.py).

Keeps all new holistically objective categories, specialty one-off actors, reveal role
explanations, TV hand-tiers, franchise anchors, and TMDB .cache/ extractors cleanly
separated from buildUniverse.py's AST inspection of HAND in puzzleFactory_new.py.
"""
import json
import os
import re
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.path.join(HERE, ".cache")

# Actors excluded from appearing on any puzzle board
EXCLUDED_ACTORS = {
    "Bill Cosby",
    "Kevin Spacey",
    "Jeffrey Jones",
    "Cuba Gooding Jr.",
    "Russell Brand",
    "Mel Gibson",
}

# ==========================================
# 1. ADDITIONAL SPECIALTY / ONE-OFF ACTORS
# All TMDB profile_paths verified directly against local .cache/ and actor_universe.csv.
# ==========================================
EXTRA_SPECIALTY = [
    # Royalty in the Name
    dict(name="Winston Duke", profile_path="/MhBiZbryibwuoEtPL9Ns8pYHC1.jpg", first_name="Winston", last_name="Duke", initials="WD"),
    # Played James Bond
    dict(name="Roger Moore", profile_path="/qUjeguNlZzpwh2bGUwEq2n2GNPx.jpg", first_name="Roger", last_name="Moore", initials="RM"),
    dict(name="Timothy Dalton", profile_path="/rKYQd6ihqWiOaCHEDrvgV2VPtAo.jpg", first_name="Timothy", last_name="Dalton", initials="TD"),
    # Played Superman / Lex Luthor
    dict(name="Christopher Reeve", profile_path="/vAGrPf3ajy6OVE3FhgABynZfybP.jpg", first_name="Christopher", last_name="Reeve", initials="CR"),
    dict(name="Brandon Routh", profile_path="/iPonANuyk3eOHjADqd4h9sBwvX1.jpg", first_name="Brandon", last_name="Routh", initials="BR"),
    dict(name="David Corenswet", profile_path="/yoQxpUPt3le9zY4Sab3g2ANy4CE.jpg", first_name="David", last_name="Corenswet", initials="DC"),
    dict(name="Tom Welling", profile_path="/iLyXgCimAWNHSjkTXb7e5KgcMWh.jpg", first_name="Tom", last_name="Welling", initials="TW"),
    dict(name="Michael Rosenbaum", profile_path="/ymiZjRwcS3gcCtsfv4w3GjRc2yc.jpg", first_name="Michael", last_name="Rosenbaum", initials="MR"),
    # Played the Hulk
    dict(name="Lou Ferrigno", profile_path="/obTtRrm8EbDzuiKpLjAd9s1i9v5.jpg", first_name="Lou", last_name="Ferrigno", initials="LF"),
    # EGOT Winners (also wired into Grammy/Tony/Oscar/Musical/Directed extras)
    dict(name="Mel Brooks", profile_path="/c21qNcMJlHnRolfhQhZOVacjtwI.jpg", first_name="Mel", last_name="Brooks", initials="MB"),
    dict(name="Audrey Hepburn", profile_path="/wg3RRHA5jV755dV0ksQ9g0Nc2xE.jpg", first_name="Audrey", last_name="Hepburn", initials="AH"),
    dict(name="Jennifer Hudson", profile_path="/4wpTUqEjHYjDMj0Fv6BvfjeIS1H.jpg", first_name="Jennifer", last_name="Hudson", initials="JH"),
    dict(name="John Legend", profile_path="/cCv0YBy2YFFWp9h3kvNPmwWwrCD.jpg", first_name="John", last_name="Legend", initials="JL"),
    # New Exact-4 Squads
    dict(name="Alan Ruck", profile_path="/hj7CuWinT12hMKjRhSO4XEMVq7w.jpg", first_name="Alan", last_name="Ruck", initials="AR"),
    dict(name="Phyllis Smith", profile_path="/h9w9pQbiderRWAC2mi7spjzuIGz.jpg", first_name="Phyllis", last_name="Smith", initials="PS"),
    dict(name="Michael Palin", profile_path="/gWz8S2FEUEm1f3LQrN8cSUjnfhu.jpg", first_name="Michael", last_name="Palin", initials="MP"),
    dict(name="Terry Gilliam", profile_path="/7qBkaXxANmnb6hqQCBc4iWqXEL6.jpg", first_name="Terry", last_name="Gilliam", initials="TG"),
    dict(name="Lea Thompson", profile_path="/85E9NTEfkRdUdK4kTrrnk5of25w.jpg", first_name="Lea", last_name="Thompson", initials="LT",
         movie_credits="Back to the Future|Back to the Future Part II|Back to the Future Part III"),
    dict(name="Thomas F. Wilson", profile_path="/mVhm65ZVBIRIptWGiMIvoUy0Khi.jpg", first_name="Thomas", last_name="Wilson", initials="TFW",
         movie_credits="Back to the Future|Back to the Future Part II|Back to the Future Part III"),
    dict(name="Glenn Howerton", profile_path="/r3KJd0Ea7lyrAHWl2Ww8lMh29hx.jpg", first_name="Glenn", last_name="Howerton", initials="GH"),
    dict(name="Rob McElhenney", profile_path="/gcep3ItyxaZ3ljH1IS6Lfkm8IAs.jpg", first_name="Rob", last_name="McElhenney", initials="RM"),
    dict(name="Kaitlin Olson", profile_path="/z84SKRCVl9zPhP9AINVS8Bx8dRO.jpg", first_name="Kaitlin", last_name="Olson", initials="KO"),
    dict(name="Jeremy Allen White", profile_path="/pXRADDRhprgaQ4Bri44NH3bYeu6.jpg", first_name="Jeremy", last_name="White", initials="JAW"),
    dict(name="Ayo Edebiri", profile_path="/wrqYWaAmVPM2yueEEQUtMo6kCp2.jpg", first_name="Ayo", last_name="Edebiri", initials="AE"),
    dict(name="Abby Elliott", profile_path="/v7h08EsTce2pLHkZiaFe1QRuYbU.jpg", first_name="Abby", last_name="Elliott", initials="AE"),
]

# Specialty-backed hand groups allowed to include multiple restricted specialty actors
# (treated like heavy squads: never paired with other restricted actors on the same board).
SPECIALTY_GROUPS = {
    "Played James Bond",
    "Played Superman",
    "Played Lex Luthor",
    "Played the Hulk",
    "EGOT Winners",
    "Royalty in the Name",
    "In a Back to the Future Movie",
}

# ==========================================
# 2. HAND-TIERED TV SHOWS (replaces raw TMDB vote bucketing)
# ==========================================
TV_TIER = {
    # Yellow (0): giant household ensembles
    "Friends": 0, "The Office": 0, "Game of Thrones": 0, "Breaking Bad": 0, "Stranger Things": 0,
    "The Big Bang Theory": 0, "Modern Family": 0, "Grey's Anatomy": 0, "Parks and Recreation": 0,
    "How I Met Your Mother": 0, "The Sopranos": 0, "The Fresh Prince of Bel-Air": 0,
    "Cheers": 0, "Frasier": 0, "The Walking Dead": 0, "Everybody Loves Raymond": 0,
    # Green (1): major well-known hits
    "Lost": 1, "House": 1, "New Girl": 1, "Community": 1, "Arrested Development": 1,
    "Brooklyn Nine-Nine": 1, "The Good Place": 1, "Gilmore Girls": 1, "ER": 1,
    "Desperate Housewives": 1, "30 Rock": 1, "Mad Men": 1, "Succession": 1, "The Boys": 1,
    "Ted Lasso": 1, "Law & Order: Special Victims Unit": 1, "That '70s Show": 1,
    "Gossip Girl": 1, "Euphoria": 1, "Wednesday": 1, "This Is Us": 1, "Pretty Little Liars": 1,
    # Blue (2): prestige, cable, or streaming ensembles
    "Westworld": 2, "Big Little Lies": 2, "Better Call Saul": 2, "House of Cards": 2,
    "Severance": 2, "Yellowstone": 2, "The Wire": 2, "The West Wing": 2, "WandaVision": 2,
    "Hawkeye": 2, "Silo": 2, "Tulsa King": 2, "The Pacific": 2,
    # Purple (3): deeper cut
    "Fear the Walking Dead": 3,
}

# ==========================================
# 3. REVEAL ROLE BACKFILLS FOR EXISTING HAND GROUPS
# ==========================================
EXISTING_ROLES_BACKFILL = {
    "Best Actor Oscar Winners": {
        "Adrien Brody": "The Pianist", "Al Pacino": "Scent of a Woman", "Anthony Hopkins": "The Silence of the Lambs",
        "Ben Kingsley": "Gandhi", "Brendan Fraser": "The Whale", "Casey Affleck": "Manchester by the Sea",
        "Cillian Murphy": "Oppenheimer", "Colin Firth": "The King's Speech", "Daniel Day-Lewis": "There Will Be Blood",
        "Denzel Washington": "Training Day", "Dustin Hoffman": "Rain Man", "Eddie Redmayne": "The Theory of Everything",
        "F. Murray Abraham": "Amadeus", "Forest Whitaker": "The Last King of Scotland", "Gary Oldman": "Darkest Hour",
        "Gene Hackman": "The French Connection", "Geoffrey Rush": "Shine", "Jack Nicholson": "One Flew Over the Cuckoo's Nest",
        "Jamie Foxx": "Ray", "Jeff Bridges": "Crazy Heart", "Jeremy Irons": "Reversal of Fortune",
        "Joaquin Phoenix": "Joker", "Jon Voight": "Coming Home", "Kevin Spacey": "American Beauty",
        "Leonardo DiCaprio": "The Revenant", "Marlon Brando": "The Godfather", "Matthew McConaughey": "Dallas Buyers Club",
        "Michael Douglas": "Wall Street", "Nicolas Cage": "Leaving Las Vegas", "Paul Newman": "The Color of Money",
        "Philip Seymour Hoffman": "Capote", "Rami Malek": "Bohemian Rhapsody", "Richard Dreyfuss": "The Goodbye Girl",
        "Robert De Niro": "Raging Bull", "Robert Duvall": "Tender Mercies", "Russell Crowe": "Gladiator",
        "Sean Penn": "Mystic River", "Tom Hanks": "Forrest Gump", "Will Smith": "King Richard",
        "William Hurt": "Kiss of the Spider Woman",
    },
    "Best Actress Oscar Winners": {
        "Brie Larson": "Room", "Cate Blanchett": "Blue Jasmine", "Charlize Theron": "Monster",
        "Diane Keaton": "Annie Hall", "Ellen Burstyn": "Alice Doesn't Live Here Anymore", "Emma Stone": "La La Land",
        "Emma Thompson": "Howards End", "Frances McDormand": "Fargo", "Gwyneth Paltrow": "Shakespeare in Love",
        "Halle Berry": "Monster's Ball", "Helen Mirren": "The Queen", "Hilary Swank": "Million Dollar Baby",
        "Holly Hunter": "The Piano", "Jennifer Lawrence": "Silver Linings Playbook",
        "Jessica Chastain": "The Eyes of Tammy Faye", "Jodie Foster": "The Silence of the Lambs",
        "Julia Roberts": "Erin Brockovich", "Julianne Moore": "Still Alice", "Julie Andrews": "Mary Poppins",
        "Kate Winslet": "The Reader", "Kathy Bates": "Misery", "Maggie Smith": "The Prime of Miss Jean Brodie",
        "Marion Cotillard": "La Vie en Rose", "Meryl Streep": "Sophie's Choice",
        "Michelle Yeoh": "Everything Everywhere All at Once", "Natalie Portman": "Black Swan",
        "Nicole Kidman": "The Hours", "Olivia Colman": "The Favourite", "Reese Witherspoon": "Walk the Line",
        "Renée Zellweger": "Judy", "Sally Field": "Norma Rae", "Sandra Bullock": "The Blind Side",
        "Susan Sarandon": "Dead Man Walking",
    },
    "Best Supporting Actor Oscar Winners": {
        "Heath Ledger": "The Dark Knight", "Christoph Waltz": "Inglourious Basterds", "J.K. Simmons": "Whiplash",
        "Mahershala Ali": "Moonlight", "Brad Pitt": "Once Upon a Time in Hollywood", "Robert Downey Jr.": "Oppenheimer",
        "Sam Rockwell": "Three Billboards", "Kieran Culkin": "A Real Pain", "Christian Bale": "The Fighter",
        "Javier Bardem": "No Country for Old Men", "Jared Leto": "Dallas Buyers Club",
        "Morgan Freeman": "Million Dollar Baby", "Tommy Lee Jones": "The Fugitive", "Cuba Gooding Jr.": "Jerry Maguire",
        "Joe Pesci": "GoodFellas", "Robin Williams": "Good Will Hunting",
    },
    "Best Supporting Actress Oscar Winners": {
        "Anne Hathaway": "Les Misérables", "Viola Davis": "Fences", "Lupita Nyong'o": "12 Years a Slave",
        "Octavia Spencer": "The Help", "Penélope Cruz": "Vicky Cristina Barcelona",
        "Angelina Jolie": "Girl, Interrupted", "Jamie Lee Curtis": "Everything Everywhere All at Once",
        "Laura Dern": "Marriage Story", "Allison Janney": "I, Tonya", "Whoopi Goldberg": "Ghost",
        "Catherine Zeta-Jones": "Chicago",
    },
    "Has a Famous Acting Sibling": {
        "Owen Wilson": "Luke Wilson", "Luke Wilson": "Owen Wilson",
        "Chris Hemsworth": "Liam Hemsworth", "Liam Hemsworth": "Chris Hemsworth",
        "Jake Gyllenhaal": "Maggie Gyllenhaal", "Maggie Gyllenhaal": "Jake Gyllenhaal",
        "Casey Affleck": "Ben Affleck", "Ben Affleck": "Casey Affleck",
        "Dave Franco": "James Franco", "James Franco": "Dave Franco",
        "Bill Skarsgård": "Alexander Skarsgård", "Alexander Skarsgård": "Bill Skarsgård",
        "Elle Fanning": "Dakota Fanning", "Dakota Fanning": "Elle Fanning",
        "Rooney Mara": "Kate Mara", "Kate Mara": "Rooney Mara",
        "Charlie Sheen": "Emilio Estevez", "John Cusack": "Joan Cusack",
        "Joan Cusack": "John Cusack", "Marlon Wayans": "Shawn / Damon Wayans",
    },
    "Played a Batman Villain": {
        "Heath Ledger": "Joker", "Jack Nicholson": "Joker", "Joaquin Phoenix": "Joker",
        "Jared Leto": "Joker", "Tom Hardy": "Bane", "Cillian Murphy": "Scarecrow",
        "Danny DeVito": "Penguin", "Colin Farrell": "Penguin", "Jim Carrey": "Riddler",
        "Paul Dano": "Riddler", "Tommy Lee Jones": "Two-Face", "Aaron Eckhart": "Two-Face",
        "Arnold Schwarzenegger": "Mr. Freeze", "Uma Thurman": "Poison Ivy",
        "Liam Neeson": "Ra's al Ghul", "Margot Robbie": "Harley Quinn",
    },
    "Played a Bond Villain": {
        "Javier Bardem": "Skyfall", "Christoph Waltz": "Spectre", "Mads Mikkelsen": "Casino Royale",
        "Rami Malek": "No Time to Die", "Sean Bean": "GoldenEye", "Christopher Walken": "A View to a Kill",
        "Christopher Lee": "The Man with the Golden Gun", "Jonathan Pryce": "Tomorrow Never Dies",
        "Famke Janssen": "GoldenEye",
    },
    "Bond Girls": {
        "Halle Berry": "Die Another Day", "Eva Green": "Casino Royale", "Léa Seydoux": "Spectre",
        "Ana de Armas": "No Time to Die", "Rosamund Pike": "Die Another Day",
        "Michelle Yeoh": "Tomorrow Never Dies", "Olga Kurylenko": "Quantum of Solace",
        "Gemma Arterton": "Quantum of Solace", "Monica Bellucci": "Spectre", "Kim Basinger": "Never Say Never Again",
    },
    "Played the President": {
        "Harrison Ford": "Air Force One", "Morgan Freeman": "Deep Impact", "Bill Pullman": "Independence Day",
        "Michael Douglas": "The American President", "Jamie Foxx": "White House Down", "Kevin Kline": "Dave",
        "Jack Nicholson": "Mars Attacks!", "Terry Crews": "Idiocracy", "Daniel Day-Lewis": "Lincoln",
        "Josh Brolin": "W.", "Anthony Hopkins": "Nixon", "Aaron Eckhart": "Olympus Has Fallen",
        "Martin Sheen": "The West Wing", "Kevin Spacey": "House of Cards", "Julia Louis-Dreyfus": "Veep",
        "Robin Williams": "Night at the Museum",
    },
    "Played a Boxer": {
        "Sylvester Stallone": "Rocky", "Robert De Niro": "Raging Bull", "Hilary Swank": "Million Dollar Baby",
        "Mark Wahlberg": "The Fighter", "Christian Bale": "The Fighter", "Will Smith": "Ali",
        "Russell Crowe": "Cinderella Man", "Michael B. Jordan": "Creed", "Jake Gyllenhaal": "Southpaw",
        "Denzel Washington": "The Hurricane", "Brad Pitt": "Snatch", "Carl Weathers": "Rocky",
        "Dolph Lundgren": "Rocky IV",
    },
    "Played a Sports Coach": {
        "Denzel Washington": "Remember the Titans", "Al Pacino": "Any Given Sunday", "Gene Hackman": "Hoosiers",
        "Jason Sudeikis": "Ted Lasso", "Kyle Chandler": "Friday Night Lights", "Samuel L. Jackson": "Coach Carter",
        "Kurt Russell": "Miracle", "Will Ferrell": "Kicking & Screaming", "Philip Seymour Hoffman": "Moneyball",
    },
    "Played a Real Musician": {
        "Rami Malek": "Freddie Mercury", "Taron Egerton": "Elton John", "Joaquin Phoenix": "Johnny Cash",
        "Reese Witherspoon": "June Carter", "Jamie Foxx": "Ray Charles", "Chadwick Boseman": "James Brown",
        "Marion Cotillard": "Édith Piaf", "Renée Zellweger": "Judy Garland", "Val Kilmer": "Jim Morrison",
        "Timothée Chalamet": "Bob Dylan", "Bradley Cooper": "Leonard Bernstein", "Jennifer Lopez": "Selena",
        "Angela Bassett": "Tina Turner", "Viola Davis": "Ma Rainey", "Edward Norton": "Pete Seeger",
    },
    "Played an Astronaut": {
        "Tom Hanks": "Apollo 13", "Kevin Bacon": "Apollo 13", "Bill Paxton": "Apollo 13",
        "Gary Sinise": "Apollo 13", "Ryan Gosling": "First Man", "Matt Damon": "The Martian",
        "Jessica Chastain": "The Martian", "Sandra Bullock": "Gravity", "George Clooney": "Gravity",
        "Matthew McConaughey": "Interstellar", "Anne Hathaway": "Interstellar",
        "Bruce Willis": "Armageddon", "Ben Affleck": "Armageddon",
    },
    "Played a TV Doctor": {
        "Hugh Laurie": "House", "Ellen Pompeo": "Grey's Anatomy", "Patrick Dempsey": "Grey's Anatomy",
        "Sandra Oh": "Grey's Anatomy", "George Clooney": "ER", "Freddie Highmore": "The Good Doctor",
        "Neil Patrick Harris": "Doogie Howser, M.D.", "Alan Alda": "M*A*S*H", "Omar Epps": "House",
        "Lisa Edelstein": "House", "Jesse Spencer": "House", "Justin Chambers": "Grey's Anatomy",
        "Chandra Wilson": "Grey's Anatomy", "Robert Sean Leonard": "House",
        "Jennifer Morrison": "House", "Olivia Wilde": "House",
    },
    "Played the Devil": {
        "Al Pacino": "The Devil's Advocate", "Robert De Niro": "Angel Heart", "Harvey Keitel": "Little Nicky",
        "Jack Nicholson": "The Witches of Eastwick", "Peter Stormare": "Constantine",
    },
    "Played Jesus": {
        "Willem Dafoe": "The Last Temptation of Christ", "Jim Caviezel": "The Passion of the Christ",
        "Ewan McGregor": "Last Days in the Desert", "Max von Sydow": "The Greatest Story Ever Told",
    },
    "Played Dr. Watson": {
        "Jude Law": "Sherlock Holmes", "Martin Freeman": "Sherlock",
        "Lucy Liu": "Elementary", "John C. Reilly": "Holmes & Watson",
    },
    "Played Elvis Presley": {
        "Jacob Elordi": "Priscilla", "Kurt Russell": "Elvis (1979)",
        "Jonathan Rhys Meyers": "Elvis (2005)", "Michael Shannon": "Elvis & Nixon",
    },
    "Played James Bond": {
        "Daniel Craig": "Casino Royale", "Pierce Brosnan": "GoldenEye", "Sean Connery": "Dr. No",
        "Roger Moore": "Live and Let Die", "Timothy Dalton": "The Living Daylights",
    },
    "Played Superman": {
        "Henry Cavill": "Man of Steel", "Christopher Reeve": "Superman (1978)",
        "Brandon Routh": "Superman Returns", "David Corenswet": "Superman (2025)",
        "Tom Welling": "Smallville",
    },
    "Played the Hulk": {
        "Mark Ruffalo": "The Avengers", "Edward Norton": "The Incredible Hulk",
        "Eric Bana": "Hulk (2003)", "Lou Ferrigno": "The Incredible Hulk (TV)",
    },
    "Played Spider-Man": {
        "Tobey Maguire": "Spider-Man (2002)", "Andrew Garfield": "The Amazing Spider-Man",
        "Tom Holland": "Spider-Man: Homecoming", "Jake Johnson": "Into the Spider-Verse",
    },
    "Played Batman": {
        "Christian Bale": "The Dark Knight", "Robert Pattinson": "The Batman",
        "Ben Affleck": "Batman v Superman", "Michael Keaton": "Batman (1989)",
        "George Clooney": "Batman & Robin", "Val Kilmer": "Batman Forever",
    },
    "Played the Joker": {
        "Heath Ledger": "The Dark Knight", "Joaquin Phoenix": "Joker",
        "Jack Nicholson": "Batman (1989)", "Jared Leto": "Suicide Squad",
    },
    "Played Catwoman": {
        "Michelle Pfeiffer": "Batman Returns", "Anne Hathaway": "The Dark Knight Rises",
        "Zoë Kravitz": "The Batman", "Halle Berry": "Catwoman",
    },
    "Played Lex Luthor": {
        "Gene Hackman": "Superman (1978)", "Michael Rosenbaum": "Smallville",
        "Jesse Eisenberg": "Batman v Superman", "Nicholas Hoult": "Superman (2025)",
    },
    "Played Sherlock Holmes": {
        "Robert Downey Jr.": "Sherlock Holmes", "Benedict Cumberbatch": "Sherlock",
        "Henry Cavill": "Enola Holmes", "Ian McKellen": "Mr. Holmes", "Will Ferrell": "Holmes & Watson",
    },
    "Played Robin Hood": {
        "Taron Egerton": "Robin Hood (2018)", "Russell Crowe": "Robin Hood (2010)",
        "Kevin Costner": "Prince of Thieves", "Cary Elwes": "Men in Tights", "Sean Connery": "Robin and Marian",
    },
    "Played Jack Ryan": {
        "John Krasinski": "Jack Ryan", "Chris Pine": "Shadow Recruit",
        "Ben Affleck": "The Sum of All Fears", "Harrison Ford": "Patriot Games",
        "Alec Baldwin": "The Hunt for Red October",
    },
    "Basketball Movie Stars": {
        "Shaquille O'Neal": "Blue Chips",
    },
}

# Family key for Has a Famous Acting Sibling so no two siblings from the same family ever pair
SIBLING_FAMILY = {
    "Owen Wilson": "Wilson", "Luke Wilson": "Wilson",
    "Chris Hemsworth": "Hemsworth", "Liam Hemsworth": "Hemsworth",
    "Jake Gyllenhaal": "Gyllenhaal", "Maggie Gyllenhaal": "Gyllenhaal",
    "Casey Affleck": "Affleck", "Ben Affleck": "Affleck",
    "Dave Franco": "Franco", "James Franco": "Franco",
    "Bill Skarsgård": "Skarsgård", "Alexander Skarsgård": "Skarsgård",
    "Elle Fanning": "Fanning", "Dakota Fanning": "Fanning",
    "Rooney Mara": "Mara", "Kate Mara": "Mara",
    "John Cusack": "Cusack", "Joan Cusack": "Cusack",
    "Charlie Sheen": "Estevez", "Marlon Wayans": "Wayans",
}

# ==========================================
# 4. PATCHES TO EXISTING HAND LISTS (missing extras, revived picks, wizard fix)
# ==========================================
EXISTING_EXTRA_ADDITIONS = {
    "Played a TV Doctor": [
        "Zach Braff", "Donald Faison", "Sarah Chalke", "John C. McGinley",
        "Noah Wyle", "Anthony Edwards", "Eriq La Salle", "Julianna Margulies",
        "Maura Tierney", "Goran Višnjić", "Ming-Na Wen", "Linda Cardellini",
        "Richard Schiff", "Mads Mikkelsen", "Laurence Fishburne", "Ken Jeong",
        "Mindy Kaling", "Kelsey Grammer", "David Hyde Pierce", "Jane Leeves",
        "Lorraine Bracco", "Matthew Fox", "Matt Smith", "David Cross",
        "Amber Tamblyn", "Zach Galifianakis",
    ],
    "SNL Cast Members": [
        "Chevy Chase", "Tracy Morgan", "Kate McKinnon", "Leslie Jones",
        "Anthony Michael Hall", "Abby Elliott",
    ],
    "Has a Twin": ["Eva Green", "Giovanni Ribisi"],
    "Knighted or Made a Dame": ["Kristin Scott Thomas", "Sam Neill"],
    "Best Actor Oscar Winners": ["Alec Guinness"],
    "Best Actress Oscar Winners": ["Cher", "Audrey Hepburn"],
    "Best Supporting Actress Oscar Winners": ["Jennifer Hudson"],
    "Sang in a Movie Musical": ["Jennifer Hudson", "Audrey Hepburn"],
    "Also Directed Movies": ["Mel Brooks", "Terry Gilliam"],
    "Played a Princess": ["Audrey Hepburn"],
    "Rom-Com Icons": ["Audrey Hepburn"],
    "Played James Bond": ["George Lazenby"],
    "Played Superman": ["Nicolas Cage", "Dean Cain", "Tyler Hoechlin"],
    "Played Lex Luthor": ["Clancy Brown"],
    "Played the Hulk": ["Bill Bixby"],
    "Played a Batman Villain": ["Barry Keoghan", "John Turturro", "Tom Wilkinson", "Mark Strong"],
    "In a Marvel Cinematic Universe Movie": ["Winston Duke"],
    "In the TV show 'The Office'": ["Phyllis Smith"],
}

# Override picks on revived / fixed HAND lists
EXISTING_PICKS_OVERRIDE = {
    "Played James Bond": ["Daniel Craig", "Pierce Brosnan", "Sean Connery", "Roger Moore", "Timothy Dalton"],
    "Played Superman": ["Henry Cavill", "Christopher Reeve", "Brandon Routh", "David Corenswet", "Tom Welling"],
    "Played Lex Luthor": ["Gene Hackman", "Michael Rosenbaum", "Jesse Eisenberg", "Nicholas Hoult"],
    "Played the Hulk": ["Mark Ruffalo", "Edward Norton", "Eric Bana", "Lou Ferrigno"],
    "Played a Wizard": [
        "Daniel Radcliffe", "Rupert Grint", "Ian McKellen", "Michael Gambon", "Richard Harris", "Jude Law",
        "Benedict Cumberbatch", "Nicolas Cage", "James Franco", "Jeff Goldblum",
    ],
    "Famously Played an 'Elizabeth'": [
        "Keira Knightley", "Helen Mirren", "Olivia Colman", "Cate Blanchett", "Imelda Staunton",
        "Jennifer Ehle", "Amanda Seyfried", "Tina Fey",
    ],
}

EXISTING_ROLES_OVERRIDE = {
    "Played a Wizard": {
        "Daniel Radcliffe": "Harry Potter", "Rupert Grint": "Harry Potter", "Ian McKellen": "Lord of the Rings",
        "Richard Harris": "Harry Potter", "Michael Gambon": "Harry Potter", "Jude Law": "Harry Potter",
        "Benedict Cumberbatch": "Doctor Strange", "Nicolas Cage": "The Sorcerer's Apprentice",
        "James Franco": "Oz the Great and Powerful", "Jeff Goldblum": "Wicked",
    },
    "Famously Played an 'Elizabeth'": {
        "Keira Knightley": "Swann", "Cate Blanchett": "Queen Elizabeth", "Helen Mirren": "Queen Elizabeth",
        "Olivia Colman": "Queen Elizabeth", "Imelda Staunton": "Queen Elizabeth",
        "Jennifer Ehle": "Bennet", "Amanda Seyfried": "Holmes", "Tina Fey": "Liz Lemon",
    },
}

# ==========================================
# 5. NEW CURATED / OBJECTIVE HAND CATEGORIES (ALL GRILLED & APPROVED)
# ==========================================
def build_new_hand(nationality_extras_fn):
    return {
        # ---- Batch 1: Awards & Milestones (other)
        "SNL Five-Timers Club": dict(
            family="career", diff=0.72,
            picks=[
                "Tom Hanks", "Steve Martin", "Alec Baldwin", "John Goodman", "Christopher Walken",
                "Chevy Chase", "Danny DeVito", "Drew Barrymore", "Tina Fey", "Scarlett Johansson",
                "Melissa McCarthy", "Dwayne Johnson", "Ben Affleck", "Jonah Hill", "Will Ferrell",
                "Bill Murray", "Woody Harrelson", "Paul Rudd", "Emma Stone", "Justin Timberlake",
                "Kristen Wiig",
            ],
            extra=["Candice Bergen", "Buck Henry", "Elliott Gould", "Paul Simon", "Martin Short", "John Mulaney"],
        ),
        "Won an Oscar for Playing a Real Person": dict(
            family="award", diff=0.55,
            picks=[
                "Rami Malek", "Cillian Murphy", "Jamie Foxx", "Gary Oldman", "Daniel Day-Lewis",
                "Helen Mirren", "Meryl Streep", "Eddie Redmayne", "Colin Firth", "Reese Witherspoon",
                "Charlize Theron", "Renée Zellweger", "Will Smith", "Julia Roberts", "Sandra Bullock",
                "Robert De Niro", "Ben Kingsley", "Sean Penn", "Forest Whitaker", "Matthew McConaughey",
                "Marion Cotillard", "Jessica Chastain", "Philip Seymour Hoffman", "Mahershala Ali",
                "Christian Bale", "Allison Janney", "Nicole Kidman", "Geoffrey Rush", "Cate Blanchett",
                "Mark Rylance",
            ],
            roles={
                "Rami Malek": "Freddie Mercury", "Cillian Murphy": "Oppenheimer", "Jamie Foxx": "Ray Charles",
                "Gary Oldman": "Winston Churchill", "Daniel Day-Lewis": "Abraham Lincoln",
                "Helen Mirren": "Queen Elizabeth II", "Meryl Streep": "Margaret Thatcher",
                "Eddie Redmayne": "Stephen Hawking", "Colin Firth": "King George VI",
                "Reese Witherspoon": "June Carter", "Charlize Theron": "Aileen Wuornos",
                "Renée Zellweger": "Judy Garland", "Will Smith": "Richard Williams",
                "Julia Roberts": "Erin Brockovich", "Sandra Bullock": "Leigh Anne Tuohy",
                "Robert De Niro": "Jake LaMotta", "Ben Kingsley": "Gandhi", "Sean Penn": "Harvey Milk",
                "Forest Whitaker": "Idi Amin", "Matthew McConaughey": "Ron Woodroof",
                "Marion Cotillard": "Édith Piaf", "Jessica Chastain": "Tammy Faye Bakker",
                "Philip Seymour Hoffman": "Truman Capote", "Mahershala Ali": "Don Shirley",
                "Christian Bale": "Dicky Eklund", "Allison Janney": "LaVona Golden",
                "Nicole Kidman": "Virginia Woolf", "Geoffrey Rush": "David Helfgott",
                "Cate Blanchett": "Katharine Hepburn", "Mark Rylance": "Rudolf Abel",
            },
            extra=[
                "F. Murray Abraham", "Adrien Brody", "Joaquin Phoenix", "Jared Leto", "Jim Broadbent",
                "Daniel Kaluuya", "Sam Rockwell", "Melissa Leo", "Marcia Gay Harden", "Sissy Spacek",
                "Denzel Washington", "George Clooney", "Chris Cooper", "Jennifer Connelly", "Martin Landau",
                "Robert Downey Jr.", "Salma Hayek Pinault",
            ],
        ),
        "Won an Acting Razzie": dict(
            family="award", diff=0.78,
            picks=[
                "Halle Berry", "Sandra Bullock", "Ben Affleck", "Adam Sandler", "Eddie Murphy",
                "John Travolta", "Sylvester Stallone", "Kevin Costner", "Mike Myers", "Jared Leto",
                "Tom Cruise", "Jennifer Lopez", "Tom Hanks", "Eddie Redmayne", "Jamie Dornan",
                "Dakota Johnson", "Cameron Diaz", "Kristen Stewart",
            ],
            roles={
                "Halle Berry": "Catwoman", "Sandra Bullock": "All About Steve", "Ben Affleck": "Gigli",
                "Adam Sandler": "Jack and Jill", "Eddie Murphy": "Norbit", "John Travolta": "Battlefield Earth",
                "Sylvester Stallone": "Rhinestone", "Kevin Costner": "The Postman", "Mike Myers": "The Love Guru",
                "Jared Leto": "Morbius", "Tom Cruise": "The Mummy", "Jennifer Lopez": "Gigli",
                "Tom Hanks": "Elvis", "Eddie Redmayne": "Jupiter Ascending",
                "Jamie Dornan": "Fifty Shades of Grey", "Dakota Johnson": "Fifty Shades of Grey",
                "Cameron Diaz": "The Other Woman", "Kristen Stewart": "Breaking Dawn Part 2",
            },
            extra=[
                "Will Smith", "Jaden Smith", "Madonna", "Sharon Stone", "Ashton Kutcher", "Al Pacino",
                "Mel Gibson", "Megan Fox", "Kim Basinger", "Robert Pattinson", "Dwayne Johnson",
                "Hayden Christensen", "Billy Ray Cyrus", "Taylor Lautner", "Bruce Willis", "Jon Voight",
                "Marlon Brando", "Dan Aykroyd", "Rob Schneider", "David Spade", "Faye Dunaway",
                "Liza Minnelli", "Demi Moore", "Brooke Shields", "M. Night Shyamalan", "LeBron James",
                "Amy Schumer", "Melissa McCarthy", "Rebel Wilson", "James Corden", "Rihanna",
                "Arnold Schwarzenegger", "Dennis Rodman", "Shaquille O'Neal", "John C. Reilly",
            ],
        ),
        "Tony Award Winners": dict(
            family="award", diff=0.76,
            picks=[
                "Hugh Jackman", "Neil Patrick Harris", "Idina Menzel", "Jonathan Groff", "Daniel Radcliffe",
                "Matthew Broderick", "Viola Davis", "Denzel Washington", "Bryan Cranston", "Andrew Garfield",
                "Ian McKellen", "Helen Mirren", "Judi Dench", "Maggie Smith", "Al Pacino",
                "Sarah Snook", "Jeremy Strong", "James Earl Jones", "John Lithgow", "Jane Krakowski",
                "Cynthia Nixon", "Laurence Fishburne", "Kevin Kline",
            ],
            extra=[
                "Eddie Redmayne", "Scarlett Johansson", "Mark Rylance", "Kevin Spacey", "Geoffrey Rush",
                "Christopher Plummer", "Jonathan Pryce", "Frances McDormand", "Billy Crudup", "Alan Arkin",
                "Jeremy Irons", "Ralph Fiennes", "Philip Seymour Hoffman", "Catherine Zeta-Jones",
                "Glenn Close", "Ellen Burstyn", "Frank Langella", "Liev Schreiber",
                "John Benjamin Hickey", "Mandy Patinkin", "Nathan Lane", "Alan Cumming", "Kristin Chenoweth",
                "Mel Brooks", "Audrey Hepburn", "Jennifer Hudson", "John Legend", "Whoopi Goldberg",
                "Jim Parsons", "Kieran Culkin", "David Hyde Pierce", "John Mahoney", "Sean Hayes",
                "Christine Baranski", "Stockard Channing", "Ciarán Hinds", "Stephen Dillane",
                "Brian Cox", "F. Murray Abraham", "Robert Sean Leonard", "Bill Irwin", "Jeffrey Wright",
                "Courtney B. Vance", "Anika Noni Rose", "Leslie Odom Jr.", "Daveed Diggs",
                "J.K. Simmons", "Jessica Lange", "Sally Field", "Diane Keaton", "Julie Andrews",
            ],
        ),
        "Won a Grammy for Music": dict(
            family="award", diff=0.75,
            picks=[
                "Will Smith", "Jamie Foxx", "Donald Glover", "Jack Black", "Hugh Jackman",
                "Bradley Cooper", "Steve Martin", "Idina Menzel", "Jonathan Groff",
                "Justin Timberlake", "Cher", "Madonna", "Eminem", "Rihanna", "Beyoncé",
                "Sting", "Harry Styles", "Christina Aguilera", "Common", "Ludacris",
                "Queen Latifah", "Ice-T", "Jennifer Hudson", "John Legend",
            ],
            extra=[
                # Comedy / spoken word / audiobook Grammy winners (kept in extra so no ambiguity)
                "Robin Williams", "Eddie Murphy", "Chris Rock", "Kate Winslet", "Viola Davis",
                "Whoopi Goldberg", "Tiffany Haddish", "Mel Brooks", "Audrey Hepburn",
                "Bill Murray", "Martin Short", "Patton Oswalt", "Zach Galifianakis",
                "Joaquin Phoenix", "Reese Witherspoon", "Meryl Streep", "Julie Andrews",
                "Anne Hathaway", "Emma Stone", "Ryan Gosling", "Lady Gaga", "Taylor Swift",
                "Miley Cyrus", "Selena Gomez", "Zendaya", "Jared Leto", "Mark Wahlberg",
                "Snoop Dogg", "LL Cool J", "50 Cent", "Weird Al Yankovic", "Lin-Manuel Miranda",
                "Daveed Diggs", "Leslie Odom Jr.", "Cynthia Erivo", "Ariana Grande",
            ],
        ),
        "Won Both Lead and Supporting Oscars": dict(
            family="award", diff=0.82,
            picks=[
                "Meryl Streep", "Jack Nicholson", "Robert De Niro", "Denzel Washington", "Gene Hackman",
                "Kevin Spacey", "Cate Blanchett", "Maggie Smith", "Renée Zellweger",
            ],
            roles={
                "Meryl Streep": "Sophie's Choice / Kramer vs. Kramer",
                "Jack Nicholson": "Cuckoo's Nest / Terms of Endearment",
                "Robert De Niro": "Raging Bull / The Godfather Part II",
                "Denzel Washington": "Training Day / Glory",
                "Gene Hackman": "The French Connection / Unforgiven",
                "Kevin Spacey": "American Beauty / The Usual Suspects",
                "Cate Blanchett": "Blue Jasmine / The Aviator",
                "Maggie Smith": "Miss Jean Brodie / California Suite",
                "Renée Zellweger": "Judy / Cold Mountain",
            },
            extra=["Jessica Lange", "Ingrid Bergman", "Helen Hayes"],
        ),
        "EGOT Winners": dict(
            family="award", diff=0.8,
            picks=["Whoopi Goldberg", "Viola Davis", "Mel Brooks", "Audrey Hepburn", "Jennifer Hudson", "John Legend"],
            extra=["Elton John", "Rita Moreno", "John Gielgud", "Mike Nichols", "Alan Menken", "Tim Rice", "Andrew Lloyd Webber"],
        ),

        # ---- Batch 9: Objective Nationalities (other)
        "Scottish": dict(
            family="life", diff=0.55,
            picks=[
                "Sean Connery", "Ewan McGregor", "James McAvoy", "Gerard Butler", "Karen Gillan",
                "Brian Cox", "Robbie Coltrane", "Kelly Macdonald", "Richard Madden", "Billy Boyd", "Iain Glen",
            ],
            extra=nationality_extras_fn(["Scotland"], ["Tilda Swinton", "David Tennant", "Robert Carlyle", "Alan Cumming", "Peter Capaldi"]),
        ),
        "Scandinavian": dict(
            family="life", diff=0.58,
            picks=[
                "Stellan Skarsgård", "Alexander Skarsgård", "Bill Skarsgård", "Rebecca Ferguson",
                "Alicia Vikander", "Mads Mikkelsen", "Nikolaj Coster-Waldau", "Max von Sydow",
                "Dolph Lundgren", "Peter Stormare", "Noomi Rapace", "Joel Kinnaman",
            ],
            extra=nationality_extras_fn(
                ["Sweden", "Denmark", "Norway", "Iceland", "Finland"],
                ["Viggo Mortensen", "Connie Nielsen", "Malin Akerman", "Giancarlo Esposito", "Scarlett Johansson"],
            ),
        ),

        # ---- Batches 3 & 4: Purple/Blue Famously Played a '...' (holistic extra auto-added from TMDB cache!)
        "Famously Played a 'Tony'": dict(
            family="role", diff=0.8,
            picks=["Robert Downey Jr.", "James Gandolfini", "Al Pacino", "John Travolta"],
            roles={"Robert Downey Jr.": "Stark", "James Gandolfini": "Soprano", "Al Pacino": "Montana", "John Travolta": "Manero"},
            extra=["Viggo Mortensen", "Ben Affleck"],
        ),
        "Famously Played a 'Frank'": dict(
            family="role", diff=0.8,
            picks=["Leonardo DiCaprio", "Kevin Spacey", "Danny DeVito", "Jack Nicholson", "Denzel Washington"],
            roles={
                "Leonardo DiCaprio": "Abagnale", "Kevin Spacey": "Underwood", "Danny DeVito": "Reynolds",
                "Jack Nicholson": "Costello", "Denzel Washington": "Lucas",
            },
            extra=["Robert De Niro", "Tim Curry", "Jon Bernthal", "Leslie Nielsen", "Liam Neeson", "William H. Macy"],
        ),
        "Famously Played a 'Nick'": dict(
            family="role", diff=0.8,
            picks=["Samuel L. Jackson", "Ben Affleck", "Jason Bateman", "Tobey Maguire", "Jake Johnson"],
            roles={
                "Samuel L. Jackson": "Fury", "Ben Affleck": "Dunne", "Jason Bateman": "Wilde",
                "Tobey Maguire": "Carraway", "Jake Johnson": "Miller",
            },
            extra=["Tom Cruise", "Jamie Foxx", "Joel Edgerton"],
        ),
        "Famously Played a 'Captain'": dict(
            family="role", diff=0.55,
            picks=[
                "Chris Evans", "Johnny Depp", "Brie Larson", "Chris Pine", "Patrick Stewart",
                "Tom Hanks", "Dustin Hoffman", "Jude Law",
            ],
            roles={
                "Chris Evans": "Captain America", "Johnny Depp": "Captain Jack Sparrow",
                "Brie Larson": "Captain Marvel", "Chris Pine": "Captain Kirk",
                "Patrick Stewart": "Captain Picard", "Tom Hanks": "Captain Miller / Phillips",
                "Dustin Hoffman": "Captain Hook", "Jude Law": "Captain Hook",
            },
            extra=["Anthony Mackie", "Nathan Fillion", "Jason Isaacs", "Kurt Russell", "Robin Williams", "Mark Strong"],
        ),
        "Famously Played a 'Sam'": dict(
            family="role", diff=0.8,
            picks=["Sean Astin", "Shia LaBeouf", "Ted Danson", "Anthony Mackie"],
            roles={"Sean Astin": "Gamgee", "Shia LaBeouf": "Witwicky", "Ted Danson": "Malone", "Anthony Mackie": "Wilson"},
            extra=["Robert De Niro", "Jared Padalecki", "Patrick Swayze", "Sam Rockwell"],
        ),
        "Famously Played an 'Alan'": dict(
            family="role", diff=0.8,
            picks=["Zach Galifianakis", "Benedict Cumberbatch", "Robin Williams", "Sam Neill"],
            roles={"Zach Galifianakis": "Garner", "Benedict Cumberbatch": "Turing", "Robin Williams": "Parrish", "Sam Neill": "Grant"},
            extra=["Jude Law", "Morgan Freeman", "Jeremy Irons"],
        ),
        "Famously Played a 'James'": dict(
            family="role", diff=0.8,
            picks=[
                "Daniel Craig", "Pierce Brosnan", "Sean Connery", "Chris Pine",
                "Sebastian Stan", "Gary Oldman", "J.K. Simmons",
            ],
            roles={
                "Daniel Craig": "Bond", "Pierce Brosnan": "Bond", "Sean Connery": "Bond",
                "Chris Pine": "Kirk", "Sebastian Stan": "Bucky Barnes",
                "Gary Oldman": "Gordon", "J.K. Simmons": "Gordon",
            },
            extra=["John Goodman", "Bob Odenkirk", "Jeffrey Wright", "Robert De Niro", "Bruce Willis", "Chris Hemsworth", "Roger Moore", "Timothy Dalton"],
        ),

        # ---- Batch 4, 9 & User Follow-up: Crisp Role Groups
        "Played Twins or Dual Roles": dict(
            family="role", diff=0.8,
            picks=[
                "Lindsay Lohan", "Nicolas Cage", "Tom Hardy", "Michael B. Jordan", "Eddie Murphy",
                "Mike Myers", "Lupita Nyong'o", "Jake Gyllenhaal", "Paul Dano", "Armie Hammer",
                "Sam Rockwell", "Adam Sandler", "Jeremy Irons",
            ],
            roles={
                "Lindsay Lohan": "The Parent Trap", "Nicolas Cage": "Adaptation", "Tom Hardy": "Legend",
                "Michael B. Jordan": "Sinners", "Eddie Murphy": "The Nutty Professor", "Mike Myers": "Austin Powers",
                "Lupita Nyong'o": "Us", "Jake Gyllenhaal": "Enemy", "Paul Dano": "There Will Be Blood",
                "Armie Hammer": "The Social Network", "Sam Rockwell": "Moon", "Adam Sandler": "Jack and Jill",
                "Jeremy Irons": "Dead Ringers",
            },
            extra=[
                "Christian Bale", "Hugh Jackman", "Edward Norton", "Jesse Eisenberg", "Tilda Swinton",
                "Lisa Kudrow", "Mark Ruffalo", "Michael Fassbender", "James McAvoy", "Tom Hanks",
                "Halle Berry", "Jim Broadbent", "Hugo Weaving", "Ben Whishaw", "Robert Pattinson",
                "Noomi Rapace", "Michael J. Fox", "John Travolta", "Alec Guinness", "Peter Sellers",
                "Will Smith", "Ryan Reynolds", "Ewan McGregor", "Bette Midler", "Cate Blanchett",
            ],
        ),
        "Played a British Queen": dict(
            family="role", diff=0.55,
            picks=[
                "Helen Mirren", "Olivia Colman", "Claire Foy", "Imelda Staunton",
                "Cate Blanchett", "Judi Dench", "Emily Blunt", "Margot Robbie",
            ],
            roles={
                "Helen Mirren": "Elizabeth II", "Olivia Colman": "Queen Anne / Elizabeth II",
                "Claire Foy": "Elizabeth II", "Imelda Staunton": "Elizabeth II",
                "Cate Blanchett": "Elizabeth I", "Judi Dench": "Victoria / Elizabeth I",
                "Emily Blunt": "Queen Victoria", "Margot Robbie": "Elizabeth I",
            },
            extra=["Saoirse Ronan", "Natalie Portman", "Helena Bonham Carter", "Vanessa Kirby", "Emma Corrin", "Rachel Weisz", "Keira Knightley"],
        ),
        "Played a Greek or Norse God": dict(
            family="role", diff=0.55,
            picks=[
                "Chris Hemsworth", "Tom Hiddleston", "Anthony Hopkins", "Cate Blanchett",
                "Liam Neeson", "Russell Crowe", "Ralph Fiennes", "Sean Bean", "Jeff Goldblum",
            ],
            roles={
                "Chris Hemsworth": "Thor (MCU)", "Tom Hiddleston": "Loki (MCU)", "Anthony Hopkins": "Odin (MCU)",
                "Cate Blanchett": "Hela (MCU)", "Liam Neeson": "Zeus (Clash of the Titans)",
                "Russell Crowe": "Zeus (Thor: Love and Thunder)", "Ralph Fiennes": "Hades (Clash of the Titans)",
                "Sean Bean": "Zeus (Percy Jackson)", "Jeff Goldblum": "Zeus (Kaos)",
            },
            extra=[
                "Dwayne Johnson", "Natalie Portman", "Tessa Thompson", "Idris Elba", "Pierce Brosnan",
                "Luke Evans", "Henry Cavill", "Mickey Rourke", "David Thewlis", "Steve Coogan",
                "Kevin McKidd", "Danny DeVito", "James Woods", "Christian Bale", "Gal Gadot",
                "Jason Momoa", "Mads Mikkelsen", "Stellan Skarsgård",
            ],
        ),
        "Played a Spider-Man Villain": dict(
            family="role", diff=0.38,
            picks=[
                "Willem Dafoe", "Alfred Molina", "Jamie Foxx", "Michael Keaton", "Jake Gyllenhaal",
                "Tom Hardy", "James Franco", "Thomas Haden Church", "Topher Grace", "Rhys Ifans",
                "Paul Giamatti", "Dane DeHaan", "Woody Harrelson", "Jared Leto",
            ],
            roles={
                "Willem Dafoe": "Green Goblin", "Alfred Molina": "Doc Ock", "Jamie Foxx": "Electro",
                "Michael Keaton": "Vulture", "Jake Gyllenhaal": "Mysterio", "Tom Hardy": "Venom",
                "James Franco": "New Goblin", "Thomas Haden Church": "Sandman", "Topher Grace": "Venom",
                "Rhys Ifans": "The Lizard", "Paul Giamatti": "Rhino", "Dane DeHaan": "Green Goblin",
                "Woody Harrelson": "Carnage", "Jared Leto": "Morbius",
            },
            extra=[
                "Liev Schreiber", "Kathryn Hahn", "Aaron Taylor-Johnson", "Vincent D'Onofrio",
                "Mahershala Ali", "Oscar Isaac", "Jason Schwartzman", "Nicolas Cage",
            ],
        ),
    }


# ==========================================
# 6. NEW WORDPLAY / OBJECTIVE NAME LISTS
# ==========================================
# Replaces broken Food/Animal/Hidden Colors and adds Royalty, Accented, Initials-First.
NEW_NAME_LISTS = {
    "Food in the Name": dict(
        diff=0.75,
        picks=["Kevin Bacon", "Sean Bean", "Brie Larson", "Alison Brie", "Tim Curry", "Halle Berry", "Barry Pepper"],
        keywords=[
            "bacon", "bean", "ham", "hamm", "brie", "curry", "cook", "cooke", "cube", "olive", "rice",
            "pepper", "salt", "berry", "candy", "cake", "pie", "pickle", "apple", "nut", "cherry",
            "honey", "sugar", "lemon", "kale", "corn", "bun", "gin", "rye", "mint", "jam", "basil",
            "butter", "plum", "sage", "ginger", "peach", "peel", "peele",
        ],
    ),
    "Animal in the Name": dict(
        diff=0.72,
        picks=[
            "Megan Fox", "Michael J. Fox", "Matthew Fox", "Ryan Gosling", "Rosamund Pike",
            "Robin Williams", "Robin Wright", "Jay Baruchel", "Kevin Hart",
        ],
        keywords=[
            "fox", "foxx", "wolf", "gosling", "pike", "crow", "crowe", "hawk", "hawke", "hart",
            "bull", "lamb", "bear", "swan", "drake", "finch", "wren", "colt", "buck", "bird",
            "lion", "seal", "eagle", "raven", "robin", "jay", "fish", "snipe", "snipes", "leo",
            "martin", "crane", "ram", "fawn", "stag", "boar", "hog", "hogg", "bass", "trout",
            "shark", "whale", "otter", "badger", "hare", "hound", "tiger", "panther", "dove",
            "owl", "duck", "goose", "lark", "rook", "rooker",
        ],
    ),
    "Colors in the Name": dict(
        diff=0.35,
        picks=[
            "Jack Black", "Betty White", "Eva Green", "Clancy Brown", "Millie Bobby Brown",
            "Sterling K. Brown", "Rose Byrne", "Rose McGowan", "Amber Heard", "Scarlett Johansson",
        ],
        keywords=[
            "black", "white", "green", "brown", "gold", "silver", "gray", "grey", "red", "blue",
            "pink", "rose", "violet", "amber", "ruby", "scarlett", "scarlet", "jade", "olive",
            "plum", "ivory", "coral", "teal", "cyan", "maroon",
        ],
    ),
    "Royalty in the Name": dict(
        diff=0.78,
        picks=["Queen Latifah", "Joey King", "James Earl Jones", "Sacha Baron Cohen", "Winston Duke"],
        keywords=[
            "queen", "king", "prince", "princess", "duke", "duchess", "earl", "baron", "lord",
            "lady", "count", "knight", "emperor", "tsar", "czar", "kaiser",
        ],
    ),
    "Car Brand in the Name": dict(
        diff=0.82,
        picks=["Harrison Ford", "Andrew Lincoln", "Wes Bentley", "Chevy Chase"],
        keywords=[
            "ford", "lincoln", "bentley", "chevy", "morgan", "austin", "mercedes", "dodge", "jaguar",
            "ferrari", "porsche", "tesla", "lexus", "audi", "fiat", "volvo", "saab", "lotus",
            "mazda", "honda", "nissan", "jeep", "buick", "cadillac", "mini", "smart", "acura",
            "bugatti", "maserati", "lamborghini", "mclaren", "subaru", "kia", "hyundai", "royce", "rover",
        ],
    ),
}

# Strict prefix-substring Hidden Colors (excludes whole-word colors; cross-excludes Colors in the Name!)
HIDDEN_COLOR_PICKS = {
    "Jeff Goldblum": "gold", "Whoopi Goldberg": "gold", "Tony Goldwyn": "gold",
    "Eddie Redmayne": "red", "Lance Reddick": "red",
    "Bruce Greenwood": "green", "Max Greenfield": "green",
    "Sarah Silverman": "silver",
    "Emily Browning": "brown",
    "Jada Pinkett Smith": "pink",
    "Christopher Plummer": "plum",
}
HIDDEN_COLOR_PREFIXES = ("gold", "red", "green", "silver", "brown", "pink", "plum", "black", "white", "blue", "gray", "grey", "rose", "amber", "jade", "olive")

# ==========================================
# 7. NEW AUTEUR DIRECTORS, SOURCE ADAPTATIONS, ANIMATION STUDIOS, TV GUEST STARS
# ==========================================
NEW_DIRECTORS = {
    "Starred in a Wes Anderson Movie": {
        "director": "Wes Anderson",
        "picks": {
            "Bill Murray": "Rushmore", "Owen Wilson": "The Royal Tenenbaums",
            "Ralph Fiennes": "The Grand Budapest Hotel", "Ben Stiller": "The Royal Tenenbaums",
            "Edward Norton": "Moonrise Kingdom", "Willem Dafoe": "The Life Aquatic",
            "Adrien Brody": "The Darjeeling Limited", "Jeff Goldblum": "The Grand Budapest Hotel",
            "Tilda Swinton": "The Grand Budapest Hotel", "Frances McDormand": "Moonrise Kingdom",
            "Gene Hackman": "The Royal Tenenbaums", "Jason Schwartzman": "Rushmore",
            "Scarlett Johansson": "Asteroid City", "Tom Hanks": "Asteroid City",
            "Bruce Willis": "Moonrise Kingdom", "Cate Blanchett": "The Life Aquatic",
        },
        "extra_films": ["Bottle Rocket", "Rushmore", "The Royal Tenenbaums", "The Life Aquatic with Steve Zissou",
                        "The Darjeeling Limited", "Fantastic Mr. Fox", "Moonrise Kingdom",
                        "The Grand Budapest Hotel", "Isle of Dogs", "The French Dispatch", "Asteroid City"],
    },
    "Starred in a Tim Burton Movie": {
        "director": "Tim Burton",
        "picks": {
            "Johnny Depp": "Edward Scissorhands", "Michael Keaton": "Beetlejuice",
            "Winona Ryder": "Beetlejuice", "Helena Bonham Carter": "Sweeney Todd",
            "Danny DeVito": "Big Fish", "Michelle Pfeiffer": "Batman Returns",
            "Ewan McGregor": "Big Fish", "Jenna Ortega": "Beetlejuice Beetlejuice",
            "Eva Green": "Miss Peregrine's Home", "Christoph Waltz": "Big Eyes",
            "Amy Adams": "Big Eyes", "Anne Hathaway": "Alice in Wonderland",
            "Jack Nicholson": "Batman",
        },
    },
    "Starred in a James Cameron Movie": {
        "director": "James Cameron",
        "picks": {
            "Arnold Schwarzenegger": "The Terminator", "Linda Hamilton": "The Terminator",
            "Sigourney Weaver": "Aliens", "Bill Paxton": "Aliens",
            "Jamie Lee Curtis": "True Lies", "Leonardo DiCaprio": "Titanic",
            "Kate Winslet": "Titanic", "Kathy Bates": "Titanic",
            "Sam Worthington": "Avatar", "Zoe Saldaña": "Avatar",
            "Ed Harris": "The Abyss",
        },
    },
}

# Source Material Adaptations (all verified against 2,695-movie TMDB cache for holistic members!)
ADAPTATIONS = {
    "Starred in a Stephen King Adaptation": dict(
        tier=2,
        films=[
            "The Shining", "The Shawshank Redemption", "The Green Mile", "Misery", "It", "It Chapter Two",
            "Stand by Me", "Carrie", "1408", "Doctor Sleep", "The Mist", "Pet Sematary", "The Dark Tower",
            "Secret Window", "Firestarter", "Christine", "Cujo", "The Dead Zone", "Dolores Claiborne",
            "Hearts in Atlantis", "Dreamcatcher", "Gerald's Game", "1922", "The Running Man",
        ],
        picks={
            "Tom Hanks": "The Green Mile", "Michael Clarke Duncan": "The Green Mile",
            "Morgan Freeman": "The Shawshank Redemption", "Tim Robbins": "The Shawshank Redemption",
            "Jack Nicholson": "The Shining", "Kathy Bates": "Misery",
            "Bill Skarsgård": "It", "Finn Wolfhard": "It", "James McAvoy": "It Chapter Two",
            "Jessica Chastain": "It Chapter Two", "Ewan McGregor": "Doctor Sleep",
            "Rebecca Ferguson": "Doctor Sleep", "John Cusack": "1408", "Samuel L. Jackson": "1408",
            "Johnny Depp": "Secret Window", "Julianne Moore": "Carrie", "Chloë Grace Moretz": "Carrie",
            "Idris Elba": "The Dark Tower", "Matthew McConaughey": "The Dark Tower",
            "Kiefer Sutherland": "Stand by Me", "Drew Barrymore": "Firestarter", "Zac Efron": "Firestarter",
        },
    ),
    "Starred in a Roald Dahl Adaptation": dict(
        tier=2,
        films=[
            "Charlie and the Chocolate Factory", "Willy Wonka & the Chocolate Factory", "Wonka",
            "Matilda", "The Witches", "Fantastic Mr. Fox", "The BFG", "James and the Giant Peach",
            "Roald Dahl's Matilda the Musical", "The Wonderful Story of Henry Sugar",
        ],
        picks={
            "Johnny Depp": "Charlie and the Chocolate Factory", "Freddie Highmore": "Charlie and the Chocolate Factory",
            "Timothée Chalamet": "Wonka", "Hugh Grant": "Wonka", "Olivia Colman": "Wonka",
            "Danny DeVito": "Matilda", "Rhea Perlman": "Matilda",
            "George Clooney": "Fantastic Mr. Fox", "Meryl Streep": "Fantastic Mr. Fox",
            "Anne Hathaway": "The Witches", "Anjelica Huston": "The Witches", "Octavia Spencer": "The Witches",
            "Mark Rylance": "The BFG", "Emma Thompson": "Matilda the Musical",
        },
        extra=["Gene Wilder", "Ralph Fiennes", "Benedict Cumberbatch", "Dev Patel", "Ben Kingsley", "Helena Bonham Carter"],
    ),
    "Starred in a Nicholas Sparks Adaptation": dict(
        tier=3,
        films=[
            "The Notebook", "A Walk to Remember", "Dear John", "The Last Song", "Safe Haven",
            "The Lucky One", "Nights in Rodanthe", "Message in a Bottle", "The Best of Me",
            "The Longest Ride", "The Choice",
        ],
        picks={
            "Ryan Gosling": "The Notebook", "Rachel McAdams": "The Notebook",
            "Channing Tatum": "Dear John", "Amanda Seyfried": "Dear John",
            "Zac Efron": "The Lucky One", "Mandy Moore": "A Walk to Remember",
            "Liam Hemsworth": "The Last Song", "James Marsden": "The Best of Me",
            "Michelle Monaghan": "The Best of Me", "Josh Duhamel": "Safe Haven",
            "Cobie Smulders": "Safe Haven", "Kevin Costner": "Message in a Bottle",
        },
        extra=["Miley Cyrus", "Richard Gere", "Diane Lane", "Robin Wright", "Paul Newman", "Scott Eastwood"],
    ),
    "Starred in a Video Game Adaptation": dict(
        tier=2,
        films=[
            "The Super Mario Bros. Movie", "Sonic the Hedgehog", "Sonic the Hedgehog 2", "Sonic the Hedgehog 3",
            "Pokémon Detective Pikachu", "Uncharted", "Tomb Raider", "Lara Croft: Tomb Raider",
            "Lara Croft: Tomb Raider - The Cradle of Life", "Prince of Persia: The Sands of Time",
            "Assassin's Creed", "Resident Evil", "Resident Evil: Apocalypse", "Resident Evil: Extinction",
            "Warcraft", "Rampage", "Mortal Kombat", "Five Nights at Freddy's", "Gran Turismo",
            "Need for Speed", "Hitman", "Max Payne", "Silent Hill", "Doom", "Borderlands",
            "A Minecraft Movie", "The Angry Birds Movie", "The Angry Birds Movie 2",
        ],
        shows=["The Last of Us", "The Witcher", "Fallout", "Arcane", "Halo"],
        picks={
            "Chris Pratt": "Super Mario Bros.", "Anya Taylor-Joy": "Super Mario Bros.", "Charlie Day": "Super Mario Bros.",
            "Jack Black": "Minecraft / Super Mario Bros.", "Jason Momoa": "A Minecraft Movie",
            "Jim Carrey": "Sonic the Hedgehog", "Keanu Reeves": "Sonic the Hedgehog 3", "Idris Elba": "Sonic the Hedgehog 2",
            "Ryan Reynolds": "Detective Pikachu", "Angelina Jolie": "Tomb Raider", "Alicia Vikander": "Tomb Raider",
            "Tom Holland": "Uncharted", "Mark Wahlberg": "Uncharted", "Jake Gyllenhaal": "Prince of Persia",
            "Michael Fassbender": "Assassin's Creed", "Dwayne Johnson": "Rampage",
            "Josh Hutcherson": "Five Nights at Freddy's", "Matthew Lillard": "Five Nights at Freddy's",
            "David Harbour": "Gran Turismo", "Orlando Bloom": "Gran Turismo",
            "Pedro Pascal": "The Last of Us", "Henry Cavill": "The Witcher", "Walton Goggins": "Fallout",
            "Aaron Paul": "Need for Speed", "Cate Blanchett": "Borderlands", "Kevin Hart": "Borderlands",
        },
        extra=["Milla Jovovich", "Bella Ramsey", "Ella Purnell", "Seth Rogen", "James Marsden", "Karl Urban", "Sean Bean", "Daniel Craig", "Michelle Rodriguez"],
    ),
    "Starred in a Dr. Seuss Adaptation": dict(
        tier=2,
        films=["How the Grinch Stole Christmas", "The Grinch", "The Cat in the Hat", "The Lorax", "Horton Hears a Who!"],
        picks={
            "Jim Carrey": "How the Grinch Stole Christmas", "Mike Myers": "The Cat in the Hat",
            "Alec Baldwin": "The Cat in the Hat", "Dakota Fanning": "The Cat in the Hat",
            "Benedict Cumberbatch": "The Grinch", "Danny DeVito": "The Lorax",
            "Zac Efron": "The Lorax", "Ed Helms": "The Lorax", "Steve Carell": "Horton Hears a Who!",
            "Will Arnett": "Horton Hears a Who!",
        },
        extra=["Anthony Hopkins", "Taylor Swift", "Seth Rogen", "Jonah Hill", "Isla Fisher", "Carol Burnett", "Rashida Jones", "Jeffrey Tambor", "Christine Baranski", "Betty White"],
    ),
    "Starred in a Jane Austen Adaptation": dict(
        tier=2,
        films=["Pride & Prejudice", "Sense and Sensibility", "Emma.", "Emma", "Persuasion", "Clueless", "Mansfield Park", "Pride and Prejudice and Zombies"],
        picks={
            "Keira Knightley": "Pride & Prejudice", "Matthew Macfadyen": "Pride & Prejudice",
            "Colin Firth": "Pride & Prejudice (1995)", "Jennifer Ehle": "Pride & Prejudice (1995)",
            "Emma Thompson": "Sense and Sensibility", "Kate Winslet": "Sense and Sensibility",
            "Hugh Grant": "Sense and Sensibility", "Alan Rickman": "Sense and Sensibility",
            "Anya Taylor-Joy": "Emma.", "Gwyneth Paltrow": "Emma", "Dakota Johnson": "Persuasion",
        },
        # Clueless explicitly kept in extra (modern adaptation, per grill-me Batch 6 A1!)
        extra=["Alicia Silverstone", "Paul Rudd", "Donald Faison", "Rosamund Pike", "Carey Mulligan", "Judi Dench", "Donald Sutherland", "Ewan McGregor", "Lily James", "Bill Nighy", "Toni Collette"],
    ),
    "Starred in a Toy Movie": dict(
        tier=2,
        films=[
            "Barbie", "Transformers", "Transformers: Revenge of the Fallen", "Transformers: Dark of the Moon",
            "Transformers: Age of Extinction", "Transformers: The Last Knight", "Bumblebee",
            "G.I. Joe: The Rise of Cobra", "G.I. Joe: Retaliation",
            "The Lego Movie", "The Lego Movie 2: The Second Part", "The Lego Batman Movie",
            "Trolls", "Trolls World Tour", "Trolls Band Together", "Masters of the Universe",
        ],
        picks={
            "Margot Robbie": "Barbie", "Ryan Gosling": "Barbie", "America Ferrera": "Barbie",
            "Shia LaBeouf": "Transformers", "Megan Fox": "Transformers", "Mark Wahlberg": "Transformers",
            "Hailee Steinfeld": "Bumblebee", "Channing Tatum": "G.I. Joe", "Dwayne Johnson": "G.I. Joe",
            "Chris Pratt": "The Lego Movie", "Will Ferrell": "The Lego Movie", "Elizabeth Banks": "The Lego Movie",
            "Will Arnett": "The Lego Movie", "Justin Timberlake": "Trolls", "Anna Kendrick": "Trolls",
            "Dolph Lundgren": "Masters of the Universe",
        },
        # Distinct property tag (Barbie / Transformers / G.I. Joe / Lego / Trolls / He-Man)
        property_of={
            "Margot Robbie": "Barbie", "Ryan Gosling": "Barbie", "America Ferrera": "Barbie",
            "Shia LaBeouf": "Transformers", "Megan Fox": "Transformers", "Mark Wahlberg": "Transformers",
            "Hailee Steinfeld": "Transformers", "Channing Tatum": "G.I. Joe", "Dwayne Johnson": "G.I. Joe",
            "Chris Pratt": "Lego", "Will Ferrell": "Lego", "Elizabeth Banks": "Lego", "Will Arnett": "Lego",
            "Justin Timberlake": "Trolls", "Anna Kendrick": "Trolls", "Dolph Lundgren": "He-Man",
        },
        extra=["Simu Liu", "Kate McKinnon", "Josh Duhamel", "John Cena", "Bruce Willis", "Joseph Gordon-Levitt", "Liam Neeson", "Morgan Freeman", "Zooey Deschanel", "James Corden"],
    ),
    "Starred in a Board Game Movie": dict(
        tier=2,
        films=[
            "Jumanji", "Jumanji: Welcome to the Jungle", "Jumanji: The Next Level",
            "Dungeons & Dragons: Honor Among Thieves", "Battleship", "Clue", "Zathura: A Space Adventure",
        ],
        picks={
            "Robin Williams": "Jumanji", "Dwayne Johnson": "Jumanji", "Kevin Hart": "Jumanji",
            "Jack Black": "Jumanji", "Karen Gillan": "Jumanji", "Kirsten Dunst": "Jumanji",
            "Chris Pine": "Dungeons & Dragons", "Michelle Rodriguez": "Dungeons & Dragons",
            "Hugh Grant": "Dungeons & Dragons", "Justice Smith": "Dungeons & Dragons",
            "Liam Neeson": "Battleship", "Rihanna": "Battleship", "Taylor Kitsch": "Battleship",
            "Alexander Skarsgård": "Battleship", "Tim Curry": "Clue", "Christopher Lloyd": "Clue",
            "Josh Hutcherson": "Zathura", "Kristen Stewart": "Zathura",
        },
        property_of={
            "Robin Williams": "Jumanji", "Dwayne Johnson": "Jumanji", "Kevin Hart": "Jumanji",
            "Jack Black": "Jumanji", "Karen Gillan": "Jumanji", "Kirsten Dunst": "Jumanji",
            "Chris Pine": "D&D", "Michelle Rodriguez": "D&D", "Hugh Grant": "D&D", "Justice Smith": "D&D",
            "Liam Neeson": "Battleship", "Rihanna": "Battleship", "Taylor Kitsch": "Battleship",
            "Alexander Skarsgård": "Battleship", "Tim Curry": "Clue", "Christopher Lloyd": "Clue",
            "Josh Hutcherson": "Zathura", "Kristen Stewart": "Zathura",
        },
        extra=["Dax Shepard", "Tim Robbins", "Bonnie Hunt", "Nick Jonas", "Awkwafina", "Danny DeVito", "Danny Glover", "Jesse Plemons", "Brooklyn Decker", "Madeline Kahn", "Michael McKean"],
    ),
}

# Animation Studios (all TMDB-extracted for holistic members; distinct-franchise guard!)
ANIMATION_STUDIOS = {
    "Voiced a Pixar Character": dict(
        tier=1,
        films=[
            "Toy Story", "Toy Story 2", "Toy Story 3", "Toy Story 4", "A Bug's Life", "Monsters, Inc.",
            "Monsters University", "Finding Nemo", "Finding Dory", "The Incredibles", "Incredibles 2",
            "Cars", "Cars 2", "Cars 3", "Ratatouille", "WALL·E", "Up", "Brave", "Inside Out",
            "Inside Out 2", "The Good Dinosaur", "Coco", "Onward", "Soul", "Luca", "Turning Red",
            "Lightyear", "Elemental", "Elio",
        ],
        picks={
            "Tom Hanks": "Toy Story", "Tim Allen": "Toy Story", "Joan Cusack": "Toy Story",
            "Billy Crystal": "Monsters, Inc.", "John Goodman": "Monsters, Inc.", "Steve Buscemi": "Monsters, Inc.",
            "Albert Brooks": "Finding Nemo", "Willem Dafoe": "Finding Nemo",
            "Craig T. Nelson": "The Incredibles", "Holly Hunter": "The Incredibles", "Samuel L. Jackson": "The Incredibles",
            "Owen Wilson": "Cars", "Paul Newman": "Cars",
            "Amy Poehler": "Inside Out", "Bill Hader": "Inside Out", "Mindy Kaling": "Inside Out",
            "Jamie Foxx": "Soul", "Tina Fey": "Soul",
            "Chris Pratt": "Onward", "Tom Holland": "Onward", "Julia Louis-Dreyfus": "Onward",
            "Christopher Plummer": "Up", "Kelly Macdonald": "Brave", "Emma Thompson": "Brave",
        },
    ),
    "Voiced a Disney Animated Character": dict(
        tier=2,
        films=[
            "The Lion King", "Aladdin", "Frozen", "Frozen II", "Zootopia", "Wreck-It Ralph",
            "Ralph Breaks the Internet", "Tangled", "Moana", "Moana 2", "Big Hero 6", "Mulan",
            "Hercules", "The Emperor's New Groove", "Tarzan", "Beauty and the Beast",
            "The Little Mermaid", "Pocahontas", "The Hunchback of Notre Dame", "Lilo & Stitch",
            "Atlantis: The Lost Empire", "Treasure Planet", "Brother Bear", "Bolt",
            "The Princess and the Frog", "Encanto", "Raya and the Last Dragon", "Wish",
            "The Jungle Book", "101 Dalmatians", "Robin Hood",
        ],
        picks={
            "Robin Williams": "Aladdin", "Matthew Broderick": "The Lion King", "Jeremy Irons": "The Lion King",
            "James Earl Jones": "The Lion King", "Kristen Bell": "Frozen", "Idina Menzel": "Frozen",
            "Josh Gad": "Frozen", "Jonathan Groff": "Frozen", "Dwayne Johnson": "Moana",
            "Jason Bateman": "Zootopia", "Idris Elba": "Zootopia",
            "John C. Reilly": "Wreck-It Ralph", "Sarah Silverman": "Wreck-It Ralph",
            "Mandy Moore": "Tangled", "Zachary Levi": "Tangled",
            "Eddie Murphy": "Mulan", "John Goodman": "The Emperor's New Groove",
            "Danny DeVito": "Hercules", "Awkwafina": "Raya and the Last Dragon",
            "John Travolta": "Bolt", "Miley Cyrus": "Bolt",
        },
        animated_only=True,
    ),
    "Voiced a DreamWorks Character": dict(
        tier=2,
        films=[
            "Shrek", "Shrek 2", "Shrek the Third", "Shrek Forever After", "Puss in Boots",
            "Puss in Boots: The Last Wish", "Madagascar", "Madagascar: Escape 2 Africa",
            "Madagascar 3: Europe's Most Wanted", "Kung Fu Panda", "Kung Fu Panda 2",
            "Kung Fu Panda 3", "Kung Fu Panda 4", "How to Train Your Dragon",
            "How to Train Your Dragon 2", "How to Train Your Dragon: The Hidden World",
            "Megamind", "Trolls", "Trolls World Tour", "Trolls Band Together",
            "The Croods", "The Croods: A New Age", "The Boss Baby", "Monsters vs Aliens",
            "Over the Hedge", "Shark Tale", "Bee Movie", "The Prince of Egypt", "Antz",
            "Chicken Run", "The Bad Guys", "The Wild Robot", "Rise of the Guardians", "Turbo", "Home",
        ],
        picks={
            "Mike Myers": "Shrek", "Eddie Murphy": "Shrek", "Cameron Diaz": "Shrek", "Antonio Banderas": "Shrek",
            "Ben Stiller": "Madagascar", "Chris Rock": "Madagascar", "David Schwimmer": "Madagascar",
            "Jack Black": "Kung Fu Panda", "Dustin Hoffman": "Kung Fu Panda", "Angelina Jolie": "Kung Fu Panda",
            "Jay Baruchel": "How to Train Your Dragon", "Gerard Butler": "How to Train Your Dragon",
            "America Ferrera": "How to Train Your Dragon",
            "Will Ferrell": "Megamind", "Brad Pitt": "Megamind", "Tina Fey": "Megamind",
            "Justin Timberlake": "Trolls", "Anna Kendrick": "Trolls",
            "Alec Baldwin": "The Boss Baby", "Nicolas Cage": "The Croods", "Emma Stone": "The Croods",
            "Ryan Reynolds": "The Croods", "Jerry Seinfeld": "Bee Movie",
            "Will Smith": "Shark Tale", "Bruce Willis": "Over the Hedge", "Steve Carell": "Over the Hedge",
        },
        animated_only=True,
    ),
}

# TV Guest Stars (holistic members = ALL pool guests + main cast from TMDB aggregate_credits!)
TV_GUEST_STARS = {
    "Guest-Starred on Friends": dict(
        show="Friends", tier=3,
        picks=[
            "Brad Pitt", "Bruce Willis", "George Clooney", "Robin Williams", "Julia Roberts",
            "Reese Witherspoon", "Ben Stiller", "Danny DeVito", "Alec Baldwin", "Winona Ryder",
            "Gary Oldman", "Paul Rudd", "Sean Penn", "Charlie Sheen", "Hugh Laurie",
            "Dakota Fanning", "Jon Favreau", "Hank Azaria", "Anna Faris", "Billy Crystal",
            "Jeff Goldblum", "Susan Sarandon", "Jean-Claude Van Damme",
        ],
    ),
    "Guest-Starred on The Office": dict(
        show="The Office", tier=3,
        picks=[
            "Will Ferrell", "Idris Elba", "Kathy Bates", "Amy Adams", "Jack Black",
            "Jessica Alba", "Jim Carrey", "Ray Romano", "Timothy Olyphant", "Bob Odenkirk",
            "Will Arnett", "Ken Jeong", "Christian Slater", "Dakota Johnson", "Joan Cusack",
        ],
    ),
    "Guest-Starred on Parks and Recreation": dict(
        show="Parks and Recreation", tier=3,
        picks=[
            "Paul Rudd", "Kathryn Hahn", "Jenny Slate", "Kristen Bell", "Jon Hamm",
            "Will Arnett", "Sam Elliott", "J.K. Simmons", "Jason Schwartzman",
            "Jonathan Banks", "John Cena", "Andy Samberg", "Bill Murray", "Justin Theroux",
        ],
    ),
}

MICHAEL_SCHUR_SHOWS = ["The Office", "Parks and Recreation", "Brooklyn Nine-Nine", "The Good Place"]

# ==========================================
# 8. EXTRA FRANCHISES, VOICE FRANCHISES, FRANCHISE ANCHORS, EXTRA SQUADS
# ==========================================
EXTRA_FRANCHISES = {
    "In a Ghostbusters Movie": (0.35, lambda t: t.startswith("Ghostbusters")),
    "In a Star Trek Movie": (0.4, lambda t: t.startswith("Star Trek")),
    "In a Jumanji Movie": (0.35, lambda t: t.startswith("Jumanji")),
    "In a Mummy Movie": (0.4, lambda t: t.startswith("The Mummy")),
    "In a Dune Movie": (0.35, lambda t: t.startswith("Dune")),
    "In a Now You See Me Movie": (0.4, lambda t: t.startswith("Now You See Me")),
    "In a Zombieland Movie": (0.4, lambda t: t.startswith("Zombieland")),
    "In a Kingsman Movie": (0.45, lambda t: t.startswith("Kingsman") or t == "The King's Man"),
    "In a Fantastic Four Movie": (0.4, lambda t: "Fantastic Four" in t or "Fantastic 4" in t),
    "Voiced a Kung Fu Panda Character": (0.4, lambda t: t.startswith("Kung Fu Panda")),
    "Voiced an Ice Age Character": (0.45, lambda t: t.startswith("Ice Age")),
    "Voiced a How to Train Your Dragon Character": (0.45, lambda t: t.startswith("How to Train Your Dragon")),
    "Voiced a Despicable Me Character": (0.4, lambda t: t.startswith("Despicable Me") or t.startswith("Minions")),
    "Voiced a Cars Character": (0.45, lambda t: t == "Cars" or t.startswith("Cars ")),
    "Voiced a Madagascar Character": (0.4, lambda t: t.startswith("Madagascar")),
}

EXTRA_VOICE_FRANCHISES = {
    "Voiced a Kung Fu Panda Character",
    "Voiced an Ice Age Character",
    "Voiced a How to Train Your Dragon Character",
    "Voiced a Despicable Me Character",
    "Voiced a Cars Character",
    "Voiced a Madagascar Character",
}

# Signature anchor leads: at least 1 actor from this set MUST appear whenever the franchise is picked!
FRANCHISE_ANCHORS = {
    "In an Indiana Jones Movie": {"Harrison Ford"},
    "In a Bourne Movie": {"Matt Damon"},
    "In a Mission: Impossible Movie": {"Tom Cruise"},
    "In a John Wick Movie": {"Keanu Reeves"},
    "In a Matrix Movie": {"Keanu Reeves"},
    "In a Pirates of the Caribbean Movie": {"Johnny Depp"},
    "In a Rocky or Creed Movie": {"Sylvester Stallone", "Michael B. Jordan"},
    "In a Back to the Future Movie": {"Michael J. Fox", "Christopher Lloyd"},
    "In a Night at the Museum Movie": {"Ben Stiller"},
    "In a Meet the Parents Movie": {"Ben Stiller", "Robert De Niro"},
    "In a Harry Potter Movie": {"Daniel Radcliffe", "Emma Watson", "Rupert Grint"},
    "In a Hunger Games Movie": {"Jennifer Lawrence"},
    "In a Fast & Furious Movie": {"Vin Diesel", "Paul Walker"},
    "In an Ocean's Movie": {"George Clooney", "Brad Pitt"},
    "In a Godfather Movie": {"Al Pacino", "Marlon Brando", "Robert De Niro"},
    "In a Terminator Movie": {"Arnold Schwarzenegger", "Linda Hamilton"},
    "In an Alien Movie": {"Sigourney Weaver"},
    "In a Men in Black Movie": {"Will Smith", "Tommy Lee Jones"},
    "In a Twilight Movie": {"Robert Pattinson", "Kristen Stewart"},
    "In a Scream Movie": {"Neve Campbell", "Courteney Cox"},
    "In a Conjuring Universe Movie": {"Patrick Wilson", "Vera Farmiga"},
    "In a Hangover Movie": {"Bradley Cooper", "Ed Helms", "Zach Galifianakis"},
    "In a James Bond Movie": {"Daniel Craig", "Pierce Brosnan", "Sean Connery"},
    "In a Planet of the Apes Movie": {"Andy Serkis", "James Franco", "Woody Harrelson"},
    "In a Ghostbusters Movie": {"Bill Murray", "Dan Aykroyd", "Paul Rudd", "Melissa McCarthy"},
    "In a Star Trek Movie": {"Chris Pine", "Zachary Quinto", "Patrick Stewart"},
    "In a Jumanji Movie": {"Dwayne Johnson", "Robin Williams"},
    "In a Mummy Movie": {"Brendan Fraser", "Rachel Weisz"},
    "In a Dune Movie": {"Timothée Chalamet", "Zendaya", "Rebecca Ferguson"},
    "In a Now You See Me Movie": {"Jesse Eisenberg", "Woody Harrelson"},
    "In a Zombieland Movie": {"Jesse Eisenberg", "Woody Harrelson", "Emma Stone"},
    "In a Kingsman Movie": {"Taron Egerton", "Colin Firth"},
    "Voiced a Toy Story Character": {"Tom Hanks", "Tim Allen"},
    "Voiced a Shrek Character": {"Mike Myers", "Eddie Murphy"},
    "Voiced a Kung Fu Panda Character": {"Jack Black"},
    "Voiced an Ice Age Character": {"Ray Romano", "John Leguizamo", "Denis Leary"},
    "Voiced a How to Train Your Dragon Character": {"Jay Baruchel", "Gerard Butler"},
    "Voiced a Despicable Me Character": {"Steve Carell"},
    "Voiced a Cars Character": {"Owen Wilson"},
    "Voiced a Madagascar Character": {"Ben Stiller", "Chris Rock"},
}

# 12 New Exact-4 Squads (zero shared actor last names!)
EXTRA_SQUADS = {
    # All-in-pool (6)
    "The Zoo Animals (Madagascar)": ("Madagascar", {
        "Ben Stiller": "Alex", "Chris Rock": "Marty", "David Schwimmer": "Melman", "Jada Pinkett Smith": "Gloria"}),
    "The Pride Lands (The Lion King, 1994)": ("The Lion King (1994)", {
        "Matthew Broderick": "Simba", "Jeremy Irons": "Scar", "James Earl Jones": "Mufasa", "Whoopi Goldberg": "Shenzi"}),
    "The Mario Crew (The Super Mario Bros. Movie)": ("The Super Mario Bros. Movie", {
        "Chris Pratt": "Mario", "Charlie Day": "Luigi", "Anya Taylor-Joy": "Princess Peach", "Jack Black": "Bowser"}),
    "The Four Humans (The Good Place)": ("The Good Place", {
        "Kristen Bell": "Eleanor", "William Jackson Harper": "Chidi", "Jameela Jamil": "Tahani", "Manny Jacinto": "Jason"}),
    "The Survivors (Zombieland)": ("Zombieland", {
        "Jesse Eisenberg": "Columbus", "Woody Harrelson": "Tallahassee", "Emma Stone": "Wichita", "Abigail Breslin": "Little Rock"}),
    "The Core Four (The Matrix)": ("The Matrix", {
        "Keanu Reeves": "Neo", "Laurence Fishburne": "Morpheus", "Carrie-Anne Moss": "Trinity", "Hugo Weaving": "Agent Smith"}),
    # 1-3 one-off actors (6)
    "The Roy Siblings (Succession)": ("Succession", {
        "Jeremy Strong": "Kendall", "Kieran Culkin": "Roman", "Sarah Snook": "Shiv", "Alan Ruck": "Connor"}),
    "The Emotions (Inside Out)": ("Inside Out", {
        "Amy Poehler": "Joy", "Bill Hader": "Fear", "Mindy Kaling": "Disgust", "Phyllis Smith": "Sadness"}),
    "Monty Python": ("Monty Python and the Holy Grail", {
        "John Cleese": "Sir Lancelot", "Eric Idle": "Sir Robin", "Michael Palin": "Sir Galahad", "Terry Gilliam": "Patsy"}),
    "Hill Valley (Back to the Future)": ("Back to the Future", {
        "Michael J. Fox": "Marty McFly", "Christopher Lloyd": "Doc Brown", "Lea Thompson": "Lorraine", "Thomas F. Wilson": "Biff"}),
    "The Gang (It's Always Sunny in Philadelphia)": ("It's Always Sunny in Philadelphia", {
        "Charlie Day": "Charlie", "Glenn Howerton": "Dennis", "Rob McElhenney": "Mac", "Kaitlin Olson": "Dee"}),
    "The Kitchen (The Bear)": ("The Bear", {
        "Jeremy Allen White": "Carmy", "Ayo Edebiri": "Sydney", "Ebon Moss-Bachrach": "Richie", "Abby Elliott": "Sugar"}),
}

NEW_FIXED_TIERS = {
    # Batch 1
    "SNL Five-Timers Club": 3,
    "Won an Oscar for Playing a Real Person": 2,
    "Won an Acting Razzie": 3,
    "Tony Award Winners": 3,
    "Won a Grammy for Music": 3,
    "Won Both Lead and Supporting Oscars": 3,
    "EGOT Winners": 3,
    # Batch 2
    "Food in the Name": 3,
    "Animal in the Name": 3,
    "Colors in the Name": 1,
    "Hidden Colors": 3,
    "Accented Names": 0,
    "Royalty in the Name": 3,
    "First Name Is Initials": 0,
    # Batches 3 & 4
    "Famously Played a 'Tony'": 3,
    "Famously Played a 'Frank'": 3,
    "Famously Played a 'Nick'": 3,
    "Famously Played an 'Elizabeth'": 3,
    "Famously Played a 'Captain'": 2,
    "Famously Played a 'Sam'": 3,
    "Famously Played an 'Alan'": 3,
    "Famously Played a 'James'": 3,
    "Played Twins or Dual Roles": 3,
    # Batches 5 & 6
    "Starred in a Stephen King Adaptation": 2,
    "Starred in a Roald Dahl Adaptation": 2,
    "Starred in a Nicholas Sparks Adaptation": 3,
    "Starred in a Video Game Adaptation": 2,
    "Starred in a Dr. Seuss Adaptation": 2,
    "Starred in a Jane Austen Adaptation": 2,
    "Starred in a Toy Movie": 2,
    "Starred in a Board Game Movie": 2,
    "Voiced a Pixar Character": 1,
    "Voiced a Disney Animated Character": 2,
    "Voiced a DreamWorks Character": 2,
    # Batch 7
    "Guest-Starred on Friends": 3,
    "Guest-Starred on The Office": 3,
    "Guest-Starred on Parks and Recreation": 3,
    "Starred in a Michael Schur Show": 2,
    # Batches 8, 9, 10, Follow-up
    "Starred in a Wes Anderson Movie": 2,
    "Starred in a Tim Burton Movie": 1,
    "Starred in a James Cameron Movie": 2,
    "Scottish": 2,
    "Scandinavian": 2,
    "Played a British Queen": 2,
    "Played a Greek or Norse God": 2,
    "Played James Bond": 1,
    "Played Superman": 1,
    "Played the Hulk": 1,
    "Played a Spider-Man Villain": 1,
    # New squads
    "The Zoo Animals (Madagascar)": 0,
    "The Pride Lands (The Lion King, 1994)": 0,
    "The Mario Crew (The Super Mario Bros. Movie)": 0,
    "The Four Humans (The Good Place)": 1,
    "The Survivors (Zombieland)": 1,
    "The Core Four (The Matrix)": 0,
    "The Roy Siblings (Succession)": 1,
    "The Emotions (Inside Out)": 0,
    "Monty Python": 1,
    "Hill Valley (Back to the Future)": 0,
    "The Gang (It's Always Sunny in Philadelphia)": 1,
    "The Kitchen (The Bear)": 1,
}

# Groups where all 4 picked actors must have distinct source roles (movies / shows / franchises)
EXTRA_DISTINCT_ROLES = {
    # All directors
    "Starred in a Tarantino Movie", "Starred in a Christopher Nolan Movie", "Starred in a Scorsese Movie",
    "Starred in a Wes Anderson Movie", "Starred in a Tim Burton Movie", "Starred in a James Cameron Movie",
    # Existing role groups that previously clustered same-movie actors
    "Played a Wizard", "Played a Witch", "Played a Pirate", "Played a Vampire", "Played a Magician",
    "Played a Pilot", "Played a Nun", "Played Themselves", "Played a Boxer", "Played an Astronaut",
    "Played the President", "Played a Real Musician", "Played a Sports Coach", "Played a TV Doctor",
    "Baseball Movie Stars", "Football Movie Stars", "Basketball Movie Stars", "Played a Bond Villain",
    "Bond Girls", "Played a Spider-Man Villain",
    # New role / adaptation / studio / Schur groups
    "Played Twins or Dual Roles", "Played a Greek or Norse God",
    "Starred in a Stephen King Adaptation", "Starred in a Roald Dahl Adaptation",
    "Starred in a Nicholas Sparks Adaptation", "Starred in a Video Game Adaptation",
    "Starred in a Dr. Seuss Adaptation", "Starred in a Jane Austen Adaptation",
    "Starred in a Toy Movie", "Starred in a Board Game Movie",
    "Voiced a Pixar Character", "Voiced a Disney Animated Character", "Voiced a DreamWorks Character",
    "Starred in a Michael Schur Show",
}

# Explicit distinct-key maps: no two picked actors in a group may share the same key.
DISTINCT_KEYS_BY_TITLE = {
    "Has a Famous Acting Sibling": SIBLING_FAMILY,
    "Played a Greek or Norse God": {
        "Chris Hemsworth": "MCU", "Tom Hiddleston": "MCU", "Anthony Hopkins": "MCU",
        "Cate Blanchett": "MCU", "Russell Crowe": "MCU",
        "Liam Neeson": "Clash of the Titans", "Ralph Fiennes": "Clash of the Titans",
        "Sean Bean": "Percy Jackson", "Jeff Goldblum": "Kaos",
    },
    "Starred in a Jane Austen Adaptation": {
        "Keira Knightley": "Pride & Prejudice", "Matthew Macfadyen": "Pride & Prejudice",
        "Colin Firth": "Pride & Prejudice", "Jennifer Ehle": "Pride & Prejudice",
        "Emma Thompson": "Sense and Sensibility", "Kate Winslet": "Sense and Sensibility",
        "Hugh Grant": "Sense and Sensibility", "Alan Rickman": "Sense and Sensibility",
        "Anya Taylor-Joy": "Emma", "Gwyneth Paltrow": "Emma",
        "Dakota Johnson": "Persuasion",
    },
    "Starred in a Video Game Adaptation": {
        "Chris Pratt": "Mario", "Anya Taylor-Joy": "Mario", "Charlie Day": "Mario",
        "Jack Black": "Minecraft", "Jason Momoa": "Minecraft",
        "Jim Carrey": "Sonic", "Keanu Reeves": "Sonic", "Idris Elba": "Sonic",
        "Ryan Reynolds": "Pokemon", "Angelina Jolie": "Tomb Raider", "Alicia Vikander": "Tomb Raider",
        "Tom Holland": "Uncharted", "Mark Wahlberg": "Uncharted", "Jake Gyllenhaal": "Prince of Persia",
        "Michael Fassbender": "Assassin's Creed", "Dwayne Johnson": "Rampage",
        "Josh Hutcherson": "FNAF", "Matthew Lillard": "FNAF",
        "David Harbour": "Gran Turismo", "Orlando Bloom": "Gran Turismo",
        "Pedro Pascal": "The Last of Us", "Henry Cavill": "The Witcher", "Walton Goggins": "Fallout",
        "Aaron Paul": "Need for Speed", "Cate Blanchett": "Borderlands", "Kevin Hart": "Borderlands",
    },
    "Played a Batman Villain": {
        "Heath Ledger": "Joker", "Jack Nicholson": "Joker", "Joaquin Phoenix": "Joker", "Jared Leto": "Joker",
        "Tom Hardy": "Bane", "Cillian Murphy": "Scarecrow",
        "Danny DeVito": "Penguin", "Colin Farrell": "Penguin",
        "Jim Carrey": "Riddler", "Paul Dano": "Riddler",
        "Tommy Lee Jones": "Two-Face", "Aaron Eckhart": "Two-Face",
        "Arnold Schwarzenegger": "Mr. Freeze", "Uma Thurman": "Poison Ivy",
        "Liam Neeson": "Ra's al Ghul", "Margot Robbie": "Harley Quinn",
    },
    "Played a Spider-Man Villain": {
        "Willem Dafoe": "Green Goblin", "Dane DeHaan": "Green Goblin", "James Franco": "New Goblin",
        "Alfred Molina": "Doc Ock", "Jamie Foxx": "Electro", "Michael Keaton": "Vulture",
        "Jake Gyllenhaal": "Mysterio", "Tom Hardy": "Venom", "Topher Grace": "Venom",
        "Thomas Haden Church": "Sandman", "Rhys Ifans": "Lizard", "Paul Giamatti": "Rhino",
        "Woody Harrelson": "Carnage", "Jared Leto": "Morbius",
    },
}

# ==========================================
# 9. TMDB .cache/ SINGLE-PASS EXTRACTOR
# ==========================================
def load_tmdb_cache_index(movies_df, shows_df, pool_set):
    """Single pass over cached movie & TV credit JSONs (~0.4s) to extract holistic member sets."""
    # Map lowercase cleaned movie title -> list of (movie_id, display_title, is_animated, votes)
    movies_by_clean = defaultdict(list)
    for r in movies_df.itertuples():
        clean = re.sub(r' \(\d{4}\)$', '', str(r.title)).strip().lower()
        movies_by_clean[clean].append((int(r.id), str(r.title), str(r.animated) == 'True', int(r.vote_count)))

    director_members = defaultdict(set)      # director_name -> set(pool actors in any cached film)
    movie_all_cast = defaultdict(set)        # movie_id -> set(pool actors at any billing)
    char_first_members = defaultdict(set)    # lowercase first word/prefix -> set(pool actors billed <=5)
    animated_puzzle_casts = defaultdict(set) # display_title (puzzle_ok animated) -> set(pool actors order < 10)

    target_directors = {
        "Quentin Tarantino", "Christopher Nolan", "Martin Scorsese",
        "Wes Anderson", "Tim Burton", "James Cameron",
    }

    for r in movies_df.itertuples():
        mid = int(r.id)
        fn = os.path.join(CACHE_DIR, f"_movie_{mid}_credits_.json")
        if not os.path.exists(fn):
            continue
        with open(fn) as f:
            data = json.load(f)
        is_anim = str(r.animated) == 'True'
        is_puz = str(r.puzzle_ok) == 'True'
        m_title = str(r.title)

        cast_list = data.get("cast", [])
        pool_in_movie = set()
        for c in cast_list:
            name = c.get("name")
            if name not in pool_set:
                continue
            pool_in_movie.add(name)
            order = c.get("order", 99)
            if is_anim and is_puz and order < 10:
                animated_puzzle_casts[m_title].add(name)
            if order <= 5:
                ch = re.sub(r'\s*\(voice\)\s*', '', c.get("character") or '', flags=re.I).strip()
                if ch:
                    primary = ch.split('/')[0].strip()
                    toks = primary.split()
                    if toks:
                        w0 = toks[0].lower().rstrip('.')
                        char_first_members[w0].add(name)
        movie_all_cast[mid] = pool_in_movie

        for cr in data.get("crew", []):
            if cr.get("job") == "Director" and cr.get("name") in target_directors:
                director_members[cr["name"]].update(pool_in_movie)

    # TV show full aggregate credits (guests + main cast)
    tv_all_cast = {}
    for r in shows_df.itertuples():
        sid = int(r.id)
        fn = os.path.join(CACHE_DIR, f"_tv_{sid}_aggregate_credits_.json")
        if not os.path.exists(fn):
            continue
        with open(fn) as f:
            data = json.load(f)
        tv_all_cast[str(r.name)] = {c["name"] for c in data.get("cast", []) if c.get("name") in pool_set}

    def members_for_films(film_titles, animated_only=False):
        out = set()
        for ft in film_titles:
            for mid, _, is_anim, _ in movies_by_clean.get(ft.strip().lower(), []):
                if animated_only and not is_anim:
                    continue
                out.update(movie_all_cast.get(mid, ()))
        return out

    return {
        "director_members": director_members,
        "char_first_members": char_first_members,
        "tv_all_cast": tv_all_cast,
        "animated_puzzle_casts": animated_puzzle_casts,
        "members_for_films": members_for_films,
    }
