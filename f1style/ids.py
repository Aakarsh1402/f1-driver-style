"""Circuit keys, team lineages and the ID strings every table joins on (PLAN §3.1, §3.5, B10).

IDs are built only here and in lineups.py, so a typo can't make two tables silently disagree.
"""

# FastF1's Location string changes for some circuits over the years; one key per circuit
ALIAS = {"Miami Gardens": "Miami", "Yas Marina": "Yas Island", "Marina Bay": "Singapore", "Monte Carlo": "Monaco"}
# the 2020 Sakhir outer loop shares most of its track with Sakhir, so it must sit in the same fold
FOLD_GROUP = {"Sakhir Outer": "Sakhir"}
SESSION_CODES = {"Race": "R", "Qualifying": "Q", "Sprint": "S"}

LINEAGE = {"Mercedes": "MER", "Ferrari": "FER", "Red Bull Racing": "RBR", "Red Bull": "RBR", "McLaren": "MCL",
           "Williams": "WIL", "Haas F1 Team": "HAA", "Haas": "HAA",
           "Force India": "AMR", "Racing Point Force India": "AMR", "Racing Point": "AMR", "Aston Martin": "AMR",
           "Sauber": "SAU", "Alfa Romeo Racing": "SAU", "Alfa Romeo": "SAU", "Kick Sauber": "SAU",
           "Stake F1 Team Kick Sauber": "SAU", "Audi": "SAU", "Toro Rosso": "RB2", "Scuderia Toro Rosso": "RB2",
           "AlphaTauri": "RB2", "Scuderia AlphaTauri": "RB2", "RB": "RB2", "RB F1 Team": "RB2",
           "Visa Cash App RB": "RB2", "Racing Bulls": "RB2", "Renault": "ALP", "Alpine": "ALP", "Alpine F1 Team": "ALP",
           "Cadillac": "CAD", "Cadillac F1 Team": "CAD"}


def circuit_key(location, event_name):
    return "Sakhir Outer" if event_name == "Sakhir Grand Prix" else ALIAS.get(location, location)


def fold_group(circuit):
    return FOLD_GROUP.get(circuit, circuit)


def session_id(year, rnd, ses):
    return f"{year}_{rnd:02d}_{ses}"


def lap_uid(sid, driver, lap):
    return f"{sid}_{driver}_{lap:03d}"
