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
import itertools
import json
import math
import random
import re
from collections import Counter, defaultdict
from datetime import date

import pandas as pd

TARGET = 730                           # puzzles to generate
START_DATE = date(2026, 12, 1)         # must match START_DATE in hollywood-connections.html
OUTPUT = 'jsons/puzzle_batch.json'
MAX_SCREEN = 3
FRANCHISE_SHARE = 0.15                 # at most ~1 in 7 puzzles has a franchise group
FRANCHISE_TOP_CREDITS = 5              # the franchise film must be one of the actor's 5 best-known movies
FRANCHISE_MAX_ORDER = 5                # ...and they must be billed in its top 6

# ==========================================
# 1. DATA
# ==========================================
df = pd.read_csv('lists/hc_actors.csv').fillna('')
movies_df = pd.read_csv('lists/hc_movies.csv').fillna('')
shows_df = pd.read_csv('lists/hc_shows.csv').fillna('')
roles_df = pd.read_csv('lists/hc_roles.csv').fillna('')


def _split(v):
    return set(x.strip() for x in str(v).split('|') if x.strip())


ALL_NAMES = df['name'].tolist()
POOL = set(ALL_NAMES)
PROFILE = dict(zip(df['name'], df['profile_path']))
FIRST = dict(zip(df['name'], df['first_name']))
LAST = dict(zip(df['name'], df['last_name']))
INITIALS = dict(zip(df['name'], df['initials']))
MOVIE_SET = {n: _split(v) for n, v in zip(df['name'], df['movie_credits'])}
# movie_credits is ordered best-known first (buildUniverse sorts by role score)
TOP_MOVIES = {n: [x.strip() for x in str(v).split('|') if x.strip()][:FRANCHISE_TOP_CREDITS]
              for n, v in zip(df['name'], df['movie_credits'])}
TV_SET = {n: _split(v) for n, v in zip(df['name'], df['tv_shows'])}
OPTIONS = dict(zip(df['name'], df['options']))
ANCHORED = {n: s for n, s in zip(df['name'], df['anchored_show']) if s}
RESTRICTED = set(ANCHORED) | {n for n, o in OPTIONS.items() if o < 2}
LOW_OPTION = {n for n, o in OPTIONS.items() if o == 2}
MOVIE_VOTES = dict(zip(movies_df['title'], movies_df['vote_count']))
ANIMATED = set(movies_df.loc[movies_df['animated'].astype(str) == 'True', 'title'])
SHOW_VOTES = dict(zip(shows_df['name'], shows_df['votes']))
ORDER = {(r.name, r.title): r.order for r in roles_df.itertuples()}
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

# ==========================================
# 3. GROUP TEMPLATES
# A template is a possible group: everyone who qualifies (members) and who may be chosen (picks).
# ==========================================
NAME_FIRSTS = set(df['first_name'])


def _norm(n):
    return re.sub(r'[^a-z ]', '', n.lower())


def _groups(mapping):
    out = defaultdict(list)
    for n, v in mapping.items():
        if v:
            out[v].append(n)
    return out


