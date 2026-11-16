"""T32 (E32): is it the driver, or the seat? Two controls for the step "same team, so the difference is the driver".

(a) The seat placebo. A seat pair is two drivers D1, D2 who drove the same seat of one team-year one after the other
    and never raced each other in it; T is the teammate who stayed through both periods.
        real     D1's laps against D2's laps
        placebo  T's laps in D1's sessions against T's laps in D2's sessions
    Both with E01's C1-LR on the session-centred STYLE features, clean R laps, leave one circuit out, scored by
    evaluate.pair_table. The placebo holds everything that changed between the two periods and isn't the driver in
    that seat. A circuit holds one class only, so this is NOT T1's protocol and neither number compares with E01's.
(b) The artefact ceiling (--part artefact; added after (a)).

The setup is in decisions.md (16 Nov), written before the first run.

    python scripts/74_seat.py --quick            (the first two seat pairs, output discarded)
    python scripts/74_seat.py --subset pilot
    python scripts/74_seat.py                    -> results/tables/E32.md, E32_seats.csv, results/figures/F25
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp                                # noqa: E402
from f1style.classical import centre                                          # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="the first two seat pairs, output discarded")
ap.add_argument("--seed", type=int, default=0)
args = ap.parse_args()
t0 = time.time()
root = Path(tempfile.mkdtemp(prefix="f1q_")) if args.quick else results(args.subset)
(root / "tables").mkdir(parents=True, exist_ok=True)
MIN_SESSIONS, MIN_LAPS, DRAWS = 3, 20, 1000

laps = lp.load_laps(proc(args.subset))
c = laps[laps.clean].copy()
c[STYLE] = centre(c, STYLE).to_numpy()                 # the session mean over its clean laps, every driver: no labels
c = c[c.ses == "R"]
races = laps[laps.ses == "R"]
together = races.groupby("team_session").driver.agg(frozenset)      # who raced with whom


def seat_pairs():
    """Every seat pair of every team-year, testable or not: (year, lineage, D1, D2, T or None, sessions of D1, of D2)."""
    out = []
    drivers = races[races.pair_season.notna()].groupby(["year", "lineage"]).driver.unique()
    for (y, L), ds in drivers[drivers.map(len) >= 3].items():
        ts = together[together.index.isin(races[(races.year == y) & (races.lineage == L)].team_session)]
        cy = c[(c.year == y) & (c.lineage == L)]
        ses = {d: set(cy[cy.driver == d].session_id) for d in ds}
        for d1 in sorted(ds):
            for d2 in sorted(ds):
                if d1 >= d2 or any({d1, d2} <= s for s in ts):
                    continue                           # they raced each other in this team-year: teammates, not a seat pair
                stay = [t for t in ds if t not in (d1, d2) and ses[d1] & ses[t] and ses[d2] & ses[t]]
                T = max(stay, key=lambda t: len(ses[t] & (ses[d1] | ses[d2]))) if stay else None
                out.append((int(y), L, d1, d2, T, ses[d1], ses[d2]))
    return out


def loco(g, is_a, a, b, name):
    """Leave one circuit out; the scores as a frame evaluate.pair_table reads (driver = the class label)."""
    X, grp, s = g[STYLE].to_numpy(), g.fold_group.to_numpy(), np.full(len(g), np.nan)
    for f in np.unique(grp):
        tr = grp != f
        if is_a[tr].all() or not is_a[tr].any():       # one class has no other circuit: this circuit can't be scored
            continue
        ss = StandardScaler().fit(X[tr])
        m = LogisticRegression(C=0.3, max_iter=2000).fit(ss.transform(X[tr]), is_a[tr])
        s[~tr] = m.decision_function(ss.transform(X[~tr]))
    p = pd.DataFrame(dict(lap_uid=g.lap_uid.to_numpy(), s=s, fold_group=grp, pair_season=name, driver=np.where(is_a, a, b),
                          team_session=g.session_id.to_numpy(), key=g.lap.to_numpy()))
    return p.dropna(subset=["s"])


def seat_test():
    rows = []
    pairs = seat_pairs()[:2] if args.quick else seat_pairs()
    for y, L, d1, d2, T, s1, s2 in pairs:
        base = dict(year=y, lineage=L, d1=d1, d2=d2, stayer=T or "–", sessions_d1=len(s1), sessions_d2=len(s2))
        if T is None or min(len(s1), len(s2)) < MIN_SESSIONS:
            rows.append(dict(base, testable=False, why="no stayer" if T is None else f"under {MIN_SESSIONS} sessions for one driver"))
            continue
        cy = c[(c.year == y) & (c.lineage == L)]
        g = cy[cy.driver.isin([d1, d2])]
        real = ev.pair_table(loco(g, (g.driver == d1).to_numpy(), d1, d2, f"{y}_{L}_{d1}_{d2}"), min_laps=MIN_LAPS).iloc[0]
        gt = cy[(cy.driver == T) & cy.session_id.isin(s1 ^ s2)]
        plac = ev.pair_table(loco(gt, gt.session_id.isin(s1).to_numpy(), "Ta", "Tb", f"{y}_{L}_Ta_Tb"), min_laps=MIN_LAPS).iloc[0]
        ok = bool(real.eligible and plac.eligible)
        rows.append(dict(base, testable=ok, why="" if ok else f"under {MIN_LAPS} scored laps for one class",
                         laps_d1=int(real.nA), laps_d2=int(real.nB), laps_t_d1=int(plac.nA), laps_t_d2=int(plac.nB),
                         circuits=g.fold_group.nunique(), real=real.single, placebo=plac.single, gap=real.single - plac.single,
                         real_f1=real.f1, placebo_f1=plac.f1))
        print(f"{y} {L} {d1}/{d2} (stayer {T}): real {real.single:.3f}, placebo {plac.single:.3f}", flush=True)
    return pd.DataFrame(rows)


def seat_lines(R):
    ok = R[R.testable].copy()
    L = ["## (a) The seat placebo", "",
         "A seat pair is two drivers who drove the same seat of one team-year one after the other and never raced each "
         "other in it. **Real** = one driver's laps against the other's. **Placebo** = the stayer teammate's laps in the "
         "first driver's sessions against his laps in the second driver's sessions. Both: C1-LR (C = 0.3) on the 12 "
         "session-centred STYLE features, clean R laps, leave one circuit out, single-lap balanced accuracy from "
         f"`evaluate.pair_table` (>= {MIN_LAPS} scored laps per class).", "",
         "**This is not T1's protocol.** A circuit holds one class only, so both arms can also use whatever differs "
         "between the two periods (the car's development, the circuits, the weather). That is what the placebo "
         "measures, and it is why neither column compares with E01's 0.87.", ""]
    if not len(ok):
        return L + ["No seat pair is testable on this subset."]
    ty = ok.groupby(["year", "lineage"]).gap.mean()
    bs = np.random.default_rng(args.seed).choice(ty.to_numpy(), (DRAWS, len(ty))).mean(1)
    pos = int((ty > 0).sum())
    L += [f"- **{len(ok)} seat pairs in {len(ty)} team-years.** Mean over seat pairs: real {ok.real.mean():.3f}, placebo "
          f"{ok.placebo.mean():.3f}.",
          f"- **Real − placebo, mean over team-years** (seat pairs of one team-year share a stayer, so they are averaged "
          f"first): {ty.mean():+.3f} [{np.percentile(bs, 2.5):+.3f}, {np.percentile(bs, 97.5):+.3f}] (bootstrap over team-years); "
          f"positive in {pos} of {len(ty)} (two-sided sign test p = {binomtest(pos, len(ty), 0.5).pvalue:.3f}; with {len(ty)} "
          f"team-years it can't go below {2 * 0.5 ** len(ty):.3f}).",
          f"- Smallest gap: {ok.loc[ok.gap.idxmin(), 'year']} {ok.loc[ok.gap.idxmin(), 'lineage']} "
          f"{ok.loc[ok.gap.idxmin(), 'd1']}/{ok.loc[ok.gap.idxmin(), 'd2']} ({ok.gap.min():+.3f}).", "",
          "| year | team | seat pair | stayer | sessions | laps (real) | laps (placebo) | real | placebo | real − placebo |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r.year} | {r.lineage} | {r.d1}/{r.d2} | {r.stayer} | {r.sessions_d1} + {r.sessions_d2} | {r.laps_d1:.0f} + {r.laps_d2:.0f} | "
          f"{r.laps_t_d1:.0f} + {r.laps_t_d2:.0f} | {r.real:.3f} | {r.placebo:.3f} | {r.gap:+.3f} |" for r in ok.itertuples()]
    no = R[~R.testable]
    if len(no):
        L += ["", "Not testable: " + "; ".join(f"{r.year} {r.lineage} {r.d1}/{r.d2} ({r.sessions_d1} + {r.sessions_d2} sessions, {r.why})"
                                                for r in no.itertuples()) + "."]
    return L


def plot_f25(R):
    """F25: one row per seat pair, real (filled) and placebo (hollow)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from f1style import plots
    st = plots.use_style("report"); ok = R[R.testable].sort_values("gap").reset_index(drop=True)
    fig, ax = plt.subplots(figsize=st["fig"], constrained_layout=True)
    for i, r in ok.iterrows():
        ax.plot([r.placebo, r.real], [i, i], color=plots.BASE, lw=2, zorder=1)
        ax.plot(r.real, i, "o", color=plots.CLASSICAL, ms=8, zorder=3)
        ax.plot(r.placebo, i, "o", mfc="white", mec=plots.CLASSICAL, mew=2, ms=8, zorder=3)
    ax.axvline(0.5, color=plots.BASE, lw=1, zorder=0)
    ax.set_yticks(range(len(ok)), [f"{r.year} {r.lineage}: {r.d1}/{r.d2} (stayer {r.stayer})" for r in ok.itertuples()])
    ax.plot([], [], "o", color=plots.CLASSICAL, label="real: the two drivers of the seat")
    ax.plot([], [], "o", mfc="white", mec=plots.CLASSICAL, mew=2, label="placebo: the stayer, split by the same races")
    ax.set_xlabel("single-lap accuracy, leave one circuit out"); ax.grid(axis="x")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), frameon=False)      # above the plot: every corner has a point
    d = root / "figures"; d.mkdir(parents=True, exist_ok=True)
    fig.savefig(d / "F25.png", dpi=200); fig.savefig(d / "F25.pdf", metadata={"CreationDate": None}); plt.close(fig)
    return d / "F25.png"


R = seat_test()
R.to_csv(root / "tables" / "E32_seats.csv", index=False)
L = ["# E32: is it the driver, or the seat? (T32)", "", f"{'Pilot subset' if args.subset else 'Full data'}, seed {args.seed}.", ""] + seat_lines(R)
(root / "tables" / "E32.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
if R.testable.any():
    print(f"F25: {plot_f25(R)}")
print(f"done in {time.time() - t0:.0f} s")
