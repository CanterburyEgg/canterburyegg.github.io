"""
Hollywood Connections puzzle generator.

Reads the actor/movie/TV universe built by buildUniverse.py and writes daily puzzles to
jsons/puzzle_batch.json.

Every puzzle has four groups of four actors:
  * slot 1: a "screen" group (a movie, a TV show, a franchise, or a role several actors played)
  * slot 2: an "other" group (names, awards, careers, life facts)
  * slots 3-4: wildcards (either kind; at most 3 screen groups per puzzle)
and exactly one group of each difficulty tier: yellow (easiest), green, blue, purple.

Board rules:
  * One answer only: no actor on the board fits a group they aren't in (every template knows all
    of its members, including borderline "extra" ones).
  * Restricted actors (anchored to one show, or must-includes with under 2 options) never appear
    in name groups, anchored ones only in their own show's group, and at most 1 per puzzle.
  * At most 2 low-option actors (exactly 2 possible groups) per puzzle.

Usage (from the repo root):
    python3 scripts/hollywood_connections/puzzleFactory_new.py

Generates the full batch from scratch: puzzle #1 is START_DATE (Pacific time on the site).
"""
import argparse
import itertools
import json
import math
import os
import random
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from datetime import date, timedelta

import pandas as pd

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import hc_extensions as ext

TARGET = 730                           # puzzles to generate
START_DATE = date(2026, 12, 1)         # must match START_DATE in hollywood-connections.html
OUTPUT = 'jsons/puzzle_batch.json'
MAX_SCREEN = 4                         # allow 4 distinct screen flavors (still capped at <=2 movies, >=3 families)
FRANCHISE_SHARE = 0.36                 # ~1 in 2.8 puzzles has a franchise group across 50 franchises
FRANCHISE_TOP_CREDITS = 8              # franchise film in actor's top 8 by role score (or top-4 billed in any franchise film)
FRANCHISE_MAX_ORDER = 5                # ...and they must be billed in its top 6

# ==========================================
# 1. DATA
# ==========================================
df = pd.read_csv('lists/hc_actors.csv').fillna('')
movies_df = pd.read_csv('lists/hc_movies.csv').fillna('')
shows_df = pd.read_csv('lists/hc_shows.csv').fillna('')
roles_df = pd.read_csv('lists/hc_roles.csv').fillna('')

# Specialty actors: non-actors or one-off fourths for iconic groups/squads. They're restricted
# (options=1), so they only ever appear in the hand/squad/specialty groups that list them, never in name groups.
SPECIALTY = [
    dict(name="LeBron James", profile_path="/wcAzgD7NFT61iUJURIY26FaCVyB.jpg", first_name="LeBron", last_name="James", initials="LJ"),
    dict(name="Michael Jordan", profile_path="/ffwq9sh7213MuPojsjc3x86QGOQ.jpg", first_name="Michael", last_name="Jordan", initials="MJ"),
    dict(name="Harold Ramis", profile_path="/kmTMTxthkDAsygk3Am4IUSVYYRi.jpg", first_name="Harold", last_name="Ramis", initials="HR"),
    dict(name="Shaquille O'Neal", profile_path="/dPpPU1y7JEOQHVGv6vNLcCDJhLP.jpg", first_name="Shaquille", last_name="O'Neal", initials="SO"),
] + ext.EXTRA_SPECIALTY
_existing_names = set(df['name'])
_spec_rows = [
    {**dict(rank=len(df) + i + 1, options=1, anchored_show='', movie_credits='', tv_shows=''), **s}
    for i, s in enumerate(SPECIALTY) if s['name'] not in _existing_names
]
df = pd.concat([df, pd.DataFrame(_spec_rows)], ignore_index=True).fillna('')
if ext.EXCLUDED_ACTORS:
    df = df[~df['name'].isin(ext.EXCLUDED_ACTORS)].reset_index(drop=True)


def _split(v):
    return set(x.strip() for x in str(v).split('|') if x.strip())


ALL_NAMES = df['name'].tolist()
POOL = set(ALL_NAMES)
PROFILE = dict(zip(df['name'], df['profile_path']))
FIRST = dict(zip(df['name'], df['first_name']))
LAST = dict(zip(df['name'], df['last_name']))
INITIALS = dict(zip(df['name'], df['initials']))
MOVIE_SET = {n: _split(v) for n, v in zip(df['name'], df['movie_credits'])}
TV_SET = {n: _split(v) for n, v in zip(df['name'], df['tv_shows'])}
OPTIONS = dict(zip(df['name'], df['options']))
ANCHORED = {n: s for n, s in zip(df['name'], df['anchored_show']) if s}
RESTRICTED = set(ANCHORED) | {n for n, o in OPTIONS.items() if o < 2}
LOW_OPTION = {n for n, o in OPTIONS.items() if o == 2}
MOVIE_VOTES = dict(zip(movies_df['title'], movies_df['vote_count']))
MOVIE_YEAR = {t: int(y) for t, y in zip(movies_df['title'], movies_df['year']) if str(y).isdigit()}
ANIMATED = set(movies_df.loc[movies_df['animated'].astype(str) == 'True', 'title'])
SHOW_VOTES = dict(zip(shows_df['name'], shows_df['votes']))
ORDER = {(r.name, r.title): int(r.order) for r in roles_df.itertuples()}
# Give specialty Back to the Future leads proper billing so they qualify for the franchise
for _btf in ("Back to the Future", "Back to the Future Part II", "Back to the Future Part III"):
    ORDER.setdefault(("Lea Thompson", _btf), 2)
    ORDER.setdefault(("Thomas F. Wilson", _btf), 3)


def _age_votes(title):
    """Age-adjusted TMDB votes (same curve as buildUniverse.movie_weight) so classics aren't penalized."""
    v = MOVIE_VOTES.get(title, 5000)
    yr = MOVIE_YEAR.get(title, 2010)
    boost = min(3.0, 1.0 + max(0, 2010 - yr) * 0.04)
    return v * boost


def _role_score(actor, title):
    o = ORDER.get((actor, title), 8)
    bw = 1.2 if o <= 1 else 0.85 if o <= 3 else 0.5 if o <= 5 else 0.25 if o <= 7 else 0.15
    return max(0.05, math.log10(max(1000, _age_votes(title))) - 3.0) * bw


# Order each actor's movies by true role score (lead billing * age-boosted votes), not raw TMDB vote count.
TOP_MOVIES = {
    n: sorted(MOVIE_SET[n], key=lambda m: -_role_score(n, m))[:FRANCHISE_TOP_CREDITS]
    for n in ALL_NAMES
}
TOP8_MOVIES = TOP_MOVIES

# Deep cuts: billed below 10th, or a voice role in a live-action movie (Bill Skarsgård voicing Kro in
# Eternals). They still count as members, so they never appear alongside the group, but they're never picked.
DEEP = {(r.name, r.title) for r in roles_df.itertuples()
        if r.kind == 'movie' and (r.order >= 10 or (str(r.voice) == 'True' and r.title not in ANIMATED))}

# Birthplaces (from the older actor universe scrape) back the nationality groups
_uni = pd.read_csv('lists/actor_universe.csv').fillna('').drop_duplicates('name')
BIRTH_PLACE = {n: bp for n, bp in zip(_uni['name'], _uni['birth_place']) if n in POOL and str(bp).strip()}


def _nationality_extras(countries, also):
    """Everyone a player might argue fits a nationality group: born there, the hand-listed edge cases
    (born elsewhere but raised there), and anyone we have no birthplace for. They're never picked,
    but they can never share a board with the group either."""
    born = {n for n, bp in BIRTH_PLACE.items() if any(p.strip() in countries for p in bp.split(','))}
    return sorted(born | set(also) | (POOL - set(BIRTH_PLACE)))

