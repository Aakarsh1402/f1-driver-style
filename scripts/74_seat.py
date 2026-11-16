"""T32 (E32): is it the driver, or the seat? Two controls for the step "same team, so the difference is the driver".

(a) The seat placebo. A seat pair is two drivers D1, D2 who drove the same seat of one team-year one after the other
    and never raced each other in it; T is the teammate who stayed through both periods.
        real     D1's laps against D2's laps
        placebo  T's laps in D1's sessions against T's laps in D2's sessions
    Both with E01's C1-LR on the session-centred STYLE features, clean R laps, leave one circuit out, scored by
    evaluate.pair_table. The placebo holds everything that changed between the two periods and isn't the driver in
    that seat. A circuit holds one class only, so this is NOT T1's protocol and neither number compares with E01's.
(b) The artefact ceiling. Five lap features that are sensor or calibration, not driving, measured on the 1024-point
    grid: the share of full-throttle points that read 100, the mean of that plateau, RPM per km/h in 8th gear, the
    lap's length against the session's, and the lap's shift against the session-mean speed trace. C1-LR on these
    alone under E01's protocol, into summary.csv as E32 / C1-LR / artefacts. Beside it: artefacts_thr0 adds the share
    of low-throttle points that read 0, which may be the pedal and not the sensor.

The setup is in decisions.md (16 Nov), written before the first run.

    python scripts/74_seat.py --quick            (the first two seat pairs, output discarded)
    python scripts/74_seat.py --subset pilot
    python scripts/74_seat.py                    -> results/tables/E32.md, E32_seats.csv, E32_artefacts.csv, F25
    python scripts/74_seat.py --part seat        (or artefact: one part only; E32.md keeps the other part's section)
"""
import argparse
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import binomtest, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import evaluate as ev, laps as lp, splits                        # noqa: E402
from f1style.classical import centre, fit_pair_models                         # noqa: E402
from f1style.features import STYLE                                            # noqa: E402
from f1style.paths import proc, results                                       # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--subset", choices=["pilot"])
ap.add_argument("--quick", action="store_true", help="the first two seat pairs, output discarded")
ap.add_argument("--seed", type=int, default=0)
ap.add_argument("--part", nargs="+", choices=["seat", "artefact"], default=["seat", "artefact"])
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


# ---------------------------------------------------------------- (b) the artefact ceiling
ART = ["art_sh100", "art_plateau", "art_rpm_kmh", "art_len", "art_shift"]
SHIFTS = np.arange(-8, 9)


def lap_shift(x, m):
    """x (n, 1024) speed traces, m (1024,) the session mean. The shift s that minimises sum_k (x[k] - m[k - s])^2,
    refined between grid points with a parabola through the three lowest values; + = the lap is later."""
    ssd = np.stack([((x - np.roll(m, k)[None]) ** 2).sum(1) for k in SHIFTS], 1)
    i = ssd.argmin(1); edge = (i == 0) | (i == len(SHIFTS) - 1); j = np.clip(i, 1, len(SHIFTS) - 2); n = np.arange(len(x))
    a, b, c_ = ssd[n, j - 1], ssd[n, j], ssd[n, j + 1]; den = a - 2 * b + c_
    delta = np.where(den > 0, 0.5 * (a - c_) / np.where(den > 0, den, 1), 0.0)
    return np.where(edge, SHIFTS[i], SHIFTS[j] + np.clip(delta, -0.5, 0.5))


def artefact_features():
    """The six columns for every clean lap (art_thr0 is the one kept beside the bundle)."""
    X = lp.load_X(proc(args.subset)); M = lp.load_session_means(proc(args.subset))
    assert len(X) == len(laps), "X_lap.npy and laps.csv.gz have different lengths"
    F = pd.DataFrame(index=laps.index[laps.clean], columns=ART + ["art_thr0"], dtype=float)
    for sid, rows in laps[laps.clean].groupby("session_id").indices.items():
        idx = np.sort(laps.index[laps.clean][rows].to_numpy()); x = np.asarray(X[idx], dtype=np.float32)
        v, thr, gear, rpm = x[:, :, 0], x[:, :, 1], x[:, :, 3], x[:, :, 4]
        hi, lo = thr >= 95, thr <= 5
        with np.errstate(invalid="ignore", divide="ignore"):
            F.loc[idx, "art_sh100"] = np.where(hi.any(1), (thr >= 99.95).sum(1) / hi.sum(1), np.nan)
            F.loc[idx, "art_plateau"] = np.where(hi.any(1), np.where(hi, thr, 0).sum(1) / hi.sum(1), np.nan)
            F.loc[idx, "art_thr0"] = np.where(lo.any(1), (thr <= 0.05).sum(1) / lo.sum(1), np.nan)
            top = (np.abs(gear - 8) < 0.05) & (v > 150) & hi
            F.loc[idx, "art_rpm_kmh"] = np.where(top.sum(1) >= 5, np.nanmedian(np.where(top, rpm / v, np.nan), 1), np.nan)
        F.loc[idx, "art_shift"] = lap_shift(v, M[sid][:, 0].astype(np.float32))
    cl = laps[laps.clean]
    F["art_len"] = cl.length_m / cl.groupby("session_id").length_m.transform("median") - 1
    return F


