"""Lineages, team-sessions, pair-seasons, movers and the teammate graph (PLAN §3.5, B10)."""
import collections

import numpy as np
import pandas as pd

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


def season_tables(laps):
    """Primary lineage per (driver, year), teammate edges per year, and season-to-season moves."""
    ts = laps.drop_duplicates(["team_session", "driver"])
    cnt = ts.groupby(["driver", "year", "lineage"]).agg(n=("team_session", "size"), last=("session_id", "max")).reset_index()
    primary = cnt.sort_values(["n", "last"]).groupby(["driver", "year"]).lineage.last()
    e = laps.pair_season.dropna().drop_duplicates().str.split("_", expand=True)
    edges = pd.DataFrame({"year": e[0].astype(int), "lineage": e[1], "A": e[2], "B": e[3]}).reset_index(drop=True)
    moves = []
    for d, g in primary.groupby(level="driver"):
        items = list(g.droplevel("driver").sort_index().items())
        for (y0, l0), (y1, l1) in zip(items, items[1:]):
            moves.append(dict(driver=d, year=y1, prev_year=y0, prev=l0, lineage=l1, mover=l0 != l1))
    return primary, edges, pd.DataFrame(moves)


def graph_distance(edges, a, b):
    """Teammate links between a and b in an edge list [(A, B), ...]; None if not connected."""
    g = collections.defaultdict(set)
    for x, y in edges:
        g[x].add(y); g[y].add(x)
    dist, frontier = {a: 0}, [a]
    while frontier:
        nxt = []
        for u in frontier:
            for v in g[u] - dist.keys():
                dist[v] = dist[u] + 1; nxt.append(v)
        frontier = nxt
    return dist.get(b)


def q3_pairings(laps, min_laps=200):
    """First-time pairings per season; predictable = linked in earlier seasons and >= 200 earlier clean laps each."""
    primary, edges, moves = season_tables(laps)
    n_clean = laps[laps.clean].groupby(["driver", "year"]).size()
    mover = set(map(tuple, moves.loc[moves.mover, ["driver", "year"]].to_numpy())) if len(moves) else set()
    def prior(d, s):
        return int(n_clean[d][n_clean[d].index < s].sum()) if d in n_clean.index.get_level_values(0) else 0
    out = []
    for s in sorted(edges.year.unique()):
        past = edges[edges.year < s]; seen = set(zip(past.A, past.B))
        for r in edges[edges.year == s].itertuples():
            if (r.A, r.B) in seen:
                continue
            dist = graph_distance(list(zip(past.A, past.B)), r.A, r.B)
            out.append(dict(season=s, lineage=r.lineage, A=r.A, B=r.B, linked=dist is not None, graph_distance=dist,
                            predictable=dist is not None and min(prior(r.A, s), prior(r.B, s)) >= min_laps,
                            movers=",".join(d for d in (r.A, r.B) if (d, s) in mover)))
    return pd.DataFrame(out)


def pair_table(laps):
    """One row per pair-season: its team-sessions and clean laps (data/processed/pairs.csv)."""
    p = laps[laps.pair_season.notna()]
    t = p.groupby("pair_season").agg(year=("year", "first"), lineage=("lineage", "first"),
                                     n_sessions=("team_session", "nunique"), n_clean_laps=("clean", "sum"))
    ab = t.index.str.split("_")
    return t.assign(A=ab.str[2], B=ab.str[3]).reset_index()[["pair_season", "year", "lineage", "A", "B",
                                                              "n_sessions", "n_clean_laps"]]


def pace_gaps(laps):
    """T03: each pair-season's pace gap on clean race laps. Per team-session, A's median lap time minus B's (A = the
    first driver of the name); then the median over team-sessions, and the share of them in which A was faster."""
    r = laps[laps.clean & (laps.ses == "R") & laps.pair_season.notna()]
    med = r.groupby(["pair_season", "team_session", "driver"]).lap_time_s.median().unstack("driver")
    ps = med.index.get_level_values("pair_season")
    a = med.to_numpy()[np.arange(len(med)), med.columns.get_indexer(ps.str.split("_").str[2])]
    b = med.to_numpy()[np.arange(len(med)), med.columns.get_indexer(ps.str.split("_").str[3])]
    g = pd.DataFrame({"pair_season": ps, "gap": a - b}).dropna()
    return g.groupby("pair_season").gap.agg(gap="median", a_faster=lambda x: (x < 0).mean(), team_sessions="size")