# ==========================================
# 2. HAND LISTS
# picks: clearly fit (used to build groups). extra: borderline (a player could argue they fit),
# so they count as members for the one-answer check and never appear on a board with the group.
# Lists only need to cover the actor pool. diff: base difficulty (0 = easiest, 1 = hardest).
# ==========================================
HAND = {
    # ---- awards
    "Best Actor Oscar Winners": dict(family="award", diff=0.45, picks=[
        "Adrien Brody", "Al Pacino", "Anthony Hopkins", "Ben Kingsley", "Brendan Fraser", "Casey Affleck",
        "Cillian Murphy", "Colin Firth", "Daniel Day-Lewis", "Denzel Washington", "Dustin Hoffman",
        "Eddie Redmayne", "F. Murray Abraham", "Forest Whitaker", "Gary Oldman", "Gene Hackman",
        "Geoffrey Rush", "Jack Nicholson", "Jamie Foxx", "Jeff Bridges", "Jeremy Irons", "Joaquin Phoenix",
        "Jon Voight", "Kevin Spacey", "Leonardo DiCaprio", "Marlon Brando", "Matthew McConaughey",
        "Michael Douglas", "Nicolas Cage", "Paul Newman", "Philip Seymour Hoffman", "Rami Malek",
        "Richard Dreyfuss", "Robert De Niro", "Robert Duvall", "Russell Crowe", "Sean Penn", "Tom Hanks",
        "Will Smith", "William Hurt"], extra=[]),
    "Best Actress Oscar Winners": dict(family="award", diff=0.45, picks=[
        "Brie Larson", "Cate Blanchett", "Charlize Theron", "Diane Keaton", "Ellen Burstyn", "Emma Stone",
        "Emma Thompson", "Frances McDormand", "Gwyneth Paltrow", "Halle Berry", "Helen Hunt", "Helen Mirren",
        "Hilary Swank", "Holly Hunter", "Jennifer Lawrence", "Jessica Chastain", "Jessica Lange",
        "Jodie Foster", "Julia Roberts", "Julianne Moore", "Julie Andrews", "Kate Winslet", "Kathy Bates",
        "Maggie Smith", "Marion Cotillard", "Meryl Streep", "Michelle Yeoh", "Natalie Portman",
        "Nicole Kidman", "Olivia Colman", "Reese Witherspoon", "Renée Zellweger", "Sally Field",
        "Sandra Bullock", "Susan Sarandon"], extra=[]),
    # Only winners since 2000 are picks (the ones people remember). Earlier winners still count as
    # members so they never appear alongside it; non-winners are fair game as red herrings.
    "People's Sexiest Man Alive": dict(family="award", diff=0.5, picks=[
        "Brad Pitt", "Pierce Brosnan", "Ben Affleck", "Johnny Depp", "Jude Law", "Matthew McConaughey",
        "George Clooney", "Matt Damon", "Hugh Jackman", "Ryan Reynolds", "Bradley Cooper", "Channing Tatum",
        "Chris Hemsworth", "Dwayne Johnson", "Idris Elba", "Michael B. Jordan", "Paul Rudd", "Chris Evans",
        "Patrick Dempsey", "John Krasinski"],
        extra=["Denzel Washington", "Harrison Ford", "Richard Gere", "Tom Cruise", "Mel Gibson", "Sean Connery",
               "Patrick Swayze", "Nick Nolte", "Mark Harmon"]),   # pre-2000 winners: they did win
    "Knighted or Made a Dame": dict(family="life", diff=0.55, picks=[
        "Anthony Hopkins", "Ian McKellen", "Patrick Stewart", "Michael Caine", "Ben Kingsley",
        "Daniel Day-Lewis", "Kenneth Branagh", "Judi Dench", "Maggie Smith", "Helen Mirren", "Emma Thompson",
        "Julie Andrews", "Mark Rylance", "Sean Connery", "Alec Guinness", "Christopher Lee", "Ian Holm",
        "Michael Gambon", "John Hurt", "Jonathan Pryce", "Gary Oldman", "Imelda Staunton"], extra=[]),
    # ---- careers
    "SNL Cast Members": dict(family="career", diff=0.5, picks=[
        "Adam Sandler", "Amy Poehler", "Andy Samberg", "Ben Stiller", "Bill Hader", "Bill Murray",
        "Billy Crystal", "Chris Rock", "Dan Aykroyd", "Eddie Murphy", "Jason Sudeikis", "Jenny Slate",
        "Joan Cusack", "Julia Louis-Dreyfus", "Kristen Wiig", "Maya Rudolph", "Mike Myers",
        "Robert Downey Jr.", "Rob Schneider", "Sarah Silverman", "Tina Fey", "Will Ferrell"],
        extra=[]),
    # ---- archetypes (vague by nature, so long borderline lists)
    "Action Heroes": dict(family="archetype", diff=0.3, picks=[
        "Arnold Schwarzenegger", "Sylvester Stallone", "Bruce Willis", "Tom Cruise", "Jason Statham",
        "Keanu Reeves", "Vin Diesel", "Dwayne Johnson", "Jackie Chan", "Linda Hamilton", "Sigourney Weaver",
        "Charlize Theron", "Michelle Rodriguez"],
        extra=["Liam Neeson", "Gerard Butler", "Mark Wahlberg", "Matt Damon", "Chris Hemsworth", "Chris Evans",
               "Jason Momoa", "Dave Bautista", "John Cena", "Wesley Snipes", "Dolph Lundgren", "Jet Li",
               "Donnie Yen", "Kurt Russell", "Mel Gibson", "Harrison Ford", "Denzel Washington",
               "Nicolas Cage", "Kate Beckinsale", "Gal Gadot", "Scarlett Johansson", "Angelina Jolie",
               "Uma Thurman", "Michelle Yeoh", "Tom Hardy", "Idris Elba", "Daniel Craig", "Pierce Brosnan",
               "Sean Connery", "Ving Rhames", "Carl Weathers", "Terry Crews", "Ryan Reynolds", "Hugh Jackman",
               "Henry Cavill", "Jeremy Renner", "Paul Walker", "Tyrese Gibson", "Alan Ritchson",
               "Frank Grillo", "Karl Urban", "Chris Pratt", "Michael Biehn", "Bob Odenkirk", "Milla Jovovich",
               "Jean Reno", "Jason Clarke", "Kiefer Sutherland", "Gina Carano"]),
    "Rom-Com Icons": dict(family="archetype", diff=0.4, picks=[
        "Julia Roberts", "Hugh Grant", "Meg Ryan", "Tom Hanks", "Jennifer Aniston", "Matthew McConaughey",
        "Sandra Bullock", "Reese Witherspoon", "Drew Barrymore", "Cameron Diaz", "Richard Gere",
        "Kate Hudson", "Jennifer Lopez"],
        extra=["Bradley Cooper", "Ryan Gosling", "Rachel McAdams", "Anne Hathaway", "Emma Stone",
               "Steve Carell", "Paul Rudd", "Adam Sandler", "Ashton Kutcher", "Ben Stiller", "Vince Vaughn",
               "Owen Wilson", "Colin Firth", "Renée Zellweger", "Amy Adams", "Mila Kunis", "Zooey Deschanel",
               "Isla Fisher", "Rebel Wilson", "Channing Tatum", "Zac Efron", "Jennifer Garner", "Gerard Butler",
               "Kristen Bell", "Emma Roberts", "Lily James", "Billy Crystal", "Diane Keaton", "Glen Powell",
               "Katherine Heigl", "Sydney Sweeney", "Amanda Seyfried", "Anna Faris", "Kevin James",
               "Leslie Mann", "Kate Winslet", "Rose Byrne", "Vanessa Hudgens", "Julia Stiles"]),
    "Scream Queens": dict(family="archetype", diff=0.5, picks=[
        "Jamie Lee Curtis", "Neve Campbell", "Courteney Cox", "Sarah Michelle Gellar", "Jenna Ortega",
        "Vera Farmiga"],
        extra=["Toni Collette", "Anya Taylor-Joy", "Lupita Nyong'o",
               "Winona Ryder", "Drew Barrymore", "Florence Pugh", "Jessica Biel", "Emily Blunt", "Elisabeth Moss",
               "Rose McGowan", "Sigourney Weaver", "Mckenna Grace", "Joey King", "Jessica Chastain",
               "Naomi Watts", "Sarah Paulson", "Kathy Bates", "Selma Blair", "Kate Beckinsale", "Heather Graham",
               "Linda Hamilton", "Milla Jovovich", "Taissa Farmiga", "Mia Goth", "Abigail Breslin"]),
    # ---- nationality (picks: known as that nationality; extras: born there, raised there, or no birthplace data)
    "Australians": dict(family="life", diff=0.38, picks=[
        "Chris Hemsworth", "Liam Hemsworth", "Margot Robbie", "Cate Blanchett", "Hugh Jackman", "Heath Ledger",
        "Toni Collette", "Rose Byrne", "Geoffrey Rush", "Rebel Wilson", "Nicole Kidman", "Eric Bana"],
        extra=_nationality_extras(["Australia"], ["Russell Crowe", "Naomi Watts", "Mel Gibson", "Sam Worthington",
                                                  "Isla Fisher", "Guy Pearce"])),
    "Canadians": dict(family="life", diff=0.5, picks=[
        "Ryan Reynolds", "Rachel McAdams", "Jim Carrey", "Mike Myers", "Michael J. Fox", "Seth Rogen",
        "Ryan Gosling", "Dan Aykroyd", "Catherine O'Hara", "Sandra Oh", "Michael Cera", "Will Arnett",
        "Elliot Page", "Donald Sutherland", "Christopher Plummer", "Evangeline Lilly"],
        extra=_nationality_extras(["Canada"], ["Keanu Reeves", "Kiefer Sutherland"])),
    "Irish": dict(family="life", diff=0.55, picks=[
        "Cillian Murphy", "Colin Farrell", "Liam Neeson", "Saoirse Ronan", "Brendan Gleeson", "Domhnall Gleeson",
        "Pierce Brosnan", "Jamie Dornan"],
        extra=_nationality_extras(["Ireland", "Northern Ireland"], ["Michael Fassbender", "Richard Harris",
                                                                    "Kenneth Branagh", "Sam Neill", "Michael Gambon"])),
    # ---- other careers (roles = what's shown on reveal)
    "Also Directed Movies": dict(family="career", diff=0.45, picks=[
        "Ben Affleck", "Clint Eastwood", "Bradley Cooper", "Mel Gibson", "Kevin Costner", "Jon Favreau",
        "John Krasinski", "Olivia Wilde", "George Clooney", "Kenneth Branagh", "Ben Stiller", "Danny DeVito",
        "Sylvester Stallone"],
        roles={"Ben Affleck": "Argo", "Clint Eastwood": "Unforgiven", "Bradley Cooper": "A Star Is Born",
               "Mel Gibson": "Braveheart", "Kevin Costner": "Dances with Wolves", "Jon Favreau": "Iron Man",
               "John Krasinski": "A Quiet Place", "Olivia Wilde": "Booksmart", "George Clooney": "Good Night, and Good Luck",
               "Kenneth Branagh": "Belfast", "Ben Stiller": "Zoolander", "Danny DeVito": "Matilda",
               "Sylvester Stallone": "Rocky IV"},
        extra=["Angelina Jolie", "Denzel Washington", "Jonah Hill", "Seth Rogen", "Tom Hanks", "Ethan Hawke",
               "Natalie Portman", "Andy Serkis", "Jodie Foster", "Robert De Niro", "Sean Penn", "Gary Oldman",
               "Edward Norton", "Jason Bateman", "Elizabeth Banks", "Brie Larson", "Chris Evans", "Keanu Reeves",
               "Joseph Gordon-Levitt", "James Franco", "Ryan Gosling", "Steve Buscemi", "Tim Robbins",
               "Tommy Lee Jones", "Viggo Mortensen", "Maggie Gyllenhaal", "Ralph Fiennes", "Morgan Freeman",
               "Jack Nicholson", "Paul Newman", "Al Pacino", "Michael Keaton", "Kevin Bacon", "Dev Patel",
               "Taika Waititi", "Jordan Peele", "Greta Gerwig", "Ron Howard", "Rob Reiner", "Robert Redford"]),
    "Rappers Turned Actors": dict(family="career", diff=0.4, picks=[
        "Ice Cube", "Ludacris", "Common", "Awkwafina", "Will Smith", "Mark Wahlberg", "Donald Glover"],
        extra=["Queen Latifah", "LL Cool J", "Snoop Dogg", "50 Cent", "Ice-T", "Method Man", "Mos Def",
               "Kid Cudi", "Machine Gun Kelly", "Jaden Smith", "Daveed Diggs", "Tyrese Gibson"]),
    "Pop Stars Turned Actors": dict(family="career", diff=0.35, picks=[
        "Justin Timberlake", "Jennifer Lopez", "Selena Gomez", "Zendaya", "Harry Styles", "Mandy Moore"],
        extra=["Jamie Foxx", "Jack Black", "Hugh Jackman", "Will Smith", "Donald Glover", "Mark Wahlberg",
               "Vanessa Hudgens", "Zac Efron", "Jared Leto", "Keanu Reeves", "Johnny Depp", "Zooey Deschanel",
               "Scarlett Johansson", "Tyrese Gibson", "Ryan Gosling", "Jeff Bridges", "Kristen Bell",
               "Hilary Duff", "Miley Cyrus", "Lady Gaga", "Cher", "Beyoncé", "Dolly Parton"]),
    # ---- family and relationships (roles = the famous relative / ex, shown on reveal)
    "Famous Parent": dict(family="life", diff=0.5, picks=[
        "Michael Douglas", "Jamie Lee Curtis", "Kate Hudson", "Angelina Jolie", "Zoë Kravitz", "Dakota Johnson",
        "Laura Dern", "Gwyneth Paltrow", "Drew Barrymore", "Ben Stiller", "Josh Brolin", "Charlie Sheen",
        "Jeff Bridges", "Bryce Dallas Howard", "Jaden Smith"],
        roles={"Michael Douglas": "Kirk Douglas", "Jamie Lee Curtis": "Tony Curtis", "Kate Hudson": "Goldie Hawn",
               "Angelina Jolie": "Jon Voight", "Zoë Kravitz": "Lenny Kravitz", "Dakota Johnson": "Melanie Griffith",
               "Laura Dern": "Bruce Dern", "Gwyneth Paltrow": "Blythe Danner", "Drew Barrymore": "John Drew Barrymore",
               "Ben Stiller": "Jerry Stiller", "Josh Brolin": "James Brolin", "Charlie Sheen": "Martin Sheen",
               "Jeff Bridges": "Lloyd Bridges", "Bryce Dallas Howard": "Ron Howard", "Jaden Smith": "Will Smith"},
        extra=["Nicolas Cage", "Jason Schwartzman", "Scott Eastwood", "Anjelica Huston", "Carrie Fisher",
               "Maya Rudolph", "Emma Roberts", "Margaret Qualley", "Maya Hawke", "Lily-Rose Depp", "Jack Quaid",
               "Rashida Jones", "Kiefer Sutherland", "Liv Tyler", "Jane Fonda", "Bridget Fonda", "Zoey Deutch",
               "Chris Pine", "Jake Gyllenhaal", "Maggie Gyllenhaal", "Isabella Rossellini", "Colin Hanks",
               "Emilio Estevez", "Allison Williams", "Sofia Coppola", "Tracee Ellis Ross", "Kate Beckinsale"]),
    "Dated Brad Pitt": dict(family="life", diff=0.55, picks=[
        "Jennifer Aniston", "Angelina Jolie", "Gwyneth Paltrow", "Juliette Lewis"],
        extra=["Brad Pitt", "Geena Davis", "Christina Applegate"]),
    "Dated Ben Affleck": dict(family="life", diff=0.55, picks=[
        "Jennifer Lopez", "Jennifer Garner", "Gwyneth Paltrow", "Ana de Armas"],
        extra=["Ben Affleck"]),
    "Married a Music Star": dict(family="life", diff=0.55, picks=[
        "Gwyneth Paltrow", "Nicole Kidman", "Jessica Biel", "Jennifer Lopez", "Priyanka Chopra Jonas",
        "Sophie Turner", "Liam Hemsworth", "Sean Penn", "Nicolas Cage", "Cameron Diaz", "Russell Brand",
        "David Harbour"],
        roles={"Gwyneth Paltrow": "Chris Martin", "Nicole Kidman": "Keith Urban", "Jessica Biel": "Justin Timberlake",
               "Jennifer Lopez": "Marc Anthony", "Priyanka Chopra Jonas": "Nick Jonas", "Sophie Turner": "Joe Jonas",
               "Liam Hemsworth": "Miley Cyrus", "Sean Penn": "Madonna", "Nicolas Cage": "Lisa Marie Presley",
               "Cameron Diaz": "Benji Madden", "Russell Brand": "Katy Perry", "David Harbour": "Lily Allen"},
        extra=["Kate Hudson", "Julia Roberts", "Renée Zellweger", "Zooey Deschanel", "Halle Berry", "Josh Duhamel",
               "Michelle Williams", "Ellen Pompeo", "Elizabeth Olsen", "Christina Applegate", "Mandy Moore",
               "Beyoncé", "Selena Gomez", "Carey Mulligan", "Kat Dennings", "Liv Tyler", "Keira Knightley",
               "Elisabeth Moss", "Madonna"]),
    "Famous Commercial Faces": dict(family="career", diff=0.45, picks=[
        "Matthew McConaughey", "Ryan Reynolds", "Jeff Goldblum", "Jamie Lee Curtis", "Samuel L. Jackson",
        "Jennifer Garner", "Nicole Kidman", "Ben Affleck", "Morgan Freeman", "Matt Damon"],
        roles={"Matthew McConaughey": "Lincoln", "Ryan Reynolds": "Mint Mobile", "Jeff Goldblum": "Apartments.com",
               "Jamie Lee Curtis": "Activia", "Samuel L. Jackson": "Capital One", "Jennifer Garner": "Capital One",
               "Nicole Kidman": "AMC Theatres", "Ben Affleck": "Dunkin'", "Morgan Freeman": "Visa",
               "Matt Damon": "Crypto.com"},
        extra=["Jennifer Aniston", "George Clooney", "Brad Pitt", "Charlize Theron", "Alec Baldwin", "Bill Murray",
               "Will Ferrell", "Paul Rudd", "John Krasinski", "Danny DeVito", "Bryan Cranston", "Kevin Bacon",
               "Josh Duhamel", "Dwayne Johnson", "Keanu Reeves"]),
    "Has a Twin": dict(family="life", diff=0.75, picks=[
        "Scarlett Johansson", "Ashton Kutcher", "Vin Diesel", "Rami Malek", "Kiefer Sutherland",
        "Linda Hamilton", "Billy Dee Williams"],
        roles={"Scarlett Johansson": "Hunter", "Ashton Kutcher": "Michael", "Vin Diesel": "Paul",
               "Rami Malek": "Sami", "Kiefer Sutherland": "Rachel", "Linda Hamilton": "Leslie",
               "Billy Dee Williams": "Loretta"},
        extra=[]),
    # ---- staple role groups (Dec 2026 grill). Picks were vetted for knowability; extras are everyone
    # else who arguably fits. Groups in DISTINCT_ROLES never use two actors from the same movie.
    "Sang in a Movie Musical": dict(family="role", diff=0.4, picks=[
        "Hugh Jackman", "Anne Hathaway", "Meryl Streep", "Emma Stone", "Ryan Gosling", "Zac Efron",
        "Amanda Seyfried", "Russell Crowe", "Nicole Kidman", "Ewan McGregor", "Catherine Zeta-Jones",
        "Renée Zellweger", "John Travolta", "Bradley Cooper", "Timothée Chalamet", "Johnny Depp",
        "Helena Bonham Carter", "Pierce Brosnan", "Eddie Redmayne", "Julie Andrews", "Emily Blunt"],
        roles={"Hugh Jackman": "The Greatest Showman", "Anne Hathaway": "Les Misérables", "Meryl Streep": "Mamma Mia!",
               "Emma Stone": "La La Land", "Ryan Gosling": "La La Land", "Zac Efron": "The Greatest Showman",
               "Amanda Seyfried": "Mamma Mia!", "Russell Crowe": "Les Misérables", "Nicole Kidman": "Moulin Rouge!",
               "Ewan McGregor": "Moulin Rouge!", "Catherine Zeta-Jones": "Chicago", "Renée Zellweger": "Chicago",
               "John Travolta": "Grease", "Bradley Cooper": "A Star Is Born", "Timothée Chalamet": "Wonka",
               "Johnny Depp": "Sweeney Todd", "Helena Bonham Carter": "Sweeney Todd", "Pierce Brosnan": "Mamma Mia!",
               "Eddie Redmayne": "Les Misérables", "Julie Andrews": "The Sound of Music",
               "Emily Blunt": "Mary Poppins Returns"},
        extra=["Ansel Elgort", "Beyoncé", "Jamie Foxx", "Jennifer Hudson", "Queen Latifah", "Richard Gere",
               "Ariana Grande", "Cynthia Erivo", "Rachel Zegler", "Lady Gaga", "Joaquin Phoenix", "Reese Witherspoon",
               "Austin Butler", "Taron Egerton", "Anna Kendrick", "Rebel Wilson", "Chris Pine", "James Corden",
               "Taylor Swift", "Judi Dench", "Idris Elba", "Ian McKellen", "Colin Firth", "Stellan Skarsgård",
               "Christine Baranski", "Lily James", "Cher", "Andy Garcia", "Michelle Pfeiffer", "Amanda Bynes",
               "James Marsden", "Amy Adams", "Christopher Walken", "Zendaya", "Michelle Williams",
               "Rebecca Ferguson", "Vanessa Hudgens", "Andrew Garfield", "Gerard Butler", "Emmy Rossum",
               "Patrick Wilson", "Madonna", "Antonio Banderas", "Jonathan Pryce", "Lin-Manuel Miranda",
               "Alan Rickman", "Sacha Baron Cohen", "Christina Aguilera", "Stanley Tucci", "Cameron Diaz",
               "Rose Byrne", "Sam Elliott", "Hugh Grant", "Olivia Colman", "Keegan-Michael Key", "Rowan Atkinson",
               "Jim Broadbent", "John Leguizamo", "Ben Whishaw", "Julie Walters", "Dominic Cooper",
               "Halle Bailey", "Melissa McCarthy", "Javier Bardem", "Emma Watson", "Dan Stevens", "Luke Evans",
               "Josh Gad", "Kevin Kline", "Emma Thompson", "Will Smith", "Naomi Scott", "Gal Gadot",
               "Michelle Yeoh", "Jeff Goldblum", "Jonathan Bailey", "Selena Gomez", "Zoe Saldaña",
               "Sarah Jessica Parker", "Bette Midler", "Kathy Najimy", "Jason Segel", "Tim Curry",
               "Susan Sarandon", "Will Ferrell", "Rachel McAdams", "Hailee Steinfeld", "Kristin Chenoweth"]),
    "Played a Spy": dict(family="role", diff=0.3, picks=[
        "Daniel Craig", "Pierce Brosnan", "Sean Connery", "Tom Cruise", "Matt Damon", "Scarlett Johansson",
        "Mike Myers", "Brad Pitt", "Angelina Jolie", "Jennifer Lawrence", "Charlize Theron", "Steve Carell",
        "Arnold Schwarzenegger", "Taron Egerton", "Colin Firth", "Melissa McCarthy"],
        roles={"Daniel Craig": "Bond", "Pierce Brosnan": "Bond", "Sean Connery": "Bond", "Tom Cruise": "Mission: Impossible",
               "Matt Damon": "Bourne", "Scarlett Johansson": "Black Widow", "Mike Myers": "Austin Powers",
               "Brad Pitt": "Mr. & Mrs. Smith", "Angelina Jolie": "Salt", "Jennifer Lawrence": "Red Sparrow",
               "Charlize Theron": "Atomic Blonde", "Steve Carell": "Get Smart", "Arnold Schwarzenegger": "True Lies",
               "Taron Egerton": "Kingsman", "Colin Firth": "Kingsman", "Melissa McCarthy": "Spy"},
        extra=["Gary Oldman", "Henry Cavill", "Ryan Gosling", "Jason Statham", "Jude Law", "Rose Byrne", "Halle Berry",
               "Rebecca Ferguson", "Simon Pegg", "Ving Rhames", "Jeremy Renner", "Vin Diesel", "Chris Evans",
               "Ana de Armas", "Florence Pugh", "Kevin Costner", "Liam Neeson", "Denzel Washington", "Mark Strong",
               "Samuel L. Jackson", "Tom Hardy", "Chris Pine", "Ben Affleck", "Harrison Ford", "Alec Baldwin",
               "John Krasinski", "Mila Kunis", "Kate McKinnon", "Ashton Kutcher", "Robert Redford", "Kevin Hart",
               "Dwayne Johnson", "John Malkovich", "Bruce Willis", "Helen Mirren", "Morgan Freeman",
               "Michael Caine", "Jessica Chastain", "Penélope Cruz", "Lupita Nyong'o", "Owen Wilson",
               "Eddie Murphy", "Jackie Chan", "Jamie Lee Curtis", "Bill Paxton", "Julia Stiles", "Joan Allen",
               "Léa Seydoux", "Judi Dench", "Ralph Fiennes", "Ben Whishaw", "Naomie Harris", "Anne Hathaway",
               "Dwayne Johnson", "Henry Cavill", "Armie Hammer", "Alicia Vikander", "Elizabeth Debicki",
               "John David Washington", "Robert Pattinson", "Kurt Russell", "Cobie Smulders", "Sebastian Stan"]),
    "Played a Gangster": dict(family="role", diff=0.55, picks=[
        "Al Pacino", "Marlon Brando", "Robert De Niro", "Joe Pesci", "Ray Liotta", "James Gandolfini",
        "Denzel Washington", "Leonardo DiCaprio", "Daniel Day-Lewis"],
        roles={"Al Pacino": "The Godfather", "Marlon Brando": "The Godfather", "Robert De Niro": "Goodfellas",
               "Joe Pesci": "Goodfellas", "Ray Liotta": "Goodfellas", "James Gandolfini": "The Sopranos",
               "Denzel Washington": "American Gangster", "Leonardo DiCaprio": "Gangs of New York",
               "Daniel Day-Lewis": "Gangs of New York"},
        extra=["Johnny Depp", "Tom Hardy", "Jack Nicholson", "Cillian Murphy", "Sylvester Stallone", "James Caan",
               "Andy Garcia", "Robert Duvall", "Tom Hanks", "Paul Newman", "Daniel Craig", "Jude Law",
               "Jason Statham", "Colin Farrell", "Brendan Gleeson", "Ray Winstone", "Benicio del Toro", "Matt Damon",
               "Harvey Keitel", "Tim Roth", "Samuel L. Jackson", "John Travolta", "Ving Rhames",
               "Christopher Walken", "Wesley Snipes", "Sharon Stone", "Brad Pitt", "Vince Vaughn", "Sean Penn",
               "Michael Imperioli", "Steve Buscemi", "Michael Shannon", "Liam Neeson", "Jon Bernthal", "Idris Elba",
               "Dennis Hopper", "Gary Oldman", "Mickey Rourke", "Edie Falco", "Lorraine Bracco", "Diane Keaton",
               "Michael Caine", "Josh Brolin", "Ryan Gosling", "Emma Stone", "Kevin Costner", "Sean Connery"]),
    "Played a Teacher": dict(family="role", diff=0.4, picks=[
        "Robin Williams", "Jack Black", "Cameron Diaz", "J.K. Simmons", "Tina Fey", "Bryan Cranston",
        "Samuel L. Jackson", "Alan Rickman", "Maggie Smith", "Michelle Pfeiffer"],
        roles={"Robin Williams": "Dead Poets Society", "Jack Black": "School of Rock", "Cameron Diaz": "Bad Teacher",
               "J.K. Simmons": "Whiplash", "Tina Fey": "Mean Girls", "Bryan Cranston": "Breaking Bad",
               "Samuel L. Jackson": "Coach Carter", "Alan Rickman": "Harry Potter", "Maggie Smith": "Harry Potter",
               "Michelle Pfeiffer": "Dangerous Minds"},
        extra=["Hilary Swank", "Julia Roberts", "Paul Giamatti", "Kevin Hart", "Richard Dreyfuss",
               "Morgan Freeman", "Jason Segel", "Justin Timberlake", "Matthew Broderick", "Michael Caine",
               "Kenneth Branagh", "Emma Thompson", "Jim Broadbent", "Michael Gambon", "Richard Harris",
               "David Thewlis", "Imelda Staunton", "Brendan Gleeson", "Robbie Coltrane", "Hugh Jackman",
               "Sidney Poitier", "Denzel Washington", "Patrick Stewart", "James McAvoy", "Kevin Kline",
               "Cate Blanchett", "Judi Dench", "Ryan Gosling", "Edward James Olmos", "Kathy Bates",
               "Gary Oldman", "Ralph Fiennes", "Jenna Ortega", "Catherine Zeta-Jones", "Will Ferrell",
               "Mila Kunis", "Kristen Bell", "Kirsten Dunst", "Lisa Kudrow", "Jason Sudeikis"]),
    "Played a Lawyer": dict(family="role", diff=0.4, picks=[
        "Tom Cruise", "Denzel Washington", "Tom Hanks", "Reese Witherspoon", "Matthew McConaughey",
        "Bob Odenkirk", "Julia Roberts", "Jim Carrey", "Joe Pesci"],
        roles={"Tom Cruise": "A Few Good Men", "Denzel Washington": "Philadelphia", "Tom Hanks": "Philadelphia",
               "Reese Witherspoon": "Legally Blonde", "Matthew McConaughey": "The Lincoln Lawyer",
               "Bob Odenkirk": "Better Call Saul", "Julia Roberts": "The Pelican Brief", "Jim Carrey": "Liar Liar",
               "Joe Pesci": "My Cousin Vinny"},
        extra=["Keanu Reeves", "Al Pacino", "George Clooney", "Paul Newman", "Richard Gere", "Edward Norton",
               "Gregory Peck", "Ben Affleck", "Sandra Bullock", "Kevin Spacey", "Demi Moore", "Kevin Bacon",
               "Gene Hackman", "Robert Duvall", "Robert Downey Jr.", "Glenn Close", "John Travolta", "Viola Davis",
               "Kerry Washington", "Sarah Paulson", "David Schwimmer", "Courtney B. Vance", "Harrison Ford",
               "Jake Gyllenhaal", "Mark Ruffalo", "Anne Hathaway", "Jessica Lange", "Laura Linney",
               "Matthew Broderick", "Sigourney Weaver", "Jennifer Garner", "Charlie Day", "Jeremy Strong",
               "Marisa Tomei", "Diane Lane", "Holly Hunter", "Jeanne Tripplehorn", "Rosamund Pike", "Liam Neeson",
               "Ed Harris", "Michael Douglas", "Alicia Silverstone", "Ethan Hawke", "Jared Leto"]),
    "Played a Princess": dict(family="role", diff=0.25, picks=[
        "Emma Watson", "Lily James", "Kristen Stewart", "Anne Hathaway", "Carrie Fisher", "Robin Wright",
        "Amy Adams", "Elle Fanning"],
        roles={"Emma Watson": "Belle", "Lily James": "Cinderella", "Kristen Stewart": "Snow White",
               "Anne Hathaway": "The Princess Diaries", "Carrie Fisher": "Leia", "Robin Wright": "Buttercup",
               "Amy Adams": "Enchanted", "Elle Fanning": "Aurora"},
        extra=["Natalie Portman", "Gal Gadot", "Florence Pugh", "Kirsten Dunst", "Emma Corrin", "Charlize Theron",
               "Julia Roberts", "Lily Collins", "Rachel Zegler", "Naomi Scott", "Halle Bailey", "Drew Barrymore",
               "Julie Andrews", "Mandy Moore", "Kristen Bell", "Liv Tyler", "Cate Blanchett", "Selena Gomez",
               "Demi Lovato", "Margot Robbie", "Saoirse Ronan", "Vanessa Hudgens", "Millie Bobby Brown",
               "Joey King", "Zendaya", "Rebecca Ferguson", "Claire Danes", "Keira Knightley", "Daisy Ridley",
               "Angelina Jolie", "Hilary Duff", "Claire Foy", "Vanessa Kirby", "Olivia Colman", "Helen Mirren"]),
    "Played a Real Athlete": dict(family="role", diff=0.6, picks=[
        "Will Smith", "Chadwick Boseman", "Margot Robbie", "Robert De Niro", "Christian Bale"],
        roles={"Will Smith": "Ali", "Chadwick Boseman": "Jackie Robinson", "Margot Robbie": "Tonya Harding",
               "Robert De Niro": "Raging Bull", "Christian Bale": "Ford v Ferrari"},
        extra=["Mark Wahlberg", "Chris Hemsworth", "Zac Efron", "Dwayne Johnson", "Matt Damon", "Taron Egerton",
               "Emma Stone", "Steve Carell", "Brad Pitt", "Russell Crowe", "Daniel Brühl", "Mark Ruffalo",
               "Channing Tatum", "Miles Teller", "Shia LaBeouf", "John Goodman", "Tommy Lee Jones",
               "Dennis Quaid", "Liev Schreiber", "Harrison Ford", "Kurt Russell", "Jeremy Allen White",
               "Sebastian Stan", "Paul Walter Hauser", "Allison Janney", "Jared Leto", "Adam Driver",
               "Andrew Garfield", "Penélope Cruz", "Will Ferrell", "Cuba Gooding Jr.", "Keanu Reeves"]),
    # ---- staple award / career groups
    "Best Supporting Actor Oscar Winners": dict(family="award", diff=0.7, picks=[
        "Heath Ledger", "Christoph Waltz", "J.K. Simmons", "Mahershala Ali", "Brad Pitt", "Robert Downey Jr.",
        "Sam Rockwell", "Kieran Culkin", "Christian Bale", "Javier Bardem", "Jared Leto", "Morgan Freeman",
        "Tommy Lee Jones", "Cuba Gooding Jr.", "Joe Pesci", "Robin Williams"],
        extra=["Daniel Kaluuya", "Denzel Washington", "Jack Nicholson", "George Clooney", "Alan Arkin",
               "Benicio del Toro", "Tim Robbins", "Michael Caine", "Gene Hackman", "Jim Broadbent", "Mark Rylance",
               "Chris Cooper", "Kevin Spacey", "Ke Huy Quan", "Troy Kotsur", "Christopher Plummer", "Kevin Kline",
               "Martin Landau", "Sean Connery", "Robert De Niro", "Jack Palance", "Louis Gossett Jr.",
               "Timothy Hutton", "Walter Matthau", "Jason Robards"]),
    "Best Supporting Actress Oscar Winners": dict(family="award", diff=0.7, picks=[
        "Anne Hathaway", "Viola Davis", "Lupita Nyong'o", "Octavia Spencer", "Penélope Cruz", "Angelina Jolie",
        "Jamie Lee Curtis", "Laura Dern", "Allison Janney", "Whoopi Goldberg", "Catherine Zeta-Jones"],
        extra=["Cate Blanchett", "Jennifer Hudson", "Jennifer Connelly", "Alicia Vikander", "Patricia Arquette",
               "Tilda Swinton", "Rachel Weisz", "Marisa Tomei", "Kim Basinger", "Judi Dench", "Marcia Gay Harden",
               "Renée Zellweger", "Anna Paquin", "Melissa Leo", "Mo'Nique", "Regina King", "Zoe Saldaña",
               "Da'Vine Joy Randolph", "Ariana DeBose", "Youn Yuh-jung", "Mira Sorvino", "Juliette Binoche",
               "Dianne Wiest", "Geena Davis", "Jessica Lange", "Meryl Streep", "Brenda Fricker", "Mercedes Ruehl"]),
    "Frat Pack": dict(family="career", diff=0.5, picks=[
        "Will Ferrell", "Ben Stiller", "Vince Vaughn", "Owen Wilson", "Luke Wilson", "Jack Black", "Steve Carell"],
        extra=["Paul Rudd"]),
    # ---- exact-four non-media groups (each can only run once)
    "Three-Time Acting Oscar Winners": dict(family="award", diff=0.8, picks=[
        "Daniel Day-Lewis", "Meryl Streep", "Jack Nicholson", "Frances McDormand"],
        extra=["Katharine Hepburn", "Ingrid Bergman", "Walter Brennan"]),
    "Directed a Best Picture Winner": dict(family="career", diff=0.65, picks=[
        "Mel Gibson", "Kevin Costner", "Clint Eastwood", "Ben Affleck"],
        roles={"Mel Gibson": "Braveheart", "Kevin Costner": "Dances with Wolves", "Clint Eastwood": "Unforgiven",
               "Ben Affleck": "Argo"},
        extra=["Robert Redford", "Laurence Olivier"]),
    "Daughter of a Music Legend": dict(family="life", diff=0.6, picks=[
        "Zoë Kravitz", "Liv Tyler", "Rashida Jones", "Maya Rudolph"],
        roles={"Zoë Kravitz": "Lenny Kravitz", "Liv Tyler": "Steven Tyler", "Rashida Jones": "Quincy Jones",
               "Maya Rudolph": "Minnie Riperton"},
        extra=["Lily Collins", "Tracee Ellis Ross", "Miley Cyrus", "Liza Minnelli", "Willow Smith", "Kate Hudson"]),
    "Former Mouseketeers": dict(family="career", diff=0.5, picks=[
        "Ryan Gosling", "Justin Timberlake", "Keri Russell", "Christina Aguilera"],
        extra=["Britney Spears"]),
    "Dated Taylor Swift": dict(family="life", diff=0.45, picks=[
        "Jake Gyllenhaal", "Tom Hiddleston", "Harry Styles", "Taylor Lautner"],
        extra=["Joe Jonas", "Joe Alwyn", "John Mayer"]),
    "Known by One Name": dict(family="career", diff=0.2, picks=[
        "Zendaya", "Common", "Ludacris", "Awkwafina", "Ice-T", "Cher", "Madonna", "Eminem", "Rihanna",
        "Beyoncé", "Sting"],
        extra=[]),
    # ---- life facts
    "Child Stars": dict(family="life", diff=0.45, picks=[
        "Macaulay Culkin", "Haley Joel Osment", "Drew Barrymore", "Dakota Fanning", "Millie Bobby Brown",
        "Daniel Radcliffe", "Emma Watson", "Elijah Wood", "Jodie Foster", "Kirsten Dunst", "Natalie Portman",
        "Mckenna Grace", "Finn Wolfhard", "Jaden Smith", "Rupert Grint", "Freddie Highmore", "Lindsay Lohan",
        "Christina Ricci", "Anna Paquin"],
        extra=["Elle Fanning", "Scarlett Johansson", "Joaquin Phoenix", "Leonardo DiCaprio", "Christian Bale",
               "Jake Gyllenhaal", "Sean Astin", "Michael J. Fox", "Chloë Grace Moretz", "Hailee Steinfeld",
               "Saoirse Ronan", "Asa Butterfield", "Josh Hutcherson", "Joey King", "Iain Armitage",
               "Ty Simpkins", "Jack Dylan Grazer", "Kodi Smit-McPhee", "Zendaya", "Selena Gomez",
               "Neil Patrick Harris", "Tom Holland", "Emma Roberts", "Jamie Bell", "Tye Sheridan",
               "Nick Robinson", "Abigail Breslin", "Ryan Gosling", "Justin Timberlake", "Kristen Stewart",
               "Mila Kunis", "Miranda Cosgrove", "Vanessa Hudgens", "Zac Efron", "Jennifer Love Hewitt",
               "Sarah Michelle Gellar", "Keri Russell", "Michelle Williams", "Topher Grace", "Mara Wilson",
               "Jacob Tremblay", "Dafne Keen", "Noah Schnapp", "Gaten Matarazzo", "Caleb McLaughlin",
               "Sadie Sink", "Brooke Shields", "Tatum O'Neal", "Kurt Russell", "Ron Howard", "Wil Wheaton",
               "Corey Feldman", "River Phoenix", "Thora Birch", "Alyson Hannigan", "Melissa Joan Hart"]),

    # ---- added Nov 27: shared roles and character types
    "Played Catwoman": dict(family="role", diff=0.2, picks=[
        "Michelle Pfeiffer", "Anne Hathaway", "Zoë Kravitz", "Halle Berry"], extra=[]),
    "Played Lex Luthor": dict(family="role", diff=0.8, picks=[
        "Gene Hackman", "Kevin Spacey", "Jesse Eisenberg", "Nicholas Hoult"], extra=[]),
    "Played Dr. Watson": dict(family="role", diff=0.55, picks=[
        "Jude Law", "Martin Freeman", "Lucy Liu", "John C. Reilly"], extra=[]),
    "Played a Batman Villain": dict(family="role", diff=0.38, picks=['Heath Ledger', 'Jack Nicholson', 'Joaquin Phoenix', 'Jared Leto', 'Tom Hardy', 'Cillian Murphy', 'Danny DeVito', 'Colin Farrell', 'Jim Carrey', 'Paul Dano', 'Tommy Lee Jones', 'Aaron Eckhart', 'Arnold Schwarzenegger', 'Uma Thurman', 'Liam Neeson', 'Margot Robbie'],
        extra=['Marion Cotillard', 'Michelle Pfeiffer', 'Anne Hathaway', 'Zoë Kravitz', 'Halle Berry', 'Mark Hamill', 'Zach Galifianakis', 'Jenny Slate']),
    "Played a Bond Villain": dict(family="role", diff=0.55, picks=['Javier Bardem', 'Christoph Waltz', 'Mads Mikkelsen', 'Rami Malek', 'Sean Bean', 'Christopher Walken', 'Christopher Lee', 'Jonathan Pryce', 'Famke Janssen'],
        extra=['Dave Bautista', 'Benicio del Toro', 'Rosamund Pike']),
    "Bond Girls": dict(family="role", diff=0.38, picks=[
        "Halle Berry", "Eva Green", "Léa Seydoux", "Ana de Armas", "Rosamund Pike", "Michelle Yeoh",
        "Olga Kurylenko", "Gemma Arterton", "Monica Bellucci", "Kim Basinger"],
        extra=["Famke Janssen", "Naomie Harris"]),
    "Played Jesus": dict(family="role", diff=0.8, picks=[
        "Willem Dafoe", "Jim Caviezel", "Ewan McGregor", "Max von Sydow"], extra=["Christian Bale"]),
    "Played the Devil": dict(family="role", diff=0.8, picks=['Al Pacino', 'Robert De Niro', 'Harvey Keitel', 'Jack Nicholson', 'Peter Stormare'],
        extra=['Viggo Mortensen', 'Tim Curry']),
    "Played the President": dict(family="role", diff=0.55, picks=['Harrison Ford', 'Morgan Freeman', 'Bill Pullman', 'Michael Douglas', 'Jamie Foxx', 'Kevin Kline', 'Jack Nicholson', 'Terry Crews', 'Daniel Day-Lewis', 'Josh Brolin', 'Anthony Hopkins', 'Aaron Eckhart', 'Martin Sheen', 'Kevin Spacey', 'Julia Louis-Dreyfus', 'Robin Williams'],
        extra=['Woody Harrelson', 'Jeff Bridges', 'Bill Murray', 'James Marsden', 'Liev Schreiber', 'John Cusack', 'Greg Kinnear', 'Brendan Gleeson', 'Tony Goldwyn', 'Geena Davis', 'James Cromwell', 'Danny Glover', 'Gene Hackman', 'Bryan Cranston', 'Glenn Close', 'Sebastian Stan']),
    "Played a Boxer": dict(family="role", diff=0.5, picks=['Sylvester Stallone', 'Robert De Niro', 'Hilary Swank', 'Mark Wahlberg', 'Christian Bale', 'Will Smith', 'Russell Crowe', 'Michael B. Jordan', 'Jake Gyllenhaal', 'Denzel Washington', 'Brad Pitt', 'Carl Weathers', 'Dolph Lundgren'],
        extra=['Daniel Day-Lewis', 'Wesley Snipes', 'Morgan Freeman', 'Hugh Jackman', 'Tom Hardy', 'Joel Edgerton']),
    "Played a Sports Coach": dict(family="role", diff=0.55, picks=['Denzel Washington', 'Al Pacino', 'Gene Hackman', 'Jason Sudeikis', 'Kyle Chandler', 'Samuel L. Jackson', 'Kurt Russell', 'Will Ferrell', 'Philip Seymour Hoffman'],
        extra=['Kevin Costner', 'Matthew McConaughey', 'Ben Affleck', 'Ed Harris', 'Woody Harrelson', 'Keanu Reeves', 'Morgan Freeman', 'Clint Eastwood', 'Brad Pitt', 'Adam Sandler']),
    "Played a Real Musician": dict(family="role", diff=0.5, picks=['Rami Malek', 'Taron Egerton', 'Joaquin Phoenix', 'Reese Witherspoon', 'Jamie Foxx', 'Chadwick Boseman', 'Marion Cotillard', 'Renée Zellweger', 'Val Kilmer', 'Timothée Chalamet', 'Bradley Cooper', 'Jennifer Lopez', 'Angela Bassett', 'Viola Davis', 'Edward Norton'],
        extra=['Gary Oldman', 'Don Cheadle', 'Ethan Hawke', 'Paul Dano', 'John Cusack', 'Kristen Stewart', 'Dakota Fanning', 'Tom Hiddleston', 'Kurt Russell', 'Cate Blanchett', 'Heath Ledger', 'Christian Bale', 'Richard Gere', 'Ben Whishaw', 'Michael Shannon', 'Jonathan Rhys Meyers', 'Kevin Spacey', 'Forest Whitaker', 'Jessica Chastain', 'Anthony Mackie', 'Jamie Bell']),
    "Played an Astronaut": dict(family="role", diff=0.38, picks=['Tom Hanks', 'Kevin Bacon', 'Bill Paxton', 'Gary Sinise', 'Ryan Gosling', 'Matt Damon', 'Jessica Chastain', 'Sandra Bullock', 'George Clooney', 'Matthew McConaughey', 'Anne Hathaway', 'Bruce Willis', 'Ben Affleck'],
        extra=['Brad Pitt', 'Natalie Portman', 'Ed Harris', 'Dennis Quaid', 'Jake Gyllenhaal', 'Ryan Reynolds', 'Rebecca Ferguson', 'Cillian Murphy', 'Chris Evans', 'Kate Mara', 'Michael Peña', 'Sebastian Stan', 'Wes Bentley', 'Owen Wilson', 'Steve Buscemi', 'Michael Clarke Duncan', 'Will Patton', 'Felicity Jones', 'Kyle Chandler', 'Jon Hamm', 'Hiroyuki Sanada', 'Rose Byrne', 'Michelle Yeoh', 'Benedict Wong', 'Jason Clarke', 'Tim Robbins', 'Don Cheadle', 'Connie Nielsen']),
    "Famously Played a 'John'": dict(family="role", diff=0.8, picks=[
        "Keanu Reeves", "Bruce Willis", "Sylvester Stallone", "Michael Clarke Duncan", "Taylor Kitsch",
        "Samuel L. Jackson"],
        roles={"Keanu Reeves": "Wick", "Bruce Willis": "McClane", "Sylvester Stallone": "Rambo",
               "Michael Clarke Duncan": "Coffey", "Taylor Kitsch": "Carter", "Samuel L. Jackson": "Shaft"},
        extra=["Arnold Schwarzenegger", "Kit Harington", "Kevin Costner", "Russell Crowe", "Robin Williams",
               "Christian Bale", "Jason Clarke", "Tom Hardy", "Jude Law", "Martin Freeman"]),
    "Famously Played a 'Jack'": dict(family="role", diff=0.8, picks=[
        "Johnny Depp", "Leonardo DiCaprio", "Jack Nicholson", "Tom Cruise", "John Krasinski"],
        roles={"Johnny Depp": "Sparrow", "Leonardo DiCaprio": "Dawson", "Jack Nicholson": "Torrance",
               "Tom Cruise": "Reacher", "John Krasinski": "Ryan"},
        extra=["Jake Gyllenhaal", "Kurt Russell", "Harrison Ford", "Alec Baldwin", "Ben Affleck", "Chris Pine",
               "Keanu Reeves", "Michael Douglas", "George Clooney", "Robert De Niro", "Michael Caine",
               "Sylvester Stallone"]),
    "Played a TV Doctor": dict(family="role", diff=0.38, picks=[
        "Hugh Laurie", "Ellen Pompeo", "Patrick Dempsey", "Sandra Oh", "George Clooney", "Freddie Highmore",
        "Neil Patrick Harris", "Alan Alda", "Omar Epps", "Lisa Edelstein", "Jesse Spencer", "Justin Chambers",
        "Chandra Wilson", "Robert Sean Leonard", "Jennifer Morrison", "Olivia Wilde"], extra=[]),
    # ---- added Nov 27: careers and life facts
    "Former Disney Channel Stars": dict(family="career", diff=0.38, picks=['Zendaya', 'Selena Gomez', 'Vanessa Hudgens', 'Zac Efron', 'Shia LaBeouf', 'Ryan Gosling', 'Justin Timberlake', 'Jenna Ortega'],
        extra=['Keri Russell', 'Lindsay Lohan']),
    "Started in Stand-Up": dict(family="career", diff=0.38, picks=[
        "Kevin Hart", "Chris Rock", "Steve Martin", "Eddie Murphy", "Jim Carrey", "Robin Williams",
        "Billy Crystal", "Sarah Silverman", "Adam Sandler", "Ray Romano", "Tim Allen", "Martin Lawrence",
        "Zach Galifianakis", "Whoopi Goldberg", "Jamie Foxx", "Kevin James", "Denis Leary", "T.J. Miller",
        "Rob Schneider", "Craig Robinson", "Marlon Wayans", "David Cross", "Jenny Slate", "Ken Jeong",
        "Patton Oswalt", "Kumail Nanjiani"],
        extra=["Seth Rogen", "Michael Keaton", "Bob Odenkirk", "Awkwafina"]),
    "Hosted the Oscars": dict(family="career", diff=0.55, picks=['Billy Crystal', 'Steve Martin', 'Whoopi Goldberg', 'Chris Rock', 'Hugh Jackman', 'Anne Hathaway', 'James Franco', 'Neil Patrick Harris', 'Alec Baldwin', 'Regina Hall'],
        extra=['Alan Alda', 'Robin Williams', 'Michael Caine', 'Ellen Burstyn']),
    "Has a Famous Acting Sibling": dict(family="life", diff=0.55, picks=['Owen Wilson', 'Luke Wilson', 'Chris Hemsworth', 'Liam Hemsworth', 'Jake Gyllenhaal', 'Maggie Gyllenhaal', 'Casey Affleck', 'Ben Affleck', 'Dave Franco', 'James Franco', 'Bill Skarsgård', 'Alexander Skarsgård', 'Elle Fanning', 'Dakota Fanning', 'Rooney Mara', 'Kate Mara', 'Charlie Sheen', 'John Cusack', 'Joan Cusack', 'Marlon Wayans'],
        extra=['Elizabeth Olsen', 'Joaquin Phoenix', 'Alec Baldwin', 'Zooey Deschanel', 'Macaulay Culkin', 'Jeff Bridges', 'Julia Roberts', 'Kate Hudson', 'Anjelica Huston', 'Danny Huston', 'Jason Bateman', 'Haley Joel Osment', 'Jason Schwartzman', 'Dan Aykroyd', 'Jamie Lee Curtis', 'Michael Douglas', 'Martin Sheen', 'Ben Stiller']),
    # ---- iconic character names (picks: roles fans know by name; roles = surname shown on reveal)
    "Famously Played a 'Bruce'": dict(family="role", diff=0.8, picks=['Christian Bale', 'Ben Affleck', 'Robert Pattinson', 'Michael Keaton', 'George Clooney', 'Val Kilmer', 'Mark Ruffalo', 'Edward Norton', 'Eric Bana', 'Jim Carrey'],
        roles={'Christian Bale': 'Wayne', 'Ben Affleck': 'Wayne', 'Robert Pattinson': 'Wayne', 'Michael Keaton': 'Wayne', 'George Clooney': 'Wayne', 'Val Kilmer': 'Wayne', 'Mark Ruffalo': 'Banner', 'Edward Norton': 'Banner', 'Eric Bana': 'Banner', 'Jim Carrey': 'Nolan'},
        extra=[]),
    "Famously Played a 'Peter'": dict(family="role", diff=0.8, picks=['Tobey Maguire', 'Andrew Garfield', 'Tom Holland', 'Chris Pratt', 'Bill Murray', 'Robin Williams'],
        roles={'Tobey Maguire': 'Parker', 'Andrew Garfield': 'Parker', 'Tom Holland': 'Parker', 'Chris Pratt': 'Quill', 'Bill Murray': 'Venkman', 'Robin Williams': 'Pan'},
        extra=['John Heard', 'Miles Teller']),
    "Famously Played a 'Harry'": dict(family="role", diff=0.8, picks=['Daniel Radcliffe', 'Joe Pesci', 'Billy Crystal', 'Colin Firth', 'James Franco'],
        roles={'Daniel Radcliffe': 'Potter', 'Joe Pesci': 'Lyme', 'Billy Crystal': 'Burns', 'Colin Firth': 'Hart', 'James Franco': 'Osborn'},
        extra=['Bruce Willis', 'Arnold Schwarzenegger', 'Jeff Daniels', 'Alan Rickman']),
    "Famously Played a 'Michael'": dict(family="role", diff=0.8, picks=['Al Pacino', 'Steve Carell', 'Jason Bateman', 'George Clooney'],
        roles={'Al Pacino': 'Corleone', 'Steve Carell': 'Scott', 'Jason Bateman': 'Bluth', 'George Clooney': 'Clayton'},
        extra=['Dustin Hoffman']),
    "Famously Played an 'Elizabeth'": dict(family="role", diff=0.8, picks=['Keira Knightley', 'Cate Blanchett', 'Helen Mirren', 'Olivia Colman', 'Imelda Staunton'],
        roles={'Keira Knightley': 'Swann', 'Cate Blanchett': 'the Queen', 'Helen Mirren': 'the Queen', 'Olivia Colman': 'the Queen', 'Imelda Staunton': 'the Queen'},
        extra=[]),
    "Famously Played a 'Doc'": dict(family="role", diff=0.8, picks=['Christopher Lloyd', 'Val Kilmer', 'Paul Newman', 'Alfred Molina'],
        roles={'Christopher Lloyd': 'Brown', 'Val Kilmer': 'Holliday', 'Paul Newman': 'Hudson', 'Alfred Molina': 'Ock'},
        extra=[]),
    "Played Both a Marvel and DC Character": dict(family="role", diff=0.8, picks=[
        'Ryan Reynolds', 'Ben Affleck', 'Michael Keaton', 'Tom Hardy', 'Jared Leto', 'Christian Bale', 'Josh Brolin',
        'Halle Berry', 'Idris Elba', 'J.K. Simmons', 'Willem Dafoe', 'Russell Crowe', 'Laurence Fishburne',
        'Tommy Lee Jones', 'Michelle Pfeiffer', 'Zoë Kravitz', 'Colin Farrell', 'Nicolas Cage'],
        roles={'Ryan Reynolds': 'Deadpool / Green Lantern', 'Ben Affleck': 'Daredevil / Batman',
               'Michael Keaton': 'Vulture / Batman', 'Tom Hardy': 'Venom / Bane', 'Jared Leto': 'Morbius / Joker',
               'Christian Bale': 'Gorr / Batman', 'Josh Brolin': 'Thanos / Jonah Hex', 'Halle Berry': 'Storm / Catwoman',
               'Idris Elba': 'Heimdall / Bloodsport', 'J.K. Simmons': 'J. Jonah Jameson / Commissioner Gordon',
               'Willem Dafoe': 'Green Goblin / Vulko', 'Russell Crowe': 'Zeus / Jor-El',
               'Laurence Fishburne': 'Bill Foster / Perry White', 'Tommy Lee Jones': 'Col. Phillips / Two-Face',
               'Michelle Pfeiffer': 'Janet van Dyne / Catwoman', 'Zoë Kravitz': 'Angel / Catwoman',
               'Colin Farrell': 'Bullseye / Penguin', 'Nicolas Cage': 'Ghost Rider / Superman'},
        extra=['Djimon Hounsou', 'Zachary Levi', 'Jeffrey Wright', 'Angela Bassett', 'Hugo Weaving',
               'Dolph Lundgren', 'Henry Cavill', 'Mahershala Ali', 'Taika Waititi', 'Jennifer Garner',
               'Jason Momoa', "Vincent D'Onofrio", 'Karl Urban', 'Michael Shannon', 'Mark Strong']),
    "Played Santa": dict(family="role", diff=0.6, picks=[
        'Tim Allen', 'Kurt Russell', 'David Harbour', 'J.K. Simmons', 'Mel Gibson', 'Paul Giamatti'],
        roles={'Tim Allen': 'The Santa Clause', 'Kurt Russell': 'The Christmas Chronicles',
               'David Harbour': 'Violent Night', 'J.K. Simmons': 'Red One', 'Mel Gibson': 'Fatman',
               'Paul Giamatti': 'Fred Claus'},
        extra=['Vince Vaughn', 'Richard Attenborough', 'Ed Asner', 'Billy Bob Thornton', 'Jim Broadbent',
               'Tom Hanks', 'Dan Aykroyd', 'Kelsey Grammer', 'Bill Murray', 'Jim Carrey']),
    # ---- one-off texture groups (roles = the movie/show/band shown on reveal)
    "Played Themselves": dict(family="role", diff=0.6, picks=[
        'John Malkovich', 'Nicolas Cage', 'Bill Murray', 'Neil Patrick Harris', 'Keanu Reeves', 'Seth Rogen', 'James Franco'],
        roles={'John Malkovich': 'Being John Malkovich', 'Nicolas Cage': 'The Unbearable Weight of Massive Talent',
               'Bill Murray': 'Zombieland', 'Neil Patrick Harris': 'Harold & Kumar', 'Keanu Reeves': 'Always Be My Maybe',
               'Seth Rogen': 'This Is the End', 'James Franco': 'This Is the End'},
        extra=['Jonah Hill', 'Michael Cera', 'Danny McBride', 'Emma Watson', 'Jay Baruchel', 'Craig Robinson',
               'Jean-Claude Van Damme', 'Patrick Stewart', 'Brad Pitt', 'Kevin Bacon', 'Tom Cruise', 'Matt Damon',
               'Ben Affleck', 'Jimmy Fallon', 'Ryan Reynolds', 'Bruce Willis', 'Julia Roberts']),
    "Played a Vampire": dict(family="role", diff=0.4, picks=[
        'Tom Cruise', 'Brad Pitt', 'Robert Pattinson', 'Kristen Stewart', 'Gary Oldman', 'Kate Beckinsale',
        'Wesley Snipes', 'Kirsten Dunst', 'Antonio Banderas', 'Johnny Depp', 'Colin Farrell', 'Christopher Lee'],
        roles={'Tom Cruise': 'Interview with the Vampire', 'Brad Pitt': 'Interview with the Vampire',
               'Robert Pattinson': 'Twilight', 'Kristen Stewart': 'Twilight', 'Gary Oldman': "Bram Stoker's Dracula",
               'Kate Beckinsale': 'Underworld', 'Wesley Snipes': 'Blade', 'Kirsten Dunst': 'Interview with the Vampire',
               'Antonio Banderas': 'Interview with the Vampire', 'Johnny Depp': 'Dark Shadows',
               'Colin Farrell': 'Fright Night', 'Christopher Lee': 'Dracula'},
        extra=['Nicolas Cage', 'Hailee Steinfeld', 'Michael B. Jordan', 'Jared Leto', 'Alexander Skarsgård',
               'Bill Skarsgård', 'Tom Hiddleston', 'Tilda Swinton', 'Mia Wasikowska', 'Salma Hayek Pinault',
               'Kiefer Sutherland', 'Willem Dafoe', 'Chloë Grace Moretz', 'Ian Somerhalder', 'Stephen Moyer',
               'Taylor Lautner', 'Nikki Reed', 'Ashley Greene', 'Jackson Rathbone', 'Peter Facinelli',
               'Michael Sheen', 'Dakota Fanning', 'Adam Sandler', 'Luke Evans', 'Gerard Butler', 'Bill Nighy']),
    "Played a Magician": dict(family="role", diff=0.55, picks=[
        'Hugh Jackman', 'Christian Bale', 'Edward Norton', 'Jesse Eisenberg', 'Woody Harrelson', 'Dave Franco',
        'Isla Fisher', 'Steve Carell', 'Will Arnett', 'Jim Carrey'],
        roles={'Hugh Jackman': 'The Prestige', 'Christian Bale': 'The Prestige', 'Edward Norton': 'The Illusionist',
               'Jesse Eisenberg': 'Now You See Me', 'Woody Harrelson': 'Now You See Me', 'Dave Franco': 'Now You See Me',
               'Isla Fisher': 'Now You See Me', 'Steve Carell': 'The Incredible Burt Wonderstone',
               'Will Arnett': 'Arrested Development', 'Jim Carrey': 'The Incredible Burt Wonderstone'},
        extra=['Mark Ruffalo', 'Morgan Freeman', 'Michael Caine', 'Lizzy Caplan', 'Daniel Radcliffe', 'Steve Buscemi',
               'Olivia Wilde', 'Nicolas Cage', 'Jessica Biel', 'Paul Giamatti', 'David Bowie', 'Rebecca Hall',
               'Scarlett Johansson', 'Jason Bateman']),
    "Played Bob Dylan": dict(family="role", diff=0.8, picks=[
        'Timothée Chalamet', 'Cate Blanchett', 'Christian Bale', 'Heath Ledger', 'Ben Whishaw'],
        roles={'Timothée Chalamet': 'A Complete Unknown', 'Cate Blanchett': "I'm Not There",
               'Christian Bale': "I'm Not There", 'Heath Ledger': "I'm Not There", 'Ben Whishaw': "I'm Not There"},
        extra=['Richard Gere', 'Marcus Carl Franklin']),
    "Also Rock Musicians": dict(family="career", diff=0.55, picks=[
        'Keanu Reeves', 'Johnny Depp', 'Jared Leto', 'Jack Black', 'Ryan Gosling', 'Kevin Bacon', 'Russell Crowe',
        'Zooey Deschanel', 'Juliette Lewis', 'Jason Schwartzman'],
        roles={'Keanu Reeves': 'Dogstar', 'Johnny Depp': 'Hollywood Vampires', 'Jared Leto': 'Thirty Seconds to Mars',
               'Jack Black': 'Tenacious D', 'Ryan Gosling': "Dead Man's Bones", 'Kevin Bacon': 'The Bacon Brothers',
               'Russell Crowe': '30 Odd Foot of Grunts', 'Zooey Deschanel': 'She & Him',
               'Juliette Lewis': 'Juliette and the Licks', 'Jason Schwartzman': 'Phantom Planet'},
        extra=['Jeff Goldblum', 'Hugh Laurie', 'Jeff Bridges', 'Bruce Willis', 'Billy Bob Thornton', 'Dennis Quaid',
               'Kevin Costner', 'Steven Seagal', 'Gwyneth Paltrow', 'Scarlett Johansson', 'Jamie Foxx',
               'Justin Timberlake', 'Jennifer Lopez', 'Selena Gomez', 'Zendaya', 'Harry Styles', 'Mandy Moore',
               'Will Smith', 'Mark Wahlberg', 'Donald Glover', 'Ice Cube', 'Ludacris', 'Common', 'Awkwafina',
               'Hugh Jackman', 'Tyrese Gibson', 'Vanessa Hudgens', 'Zac Efron', 'Kristen Bell', 'Joaquin Phoenix',
               'Hailee Steinfeld', 'Taron Egerton', 'Danny Elfman', 'Tim Robbins', 'Woody Harrelson', 'Matt Berry']),
    "Played a Ghost": dict(family="role", diff=0.8, picks=[
        'Bruce Willis', 'Nicole Kidman', 'Casey Affleck', 'Michael Keaton', 'Alec Baldwin', 'Ryan Reynolds'],
        roles={'Bruce Willis': 'The Sixth Sense', 'Nicole Kidman': 'The Others', 'Casey Affleck': 'A Ghost Story',
               'Michael Keaton': 'Beetlejuice', 'Alec Baldwin': 'Beetlejuice', 'Ryan Reynolds': 'R.I.P.D.'},
        extra=['Jeff Bridges', 'Patrick Swayze', 'Geena Davis', 'Monica Bellucci', 'Willem Dafoe', 'Whoopi Goldberg',
               'Haley Joel Osment', 'Bill Murray', 'Christina Ricci', 'Kevin Costner', 'Jenna Ortega']),
    "Former Pro Athletes": dict(family="career", diff=0.4, picks=[
        'Dwayne Johnson', 'John Cena', 'Dave Bautista', 'Terry Crews', 'Carl Weathers'],
        roles={'Dwayne Johnson': 'WWE', 'John Cena': 'WWE', 'Dave Bautista': 'WWE', 'Terry Crews': 'NFL',
               'Carl Weathers': 'NFL'},
        extra=['Mark Harmon', 'Ed O\u2019Neill', "Ed O'Neill", 'Burt Reynolds', 'Jason Statham', 'Gina Carano',
               'Ronda Rousey', 'Dolph Lundgren', 'Jean-Claude Van Damme', 'Hulk Hogan', 'Mr. T', 'Michael Jordan',
               'Shaquille O\u2019Neal', 'Tom Selleck', 'Matthew McConaughey', 'Alan Ritchson', 'Channing Tatum']),
    "Played a Robot or Android": dict(family="role", diff=0.55, picks=[
        'Arnold Schwarzenegger', 'Alicia Vikander', 'Haley Joel Osment', 'Michael Fassbender', 'Robin Williams',
        'Jude Law', 'Ian Holm', 'Lance Henriksen'],
        roles={'Arnold Schwarzenegger': 'The Terminator', 'Alicia Vikander': 'Ex Machina', 'Haley Joel Osment': 'A.I.',
               'Michael Fassbender': 'Prometheus', 'Robin Williams': 'Bicentennial Man', 'Jude Law': 'A.I.',
               'Ian Holm': 'Alien', 'Lance Henriksen': 'Aliens'},
        extra=['Megan Fox', 'Scarlett Johansson', 'Mackenzie Davis', 'Robert Patrick', 'Paul Bettany', 'Alan Tudyk',
               'Rutger Hauer', 'Sean Young', 'Harrison Ford', 'Ryan Gosling', 'Ana de Armas', 'Daryl Hannah',
               'Evan Rachel Wood', 'Thandiwe Newton', 'James Marsden', 'Tessa Thompson', 'Brent Spiner',
               'Winona Ryder', 'Kristanna Loken', 'Sonoya Mizuno', 'Domhnall Gleeson', 'Anthony Daniels']),
    "Played a Pirate": dict(family="role", diff=0.4, picks=[
        'Johnny Depp', 'Geoffrey Rush', 'Dustin Hoffman', 'Hugh Jackman', 'Jason Isaacs', 'Keira Knightley'],
        roles={'Johnny Depp': 'Pirates of the Caribbean', 'Geoffrey Rush': 'Pirates of the Caribbean',
               'Dustin Hoffman': 'Hook', 'Hugh Jackman': 'Pan', 'Jason Isaacs': 'Peter Pan',
               'Keira Knightley': 'Pirates of the Caribbean'},
        extra=['Orlando Bloom', 'Ian McShane', 'Javier Bardem', 'Bill Nighy', 'Kevin McNally', 'Taika Waititi',
               'Rhys Darby', 'Jude Law', 'Rhys Ifans', 'Barkhad Abdi', 'Geena Davis', 'Matthew Modine',
               'Penélope Cruz', 'Stellan Skarsgård', 'Christopher Walken', 'Tom Hiddleston']),
    "Played an Evil Queen": dict(family="role", diff=0.55, picks=[
        'Charlize Theron', 'Julia Roberts', 'Susan Sarandon', 'Gal Gadot', 'Helena Bonham Carter', 'Tilda Swinton'],
        roles={'Charlize Theron': 'Snow White and the Huntsman', 'Julia Roberts': 'Mirror Mirror',
               'Susan Sarandon': 'Enchanted', 'Gal Gadot': 'Snow White', 'Helena Bonham Carter': 'Alice in Wonderland',
               'Tilda Swinton': 'The Chronicles of Narnia'},
        extra=['Cate Blanchett', 'Angelina Jolie', 'Emily Blunt', 'Lana Parrilla', 'Anne Hathaway', 'Glenn Close',
               'Michelle Pfeiffer', 'Uma Thurman', 'Sigourney Weaver', 'Frances McDormand']),
    "Played a Chef": dict(family="role", diff=0.6, picks=[
        'Bradley Cooper', 'Jon Favreau', 'Ralph Fiennes', 'Adam Sandler', 'Meryl Streep', 'Catherine Zeta-Jones'],
        roles={'Bradley Cooper': 'Burnt', 'Jon Favreau': 'Chef', 'Ralph Fiennes': 'The Menu', 'Adam Sandler': 'Spanglish',
               'Meryl Streep': 'Julie & Julia', 'Catherine Zeta-Jones': 'No Reservations'},
        extra=['Jeremy Allen White', 'Patton Oswalt', 'Aaron Eckhart', 'Amy Adams', 'Sienna Miller', 'John Leguizamo',
               'Helen Mirren', 'Juliette Binoche', 'Ayo Edebiri', 'Ebon Moss-Bachrach', 'Om Puri', 'Dustin Hoffman']),
    "Played a Nun": dict(family="role", diff=0.55, picks=[
        'Whoopi Goldberg', 'Meryl Streep', 'Sally Field', 'Julie Andrews', 'Maggie Smith', 'Susan Sarandon'],
        roles={'Whoopi Goldberg': 'Sister Act', 'Meryl Streep': 'Doubt', 'Sally Field': 'The Flying Nun',
               'Julie Andrews': 'The Sound of Music', 'Maggie Smith': 'Sister Act', 'Susan Sarandon': 'Dead Man Walking'},
        extra=['Sydney Sweeney', 'Taissa Farmiga', 'Margaret Qualley', 'Melissa Leo', 'Kathy Najimy', 'Audrey Hepburn',
               'Jessica Lange', 'Amy Adams', 'Vanessa Redgrave', 'Demián Bichir', 'Bonnie Aarons']),
    "Played Dracula": dict(family="role", diff=0.6, picks=[
        'Gary Oldman', 'Christopher Lee', 'Nicolas Cage', 'Gerard Butler', 'Luke Evans'],
        roles={'Gary Oldman': "Bram Stoker's Dracula", 'Christopher Lee': 'Dracula', 'Nicolas Cage': 'Renfield',
               'Gerard Butler': 'Dracula 2000', 'Luke Evans': 'Dracula Untold'},
        extra=['Adam Sandler', 'Leslie Nielsen', 'Frank Langella', 'Bela Lugosi', 'Claes Bang', 'Jonathan Rhys Meyers',
               'Richard Roxburgh', 'Rudolph Martin', 'Dominic Purcell']),
    "Played the Pope": dict(family="role", diff=0.8, picks=[
        'Anthony Hopkins', 'Jonathan Pryce', 'Jude Law', 'John Malkovich'],
        roles={'Anthony Hopkins': 'The Two Popes', 'Jonathan Pryce': 'The Two Popes', 'Jude Law': 'The Young Pope',
               'John Malkovich': 'The New Pope'},
        extra=['Ralph Fiennes', 'Stanley Tucci', 'John Lithgow', 'Isabella Rossellini']),
    # ---- sports movie stars (roles = the movie shown on reveal)
    "Baseball Movie Stars": dict(family="role", diff=0.45, picks=[
        'Kevin Costner', 'Tom Hanks', 'Brad Pitt', 'Charlie Sheen', 'Chadwick Boseman',
        'Wesley Snipes'],
        roles={'Kevin Costner': 'Field of Dreams', 'Tom Hanks': 'A League of Their Own', 'Brad Pitt': 'Moneyball',
               'Charlie Sheen': 'Major League', 'Chadwick Boseman': '42', 'Dennis Quaid': 'The Rookie',
               'Wesley Snipes': 'Major League', 'Tim Robbins': 'Bull Durham', 'Susan Sarandon': 'Bull Durham'},
        extra=['Susan Sarandon', 'Tim Robbins', 'Dennis Quaid', 'Jonah Hill', 'Clint Eastwood', 'Keanu Reeves', 'Philip Seymour Hoffman', 'Harrison Ford', 'Ray Liotta',
               'James Earl Jones', 'Tom Berenger', 'Rene Russo', 'Geena Davis', 'Madonna', 'Lori Petty',
               'Rosie O\'Donnell', 'Robert Redford', 'Glenn Close', 'Robert De Niro', 'Billy Crystal', 'Amy Adams',
               'Justin Timberlake', 'Corbin Bernsen', 'Chris Pratt', 'Jon Lovitz', 'Bill Pullman', 'Tom Selleck']),
    "Football Movie Stars": dict(family="role", diff=0.45, picks=[
        'Sandra Bullock', 'Denzel Washington', 'Adam Sandler', 'Keanu Reeves', 'Al Pacino', 'Tom Cruise', 'Cuba Gooding Jr.'],
        roles={'Sandra Bullock': 'The Blind Side', 'Denzel Washington': 'Remember the Titans',
               'Adam Sandler': 'The Waterboy', 'Keanu Reeves': 'The Replacements', 'Al Pacino': 'Any Given Sunday',
               'Will Smith': 'Concussion', 'Mark Wahlberg': 'Invincible', 'Tom Cruise': 'Jerry Maguire',
               'Cuba Gooding Jr.': 'Jerry Maguire', 'Dwayne Johnson': 'Gridiron Gang'},
        extra=['Dwayne Johnson', 'Mark Wahlberg', 'Will Smith', 'Kevin Costner', 'Chris Rock', 'Billy Bob Thornton', 'Kyle Chandler', 'Jamie Foxx', 'Cameron Diaz',
               'Ryan Gosling', 'Kathy Bates', 'Gene Hackman', 'Terry Crews', 'Sean Astin', 'Burt Reynolds',
               'Dennis Quaid', 'Renée Zellweger', 'Quinton Aaron', 'Tim McGraw', 'Henry Winkler', 'Jason Lee',
               'Nick Nolte', 'Carl Weathers', 'Jon Voight', 'LL Cool J', 'Matthew McConaughey', 'Greg Kinnear']),
    "Basketball Movie Stars": dict(family="role", diff=0.45, picks=[
        'Woody Harrelson', 'Wesley Snipes', 'Gene Hackman', 'Samuel L. Jackson', 'Adam Sandler', 'Will Ferrell', 'LeBron James', 'Michael Jordan', "Shaquille O'Neal"],
        roles={'Woody Harrelson': "White Men Can't Jump", 'Wesley Snipes': "White Men Can't Jump",
               'Gene Hackman': 'Hoosiers', 'Samuel L. Jackson': 'Coach Carter', 'Denzel Washington': 'He Got Game',
               'Adam Sandler': 'Hustle', 'Matt Damon': 'Air', 'Ben Affleck': 'Air', 'Will Ferrell': 'Semi-Pro',
               'LeBron James': 'Space Jam: A New Legacy', 'Michael Jordan': 'Space Jam', "Shaquille O'Neal": 'Kazaam'},
        extra=['Denzel Washington', 'Ben Affleck', 'Matt Damon', 'Nick Nolte', 'Bill Murray', 'Viola Davis', 'Jason Bateman', 'Chris Messina', 'Rosie Perez',
               'Dennis Hopper', 'Barbara Hershey', 'Robert Ri\'chard', 'Ashanti', 'Ray Allen', 'Queen Latifah',
               'Common', 'Don Cheadle', 'Kareem Abdul-Jabbar', 'Kevin Garnett', 'André Benjamin', 'Woody Allen']),
    # ---- shared roles
    "Played a Witch": dict(family="role", diff=0.5, picks=[
        'Nicole Kidman', 'Sandra Bullock', 'Michelle Pfeiffer', 'Susan Sarandon', 'Anjelica Huston', 'Anne Hathaway',
        'Emma Watson', 'Sarah Paulson'],
        roles={'Nicole Kidman': 'Practical Magic', 'Sandra Bullock': 'Practical Magic',
               'Michelle Pfeiffer': 'The Witches of Eastwick', 'Susan Sarandon': 'The Witches of Eastwick',
               'Anjelica Huston': 'The Witches', 'Anne Hathaway': 'The Witches', 'Emma Watson': 'Harry Potter', 'Sarah Paulson': 'American Horror Story: Coven',
               'Anya Taylor-Joy': 'The Witch'},
        extra=['Anya Taylor-Joy', 'Cher', 'Bette Midler', 'Sarah Jessica Parker', 'Kathy Najimy', 'Angelina Jolie', 'Helena Bonham Carter',
               'Maggie Smith', 'Evanna Lynch', 'Bonnie Wright', 'Tilda Swinton', 'Kiernan Shipka', 'Mia Farrow',
               'Jessica Lange', 'Emma Roberts', 'Kathryn Hahn', 'Ariana Grande', 'Cynthia Erivo',
               'Fairuza Balk', 'Neve Campbell', 'Robin Tunney', 'Alyssa Milano', 'Rose McGowan', 'Shannen Doherty',
               'Imelda Staunton', 'Julia Roberts', 'Charlize Theron', 'Michelle Yeoh', 'Gal Gadot', 'Eva Green']),
    "Played a Pilot": dict(family="role", diff=0.45, picks=[
        'Tom Cruise', 'Val Kilmer', 'Miles Teller', 'Denzel Washington', 'Tom Hanks', 'Will Smith', 'Leonardo DiCaprio',
        'Harrison Ford', 'Brie Larson'],
        roles={'Tom Cruise': 'Top Gun', 'Val Kilmer': 'Top Gun', 'Miles Teller': 'Top Gun: Maverick',
               'Denzel Washington': 'Flight', 'Tom Hanks': 'Sully', 'Will Smith': 'Independence Day',
               'Leonardo DiCaprio': 'The Aviator', 'Harrison Ford': 'Star Wars', 'Brie Larson': 'Captain Marvel'},
        extra=['Glen Powell', 'Anthony Edwards', 'Meg Ryan', 'Jennifer Connelly', 'Jon Hamm', 'Ben Affleck',
               'Josh Hartnett', 'Kurt Russell', 'Bill Pullman', 'Randy Quaid', 'Michael Fassbender', 'Leslie Nielsen',
               'Robert Hays', 'Tom Hardy', 'Chris Pratt', 'Will Poulter', 'Jake Gyllenhaal', 'Monica Barbaro',
               'Lewis Pullman', 'Hilary Swank', 'Aaron Eckhart', 'Dennis Quaid', 'Bradley Cooper', 'Dwayne Johnson',
               'Cuba Gooding Jr.', 'Liam Neeson', 'Matthew McConaughey', 'Anne Hathaway', 'Jessica Chastain',
               'Samuel L. Jackson', 'Woody Harrelson', 'Nicolas Cage', 'John Malkovich', 'Gerard Butler', 'Jodie Foster']),
    "Played a Wizard": dict(family="role", diff=0.45, picks=[
        'Daniel Radcliffe', 'Rupert Grint', 'Ian McKellen', 'Richard Harris', 'Michael Gambon', 'Jude Law'],
        roles={'Daniel Radcliffe': 'Harry Potter', 'Rupert Grint': 'Harry Potter', 'Ian McKellen': 'Gandalf',
               'Richard Harris': 'Dumbledore', 'Michael Gambon': 'Dumbledore', 'Jude Law': 'Dumbledore',
               'Benedict Cumberbatch': 'Doctor Strange', 'Nicolas Cage': "The Sorcerer's Apprentice",
               'Jay Baruchel': "The Sorcerer's Apprentice"},
        extra=['Jay Baruchel', 'Nicolas Cage', 'Benedict Cumberbatch', 'Alan Rickman', 'Ralph Fiennes', 'Tom Felton', 'Matthew Lewis', 'Gary Oldman', 'David Thewlis',
               'Eddie Redmayne', 'Johnny Depp', 'Mads Mikkelsen', 'Colin Farrell', 'Kenneth Branagh', 'Jason Isaacs',
               'Christopher Lee', 'Benedict Wong', 'Chiwetel Ejiofor', 'Tilda Swinton', 'James Franco', 'Sam Neill',
               'Matthew McConaughey', 'Idris Elba', 'Jeff Goldblum', 'Alfred Molina', 'Rachel Weisz', 'Tom Holland',
               'Chris Pratt', 'Brendan Gleeson', 'Robbie Coltrane', 'Timothy Spall', 'Ezra Miller', 'Dan Fogler']),
    # ---- seasonal (only shown in the holiday window; see SEASONAL)
    "Starred in a Christmas Movie": dict(family="role", diff=0.4, picks=[
        'Macaulay Culkin', 'Will Ferrell', 'Tim Allen', 'Jim Carrey', 'Bill Murray', 'Vince Vaughn',
        'Arnold Schwarzenegger', 'Cameron Diaz', 'Kate Winslet', 'Hugh Grant'],
        roles={'Macaulay Culkin': 'Home Alone', 'Will Ferrell': 'Elf', 'Tim Allen': 'The Santa Clause',
               'Jim Carrey': 'How the Grinch Stole Christmas', 'Bill Murray': 'Scrooged',
               'Vince Vaughn': 'Four Christmases', 'Arnold Schwarzenegger': 'Jingle All the Way',
               'Cameron Diaz': 'The Holiday', 'Kate Winslet': 'The Holiday', 'Hugh Grant': 'Love Actually'},
        extra=['Jude Law', 'Jack Black', 'Reese Witherspoon', 'Emma Thompson', 'Alan Rickman', 'Liam Neeson',
               'Keira Knightley', 'Colin Firth', 'Bill Nighy', 'Martin Freeman', 'Joe Pesci', 'Daniel Stern',
               "Catherine O'Hara", 'Zooey Deschanel', 'James Caan', 'Kurt Russell', 'David Harbour', 'J.K. Simmons',
               'Dwayne Johnson', 'Chris Evans', 'Mel Gibson', 'Paul Giamatti', 'Billy Bob Thornton', 'Tom Hanks',
               'Chevy Chase', 'Seth Rogen', 'Joseph Gordon-Levitt', 'Anthony Mackie', 'Jason Bateman',
               'Jennifer Aniston', 'T.J. Miller', 'Kate McKinnon', 'Danny DeVito', 'Matthew Broderick',
               'Emilia Clarke', 'Rachel McAdams', 'Sarah Jessica Parker', 'Diane Keaton', 'Luke Wilson',
               'Claire Danes', 'Sinbad', 'Phil Hartman', 'Ed Asner', 'Mary Steenburgen', 'Rob Schneider',
               'Tim Curry', 'John Heard', 'Robert Downey Jr.', 'Ben Affleck', 'Ice Cube', 'Kristen Bell',
               'Michael Caine', 'Jim Broadbent', 'Gary Oldman', 'Colin Hanks', 'Anna Kendrick', 'Kevin James']),
    "Played Sherlock Holmes": dict(family="role", diff=0.3, picks=[
        "Robert Downey Jr.", "Benedict Cumberbatch", "Henry Cavill", "Ian McKellen", "Will Ferrell"], extra=[]),
    "Played the Joker": dict(family="role", diff=0.25, picks=[
        "Heath Ledger", "Joaquin Phoenix", "Jack Nicholson", "Jared Leto"], extra=["Mark Hamill"]),
    "Played Batman": dict(family="role", diff=0.2, picks=[
        "Christian Bale", "Robert Pattinson", "Ben Affleck", "Michael Keaton", "George Clooney", "Val Kilmer"],
        extra=["Will Arnett"]),   # voiced Batman in The Lego Movie
    "Played Elvis Presley": dict(family="role", diff=0.6, picks=[
        "Austin Butler", "Jacob Elordi", "Kurt Russell", "Jonathan Rhys Meyers", "Michael Shannon"], extra=[]),
    "Played James Bond": dict(family="role", diff=0.15, picks=[
        "Daniel Craig", "Pierce Brosnan", "Sean Connery", "Timothy Dalton", "Roger Moore"], extra=[]),
    "Played the Hulk": dict(family="role", diff=0.3, picks=["Mark Ruffalo", "Edward Norton", "Eric Bana"], extra=[]),
    "Played Robin Hood": dict(family="role", diff=0.55, picks=[
        "Taron Egerton", "Russell Crowe", "Kevin Costner", "Cary Elwes", "Sean Connery"], extra=[]),
    "Played Jack Ryan": dict(family="role", diff=0.6, picks=[
        "John Krasinski", "Chris Pine", "Ben Affleck", "Harrison Ford", "Alec Baldwin"], extra=[]),
    "Played Spider-Man": dict(family="role", diff=0.15, picks=[
        "Tobey Maguire", "Andrew Garfield", "Tom Holland", "Jake Johnson"], extra=[]),
    "Played Superman": dict(family="role", diff=0.3, picks=[
        "Henry Cavill", "Christopher Reeve", "Brandon Routh", "Nicolas Cage", "David Corenswet"], extra=[]),
}