def build_templates():
    T = []

    def add(title, slot, family, members, picks, diff, ref=None, roles=None):
        picks = [p for p in picks if p in POOL]
        if family == 'name':
            picks = [p for p in picks if p not in RESTRICTED]
        if len(picks) >= 4:
            T.append(dict(title=title, slot=slot, family=family, members=set(members) | set(picks),
                          picks=picks, diff=diff, ident=title, ref=ref, roles=roles or {}))

    by_movie, by_show = defaultdict(list), defaultdict(list)
    for n in ALL_NAMES:
        for m in MOVIE_SET[n]:
            by_movie[m].append(n)
        for s in TV_SET[n]:
            by_show[s].append(n)
    for m, names in by_movie.items():
        if m not in ANIMATED:          # voice casts are too hard to place
            picks = [n for n in names if (n, m) not in DEEP]
            add(f"In the movie '{m}'", 'screen', 'movie', names, picks, None, ref=m)
    for s, names in by_show.items():
        add(f"In the TV show '{s}'", 'screen', 'tv', names, names, None, ref=s)
    for title, (diff, rule) in FRANCHISES.items():
        voice = title in VOICE_FRANCHISES
        def fits(n, allow_deep):
            return any(rule(re.sub(r' \(\d{4}\)$', '', t)) and (voice or t not in ANIMATED)
                       and (allow_deep or (n, t) not in DEEP) for t in MOVIE_SET[n])

        def known_for(n):
            # Pick only actors this franchise is a big part of: one of their best-known movies,
            # with a real billed role (no "research tech in a Bourne movie")
            return any(rule(re.sub(r' \(\d{4}\)$', '', t)) and (voice or t not in ANIMATED)
                       and (n, t) not in DEEP and ORDER.get((n, t), 99) <= FRANCHISE_MAX_ORDER
                       for t in TOP_MOVIES[n])
        members = [n for n in ALL_NAMES if fits(n, True)]
        names = [n for n in members if fits(n, False) and known_for(n)]
        add(title, 'screen', 'franchise', members, names, diff, ref=title)
    for title, g in HAND.items():
        slot = 'screen' if g['family'] == 'role' else 'other'
        add(title, slot, g['family'], set(g['picks']) | set(g['extra']), g['picks'], g['diff'], roles=g.get('roles'))
    for title, g in NAME_LISTS.items():
        if g.get('tokens'):
            extra = {n for n in ALL_NAMES if set(_norm(n).split()) & set(g['keywords'])}
        else:
            # match at the start of a name part ("Wolfhard", "Woodley"), not anywhere inside
            # ("Lawrence" must not count as a hidden "wren")
            extra = {n for n in ALL_NAMES if any(tok.startswith(k) for tok in _norm(n).split() for k in g['keywords'])}
        add(title, 'other', 'name', extra | set(g['picks']), g['picks'], g['diff'])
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
    colors = [n for n in ALL_NAMES if any(tok.startswith(c) for tok in n.split() for c in COLOR_WORDS)]
    add("Hidden Colors", 'other', 'name', colors, colors, 0.7)
    for kw in NAME_KEYWORDS:
        names = [n for n in ALL_NAMES if re.search(rf'\b{kw}', n)]
        add(f"Names containing '{kw}'", 'other', 'name', names, names, 0.5, ref=kw)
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
        votes = MOVIE_VOTES.get(t['ref'], 5000)
        return 0.42 - (math.log10(votes) - 4.0) * 0.25 + billing_adj(names, t['ref']) + fame_adj(names)
    if t['family'] == 'tv':
        # TV vote counts run ~3x lower than movies for the same fame
        votes = SHOW_VOTES.get(t['ref'], 2000) * 3
        return 0.42 - (math.log10(votes) - 4.0) * 0.25 + billing_adj(names, t['ref']) + fame_adj(names)
    if t['family'] == 'franchise':
        # Same lead/supporting and fame adjustments as movies, on top of how well known the franchise is
        adj = [-0.08 if o <= 2 else 0.0 if o <= 5 else 0.08 for o in franchise_orders(names, t['ref'])]
        return t['diff'] + sum(adj) / len(adj) + fame_adj(names)
    return t['diff']