def follows(F):
    """Does a feature follow the team or the driver? Driver-season medians (clean R laps), this season against the
    next, for drivers who stayed in the team and for drivers who moved."""
    r = laps.loc[F.index, ["driver", "year", "lineage", "ses"]].join(F); r = r[r.ses == "R"]
    lin = r.groupby(["driver", "year"]).lineage.agg(lambda x: x.mode()[0])
    rows = []
    for col in ART + ["art_thr0"]:
        m = r.groupby(["driver", "year"])[col].median().rename("v").to_frame().join(lin).reset_index()
        j = m.merge(m.assign(year=m.year + 1), on=["driver", "year"], suffixes=("", "_prev")).dropna(subset=["v", "v_prev"])
        st, mv = j[j.lineage == j.lineage_prev], j[j.lineage != j.lineage_prev]
        rows.append(dict(feature=col, stayers=len(st), rho_stayers=spearmanr(st.v, st.v_prev)[0], movers=len(mv),
                         rho_movers=spearmanr(mv.v, mv.v_prev)[0]))
    return pd.DataFrame(rows)


def cnn_tracks(F):
    """Spearman over pair-seasons: the CNN's R single (E03, mean of its seeds) against the pair's |A − B| in art_sh100."""
    files = sorted((results(args.subset) / "preds").glob("E03__M1__all__f*__s*.csv.gz"))
    if not files:
        return None
    P = pd.concat([pd.read_csv(f) for f in files]); want = set(sc.lap_uid)
    acc = []
    for _, g in P[P.lap_uid.isin(want)].groupby("seed"):
        e = ev.join_laps(g[["lap_uid", "s"]], laps); t = ev.pair_table(e[e.ses == "R"])
        acc.append(t[t.eligible].set_index("pair_season").single)
    acc = pd.concat(acc, axis=1).mean(1).rename("cnn")
    r = laps.loc[F.index, ["driver", "pair_season", "ses"]].join(F[["art_sh100"]]); r = r[(r.ses == "R") & r.pair_season.notna()]
    med = r.groupby(["pair_season", "driver"]).art_sh100.median().reset_index()
    a = med[med.driver == med.pair_season.str.split("_").str[2]].set_index("pair_season").art_sh100
    b = med[med.driver != med.pair_season.str.split("_").str[2]].set_index("pair_season").art_sh100
    k = pd.concat([acc, (a - b).abs().rename("d")], axis=1).dropna()
    rho, p = spearmanr(k.cnn, k.d)
    return dict(n=len(k), rho=rho, p=p)


def artefact_test():
    """E01's protocol on the artefact columns: prediction files and summary.csv rows for E32."""
    F = artefact_features()
    cz = laps[laps.clean].join(F)
    cols = ART + ["art_thr0"]
    cz[cols] = centre(cz, cols).to_numpy()
    for k, f in folds.items():
        if args.quick and k != "0":
            continue
        tr = cz[cz.ses.isin(["R", "S"]) & cz.fold_group.isin(f["train"])]
        s_k = sc[sc.fold == int(k)]; te = cz[cz.lap_uid.isin(s_k.lap_uid)]; split_of = s_k.set_index("lap_uid").split
        for variant, use in [("artefacts", ART), ("artefacts_thr0", cols)]:
            P = fit_pair_models(tr, te, use, seed=args.seed, models=["C1-LR"])
            ev.write_preds(P.assign(split=P.lap_uid.map(split_of)), "E32", "C1-LR", variant, k, args.seed, out=root)
        print(f"fold {k}: artefact rows written", flush=True)
    scq = sc[sc.fold == 0] if args.quick else sc
    ev.summarise_exp("E32", laps, scq, out=root, **(dict(n_boot=50, n_perm=50) if args.quick else {}))
    T = follows(F); T.to_csv(root / "tables" / "E32_artefacts.csv", index=False)
    return T, cnn_tracks(F), F[cols].notna().mean()


