"""Lineages, team-sessions, pair-seasons, movers and the teammate graph (PLAN §3.5, B10)."""
import numpy as np

from .ids import LINEAGE


def add_lineups(laps):
    """Adds lineage, team_session and pair_season (NaN unless the team-session is scorable, §3.5)."""
    laps = laps.copy()
    laps["team"] = laps.groupby(["session_id", "driver"]).team.transform(lambda s: s.ffill().bfill())
    unknown = sorted(set(laps.team.dropna()) - set(LINEAGE))
    if unknown or laps.team.isna().any():
        raise KeyError(f"unmapped or missing team names {unknown}: extend LINEAGE")
    laps["lineage"] = laps.team.map(LINEAGE)
    laps["team_session"] = laps.session_id + "_" + laps.lineage
    ts = laps.drop_duplicates(["team_session", "driver"])
    n_ts = ts.groupby(["year", "lineage", "driver"]).size()     # team-sessions per driver and team-season
    def pair(g):
        d = sorted(g.driver)
        y, lin = g.year.iloc[0], g.lineage.iloc[0]
        if len(d) != 2 or min(n_ts[(y, lin, x)] for x in d) < 3:
            return np.nan
        return f"{y}_{lin}_{d[0]}_{d[1]}"
    laps["pair_season"] = laps.team_session.map(ts.groupby("team_session")[["year", "lineage", "driver"]].apply(pair))
    return laps


def season_tables(*args, **kwargs):
    raise NotImplementedError("P2.4")


def graph_distance(*args, **kwargs):
    raise NotImplementedError("P2.4")


def q3_pairings(*args, **kwargs):
    raise NotImplementedError("P2.4")