# Fixed tiers (0 yellow, 1 green, 2 blue, 3 purple) for everything except movie, TV, and franchise groups,
# whose tier comes from how famous the title is and whether the four actors were leads.
FIXED_TIER = {
    # yellow
    "Played Batman": 0, "Played James Bond": 0, "Played Spider-Man": 0, "Played Catwoman": 0,
    "Played the Joker": 0, "Hyphenated Names": 0,
    # green
    "Three-Part Names": 1, "Alliterative Names": 1, "Action Heroes": 1, "Rom-Com Icons": 1, "Child Stars": 1,
    "Former Disney Channel Stars": 1, "Started in Stand-Up": 1, "SNL Cast Members": 1, "Played Superman": 1,
    "Played the Hulk": 1, "Played Sherlock Holmes": 1, "Played a Batman Villain": 1, "Bond Girls": 1,
    "Played an Astronaut": 1, "Played a TV Doctor": 1,
    "Australians": 1, "Also Directed Movies": 1, "Rappers Turned Actors": 1, "Pop Stars Turned Actors": 1,
    "Played a Vampire": 1, "Former Pro Athletes": 1, "Played a Pirate": 1,
    # blue
    "Canadians": 2, "Irish": 2, "Famous Parent": 2, "Played Santa": 2, "Dated Brad Pitt": 2, "Dated Ben Affleck": 2,
    "Played Themselves": 2, "Played a Magician": 2, "Also Rock Musicians": 2, "Played a Robot or Android": 2,
    "Played an Evil Queen": 2, "Played a Chef": 2, "Played a Nun": 2, "Played Dracula": 2,
    "Hidden Colors": 2, "Scream Queens": 2, "Played a Boxer": 2, "Played the President": 2,
    "Played a Sports Coach": 2, "Played a Real Musician": 2, "Played a Bond Villain": 2, "Played Dr. Watson": 2,
    "Played Jack Ryan": 2, "Played Robin Hood": 2, "Played Elvis Presley": 2, "Has a Famous Acting Sibling": 2,
    "Knighted or Made a Dame": 2, "Hosted the Oscars": 2, "People's Sexiest Man Alive": 2,
    # purple
    "Best Actor Oscar Winners": 3, "Best Actress Oscar Winners": 3, "Played Both a Marvel and DC Character": 3,
    "Played Bob Dylan": 3, "Played a Ghost": 3, "Played the Pope": 3,
    "Played Lex Luthor": 3, "Played Jesus": 3, "Played the Devil": 3, "Famously Played a 'John'": 3,
    "Famously Played a 'Jack'": 3,
    **{t: 3 for t in HAND if t.startswith("Famously Played")}, "Last Name Is a Job": 3, "Animal in the Last Name": 3,
    "Nature in the Last Name": 3, "Food in the Name": 3, "Place Name in the Name": 3, "Car Brand in the Name": 3,
}
FIXED_PREFIX_TIER = {"First Name: ": 0, "Last Name: ": 0, "Initials: ": 1, "Names containing ": 2}


def fixed_tier(title):
    if title in FIXED_TIER:
        return FIXED_TIER[title]
    for prefix, tier in FIXED_PREFIX_TIER.items():
        if title.startswith(prefix):
            return tier
    return None

# Movie/TV cut points on the difficulty score (title fame + leads vs supporting + actor fame).
# Anchors: The Avengers with its leads 0.12 and Breaking Bad's leads 0.26 (yellow), Fast Five 0.36 (green),
# Gemini Man 0.41 (blue), Battleship / No Time to Die's supporting cast ~0.49 (purple).
TIER_CUTS = [0.30, 0.40, 0.47]


def tier_of(d):
    return sum(d >= c for c in TIER_CUTS)


# ==========================================
# 5. MEMORY (cooldowns, not lifetime caps, so groups recycle evenly and the batch never dries up)
# ==========================================
ONE_OFFS = {"Played Themselves", "Played a Vampire", "Played a Magician", "Played Bob Dylan", "Also Rock Musicians",
            "Played a Ghost", "Former Pro Athletes", "Played a Robot or Android", "Played a Pirate",
            "Played an Evil Queen", "Played a Chef", "Played a Nun", "Played Dracula", "Played the Pope",
            "Played Santa", "Dated Brad Pitt", "Dated Ben Affleck"}
SIMPLE_NAME_PREFIXES = ('First Name', 'Last Name', 'Initials')


def group_kind(t):
    """The flavor of a group, for variety rules: what kind of 'aha' it is."""
    if t['family'] == 'name':
        return 'simple_name' if t['title'].split(':')[0] in SIMPLE_NAME_PREFIXES else 'wordplay'
    if t['title'] in ONE_OFFS:
        return 'oneoff'
    if t['title'].startswith('Famously Played'):
        return 'charname'
    return t['family']