# ---- name wordplay (solvable by reading the board). Borderline members are computed from keywords.
NAME_LISTS = {
    "Last Name Is a Job": dict(diff=0.65, picks=[
        "Gerard Butler", "Austin Butler", "Isla Fisher", "Simon Baker", "Minnie Driver", "Holly Hunter",
        "Sigourney Weaver", "Will Smith", "Maggie Smith", "Jaden Smith"],
        keywords=["butler", "fisher", "baker", "driver", "hunter", "weaver", "smith", "cooper", "turner",
                  "chandler", "taylor", "cook", "miller", "carpenter", "mason", "archer", "porter", "gardner",
                  "potter", "thatcher", "fletcher", "sawyer", "wright", "glover", "dance", "page", "marsh",
                  "shepherd", "palmer", "parker", "walker", "barber", "farmer", "tanner", "brewer", "stewart"]),
    "Animal in the Last Name": dict(diff=0.7, picks=[
        "Megan Fox", "Michael J. Fox", "Ryan Gosling", "Rosamund Pike", "Finn Wolfhard"],
        keywords=["fox", "wolf", "gosling", "pike", "crow", "hawk", "hart", "bull", "lamb", "bear", "swan",
                  "drake", "finch", "wren", "colt", "buck", "bird", "bacon", "bean", "cage", "phoenix", "lion",
                  "seal", "mule", "eagle", "raven", "steer", "hogg", "katz", "fish"]),
    "Nature in the Last Name": dict(diff=0.65, picks=[
        "Elijah Wood", "Jonah Hill", "Sally Field", "Elizabeth Banks", "Emma Stone", "Chris Pine",
        "Carrie-Anne Moss", "Orlando Bloom"],
        keywords=["wood", "hill", "field", "bank", "stone", "pine", "moss", "bloom", "rose", "green", "lane",
                  "rock", "brook", "lake", "river", "forest", "marsh", "dale", "glen", "frost", "snow", "rain",
                  "storm", "leaf", "ford", "berg", "wright", "strong", "flower", "branch", "bush", "reed"]),
    "Food in the Name": dict(diff=0.75, picks=["Kevin Bacon", "Sean Bean", "Jon Hamm", "Brie Larson"],
        keywords=["bacon", "bean", "ham", "brie", "curry", "cooke", "cube", "olive", "rice", "pepper", "salt",
                  "berry", "candy", "cake", "pie", "pickle", "apple", "nut", "cherry", "honey", "sugar", "lemon",
                  "carrey", "kale", "corn", "bun", "gin", "rye", "mint", "jam", "basil", "butter"]),
    "Place Name in the Name": dict(diff=0.8, tokens=True, picks=[
        "Tom Holland", "Denzel Washington", "Kerry Washington", "Florence Pugh", "Dakota Fanning",
        "Dakota Johnson", "Joaquin Phoenix", "Andrew Lincoln", "Michael B. Jordan", "Orlando Bloom",
        "Bryce Dallas Howard"],
        keywords=["holland", "washington", "florence", "dakota", "phoenix", "lincoln", "jordan", "orlando",
                  "dallas", "austin", "paris", "sydney", "chelsea", "brooklyn", "savannah", "georgia", "houston",
                  "cleveland", "jackson", "madison", "denver", "london", "victoria", "india", "kerry", "hudson",
                  "troy", "camden", "charlotte", "aspen", "berkeley", "nevada", "montana", "carolina", "york",
                  "kent", "devon", "cornwall", "wales", "cuba", "chad", "jersey", "boston", "phoenix"]),
    "Car Brand in the Name": dict(diff=0.85, tokens=True, picks=[
        "Harrison Ford", "Andrew Lincoln", "Morgan Freeman", "Wes Bentley"],
        keywords=["ford", "lincoln", "morgan", "bentley", "austin", "mercedes", "chevy", "dodge", "jaguar",
                  "ferrari", "porsche", "tesla", "lexus", "audi", "fiat", "volvo", "saab", "lotus", "mazda",
                  "honda", "nissan", "jeep", "buick", "cadillac", "mini", "smart", "acura", "bugatti",
                  "maserati", "lamborghini", "mclaren", "subaru", "kia", "hyundai", "royce", "rover"]),
}