def artefact_lines():
    S = pd.read_csv(root / "summary.csv"); f = root / "tables" / "E32_artefacts.csv"
    if not ((S.exp_id == "E32").any() and f.exists()):
        return []
    T = pd.read_csv(f); name = {"art_sh100": "full throttle reads 100 (share)", "art_plateau": "mean of the full-throttle plateau",
                                "art_rpm_kmh": "RPM per km/h in 8th gear", "art_len": "lap length against the session's",
                                "art_shift": "shift against the session-mean speed trace", "art_thr0": "low throttle reads 0 (share)"}
    cell = lambda v, split="R": (lambda r: f"{r['value']:.3f} [{r['ci_lo']:.3f}, {r['ci_hi']:.3f}]")(ev.report_row(S, "E32", "C1-LR", v, split))
    ref = lambda e, m, v: (lambda r: "–" if r is None else f"{r['value']:.3f}")(ev.report_row(S, e, m, v, "R"))
    L = ["", "## (b) The artefact ceiling", "",
         "How far does a classifier get on how a car's sensors read, with no driving in it? Five features per lap from "
         "the 1024-point grid (the rows of the second table), C1-LR per pair-season under E01's protocol, on T1's scored "
         "laps, through `evaluate.summarise_exp`. This is T1's protocol, so these rows do compare with E01's.", "",
         "| features | R single [95% CI] | Q single [95% CI] |", "|---|---|---|",
         f"| sensor artefacts only (5) | {cell('artefacts')} | {cell('artefacts', 'Q')} |",
         f"| the 5 plus the zero-throttle share | {cell('artefacts_thr0')} | {cell('artefacts_thr0', 'Q')} |",
         f"| for reference: lap time only (C0) | {ref('E01', 'C0', 'style')} | |",
         f"| for reference: the 12 style features (C1-LR) | {ref('E01', 'C1-LR', 'style')} | |",
         f"| for reference: the CNN | {ref('E03', 'M1', 'all')} | |", "",
         "**Does each feature follow the team or the driver?** Spearman correlation of a driver's season median (clean R "
         "laps) with his next season's. A car artefact holds for drivers who stayed and breaks for drivers who moved.", "",
         "| feature | stayers: ρ (n) | movers: ρ (n) |", "|---|---|---|"]
    L += [f"| {name[r.feature]} | {r.rho_stayers:+.2f} ({r.stayers}) | {r.rho_movers:+.2f} ({r.movers}) |" for r in T.itertuples()]
    g = root / "tables" / "E32_cnn.csv"
    if g.exists():
        k = pd.read_csv(g).iloc[0]
        L += ["", f"**Does the CNN's accuracy track the artefact?** Over {k.n:.0f} pair-seasons, the Spearman correlation between the "
              f"CNN's R single (E03, mean of its seeds) and the two drivers' difference in the full-throttle share is {k.rho:+.3f} "
              f"(p = {k.p:.2f})."]
    return L


folds = splits.load_split("t1_folds.json")
sc = ev.scored_laps(laps, folds)
seats_file = root / "tables" / "E32_seats.csv"
if "seat" in args.part:
    seat_test().to_csv(seats_file, index=False)
if "artefact" in args.part:
    T, trk, have = artefact_test()
    print("share of clean laps with each feature:", have.round(3).to_dict())
    if trk:
        pd.DataFrame([trk]).to_csv(root / "tables" / "E32_cnn.csv", index=False)
R = pd.read_csv(seats_file) if seats_file.exists() else pd.DataFrame(columns=["testable"])
L = ["# E32: is it the driver, or the seat? (T32)", "", f"{'Pilot subset' if args.subset else 'Full data'}, seed {args.seed}.", ""]
L += (seat_lines(R) if len(R) else []) + artefact_lines()
(root / "tables" / "E32.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
if "seat" in args.part and len(R) and R.testable.any():
    print(f"F25: {plot_f25(R)}")
print(f"done in {time.time() - t0:.0f} s")