class Tracker:
    # Days before the same group can return (by family, overridden by kind)
    COOLDOWN = {'movie': 50, 'tv': 30, 'franchise': 30, 'role': 21, 'award': 30, 'career': 21,
                'archetype': 21, 'life': 21, 'name': 21}
    KIND_COOLDOWN = {'simple_name': 21, 'wordplay': 21, 'oneoff': 30, 'charname': 30}
    TRIO_WINDOW = 150           # the same 3 actors can't anchor the same group within this many puzzles

    def __init__(self):
        self.last_used = {}         # group -> last puzzle index
        self.trios = {}             # (trio, group) -> last puzzle index
        self.foursomes = set()      # exact same 4 actors for the same group: never again
        self.last_four = {}         # group -> its most recent 4 actors
        self.history = []           # per puzzle: [(group, kind, family, tier)]
        self.last_kind = {}         # kind -> last puzzle index

    def cooldown(self, t):
        return self.KIND_COOLDOWN.get(group_kind(t), self.COOLDOWN[t['family']])

    def ok(self, t, names, idx):
        last = self.last_used.get(t['ident'])
        if last is not None and idx - last < self.cooldown(t):
            return False
        if (tuple(sorted(names)), t['ident']) in self.foursomes:
            return False
        # A reprise never shares 3+ actors with the group's previous appearance, however long ago it was
        if len(set(names) & self.last_four.get(t['ident'], set())) >= 3:
            return False
        return not any(idx - self.trios.get((trio, t['ident']), -10**9) < self.TRIO_WINDOW
                       for trio in itertools.combinations(sorted(names), 3))

    def add(self, t, names, idx):
        self.last_used[t['ident']] = idx
        self.foursomes.add((tuple(sorted(names)), t['ident']))
        self.last_four[t['ident']] = set(names)
        self.last_kind[group_kind(t)] = idx
        for trio in itertools.combinations(sorted(names), 3):
            self.trios[(trio, t['ident'])] = idx


tracker = Tracker()
franchise_count = 0
simple_name_count = 0

# Single-use groups (exactly 4 possible members, so they can only ever run once) are spread across the
# batch: each gets an earliest day, evenly spaced, so two never land in the same week.
_single = sorted(t['title'] for t in TEMPLATES if t['family'] != 'movie' and t['family'] != 'tv'
                 and len(t['picks']) == 4)
SINGLE_USE_AFTER = {title: round((k + 0.5) * TARGET / len(_single)) for k, title in enumerate(
    random.Random(7).sample(_single, len(_single)))}

# ==========================================
# 6. PUZZLE ASSEMBLY
# ==========================================
SCREEN_W = {'movie': 0.42, 'tv': 0.22, 'franchise': 0.12, 'role': 0.24}
OTHER_W = {'name': 0.32, 'award': 0.12, 'archetype': 0.12, 'career': 0.2, 'life': 0.24}
SIMPLE_NAME_SHARE = 0.5        # "find the four Chrises" in at most about half of puzzles
CANDIDATES = 6                 # valid boards built per day; the most interesting one ships
BY_FAMILY = defaultdict(list)
for _t in TEMPLATES:
    BY_FAMILY[_t['family']].append(_t)


def pick_template(weights):
    fam = random.choices(list(weights), weights=list(weights.values()))[0]
    return random.choice(BY_FAMILY[fam]) if BY_FAMILY[fam] else None


ACTOR_TEMPLATES = defaultdict(list)
for _i, _t in enumerate(TEMPLATES):
    for _n in _t['members']:
        ACTOR_TEMPLATES[_n].append(_i)


def count_solutions(board, limit=2):
    """How many ways can these 16 actors be split into four valid groups? (stops at `limit`)"""
    board = set(board)
    cands = set()
    for i in {i for n in board for i in ACTOR_TEMPLATES[n]}:
        inside = TEMPLATES[i]['members'] & board
        if len(inside) >= 4:
            for combo in itertools.combinations(sorted(inside), 4):
                cands.add(frozenset(combo))
    by_actor = defaultdict(list)
    for g in cands:
        for n in g:
            by_actor[n].append(g)
    found = 0

    def solve(left):
        nonlocal found
        if not left:
            found += 1
            return
        first = min(left, key=lambda n: len(by_actor[n]))
        for g in by_actor[first]:
            if g <= left:
                solve(left - g)
                if found >= limit:
                    return
    solve(frozenset(board))
    return found


def decoys(t, names, board):
    """Actors elsewhere on the board who also fit this group, even arguably (blocks ambiguity)."""
    return len((t['members'] & set(board)) - set(names))