COLOR_WORDS = ["Black", "Green", "Brown", "Red", "Gold", "Grey", "Gray", "White", "Silver", "Scarlett",
               "Amber", "Ruby", "Violet", "Rose"]

NAME_KEYWORDS = ["King", "Knight", "Prince", "Duke", "Lord", "Major", "Little", "Short", "Long",
                 "Strong", "Young", "Wise", "Hart", "Good", "Black", "Green", "Brown", "White", "Gold"]

PIXAR = {"Toy Story", "Toy Story 2", "Toy Story 3", "Toy Story 4", "A Bug's Life", "Monsters, Inc.",
         "Monsters University", "Finding Nemo", "Finding Dory", "The Incredibles", "Incredibles 2", "Cars",
         "Cars 2", "Cars 3", "Ratatouille", "WALL·E", "Up", "Brave", "Inside Out", "Inside Out 2",
         "The Good Dinosaur", "Coco", "Onward", "Soul", "Luca", "Turning Red", "Lightyear", "Elemental", "Elio"}

MCU = {"Iron Man", "The Incredible Hulk", "Iron Man 2", "Thor", "Captain America: The First Avenger", "The Avengers",
       "Iron Man 3", "Thor: The Dark World", "Captain America: The Winter Soldier", "Guardians of the Galaxy",
       "Avengers: Age of Ultron", "Ant-Man", "Captain America: Civil War", "Doctor Strange",
       "Guardians of the Galaxy Vol. 2", "Spider-Man: Homecoming", "Thor: Ragnarok", "Black Panther",
       "Avengers: Infinity War", "Ant-Man and the Wasp", "Captain Marvel", "Avengers: Endgame",
       "Spider-Man: Far From Home", "Black Widow", "Shang-Chi and the Legend of the Ten Rings", "Eternals",
       "Spider-Man: No Way Home", "Doctor Strange in the Multiverse of Madness", "Thor: Love and Thunder",
       "Black Panther: Wakanda Forever", "Ant-Man and the Wasp: Quantumania", "Guardians of the Galaxy Vol. 3",
       "The Marvels", "Deadpool & Wolverine", "Captain America: Brave New World", "Thunderbolts*",
       "The Fantastic Four: First Steps"}