def herrings(t, names, board):
    """Actors elsewhere on the board who clearly fit this group: real red herrings a player will weigh."""
    return len((set(t['picks']) & set(board)) - set(names))


def try_group(t, used_tiers, puzzle, idx):
    board = {n for _, ns, _ in puzzle for n in ns}
    picks = [p for p in t['picks'] if p not in board]
    n_restricted = sum(n in RESTRICTED for n in board)
    n_low = sum(n in LOW_OPTION for n in board)
    for _ in range(8):
        if len(picks) < 4:
            return None
        names = random.sample(picks, 4)
        if n_restricted + sum(n in RESTRICTED for n in names) > 1:
            continue
        if any(n in ANCHORED and t['ref'] != ANCHORED[n] for n in names):
            continue
        if n_low + sum(n in LOW_OPTION for n in names) > 2:
            continue
        if t['family'] == 'name' and not t['title'].startswith('Last Name') and len({LAST[n] for n in names}) < 4:
            continue  # e.g. no Will Smith + Maggie Smith in "Last Name Is a Job"
        if not tracker.ok(t, names, idx):
            continue
        d = difficulty(t, names)
        ft = fixed_tier(t['title'])
        tier = ft if ft is not None else tier_of(d)
        return names, d, tier
    return None


def allowed(t, puzzle, idx, simple_ok, franchise_ok, relax=0):
    """Per-puzzle variety rules, checked as each group is added. `relax` loosens them only on days
    the strict rules can't fill: 1 allows a third movie cast; 2 also drops the name quota and TV spacing."""
    fams = [g['family'] for g, _, _ in puzzle]
    kinds = [group_kind(g) for g, _, _ in puzzle]
    k = group_kind(t)
    if any(g['ident'] == t['ident'] for g, _, _ in puzzle):
        return False
    if idx < SINGLE_USE_AFTER.get(t['title'], 0):
        return False                                   # single-use group: wait for its slot in the year
    if t['family'] == 'movie' and fams.count('movie') >= (3 if relax else 2):
        return False
    if t['family'] == 'tv' and ('tv' in fams or (relax < 2 and tracker.history
                                                 and any(f == 'tv' for _, _, f, _ in tracker.history[-1]))):
        return False                                   # one TV group, never two days running
    if t['family'] == 'franchise' and (not franchise_ok or 'franchise' in fams):
        return False
    if k == 'simple_name' and ((not simple_ok and relax < 2) or 'simple_name' in kinds):
        return False
    if k in ('oneoff', 'charname', 'wordplay') and k in kinds:
        return False
    if len(puzzle) == 3 and len(set(fams + [t['family']])) < 3:
        return False                                   # at least three kinds of group per puzzle
    return True


def interest(final, idx):
    """Score a valid board: red herrings, variety, and freshness versus recent days."""
    board = [n for _, ns, *_ in final for n in ns]
    fams = [t['family'] for t, *_ in final]
    kinds = [group_kind(t) for t, *_ in final]
    h = sum(herrings(t, ns, board) > 0 for t, ns, *_ in final)
    s = {0: 0.0, 1: 2.0, 2: 3.0}.get(h, 2.5)                     # one or two real red herrings is the sweet spot
    s += 0.6 * (len(set(fams)) - 3)                               # more kinds of group
    s -= 1.0 if fams.count('movie') == 2 else 0.0                 # prefer a single movie cast
    purple = next(group_kind(t) for t, _, _, tier, _ in final if tier == 3)
    if tracker.history:
        prev_purple = next(k for _, k, _, tier in tracker.history[-1] if tier == 3)
        s -= 1.0 if purple == prev_purple else 0.0                # vary the kind of 'aha' in the hardest slot
        prev_kinds = {k for _, k, _, _ in tracker.history[-1]}
        s -= 0.3 * len(set(kinds) & prev_kinds)                   # don't feel like yesterday
    since = idx - tracker.last_kind.get('oneoff', -100)
    if 'oneoff' in kinds:
        s += 1.5 if since >= 5 else -1.0                          # a one-off texture group about weekly
    for t, *_ in final:
        last = tracker.last_used.get(t['ident'])
        if last is not None and idx - last <= 90:
            s -= 0.3                                              # seen fairly recently
    return s + random.random() * 0.2


def generate_puzzle(idx, attempts=4000, relax=0):
    global franchise_count, simple_name_count
    franchise_ok = franchise_count < FRANCHISE_SHARE * (idx + 1)
    simple_ok = simple_name_count < SIMPLE_NAME_SHARE * (idx + 1)
    candidates = []
    for _ in range(attempts):
        puzzle, used_tiers, n_screen = [], set(), 0
        for slot in ['screen', 'other', 'any', 'any']:
            placed = False
            for _ in range(25):
                kind = slot if slot != 'any' else random.choice(['screen', 'other'])
                if kind == 'screen' and n_screen >= MAX_SCREEN:
                    kind = 'other'
                t = pick_template(SCREEN_W if kind == 'screen' else OTHER_W)
                if t is None or not allowed(t, puzzle, idx, simple_ok, franchise_ok, relax):
                    continue
                res = try_group(t, used_tiers, puzzle, idx)
                if res:
                    names, d, tier = res
                    puzzle.append((t, names, (d, tier)))
                    n_screen += t['slot'] == 'screen'
                    placed = True
                    break
            if not placed:
                break
        if len(puzzle) != 4:
            continue
        board = [n for _, ns, _ in puzzle for n in ns]
        # Red herrings add spice, but the tier reflects the group itself
        final = [(t, names, d, base, decoys(t, names, board)) for t, names, (d, base) in puzzle]
        if any(f[4] > 2 for f in final):
            continue
        if sorted(f[3] for f in final) != [0, 1, 2, 3]:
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
    for t, names, *_ in final:
        tracker.add(t, names, idx)
    tracker.history.append([(t['ident'], group_kind(t), t['family'], tier) for t, _, _, tier, _ in final])
    board = [n for _, ns, *_ in final for n in ns]

    def actor(t, n):
        a = dict(name=n, profile_path=PROFILE[n] or None)
        if t['roles'].get(n):
            a['role'] = t['roles'][n]      # shown on reveal, e.g. "Michael J. Fox (McFly)"
        return a
    return [dict(title=t['title'], type=t['family'], tier=tier, decoys=dc, herrings=herrings(t, names, board),
                 difficulty=round(d, 3), actors=[actor(t, n) for n in names])
            for t, names, d, tier, dc in sorted(final, key=lambda x: x[3])]


def calibrate(samples=8000):
    """Put the movie/TV tier cut points at the quartiles of movie/TV group difficulty."""
    ds = []
    for _ in range(samples):
        t = random.choice(BY_FAMILY['movie'] + BY_FAMILY['tv'])
        ds.append(difficulty(t, random.sample(t['picks'], 4)))
    ds.sort()
    return [ds[int(len(ds) * q)] for q in (0.25, 0.5, 0.75)]


def main():
    global TIER_CUTS
    random.seed(2026)
    print('Movie/TV tier cut points:', TIER_CUTS)
    fam = Counter(t['family'] for t in TEMPLATES)
    print(f'{len(TEMPLATES)} group templates {dict(fam)}, {len(POOL)} actors')

    new = []
    relaxed = Counter()
    while len(new) < TARGET:
        p = None
        for relax in (0, 1, 2):     # strict rules first; loosen only if the day can't be filled
            p = generate_puzzle(len(new), attempts=1500 if relax < 2 else 4000, relax=relax)
            if p is not None:
                relaxed[relax] += 1
                break
        if p is None:
            print(f'  Stalled at {len(new)} puzzles: add more groups or data to go further.')
            break
        new.append(p)
        if len(new) % 50 == 0:
            print(f'  [{len(new)}/{TARGET}]', flush=True)
    print(f'Rule loosening: {relaxed[0]} strict, {relaxed[1]} allowed a 3rd movie, {relaxed[2]} fully relaxed')

    with open(OUTPUT, 'w') as f:
        json.dump(new, f, indent=1)
    print(f'Saved {len(new)} puzzles to {OUTPUT} (#1 = {START_DATE}); '
          f'{franchise_count} with a franchise group ({franchise_count / max(1, len(new)):.0%})')


if __name__ == '__main__':
    main()