DC_KEYS = ["Batman", "Superman", "Justice League", "Wonder Woman", "Aquaman", "Shazam", "Suicide Squad", "Joker",
           "The Dark Knight", "Man of Steel", "Green Lantern", "Birds of Prey", "Black Adam", "The Flash",
           "Blue Beetle", "Catwoman", "Watchmen", "Constantine"]
BOND = {"Dr. No", "From Russia with Love", "Goldfinger", "Thunderball", "You Only Live Twice",
        "On Her Majesty's Secret Service", "Diamonds Are Forever", "Live and Let Die", "The Man with the Golden Gun",
        "The Spy Who Loved Me", "Moonraker", "For Your Eyes Only", "Octopussy", "A View to a Kill",
        "The Living Daylights", "Licence to Kill", "GoldenEye", "Tomorrow Never Dies", "The World Is Not Enough",
        "Die Another Day", "Casino Royale", "Quantum of Solace", "Skyfall", "Spectre", "No Time to Die",
        "Never Say Never Again"}

VOICE_FRANCHISES = {"Voiced a Toy Story Character", "Voiced a Shrek Character"}
# Computed "screen" groups: (base difficulty, rule on movie titles)
FRANCHISES = {
    "In a Harry Potter Movie": (0.25, lambda t: t.startswith("Harry Potter") or t.startswith("Fantastic Beasts")),
    "In a Star Wars Movie": (0.25, lambda t: t.startswith("Star Wars") or t in {"Rogue One: A Star Wars Story", "Solo: A Star Wars Story"}),
    "In an X-Men Movie": (0.35, lambda t: t.startswith("X-Men") or t in {"X2", "Logan", "The Wolverine", "Deadpool", "Deadpool 2", "Deadpool & Wolverine"}),
    "In a Fast & Furious Movie": (0.35, lambda t: ("Fast" in t and "Furious" in t) or t in {"Fast Five", "Furious 7", "Fast X", "2 Fast 2 Furious", "The Fate of the Furious", "F9"}),
    "In a Lord of the Rings or Hobbit Movie": (0.3, lambda t: t.startswith("The Lord of the Rings") or t.startswith("The Hobbit")),
    "In a Pirates of the Caribbean Movie": (0.35, lambda t: t.startswith("Pirates of the Caribbean")),
    "In a Hunger Games Movie": (0.35, lambda t: t.startswith("The Hunger Games")),
    "In a Jurassic Park or World Movie": (0.4, lambda t: t.startswith("Jurassic")),
    "In a Mission: Impossible Movie": (0.45, lambda t: t.startswith("Mission: Impossible")),
    "In a Twilight Movie": (0.4, lambda t: t.startswith("The Twilight Saga") or t == "Twilight"),
    "In an Avengers Movie": (0.3, lambda t: t.startswith("The Avengers") or t.startswith("Avengers")),
    "In a Batman Movie": (0.4, lambda t: "Batman" in t or t.startswith("The Dark Knight")),
    "In a Marvel Cinematic Universe Movie": (0.25, lambda t: t in MCU),
    "In a DC Superhero Movie": (0.35, lambda t: any(k in t for k in DC_KEYS)),
    "In a James Bond Movie": (0.4, lambda t: t in BOND),
    "In a Spider-Man Movie": (0.3, lambda t: "Spider-Man" in t or "Spider-Verse" in t),
    "In a Transformers Movie": (0.45, lambda t: t.startswith("Transformers") or t == "Bumblebee"),
    "In a Rocky or Creed Movie": (0.4, lambda t: t.startswith("Rocky") or t.startswith("Creed")),
    "In a Terminator Movie": (0.4, lambda t: "Terminator" in t),
    "In an Alien Movie": (0.45, lambda t: t in {"Alien", "Aliens", "Alien³", "Alien Resurrection", "Prometheus", "Alien: Covenant", "Alien: Romulus"}),
    "In a Matrix Movie": (0.35, lambda t: t.startswith("The Matrix")),
    "In a Bourne Movie": (0.45, lambda t: "Bourne" in t),
    "In an Ocean's Movie": (0.35, lambda t: t.startswith("Ocean's")),
    "In a Godfather Movie": (0.35, lambda t: t.startswith("The Godfather")),
    "In a Back to the Future Movie": (0.3, lambda t: t.startswith("Back to the Future")),
    "In an Indiana Jones Movie": (0.35, lambda t: "Indiana Jones" in t or t == "Raiders of the Lost Ark"),
    "In a Planet of the Apes Movie": (0.5, lambda t: "Planet of the Apes" in t),
    "In a Men in Black Movie": (0.4, lambda t: t.startswith("Men in Black")),
    "Voiced a Toy Story Character": (0.4, lambda t: t.startswith("Toy Story")),
    "In a Night at the Museum Movie": (0.45, lambda t: t.startswith("Night at the Museum")),
    "In a Meet the Parents Movie": (0.4, lambda t: t in {"Meet the Parents", "Meet the Fockers", "Little Fockers"}),
    "In a Hangover Movie": (0.35, lambda t: t.startswith("The Hangover")),
    "In a John Wick Movie": (0.4, lambda t: t.startswith("John Wick")),
    "In a Scream Movie": (0.45, lambda t: t.startswith("Scream")),
    "In a Conjuring Universe Movie": (0.55, lambda t: t.startswith("The Conjuring") or t.startswith("Annabelle") or t.startswith("The Nun")),
    "Voiced a Shrek Character": (0.5, lambda t: t.startswith("Shrek")),
}

# "Starred in a ___ Movie": picks are hand-approved leads (actor -> film shown on reveal); everyone who appeared in
# any of the director's films at any billing is a member, so no second foursome can sneak onto a board.
DIRECTORS = {
    "Starred in a Tarantino Movie": ['Reservoir Dogs', 'Pulp Fiction', 'Jackie Brown', 'Kill Bill: Vol. 1',
        'Kill Bill: Vol. 2', 'Death Proof', 'Inglourious Basterds', 'Django Unchained', 'The Hateful Eight',
        'Once Upon a Time in... Hollywood'],
    "Starred in a Christopher Nolan Movie": ['Memento', 'Insomnia', 'Batman Begins', 'The Prestige', 'The Dark Knight',
        'Inception', 'The Dark Knight Rises', 'Interstellar', 'Dunkirk', 'Tenet', 'Oppenheimer'],
    "Starred in a Scorsese Movie": ['Taxi Driver', 'Raging Bull', 'GoodFellas', 'Casino', 'Gangs of New York',
        'The Aviator', 'The Departed', 'Shutter Island', 'The Wolf of Wall Street', 'The Irishman',
        'Killers of the Flower Moon', 'Cape Fear', 'Hugo'],
}
DIRECTOR_PICKS = {
    "Starred in a Tarantino Movie": {
        'Samuel L. Jackson': 'Pulp Fiction', 'John Travolta': 'Pulp Fiction', 'Uma Thurman': 'Kill Bill',
        'Brad Pitt': 'Inglourious Basterds', 'Leonardo DiCaprio': 'Django Unchained', 'Jamie Foxx': 'Django Unchained',
        'Christoph Waltz': 'Django Unchained', 'Margot Robbie': 'Once Upon a Time in Hollywood',
        'Lucy Liu': 'Kill Bill'},
    "Starred in a Christopher Nolan Movie": {
        'Christian Bale': 'The Dark Knight', 'Heath Ledger': 'The Dark Knight', 'Michael Caine': 'The Dark Knight',
        'Gary Oldman': 'The Dark Knight', 'Aaron Eckhart': 'The Dark Knight', 'Leonardo DiCaprio': 'Inception',
        'Joseph Gordon-Levitt': 'Inception', 'Tom Hardy': 'Inception', 'Cillian Murphy': 'Oppenheimer',
        'Emily Blunt': 'Oppenheimer', 'Matt Damon': 'Oppenheimer', 'Matthew McConaughey': 'Interstellar',
        'Anne Hathaway': 'Interstellar', 'Hugh Jackman': 'The Prestige', 'Robert Pattinson': 'Tenet',
        'John David Washington': 'Tenet'},
    "Starred in a Scorsese Movie": {
        'Robert De Niro': 'GoodFellas', 'Joe Pesci': 'GoodFellas', 'Ray Liotta': 'GoodFellas',
        'Leonardo DiCaprio': 'The Departed', 'Jack Nicholson': 'The Departed', 'Matt Damon': 'The Departed',
        'Jonah Hill': 'The Wolf of Wall Street', 'Margot Robbie': 'The Wolf of Wall Street',
        'Al Pacino': 'The Irishman', 'Jodie Foster': 'Taxi Driver', 'Mark Ruffalo': 'Shutter Island',
        'Daniel Day-Lewis': 'Gangs of New York'},
}

# ==========================================
# 3. GROUP TEMPLATES
# A template is a possible group: everyone who qualifies (members) and who may be chosen (picks).
# ==========================================
NAME_FIRSTS = set(df['first_name'])

# ==========================================
# 2b. SQUADS: iconic exact-four groups (The Plastics, the Wolfpack). Each can only ever run once.
# title -> (source movie or show for difficulty and cooldown sharing, {actor: character})
# ==========================================
SQUADS = {
    "The Wolfpack (The Hangover)": ("The Hangover", {
        "Bradley Cooper": "Phil", "Ed Helms": "Stu", "Zach Galifianakis": "Alan", "Justin Bartha": "Doug"}),
    "The Four Horsemen (Now You See Me)": ("Now You See Me", {
        "Jesse Eisenberg": "Atlas", "Woody Harrelson": "Merritt", "Dave Franco": "Jack", "Isla Fisher": "Henley"}),
    "The Avatars (Jumanji: Welcome to the Jungle)": ("Jumanji: Welcome to the Jungle", {
        "Dwayne Johnson": "Dr. Bravestone", "Kevin Hart": "Mouse Finbar", "Jack Black": "Professor Oberon",
        "Karen Gillan": "Ruby Roundhouse"}),
    "The Misters (Reservoir Dogs)": ("Reservoir Dogs", {
        "Steve Buscemi": "Mr. Pink", "Harvey Keitel": "Mr. White", "Tim Roth": "Mr. Orange", "Michael Madsen": "Mr. Blonde"}),
    "The Angels and Bosley (Charlie's Angels)": ("Charlie's Angels (2000)", {
        "Cameron Diaz": "Natalie", "Drew Barrymore": "Dylan", "Lucy Liu": "Alex", "Bill Murray": "Bosley"}),
    "Shrek, Donkey, Fiona and Puss (Shrek 2)": ("Shrek 2", {
        "Mike Myers": "Shrek", "Eddie Murphy": "Donkey", "Cameron Diaz": "Fiona", "Antonio Banderas": "Puss in Boots"}),
    "The Guys (The Big Bang Theory)": ("The Big Bang Theory", {
        "Johnny Galecki": "Leonard", "Jim Parsons": "Sheldon", "Simon Helberg": "Howard", "Kunal Nayyar": "Raj"}),
    "The Housewives (Desperate Housewives)": ("Desperate Housewives", {
        "Teri Hatcher": "Susan", "Felicity Huffman": "Lynette", "Marcia Cross": "Bree", "Eva Longoria": "Gabrielle"}),
    "The Bluth Siblings (Arrested Development)": ("Arrested Development", {
        "Jason Bateman": "Michael", "Will Arnett": "GOB", "Portia de Rossi": "Lindsay", "Tony Hale": "Buster"}),
    "The Plastics (Mean Girls)": ("Mean Girls", {
        "Lindsay Lohan": "Cady", "Rachel McAdams": "Regina", "Amanda Seyfried": "Karen", "Lacey Chabert": "Gretchen"}),
    "The Ghostbusters (Ghostbusters, 1984)": ("Ghostbusters (1984)", {
        "Bill Murray": "Venkman", "Dan Aykroyd": "Stantz", "Harold Ramis": "Spengler", "Ernie Hudson": "Zeddemore"}),
    "The Hobbits (The Lord of the Rings)": ("The Lord of the Rings: The Fellowship of the Ring", {
        "Elijah Wood": "Frodo", "Sean Astin": "Sam", "Dominic Monaghan": "Merry", "Billy Boyd": "Pippin"}),
    "The March Sisters (Little Women, 2019)": ("Little Women", {
        "Saoirse Ronan": "Jo", "Emma Watson": "Meg", "Florence Pugh": "Amy", "Eliza Scanlen": "Beth"}),
    "The Fantastic Four (2005)": ("Fantastic Four (2005)", {
        "Ioan Gruffudd": "Mr. Fantastic", "Jessica Alba": "Invisible Woman", "Chris Evans": "Human Torch",
        "Michael Chiklis": "The Thing"}),
    "The Channel 4 News Team (Anchorman)": ("Anchorman: The Legend of Ron Burgundy", {
        "Will Ferrell": "Ron Burgundy", "Paul Rudd": "Brian Fantana", "Steve Carell": "Brick Tamland",
        "David Koechner": "Champ Kind"}),
    "The Loft Guys (New Girl)": ("New Girl", {
        "Jake Johnson": "Nick", "Max Greenfield": "Schmidt", "Lamorne Morris": "Winston", "Damon Wayans Jr.": "Coach"}),
    "The Party (Stranger Things)": ("Stranger Things", {
        "Finn Wolfhard": "Mike", "Gaten Matarazzo": "Dustin", "Caleb McLaughlin": "Lucas", "Noah Schnapp": "Will"}),
    "Mystery Inc. (Scooby-Doo)": ("Scooby-Doo", {
        "Freddie Prinze Jr.": "Fred", "Sarah Michelle Gellar": "Daphne", "Matthew Lillard": "Shaggy",
        "Linda Cardellini": "Velma"}),
    "The Ghostbusters (Ghostbusters, 2016)": ("Ghostbusters (2016)", {
        "Melissa McCarthy": "Abby", "Kristen Wiig": "Erin", "Kate McKinnon": "Holtzmann", "Leslie Jones": "Patty"}),
    "The Fantastic Four (2025)": ("The Fantastic 4: First Steps", {
        "Pedro Pascal": "Mr. Fantastic", "Vanessa Kirby": "Invisible Woman", "Joseph Quinn": "Human Torch",
        "Ebon Moss-Bachrach": "The Thing"}),
    "The Sisterhood of the Traveling Pants": ("The Sisterhood of the Traveling Pants", {
        "Blake Lively": "Bridget", "Alexis Bledel": "Lena", "America Ferrera": "Carmen", "Amber Tamblyn": "Tibby"}),
    "The Flossy Posse (Girls Trip)": ("Girls Trip", {
        "Regina Hall": "Ryan", "Jada Pinkett Smith": "Lisa", "Queen Latifah": "Sasha", "Tiffany Haddish": "Dina"}),
    "Anna, Elsa, Kristoff and Olaf (Frozen)": ("Frozen (2013)", {
        "Kristen Bell": "Anna", "Idina Menzel": "Elsa", "Jonathan Groff": "Kristoff", "Josh Gad": "Olaf"}),
    "The Golden Girls": ("The Golden Girls", {
        "Bea Arthur": "Dorothy", "Betty White": "Rose", "Rue McClanahan": "Blanche", "Estelle Getty": "Sophia"}),
    "The Liars (Pretty Little Liars)": ("Pretty Little Liars", {
        "Lucy Hale": "Aria", "Troian Bellisario": "Spencer", "Ashley Benson": "Hanna", "Shay Mitchell": "Emily"}),
    "Jerry, Elaine, George and Kramer (Seinfeld)": ("Seinfeld", {
        "Jerry Seinfeld": "Jerry", "Julia Louis-Dreyfus": "Elaine", "Jason Alexander": "George",
        "Michael Richards": "Kramer"}),
    "Carrie, Samantha, Charlotte and Miranda (Sex and the City)": ("Sex and the City", {
        "Sarah Jessica Parker": "Carrie", "Kim Cattrall": "Samantha", "Kristin Davis": "Charlotte",
        "Cynthia Nixon": "Miranda"}),
    "The Roses (Schitt's Creek)": ("Schitt's Creek", {
        "Eugene Levy": "Johnny", "Catherine O'Hara": "Moira", "Dan Levy": "David", "Annie Murphy": "Alexis"}),
    "J.D., Turk, Elliot and Dr. Cox (Scrubs)": ("Scrubs", {
        "Zach Braff": "J.D.", "Donald Faison": "Turk", "Sarah Chalke": "Elliot", "John C. McGinley": "Dr. Cox"}),
}
# These shows' whole pool cast is the squad, so the squad replaces their plain TV group
SQUAD_REPLACES_TV = {"Seinfeld", "Sex and the City", "Schitt's Creek", "Scrubs", "The Golden Girls"}

# ==========================================
# 2c. APPLY EXTENSIONS (hc_extensions.py)
# Kept after HAND's literal definition so buildUniverse.py's AST loader keeps working cleanly.
# ==========================================
for _t, _picks in ext.EXISTING_PICKS_OVERRIDE.items():
    if _t in HAND:
        HAND[_t]['picks'] = list(_picks)
for _t, _roles in ext.EXISTING_ROLES_OVERRIDE.items():
    if _t in HAND:
        HAND[_t]['roles'] = dict(_roles)
for _t, _roles in ext.EXISTING_ROLES_BACKFILL.items():
    if _t in HAND:
        HAND[_t].setdefault('roles', {}).update(_roles)
for _t, _extras in ext.EXISTING_EXTRA_ADDITIONS.items():
    if _t in HAND:
        HAND[_t]['extra'] = list(dict.fromkeys(list(HAND[_t].get('extra', [])) + list(_extras)))
HAND.update(ext.build_new_hand(_nationality_extras))
# Replace broken Food/Animal/Car wordplay templates and add Colors/Royalty
NAME_LISTS.pop("Animal in the Last Name", None)
NAME_LISTS.update(ext.NEW_NAME_LISTS)
FRANCHISES.update(ext.EXTRA_FRANCHISES)
VOICE_FRANCHISES |= ext.EXTRA_VOICE_FRANCHISES
SQUADS.update(ext.EXTRA_SQUADS)


def _name_tokens(n):
    s = unicodedata.normalize('NFKD', n).encode('ascii', 'ignore').decode('ascii').lower()
    s = re.sub(r"'s\b", '', s)
    return re.findall(r'[a-z]+', s)


def _token_matches(tok, k):
    if tok == k or tok == k + 's':
        return True
    if k.endswith(('s', 'x', 'z', 'ch', 'sh')) and tok == k + 'es':
        return True
    if k.endswith('y') and len(k) > 2 and k[-2] not in 'aeiou' and tok == k[:-1] + 'ies':
        return True
    return False


def _name_matches_keywords(name, keywords):
    toks = _name_tokens(name)
    return any(_token_matches(tok, k) for tok in toks for k in keywords)


def _matched_keyword(name, keywords):
    toks = _name_tokens(name)
    for tok in toks:
        for k in keywords:
            if _token_matches(tok, k):
                return k
    return name


def _groups(mapping):
    out = defaultdict(list)
    for n, v in mapping.items():
        if v:
            out[v].append(n)
    return out


CACHE_IDX = ext.load_tmdb_cache_index(movies_df, shows_df, POOL)
EXTRA_SOLVER_SETS = []  # animated puzzle_ok movie casts included in count_solutions()


def build_templates():
    T = []
    EXTRA_SOLVER_SETS.clear()
    for m_title, cast in CACHE_IDX['animated_puzzle_casts'].items():
        if len(cast) >= 4:
            EXTRA_SOLVER_SETS.append(set(cast))

    def add(title, slot, family, members, picks, diff, ref=None, roles=None, distinct_keys=None):
        picks = [p for p in picks if p in POOL]
        if family == 'name' and title not in ext.SPECIALTY_GROUPS and title != "Car Brand in the Name":
            picks = [p for p in picks if p not in RESTRICTED]
        if len(picks) >= 4:
            T.append(dict(
                title=title, slot=slot, family=family, members=set(members) | set(picks),
                picks=picks, diff=diff, ident=title, ref=ref, roles=roles or {},
                distinct_keys=distinct_keys or {},
            ))

    by_movie, by_show = defaultdict(list), defaultdict(list)
    for n in ALL_NAMES:
        for m in MOVIE_SET[n]:
            by_movie[m].append(n)
        for s in TV_SET[n]:
            by_show[s].append(n)
    for m, names in by_movie.items():
        if m not in ANIMATED:          # voice casts are handled via studios/franchises/squads
            picks = [n for n in names if (n, m) not in DEEP]
            # Require at least one top-3 lead to exist in picks so no movie is 4 deep supporting actors
            if any(ORDER.get((n, m), 99) <= 2 for n in picks):
                add(f"In the movie '{m}'", 'screen', 'movie', names, picks, None, ref=m)
    for s, names in by_show.items():
        if s not in SQUAD_REPLACES_TV:
            extra_m = set(ext.EXISTING_EXTRA_ADDITIONS.get(f"In the TV show '{s}'", []))
            add(f"In the TV show '{s}'", 'screen', 'tv', set(names) | extra_m, names, None, ref=s)
    for title, (src, roles) in SQUADS.items():
        add(title, 'screen', 'squad', list(roles), list(roles), None, ref=src, roles=roles)
    for title, (diff, rule) in FRANCHISES.items():
        voice = title in VOICE_FRANCHISES

        def matching_movies(n, allow_deep):
            return [t for t in MOVIE_SET[n]
                    if rule(re.sub(r' \(\d{4}\)$', '', t))
                    and (voice or t not in ANIMATED)
                    and (allow_deep or (n, t) not in DEEP)]

        def known_for(n):
            # Qualify if top-4 billed in ANY film in the franchise, OR top-7 billed across 2+ franchise
            # films (franchise regulars like Owen Wilson in Meet the Parents), OR top-6 in their top-8 movies.
            ms = matching_movies(n, False)
            if any(ORDER.get((n, t), 99) <= 3 for t in ms):
                return True
            if len(ms) >= 2 and any(ORDER.get((n, t), 99) <= 6 for t in ms):
                return True
            top_set = set(TOP_MOVIES[n])
            return any(ORDER.get((n, t), 99) <= FRANCHISE_MAX_ORDER and t in top_set for t in ms)

        members = set(n for n in ALL_NAMES if matching_movies(n, True))
        members |= set(ext.EXISTING_EXTRA_ADDITIONS.get(title, []))
        names = [n for n in ALL_NAMES if n in members and matching_movies(n, False) and known_for(n)]
        # Reveal role: actor's most iconic (age-adjusted votes) top-billed movie in the franchise
        f_roles = {}
        for n in names:
            ms = matching_movies(n, False)
            best = min(ms, key=lambda t: (
                0 if ORDER.get((n, t), 99) <= 2 else (1 if ORDER.get((n, t), 99) <= 4 else 2),
                -_age_votes(t),
            ))
            f_roles[n] = re.sub(r' \(\d{4}\)$', '', best)
        add(title, 'screen', 'franchise', members, names, diff, ref=title, roles=f_roles)

    # Directors: existing 3 (Tarantino, Nolan, Scorsese) + 3 new (Wes Anderson, Tim Burton, James Cameron)
    _dir_name_map = {
        "Starred in a Tarantino Movie": "Quentin Tarantino",
        "Starred in a Christopher Nolan Movie": "Christopher Nolan",
        "Starred in a Scorsese Movie": "Martin Scorsese",
    }
    for title, films in DIRECTORS.items():
        fs = set(films)
        def in_film(t, fs=fs):
            return re.sub(r' \(\d{4}\)$', '', t) in fs
        members = {n for n in ALL_NAMES if any(in_film(t) for t in MOVIE_SET[n])}
        members |= {r.name for r in roles_df.itertuples() if r.kind == 'movie' and in_film(r.title)}
        members |= CACHE_IDX['director_members'].get(_dir_name_map[title], set())
        leads = DIRECTOR_PICKS[title]
        members |= set(leads)
        add(title, 'screen', 'director', members, list(leads), 0.45, ref=title, roles=leads)
    for title, cfg in ext.NEW_DIRECTORS.items():
        members = set(CACHE_IDX['director_members'].get(cfg['director'], set()))
        if cfg.get('extra_films'):
            members |= CACHE_IDX['members_for_films'](cfg['extra_films'])
        leads = cfg['picks']
        members |= set(leads)
        add(title, 'screen', 'director', members, list(leads), 0.5, ref=title, roles=leads)

    # Source Material Adaptations (holistic members from 2,695-movie TMDB cache)
    for title, cfg in ext.ADAPTATIONS.items():
        members = CACHE_IDX['members_for_films'](cfg['films'])
        for sh in cfg.get('shows', []):
            members |= {n for n in ALL_NAMES if sh in TV_SET[n]}
        members |= set(cfg.get('extra', [])) | set(cfg['picks'])
        dkeys = cfg.get('property_of') or ext.DISTINCT_KEYS_BY_TITLE.get(title) or cfg['picks']
        add(title, 'screen', 'adaptation', members, list(cfg['picks']), 0.55, ref=title,
            roles=cfg['picks'], distinct_keys=dkeys)

    # Animation Studios (holistic members from TMDB cache; distinct-franchise guard)
    for title, cfg in ext.ANIMATION_STUDIOS.items():
        members = CACHE_IDX['members_for_films'](cfg['films'], animated_only=cfg.get('animated_only', False))
        members |= set(cfg['picks'])
        add(title, 'screen', 'studio', members, list(cfg['picks']), 0.45, ref=title,
            roles=cfg['picks'], distinct_keys=cfg['picks'])

    # TV Guest Stars (holistic members = all pool guests + main cast from TMDB aggregate_credits)
    for title, cfg in ext.TV_GUEST_STARS.items():
        show = cfg['show']
        members = set(CACHE_IDX['tv_all_cast'].get(show, set())) | set(cfg['picks'])
        members |= {n for n in ALL_NAMES if show in TV_SET[n]}
        add(title, 'screen', 'guest', members, cfg['picks'], 0.78, ref=show)

    # Michael Schur Show (1 actor from each of The Office, Parks & Rec, Brooklyn Nine-Nine, The Good Place)
    schur_roles = {}
    schur_members = set()
    for sh in ext.MICHAEL_SCHUR_SHOWS:
        for n in ALL_NAMES:
            if sh in TV_SET[n]:
                schur_members.add(n)
                if n not in RESTRICTED and n not in schur_roles:
                    schur_roles[n] = sh
    add("Starred in a Michael Schur Show", 'screen', 'role', schur_members, list(schur_roles), 0.55,
        ref="Michael Schur", roles=schur_roles, distinct_keys=schur_roles)

    for title, g in HAND.items():
        slot = 'screen' if g['family'] == 'role' else 'other'
        roles = g.get('roles') or {}
        members = set(g['picks']) | set(g['extra'])
        # Auto-extract holistic character first-name/title extras from TMDB cache for Famously Played groups
        cm = re.match(r"^Famously Played an? '(.+)'$", title)
        if cm:
            word = cm.group(1).lower()
            members |= CACHE_IDX['char_first_members'].get(word, set())
            if roles:
                valid_picks = [p for p in g['picks'] if p in POOL]
                if len({roles.get(p, p) for p in valid_picks}) < 4:
                    continue
        dkeys = ext.DISTINCT_KEYS_BY_TITLE.get(title)
        add(title, slot, g['family'], members, g['picks'], g['diff'], roles=roles, distinct_keys=dkeys)

    # Whole-word dictionary NAME_LISTS with distinct-matched-keyword guard
    hidden_color_all = {
        n for n in ALL_NAMES
        if any(tok.startswith(c) and tok != c and tok != c + 's'
               for tok in _name_tokens(n) for c in ext.HIDDEN_COLOR_PREFIXES)
    }
    whole_color_all = {
        n for n in ALL_NAMES
        if _name_matches_keywords(n, [k.lower() for k in NAME_LISTS['Colors in the Name']['keywords']])
    }
    for title, g in NAME_LISTS.items():
        kws = [k.lower() for k in g['keywords']]
        picks = [p for p in g['picks'] if _name_matches_keywords(p, kws)]
        extra = {n for n in ALL_NAMES if _name_matches_keywords(n, kws)}
        if title == "Colors in the Name":
            extra |= hidden_color_all  # cross-exclude Hidden Colors substrings
        dkeys = {p: _matched_keyword(p, kws) for p in picks}
        add(title, 'other', 'name', extra | set(picks), picks, g['diff'], distinct_keys=dkeys)

    # Strict prefix-substring Hidden Colors (Purple; cross-excludes whole-word Colors in the Name)
    hc_picks = [p for p in ext.HIDDEN_COLOR_PICKS if p in POOL and p not in RESTRICTED]
    add("Hidden Colors", 'other', 'name', hidden_color_all | whole_color_all | set(hc_picks),
        hc_picks, 0.78, distinct_keys=ext.HIDDEN_COLOR_PICKS)

    # Objective structural name groups
    accented = [n for n in ALL_NAMES if any(ord(c) > 127 for c in n)]
    add("Accented Names", 'other', 'name', accented, accented, 0.18)
    init_first_picks = ["J.K. Simmons", "T.J. Miller", "B.J. Novak", "BD Wong"]
    init_first_all = [n for n in ALL_NAMES if re.match(r'^([A-Z]\.){1,2}\s|^[A-Z]{2}\s', n)]
    add("First Name Is Initials", 'other', 'name', set(init_first_all) | set(init_first_picks), init_first_picks, 0.16)

    for val, names in _groups(FIRST).items():
        add(f"First Name: {val}", 'other', 'name', names, names, 0.12, ref=val)
    for val, names in _groups(LAST).items():
        add(f"Last Name: {val}", 'other', 'name', names, names, 0.15, ref=val)
    for val, names in _groups(INITIALS).items():
        add(f"Initials: {val}", 'other', 'name', names, names, 0.3, ref=val)
    allit = [n for n in ALL_NAMES if len(n.split()) >= 2 and n.split()[0][0].upper() == n.split()[-1][0].upper()]
    add("Alliterative Names", 'other', 'name', allit, allit, 0.4)
    hyph = [n for n in ALL_NAMES if '-' in n]
    add("Hyphenated Names", 'other', 'name', hyph, hyph, 0.25)
    three = [n for n in ALL_NAMES if len(n.split()) == 3]
    add("Three-Part Names", 'other', 'name', three, three, 0.3)
    return T


TEMPLATES = build_templates()
SCREEN = [t for t in TEMPLATES if t['slot'] == 'screen']
OTHER = [t for t in TEMPLATES if t['slot'] == 'other']

# ==========================================
# 4. DIFFICULTY
# ==========================================
def billing_adj(names, title):
    """Leads are easy to place in a movie or show; supporting parts are hard."""
    adj = []
    for n in names:
        o = ORDER.get((n, title), 8)
        adj.append(-0.08 if o <= 2 else 0.0 if o <= 5 else 0.08 if o <= 9 else 0.15)
    return sum(adj) / len(adj)


RANK = dict(zip(df['name'], df['rank']))


def fame_adj(names):
    """Famous actors are easier to place: the four biggest names in the pool pull a group down,
    four lesser-known ones push it up. Ranks run 1 (most famous) to ~800."""
    mean_rank = sum(RANK.get(n, 600) for n in names) / len(names)
    return (mean_rank / len(RANK) - 0.4) * 0.3


def franchise_orders(names, title):
    """Each actor's best billing across the franchise's movies."""
    rule = FRANCHISES[title][1]
    return [min((ORDER.get((n, t), 8) for t in MOVIE_SET[n] if rule(re.sub(r' \(\d{4}\)$', '', t))), default=8)
            for n in names]


def difficulty(t, names):
    if t['family'] == 'movie':
        votes = _age_votes(t['ref'])
        return 0.44 - (math.log10(votes) - 4.0) * 0.25 + billing_adj(names, t['ref']) + fame_adj(names)
    if t['family'] == 'tv':
        votes = SHOW_VOTES.get(t['ref'], 2000) * 3
        return 0.42 - (math.log10(votes) - 4.0) * 0.25 + billing_adj(names, t['ref']) + fame_adj(names)
    if t['family'] == 'squad':
        if t['ref'] in SHOW_VOTES:
            votes = SHOW_VOTES[t['ref']] * 3
        else:
            votes = MOVIE_VOTES.get(t['ref'], 3000)
        return 0.37 - (math.log10(votes) - 4.0) * 0.25 + billing_adj(names, t['ref']) + fame_adj(names)
    if t['family'] == 'franchise':
        adj = [-0.08 if o <= 2 else 0.0 if o <= 5 else 0.08 for o in franchise_orders(names, t['ref'])]
        return t['diff'] + sum(adj) / len(adj) + fame_adj(names)
    return t['diff']



# Fixed tiers (0 yellow, 1 green, 2 blue, 3 purple) for everything except movie and franchise groups,
# whose tier comes from how famous the title is and whether the four actors were leads.
FIXED_TIER = {
    # yellow
    "Played Batman": 0, "Played Spider-Man": 0, "Played Catwoman": 0,
    "Played the Joker": 0, "Hyphenated Names": 0,
    # green
    "Three-Part Names": 1, "Alliterative Names": 1, "Action Heroes": 1, "Rom-Com Icons": 1, "Child Stars": 1,
    "Former Disney Channel Stars": 1, "Started in Stand-Up": 1, "SNL Cast Members": 1, "Played Superman": 1,
    "Played James Bond": 1, "Played the Hulk": 1, "Played Sherlock Holmes": 1, "Played a Batman Villain": 1,
    "Bond Girls": 1, "Played an Astronaut": 1, "Played a TV Doctor": 1,
    "Australians": 1, "Also Directed Movies": 1, "Rappers Turned Actors": 1, "Pop Stars Turned Actors": 1,
    "Played a Vampire": 1, "Former Pro Athletes": 1, "Played a Pirate": 1,
    "Baseball Movie Stars": 1, "Football Movie Stars": 1, "Basketball Movie Stars": 1, "Played a Pilot": 1,
    "Played a Wizard": 1, "Starred in a Tarantino Movie": 1, "Starred in a Christopher Nolan Movie": 1,
    "Starred in a Scorsese Movie": 1, "Starred in a Christmas Movie": 1,
    # blue
    "Played a Witch": 2,
    "Canadians": 2, "Irish": 2, "Famous Parent": 2, "Played Santa": 2, "Dated Brad Pitt": 2, "Dated Ben Affleck": 2,
    "Married a Music Star": 2, "Famous Commercial Faces": 1, "Has a Twin": 3, "Known by One Name": 0,
    "Sang in a Movie Musical": 1, "Played a Spy": 0, "Played a Gangster": 2, "Played a Teacher": 1,
    "Played a Lawyer": 1, "Played a Princess": 0, "Played a Real Athlete": 2, "Frat Pack": 2,
    "Best Supporting Actor Oscar Winners": 3, "Best Supporting Actress Oscar Winners": 3,
    "Three-Time Acting Oscar Winners": 3, "Directed a Best Picture Winner": 2, "Daughter of a Music Legend": 2,
    "Former Mouseketeers": 1, "Dated Taylor Swift": 1,
    # Squads: hand tiers (TMDB votes undercount classic TV and comedies, so computed tiers misfire)
    **{t: 0 for t in ["The Golden Girls", "The Housewives (Desperate Housewives)", "The Guys (The Big Bang Theory)",
                      "The Ghostbusters (Ghostbusters, 1984)", "The Party (Stranger Things)",
                      "Shrek, Donkey, Fiona and Puss (Shrek 2)", "Anna, Elsa, Kristoff and Olaf (Frozen)",
                      "The Angels and Bosley (Charlie's Angels)", "Jerry, Elaine, George and Kramer (Seinfeld)",
                      "Carrie, Samantha, Charlotte and Miranda (Sex and the City)"]},
    **{t: 1 for t in ["The Wolfpack (The Hangover)", "The Avatars (Jumanji: Welcome to the Jungle)",
                      "The Plastics (Mean Girls)", "The Hobbits (The Lord of the Rings)", "Mystery Inc. (Scooby-Doo)",
                      "The Ghostbusters (Ghostbusters, 2016)", "The March Sisters (Little Women, 2019)",
                      "The Channel 4 News Team (Anchorman)", "The Liars (Pretty Little Liars)",
                      "The Roses (Schitt's Creek)", "J.D., Turk, Elliot and Dr. Cox (Scrubs)"]},
    **{t: 2 for t in ["The Four Horsemen (Now You See Me)", "The Bluth Siblings (Arrested Development)",
                      "The Loft Guys (New Girl)", "The Fantastic Four (2005)", "The Fantastic Four (2025)",
                      "The Flossy Posse (Girls Trip)", "The Sisterhood of the Traveling Pants"]},
    "The Misters (Reservoir Dogs)": 3,
    "Played Themselves": 2, "Played a Magician": 2, "Also Rock Musicians": 2, "Played a Robot or Android": 2,
    "Played an Evil Queen": 2, "Played a Chef": 2, "Played a Nun": 2, "Played Dracula": 2,
    "Scream Queens": 2, "Played a Boxer": 2, "Played the President": 2,
    "Played a Sports Coach": 2, "Played a Real Musician": 2, "Played a Bond Villain": 2, "Played Dr. Watson": 2,
    "Played Jack Ryan": 2, "Played Robin Hood": 2, "Played Elvis Presley": 2, "Has a Famous Acting Sibling": 2,
    "Knighted or Made a Dame": 2, "Hosted the Oscars": 2, "People's Sexiest Man Alive": 2,
    # purple
    "Best Actor Oscar Winners": 3, "Best Actress Oscar Winners": 3, "Played Both a Marvel and DC Character": 3,
    "Played Bob Dylan": 3, "Played a Ghost": 3, "Played the Pope": 3,
    "Played Lex Luthor": 3, "Played Jesus": 3, "Played the Devil": 3, "Famously Played a 'John'": 3,
    "Famously Played a 'Jack'": 3,
    **{t: 3 for t in HAND if t.startswith("Famously Played")}, "Last Name Is a Job": 3,
    "Nature in the Last Name": 3, "Food in the Name": 3, "Place Name in the Name": 3, "Car Brand in the Name": 3,
    # Hand-tiered TV shows + all newly approved tiers from hc_extensions
    **{f"In the TV show '{s}'": tier for s, tier in ext.TV_TIER.items()},
    **ext.NEW_FIXED_TIERS,
}
FIXED_PREFIX_TIER = {"First Name: ": 0, "Last Name: ": 0, "Initials: ": 1, "Names containing ": 2}


def fixed_tier(title):
    if title in FIXED_TIER:
        return FIXED_TIER[title]
    for prefix, tier in FIXED_PREFIX_TIER.items():
        if title.startswith(prefix):
            return tier
    return None

# Movie/franchise cut points on the difficulty score (age-adjusted votes + top-2 lead + actor fame).
TIER_CUTS = [0.322, 0.360, 0.402]


def tier_of(d):
    return sum(d >= c for c in TIER_CUTS)


# ==========================================
# 5. MEMORY & PACING (90-day / 8x universal caps, lifetime shared trios, 4-day actor cooldown)
# ==========================================
ONE_OFFS = {"Played Themselves", "Played a Vampire", "Played a Magician", "Played Bob Dylan", "Also Rock Musicians",
            "Played a Ghost", "Former Pro Athletes", "Played a Robot or Android", "Played a Pirate",
            "Played an Evil Queen", "Played a Chef", "Played a Nun", "Played Dracula", "Played the Pope",
            "Played Santa", "Dated Brad Pitt", "Dated Ben Affleck"}
SIMPLE_NAME_PREFIXES = ('First Name', 'Last Name', 'Initials')
# Role / director / adaptation / studio groups that never reuse the same source movie/show
DISTINCT_ROLES = {
    "Sang in a Movie Musical", "Played a Spy", "Played a Gangster", "Played a Teacher",
    "Played a Lawyer", "Played a Princess", "Played a Real Athlete",
} | ext.EXTRA_DISTINCT_ROLES
# Holiday groups only appear from Nov 20 through Dec 31 (by the puzzle's date)
SEASONAL = {"Starred in a Christmas Movie", "Played Santa"}

# Ultra-niche groups stay at <=3 uses spread across 730 days; everything else scales cleanly by
# cast/pool size up to 8x (90-day cooldown) with Pigeonhole bounds (<=5 picks -> 1x, 6 picks -> <=3x).
_CAP3 = ["Has a Twin", "Hosted the Oscars", "Knighted or Made a Dame", "People's Sexiest Man Alive",
         "Dated Brad Pitt", "Dated Ben Affleck", "Played Jesus", "Played the Devil", "Played Catwoman",
         "Played Lex Luthor", "Played Dr. Watson", "Played Robin Hood", "Played Jack Ryan", "Played Elvis Presley"]
MAX_USES = {t: 3 for t in _CAP3 + sorted(ONE_OFFS - SEASONAL)}
_MAX_RNG = random.Random(11)
# Spread ultra-low-cap (3x) niche groups' opening days so they don't all cluster in Week 1
CAP_START = {t: _MAX_RNG.randrange(max(1, TARGET // n)) for t, n in MAX_USES.items()}


def in_holiday_window(idx):
    from datetime import timedelta
    d = START_DATE + timedelta(days=idx)
    return (d.month == 11 and d.day >= 20) or d.month == 12


def group_kind(t):
    """The flavor of a group, for variety rules: what kind of 'aha' it is."""
    if t['family'] == 'name':
        return 'simple_name' if t['title'].split(':')[0] in SIMPLE_NAME_PREFIXES else 'wordplay'
    if t['title'] in ONE_OFFS:
        return 'oneoff'
    if t['title'].startswith('Famously Played'):
        return 'charname'
    return t['family']


# Map every movie title -> all franchise titles it belongs to, so lifetime trios & shadow cooldowns
# are shared across a movie, its squad, and its franchise.
MOVIE_FRANCHISES = defaultdict(set)
for _m in MOVIE_VOTES:
    _clean = re.sub(r' \(\d{4}\)$', '', _m)
    for _ft, (_, _rule) in FRANCHISES.items():
        if _rule(_clean) and (_ft in VOICE_FRANCHISES or _m not in ANIMATED):
            MOVIE_FRANCHISES[_m].add(_ft)


def _compute_shadows(t):
    if not t.get('ref'):
        return ()
    if t['family'] == 'squad':
        out = [f"In the movie '{t['ref']}'", f"In the TV show '{t['ref']}'"]
        out.extend(sorted(MOVIE_FRANCHISES.get(t['ref'], ())))
        return tuple(out)
    if t['family'] in ('movie', 'tv'):
        return tuple(s for s, (src, _) in SQUADS.items() if src == t['ref'])
    if t['family'] == 'franchise':
        return tuple(s for s, (src, _) in SQUADS.items() if t['ref'] in MOVIE_FRANCHISES.get(src, ()))
    return ()


SHADOWS_MAP = {t['ident']: _compute_shadows(t) for t in TEMPLATES}
FIXED_TIER_MAP = {t['ident']: fixed_tier(t['title']) for t in TEMPLATES}
_SQUAD_PICKS = {t['ident']: set(t['picks']) for t in TEMPLATES if t['family'] == 'squad'}
SHADOW_SQUADS_MAP = {
    t['ident']: [(sh, _SQUAD_PICKS[sh]) for sh in SHADOWS_MAP.get(t['ident'], ()) if sh in _SQUAD_PICKS]
    for t in TEMPLATES
}


def shadows(t):
    """Idents of groups that share a source with t (a squad and its movie/show/franchise)."""
    return SHADOWS_MAP.get(t['ident'], ())


def _compute_trio_scopes(t):
    scopes = {t['ident']}
    if t['family'] in ('movie', 'squad') and t.get('ref'):
        scopes |= MOVIE_FRANCHISES.get(t['ref'], set())
        scopes.update(SHADOWS_MAP.get(t['ident'], ()))
    elif t['family'] == 'franchise':
        scopes.update(SHADOWS_MAP.get(t['ident'], ()))
    return frozenset(scopes)


TRIO_SCOPES_MAP = {t['ident']: _compute_trio_scopes(t) for t in TEMPLATES}


def trio_scopes(t):
    """Scopes where 3-actor trios are banned for life (shared across movies, squads, and franchises)."""
    return TRIO_SCOPES_MAP.get(t['ident'], frozenset({t['ident']}))


class Tracker:
    PAIR_WINDOW = 365           # same two categories never share a board twice within a year

    def __init__(self):
        self.last_used = {}         # group -> last puzzle index
        self.trios = set()          # lifetime (trio, scope) pairs: never repeat 3 actors in same group/franchise
        self.foursomes = set()      # exact same 4 actors for the same group: never again
        self.last_four = {}         # group -> its most recent 4 actors
        self.history = []           # per puzzle: [(group, kind, family, tier)]
        self.last_kind = {}         # kind -> last puzzle index
        self.uses = {}              # group -> times used
        self.actor_last = {}        # actor -> last puzzle index (for 4-day actor cooldown)
        self.pair_last = {}         # (idA, idB) -> last puzzle index they appeared together
        self.exhausted = set()      # templates proven to have 0 valid trio-free quartets left
        self.cd_scale = 1.0

    def cap(self, t, relax=0):
        np = len(t['picks'])
        # Under a lifetime 3-actor trio ban, any group with <=5 picks can only ever be used once
        # (Pigeonhole Principle: two 4-subsets of a 5-set share >=3 elements), and 6 picks at most 3x.
        if t['family'] == 'squad' or np <= 5:
            return 1
        if t['family'] == 'movie':
            base = 3 if np == 6 else (4 if np == 7 else (5 if np <= 9 else 6))
            return base + (1 if relax >= 3 and np >= 7 else 0)
        if t['family'] == 'tv':
            base = 3 if np == 6 else (4 if np <= 8 else 6)
            return base + (1 if relax >= 3 and np >= 7 else 0)
        if t['family'] == 'franchise':
            if np == 6:
                base = 3
            elif np <= 9:
                base = 5
            else:
                base = 11 if relax >= 3 else (10 if relax >= 2 else 9)
            return base
        if t['title'] in MAX_USES:
            base = MAX_USES[t['title']]
        else:
            # 90d/8x for <10-pick categories; 80d/9x for large (>=10-pick) categories; 10x/12x only in fallback
            if np >= 10:
                base = 12 if relax >= 3 else (10 if relax >= 2 else 9)
            else:
                base = 10 if relax >= 3 else (9 if relax >= 2 else 8)
        if np == 6:
            return min(base, 3)
        if np == 7:
            return min(base, 5)
        return base

    def cooldown(self, t, relax=0):
        if t['title'] in MAX_USES:
            base = max(90, int(TARGET / MAX_USES[t['title']] * 0.72))
            return int(base * self.cd_scale)
        if relax >= 3:
            base = 55
        elif relax >= 2:
            base = 65
        else:
            base = 80 if len(t['picks']) >= 10 and t['family'] not in ('movie', 'tv') else 90
        return int(base * self.cd_scale)

    def actor_cooldown(self, relax=0):
        return 4 if relax < 2 else (2 if relax == 2 else 0)

    def pair_window(self, relax=0):
        return self.PAIR_WINDOW if relax < 3 else 180

    def pair_ok(self, id1, id2, idx, relax=0):
        pair = (id1, id2) if id1 < id2 else (id2, id1)
        return idx - self.pair_last.get(pair, -10**9) >= self.pair_window(relax)

    def record_pairs(self, idents, idx):
        for a, b in itertools.combinations(sorted(idents), 2):
            self.pair_last[(a, b)] = idx

    def template_eligible(self, t, idx, relax=0):
        if t['ident'] in self.exhausted:
            return False
        if self.uses.get(t['ident'], 0) >= self.cap(t, relax):
            return False
        if idx < CAP_START.get(t['title'], 0):
            return False
        if idx < SINGLE_USE_AFTER.get(t['title'], 0):
            return False
        if t['title'] in SEASONAL and not in_holiday_window(idx):
            return False
        last = self.last_used.get(t['ident'])
        if last is not None and idx - last < self.cooldown(t, relax):
            return False
        for sh in shadows(t):
            if idx - self.last_used.get(sh, -10**9) < 60:
                return False
        return True

    def _has_valid_quartet(self, t):
        """Return False if no valid trio-free quartet can ever be formed from t again (retires zombies)."""
        picks = t['picks']
        if len(picks) > 16:
            return True
        scopes = trio_scopes(t)
        dkeys = t.get('distinct_keys')
        drole = t['title'] in DISTINCT_ROLES
        charname = group_kind(t) == 'charname' and bool(t.get('roles'))
        need_last = ((t['family'] == 'name' and not t['title'].startswith('Last Name:'))
                     or t['title'] in ('Scandinavian', 'Accented Names'))
        exempt = _is_heavy_exempt(t)
        tv_max_r = 2 if (t['family'] == 'tv' and sum(p not in RESTRICTED for p in picks) >= 2) else 3
        anchors = ext.FRANCHISE_ANCHORS.get(t['title']) if t['family'] == 'franchise' else None
        last4 = self.last_four.get(t['ident'], set())
        for combo in itertools.combinations(picks, 4):
            if t['family'] == 'movie' and not any(ORDER.get((n, t['ref']), 99) <= 2 for n in combo):
                continue
            if anchors and not any(n in anchors for n in combo):
                continue
            if not exempt:
                r = sum(n in RESTRICTED for n in combo)
                if t['family'] == 'tv':
                    if r > tv_max_r:
                        continue
                elif r > 1:
                    continue
            if any(n in ANCHORED and t['ref'] != ANCHORED[n] for n in combo):
                continue
            if sum(n in LOW_OPTION for n in combo) > 2:
                continue
            if dkeys and len({dkeys.get(n, n) for n in combo}) < 4:
                continue
            elif drole:
                films = [f.strip() for n in combo for f in t['roles'].get(n, n).split('/')]
                if len(films) != len(set(films)):
                    continue
            if charname and len({t['roles'].get(n, n) for n in combo}) < 4:
                continue
            if need_last and len({LAST[n] for n in combo}) < 4:
                continue
            s_combo = tuple(sorted(combo))
            if (s_combo, t['ident']) in self.foursomes:
                continue
            if len(set(combo) & last4) >= 3:
                continue
            if any((trio, sc) in self.trios for trio in itertools.combinations(s_combo, 3) for sc in scopes):
                continue
            return True
        return False

    def ok(self, t, names, idx, relax=0):
        if not self.template_eligible(t, idx, relax):
            return False
        acd = self.actor_cooldown(relax)
        if acd > 0 and any(idx - self.actor_last.get(n, -10**9) < acd for n in names):
            return False
        if (tuple(sorted(names)), t['ident']) in self.foursomes:
            return False
        if len(set(names) & self.last_four.get(t['ident'], set())) >= 3:
            return False
        scopes = trio_scopes(t)
        for trio in itertools.combinations(sorted(names), 3):
            for sc in scopes:
                if (trio, sc) in self.trios:
                    return False
        return True

    def add(self, t, names, idx):
        for sh in shadows(t):
            self.last_used[sh] = idx
        self.uses[t['ident']] = self.uses.get(t['ident'], 0) + 1
        self.last_used[t['ident']] = idx
        self.foursomes.add((tuple(sorted(names)), t['ident']))
        self.last_four[t['ident']] = set(names)
        self.last_kind[group_kind(t)] = idx
        for n in names:
            self.actor_last[n] = idx
        scopes = trio_scopes(t)
        for trio in itertools.combinations(sorted(names), 3):
            for sc in scopes:
                self.trios.add((trio, sc))
        if t.get('picks') and len(t['picks']) <= 16 and not self._has_valid_quartet(t):
            self.exhausted.add(t['ident'])


tracker = Tracker()
franchise_count = 0
simple_name_count = 0
curated_count = 0
other_non_count = 0


def _is_curated(t):
    return t['slot'] == 'screen' and t['family'] not in ('movie', 'tv', 'franchise', 'squad')


def _is_other_non(t):
    return t['slot'] == 'other' and group_kind(t) != 'simple_name'


# Single-use groups (<=5 picks or squads: under a lifetime trio ban they can only ever run once) are
# evenly spaced across the 730-day batch so they arrive as a steady stream of surprises.
_single = sorted(t['title'] for t in TEMPLATES if t['family'] not in ('movie', 'tv')
                 and (t['family'] == 'squad' or len(t['picks']) <= 5))
SINGLE_USE_AFTER = {title: round((k + 0.5) * TARGET / len(_single)) for k, title in enumerate(
    random.Random(7).sample(_single, len(_single)))}

# ==========================================
# 6. PUZZLE ASSEMBLY
# ==========================================
SIMPLE_NAME_SHARE = 0.45       # "find the four Chrises" in ~45% of puzzles
CURATED_SHARE = 0.60           # pace ~91 curated screen categories smoothly across 80-90d windows
OTHER_NON_SHARE = 0.46         # pace ~59 non-simple 'other' categories smoothly across 80-90d windows
CANDIDATES = 8                 # valid boards built per day; the most interesting one ships
BY_FAMILY = defaultdict(list)
for _t in TEMPLATES:
    BY_FAMILY[_t['family']].append(_t)
SEASONAL_T = [t for t in TEMPLATES if t['title'] in SEASONAL]
SQUAD_T = [t for t in TEMPLATES if t['family'] == 'squad']
CURATED_T = [t for t in SCREEN if _is_curated(t)]

# Movie quality weight: gently prefer well-known hits and age-boosted classics over 5,300-vote flops
MOVIE_PICK_W = {
    t['ident']: max(1.0, (_age_votes(t['ref']) / 5000.0) ** 0.55)
    for t in BY_FAMILY['movie']
}

# Precompute solver sets: all active templates + animated puzzle_ok movie casts
SOLVER_SETS = [t['members'] for t in TEMPLATES] + list(EXTRA_SOLVER_SETS)
ACTOR_SOLVER_SETS = defaultdict(list)
for _i, _mset in enumerate(SOLVER_SETS):
    for _n in _mset:
        ACTOR_SOLVER_SETS[_n].append(_i)


def _index_by_tier(entries):
    """Build {tier: (templates, cum_weights, total_w)} for O(1) tier-filtered sampling."""
    groups = defaultdict(list)
    for t, w, ft in entries:
        groups[ft].append((t, w))
    out = {}
    for ft, items in groups.items():
        ts = [x[0] for x in items]
        cw = list(itertools.accumulate(x[1] for x in items))
        out[ft] = (ts, cw, cw[-1])
    return out


def _index_flat(entries):
    if not entries:
        return None
    ts = [x[0] for x in entries]
    cw = list(itertools.accumulate(x[1] for x in entries))
    return (ts, cw, cw[-1])


def _sample_indexed(by_tier, needed_tiers):
    if not by_tier:
        return None
    active = [by_tier[tier] for tier in needed_tiers if tier in by_tier]
    if not active:
        return None
    if len(active) == 1:
        ts, cw, _ = active[0]
    else:
        tot = sum(a[2] for a in active)
        r = random.random() * tot
        ts, cw, _ = active[-1]
        for a in active:
            r -= a[2]
            if r <= 0:
                ts, cw, _ = a
                break
    return random.choices(ts, cum_weights=cw, k=1)[0]


def _sample_flat(flat):
    if flat is None:
        return None
    ts, cw, _ = flat
    return random.choices(ts, cum_weights=cw, k=1)[0]


def _build_day_pools(idx, simple_ok, franchise_ok, curated_ok, other_non_ok, relax):
    """Precompute tier-indexed eligible templates and cumulative weights once per day."""
    other_simple, other_non = [], []
    for t in OTHER:
        if tracker.template_eligible(t, idx, relax):
            w = max(0.5, tracker.cap(t, relax) - tracker.uses.get(t['ident'], 0))
            if group_kind(t) == 'simple_name':
                other_simple.append((t, w, FIXED_TIER_MAP[t['ident']]))
            else:
                other_non.append((t, w, FIXED_TIER_MAP[t['ident']]))

    hol = [(t, 1.0, FIXED_TIER_MAP[t['ident']]) for t in SEASONAL_T
           if in_holiday_window(idx) and tracker.template_eligible(t, idx, relax)]
    squads = [(t, 1.0, FIXED_TIER_MAP[t['ident']]) for t in SQUAD_T
              if tracker.template_eligible(t, idx, relax)]
    movs = [(t, MOVIE_PICK_W[t['ident']] * (tracker.cap(t, relax) - tracker.uses.get(t['ident'], 0)))
            for t in BY_FAMILY['movie'] if tracker.template_eligible(t, idx, relax)]
    tvs = [(t, tracker.cap(t, relax) - tracker.uses.get(t['ident'], 0), FIXED_TIER_MAP[t['ident']])
           for t in BY_FAMILY['tv'] if tracker.template_eligible(t, idx, relax)]
    frans = [(t, tracker.cap(t, relax) - tracker.uses.get(t['ident'], 0))
             for t in BY_FAMILY['franchise'] if franchise_ok and tracker.template_eligible(t, idx, relax)]
    curated = [(t, max(0.5, tracker.cap(t, relax) - tracker.uses.get(t['ident'], 0)), FIXED_TIER_MAP[t['ident']])
               for t in CURATED_T if tracker.template_eligible(t, idx, relax)]
    return dict(
        other_simple=_index_by_tier(other_simple),
        other_non=_index_by_tier(other_non),
        hol=_index_by_tier(hol),
        squads=_index_by_tier(squads),
        movs=_index_flat(movs),
        tvs=_index_by_tier(tvs),
        frans=_index_flat(frans),
        curated=_index_by_tier(curated),
        simple_ok=simple_ok or relax >= 2,
        curated_ok=curated_ok or relax >= 2,
        other_non_ok=other_non_ok or relax >= 2,
    )


def pick_template(pools, kind, needed_tiers):
    """O(1) capacity- and pace-balanced sampling from pre-indexed daily pools."""
    if kind == 'other':
        has_s = pools['simple_ok'] and any(tier in pools['other_simple'] for tier in needed_tiers)
        has_n = any(tier in pools['other_non'] for tier in needed_tiers)
        if not has_s and not has_n:
            return None
        if has_s and has_n:
            p_simple = 0.48 if pools['other_non_ok'] else 0.92
            use_simple = random.random() < p_simple
        else:
            use_simple = has_s
        return _sample_indexed(pools['other_simple'] if use_simple else pools['other_non'], needed_tiers)

    if pools['hol'] and random.random() < 0.22:
        t = _sample_indexed(pools['hol'], needed_tiers)
        if t is not None:
            return t
    if pools['squads'] and random.random() < 0.24:
        t = _sample_indexed(pools['squads'], needed_tiers)
        if t is not None:
            return t

    buckets = []
    if pools['movs']:
        buckets.append((0.48, 'movs'))
    if any(tier in pools['tvs'] for tier in needed_tiers):
        buckets.append((0.08, 'tvs'))
    if pools['frans']:
        buckets.append((0.14, 'frans'))
    if any(tier in pools['squads'] for tier in needed_tiers):
        buckets.append((0.03, 'squads'))
    if any(tier in pools['curated'] for tier in needed_tiers):
        buckets.append((0.27 if pools['curated_ok'] else 0.04, 'curated'))
    if not buckets:
        return None
    tot = sum(b[0] for b in buckets)
    r = random.random() * tot
    chosen = buckets[-1][1]
    for w, name in buckets:
        r -= w
        if r <= 0:
            chosen = name
            break
    if chosen in ('movs', 'frans'):
        return _sample_flat(pools[chosen])
    return _sample_indexed(pools[chosen], needed_tiers)


def count_solutions(board, limit=2):
    """How many ways can these 16 actors be split into four valid groups? (16-bit bitmask exact cover)"""
    board_list = list(board)
    bit_of = {n: 1 << i for i, n in enumerate(board_list)}
    board_set = set(board_list)
    seen_masks = set()
    by_lsb = defaultdict(list)
    for i in {i for n in board_list for i in ACTOR_SOLVER_SETS[n]}:
        inside = SOLVER_SETS[i] & board_set
        if len(inside) >= 4:
            bits = [bit_of[n] for n in inside]
            for a, b, c, d in itertools.combinations(bits, 4):
                m = a | b | c | d
                if m not in seen_masks:
                    seen_masks.add(m)
                    by_lsb[m & -m].append(m)

    found = 0
    dead = set()  # bitmasks proven to have 0 solutions

    def solve(left):
        nonlocal found
        if not left:
            found += 1
            return True
        if left in dead:
            return False
        lsb = left & -left
        any_sol = False
        for m in by_lsb.get(lsb, ()):
            if (m & left) == m:
                if solve(left ^ m):
                    any_sol = True
                    if found >= limit:
                        return True
        if not any_sol:
            dead.add(left)
        return any_sol

    solve((1 << len(board_list)) - 1)
    return found


def decoys(t, names, board):
    """Actors elsewhere on the board who also fit this group, even arguably (blocks ambiguity)."""
    return len((t['members'] & set(board)) - set(names))


def herrings(t, names, board):
    """Actors elsewhere on the board who clearly fit this group: real red herrings a player will weigh."""
    return len((set(t['picks']) & set(board)) - set(names))


def _is_heavy_exempt(t):
    return t['family'] == 'squad' or t['title'] in ext.SPECIALTY_GROUPS


def try_group(t, used_tiers, puzzle, idx, relax=0):
    board = {n for _, ns, _ in puzzle for n in ns}
    acd = tracker.actor_cooldown(relax)
    picks = [p for p in t['picks'] if p not in board and (acd == 0 or idx - tracker.actor_last.get(p, -10**9) >= acd)]
    if len(picks) < 4:
        return None

    # Pre-check fixed tier before sampling
    ft = fixed_tier(t['title'])
    if ft is not None and ft in used_tiers:
        return None

    # Identify required anchor / lead actors up front so sampling is fast and deterministic in quality
    req_leads = None
    if t['family'] == 'movie':
        req_leads = [p for p in picks if ORDER.get((p, t['ref']), 99) <= 1]
        if not req_leads:
            req_leads = [p for p in picks if ORDER.get((p, t['ref']), 99) <= 2]
        if not req_leads:
            return None
    elif t['family'] == 'franchise' and t['title'] in ext.FRANCHISE_ANCHORS:
        req_leads = [p for p in picks if p in ext.FRANCHISE_ANCHORS[t['title']]]
        if not req_leads:
            return None

    n_restricted = sum(n in RESTRICTED for pt, ns, _ in puzzle
                       if pt['family'] != 'tv' and not _is_heavy_exempt(pt) for n in ns)
    n_low = sum(n in LOW_OPTION for n in board)
    heavy = any(_is_heavy_exempt(pt) and sum(n in RESTRICTED for n in ns) >= 2 for pt, ns, _ in puzzle)
    tv_max_r = 2 if (t['family'] == 'tv' and sum(p not in RESTRICTED for p in picks) >= 2) else 3

    for _ in range(12):
        if req_leads:
            lead = random.choice(req_leads)
            others = [p for p in picks if p != lead]
            if len(others) < 3:
                return None
            names = [lead] + random.sample(others, 3)
        else:
            names = random.sample(picks, 4)

        r_new = sum(n in RESTRICTED for n in names)
        if (heavy and r_new) or (_is_heavy_exempt(t) and r_new >= 2 and any(n in RESTRICTED for n in board)):
            continue
        if _is_heavy_exempt(t):
            pass
        elif t['family'] == 'tv':
            if r_new > tv_max_r:
                continue
        elif n_restricted + r_new > 1:
            continue
        if any(n in ANCHORED and t['ref'] != ANCHORED[n] for n in names):
            continue
        if n_low + sum(n in LOW_OPTION for n in names) > 2:
            continue
        # Distinct source/property/family/keyword guard (covers siblings, wizards, gods, toys, foods, animals, colors, etc.)
        if t.get('distinct_keys'):
            if len({t['distinct_keys'].get(n, n) for n in names}) < 4:
                continue
        elif t['title'] in DISTINCT_ROLES:
            films = [f.strip() for n in names for f in t['roles'].get(n, n).split('/')]
            if len(films) != len(set(films)):
                continue
        if group_kind(t) == 'charname' and t['roles']:
            if len({t['roles'].get(n, n) for n in names}) < 4:
                continue
        # Fixed bug: 'Last Name:' (with colon) so 'Last Name Is a Job' is NOT exempted! Also enforce on Scandinavian.
        if ((t['family'] == 'name' and not t['title'].startswith('Last Name:'))
                or t['title'] in ('Scandinavian', 'Accented Names')):
            if len({LAST[n] for n in names}) < 4:
                continue
        # Reserve trios of any unused shadow squad so iconic squads (e.g. The Plastics, The Wolfpack,
        # The Roy Siblings) aren't preempted by their parent movie/show/franchise before their day arrives.
        unused_sq = [sp for sid, sp in SHADOW_SQUADS_MAP.get(t['ident'], ()) if not tracker.uses.get(sid)]
        if unused_sq and any(len(set(names) & sp) >= 3 for sp in unused_sq):
            continue
        if not tracker.ok(t, names, idx, relax):
            continue
        d = difficulty(t, names)
        tier = ft if ft is not None else tier_of(d)
        if tier in used_tiers:
            continue
        return names, d, tier
    return None


def allowed(t, puzzle, idx, simple_ok, franchise_ok, relax=0):
    """Per-puzzle variety rules, checked as each group is added."""
    fams = [g['family'] for g, _, _ in puzzle]
    kinds = [group_kind(g) for g, _, _ in puzzle]
    k = group_kind(t)
    if any(g['ident'] == t['ident'] for g, _, _ in puzzle):
        return False
    if t.get('ref') and t['family'] in ('squad', 'movie', 'tv') and any(
            g.get('ref') == t['ref'] for g, _, _ in puzzle):
        return False
    # Never pair the same two categories on two boards within a year (365 days)
    if any(not tracker.pair_ok(t['ident'], g['ident'], idx, relax) for g, _, _ in puzzle):
        return False
    # Never pair a squad with its own movie/franchise or two groups sharing a shadow
    sh = set(shadows(t))
    if sh and any(g['ident'] in sh for g, _, _ in puzzle):
        return False
    if t['family'] == 'movie' and fams.count('movie') >= (3 if relax else 2):
        return False
    if t['family'] == 'tv' and ('tv' in fams or (relax < 2 and tracker.history
                                                 and any(f == 'tv' for _, _, f, _ in tracker.history[-1]))):
        return False
    if t['family'] == 'franchise' and (not franchise_ok or 'franchise' in fams):
        return False
    if t['family'] in ('director', 'adaptation', 'studio', 'guest') and t['family'] in fams:
        return False
    if k == 'simple_name' and ((not simple_ok and relax < 2) or 'simple_name' in kinds):
        return False
    if k in ('oneoff', 'charname', 'wordplay') and k in kinds:
        return False
    if len(puzzle) == 3 and len(set(fams + [t['family']])) < (2 if relax >= 1 and fams.count('movie') == 2 and t['family'] == 'movie' else 3):
        return False
    return True


def interest(final, idx):
    """Score a valid board: red herrings, variety, and freshness versus recent days."""
    board = [n for _, ns, *_ in final for n in ns]
    fams = [t['family'] for t, *_ in final]
    kinds = [group_kind(t) for t, *_ in final]
    h = sum(herrings(t, ns, board) > 0 for t, ns, *_ in final)
    s = {0: 0.0, 1: 2.0, 2: 3.0}.get(h, 2.5)                     # one or two real red herrings is the sweet spot
    s += 0.6 * (len(set(fams)) - 3)                               # gently reward 4 distinct families
    s -= 0.15 if fams.count('movie') == 2 else 0.0                # 1 or 2 movie casts per puzzle both feel great
    purple = next(group_kind(t) for t, _, _, tier, _ in final if tier == 3)
    if tracker.history:
        prev_purple = next(k for _, k, _, tier in tracker.history[-1] if tier == 3)
        s -= 1.0 if purple == prev_purple else 0.0
        prev_kinds = {k for _, k, _, _ in tracker.history[-1]}
        s -= 0.35 * len(set(kinds) & prev_kinds)
    since = idx - tracker.last_kind.get('oneoff', -100)
    if 'oneoff' in kinds:
        s += 1.2 if since >= 5 else -0.8
    if any(t['title'] in SEASONAL for t, *_ in final):
        s += 2.0
    for t, *_ in final:
        last = tracker.last_used.get(t['ident'])
        if last is not None and idx - last <= 120:
            s -= 0.4
    return s + random.random() * 0.2


def generate_puzzle(idx, attempts=500, relax=0):
    global franchise_count, simple_name_count, curated_count, other_non_count
    # Small +2 cushion prevents single-day boundary deadlocks while keeping long-run shares exact
    franchise_ok = franchise_count < FRANCHISE_SHARE * (idx + 1) + 2
    simple_ok = simple_name_count < SIMPLE_NAME_SHARE * (idx + 1) + 2
    curated_ok = curated_count < CURATED_SHARE * (idx + 1)
    other_non_ok = other_non_count < OTHER_NON_SHARE * (idx + 1)
    pools = _build_day_pools(idx, simple_ok, franchise_ok, curated_ok, other_non_ok, relax)
    candidates = []
    for _ in range(attempts):
        puzzle, used_tiers, n_screen = [], set(), 0
        # Anchor an 'other' group in slot 2 when 'other' capacity is on pace; otherwise allow 4 screen groups
        p_other = 0.88 if (other_non_ok or simple_ok) else 0.35
        slot2 = 'other' if random.random() < p_other else 'screen'
        for slot in ['screen', slot2, 'screen', 'any']:
            placed = False
            needed_tiers = {0, 1, 2, 3} - used_tiers
            for _ in range(25):
                kind = slot if slot != 'any' else ('screen' if random.random() < 0.90 else 'other')
                if kind == 'screen' and n_screen >= MAX_SCREEN:
                    kind = 'other'
                t = pick_template(pools, kind, needed_tiers)
                if t is None and kind == 'other':
                    t = pick_template(pools, 'screen', needed_tiers)
                if t is None or not allowed(t, puzzle, idx, simple_ok, franchise_ok, relax):
                    continue
                res = try_group(t, used_tiers, puzzle, idx, relax)
                if res:
                    names, d, tier = res
                    puzzle.append((t, names, (d, tier)))
                    used_tiers.add(tier)
                    n_screen += t['slot'] == 'screen'
                    placed = True
                    break
            if not placed:
                break
        if len(puzzle) != 4 or used_tiers != {0, 1, 2, 3}:
            continue
        board = [n for _, ns, _ in puzzle for n in ns]
        final = [(t, names, d, base, decoys(t, names, board)) for t, names, (d, base) in puzzle]
        if any(f[4] > 2 for f in final):
            continue
        if count_solutions(board) != 1:
            continue
        candidates.append((interest(final, idx), final))
        if len(candidates) >= CANDIDATES:
            break
    if not candidates:
        return None
    _, final = max(candidates, key=lambda c: c[0])
    franchise_count += any(t['family'] == 'franchise' for t, *_ in final)
    simple_name_count += any(group_kind(t) == 'simple_name' for t, *_ in final)
    curated_count += sum(_is_curated(t) for t, *_ in final)
    other_non_count += sum(_is_other_non(t) for t, *_ in final)
    for t, names, *_ in final:
        tracker.add(t, names, idx)
    tracker.record_pairs([t['ident'] for t, *_ in final], idx)
    tracker.history.append([(t['ident'], group_kind(t), t['family'], tier) for t, _, _, tier, _ in final])
    board = [n for _, ns, *_ in final for n in ns]

    def actor(t, n):
        a = dict(name=n, profile_path=PROFILE[n] or None)
        if t['roles'].get(n):
            a['role'] = t['roles'][n]
        return a
    return [dict(title=t['title'], type=t['family'], tier=tier, decoys=dc, herrings=herrings(t, names, board),
                 difficulty=round(d, 3), actors=[actor(t, n) for n in names])
            for t, names, d, tier, dc in sorted(final, key=lambda x: x[3])]


def calibrate(samples=8000):
    """Put the movie/TV tier cut points at the quartiles of movie group difficulty."""
    ds = []
    for _ in range(samples):
        t = random.choice(BY_FAMILY['movie'])
        ds.append(difficulty(t, random.sample(t['picks'], 4)))
    ds.sort()
    return [ds[int(len(ds) * q)] for q in (0.25, 0.5, 0.75)]


def replay_frozen(puzzles):
    """Replay already-published puzzles into tracker and quota counters so regenerated days respect cooldowns."""
    global franchise_count, simple_name_count, curated_count, other_non_count
    by_ident = {t['ident']: t for t in TEMPLATES}
    for idx, puzzle in enumerate(puzzles):
        entries = []
        for g in puzzle:
            t = by_ident.get(g['title']) or dict(
                title=g['title'], ident=g['title'], family=g['type'], slot='screen', ref=None, roles={})
            names = [a['name'] for a in g['actors']]
            entries.append((t, names, g['tier']))
        franchise_count += any(t['family'] == 'franchise' for t, _, _ in entries)
        simple_name_count += any(group_kind(t) == 'simple_name' for t, _, _ in entries)
        curated_count += sum(_is_curated(t) for t, _, _ in entries)
        other_non_count += sum(_is_other_non(t) for t, _, _ in entries)
        for t, names, _ in entries:
            tracker.add(t, names, idx)
        tracker.record_pairs([t['ident'] for t, _, _ in entries], idx)
        tracker.history.append([(t['ident'], group_kind(t), t['family'], tier) for t, _, tier in entries])


def main():
    global TIER_CUTS
    parser = argparse.ArgumentParser(description='Generate Hollywood Connections daily puzzles.')
    parser.add_argument('--keep-through', metavar='YYYY-MM-DD',
                        help='Keep existing puzzles from START_DATE through this date (inclusive) frozen.')
    args = parser.parse_args()

    random.seed(2026)
    print('Movie/franchise tier cut points:', TIER_CUTS)
    fam = Counter(t['family'] for t in TEMPLATES)
    print(f'{len(TEMPLATES)} group templates {dict(fam)}, {len(POOL)} actors')
    for title, g in NAME_LISTS.items():
        kws = [k.lower() for k in g['keywords']]
        picks = [p for p in g['picks'] if p in POOL
                 and (title in ext.SPECIALTY_GROUPS or title == "Car Brand in the Name" or p not in RESTRICTED)
                 and _name_matches_keywords(p, kws)]
        if len(picks) < 5:
            print(f'  Compact NAME_LISTS "{title}": {len(picks)} picks: {picks}')

    new = []
    if args.keep_through:
        keep_date = date.fromisoformat(args.keep_through)
        keep_n = (keep_date - START_DATE).days + 1
        if keep_n > 0:
            with open(OUTPUT) as f:
                existing = json.load(f)
            if keep_n > len(existing):
                raise ValueError(f'--keep-through {args.keep_through} needs {keep_n} puzzles, but {OUTPUT} only has {len(existing)}')
            new = existing[:keep_n]
            replay_frozen(new)
            print(f'Kept {len(new)} frozen puzzles ({START_DATE} through {keep_date}) from {OUTPUT}', flush=True)

    relaxed = Counter()
    while len(new) < TARGET:
        p = None
        for relax in (0, 1, 2, 3):  # strict 90d/8x first; loosen to 60d/12x only if a day can't fill
            tracker.cd_scale = 0.75 if relax == 3 else 1.0
            p = generate_puzzle(len(new), attempts=450 if relax < 2 else 1200, relax=relax)
            if p is not None:
                relaxed[relax] += 1
                break
        if p is None:
            print(f'  Stalled at {len(new)} puzzles: add more groups or data to go further.')
            break
        new.append(p)
        if len(new) % 50 == 0:
            print(f'  [{len(new)}/{TARGET}]', flush=True)
    print(f'Rule loosening: {relaxed[0]} strict (90d/8x), {relaxed[1]} allowed 3rd movie, {relaxed[2]} 60d/12x fallback, {relaxed[3]} further relaxed')

    with open(OUTPUT, 'w') as f:
        json.dump(new, f, indent=1)
    print(f'Saved {len(new)} puzzles to {OUTPUT} (#1 = {START_DATE}); '
          f'{franchise_count} with a franchise group ({franchise_count / max(1, len(new)):.0%})')


if __name__ == '__main__':
    main()
