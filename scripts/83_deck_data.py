"""T28: every number and shape the HTML deck draws, written to report/slides/data.js (window.DECK = {...}).

The deck (report/slides/deck.html) only draws. Accuracies come from summary.csv through evaluate.report_row, or
from the result tables the report also quotes, so a slide and the report can't disagree (AGENTS rule 11).
Traces and track shapes come from the lap table and the raw position feed, downsampled for the browser.

    python scripts/83_deck_data.py            -> report/slides/data.js
    python scripts/83_deck_data.py --quick    (same file; a smoke test, it is fast anyway)
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from f1style import evaluate as ev, laps as lp, lineups, plots, splits  # noqa: E402
from f1style.paths import proc, results                                  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--quick", action="store_true")
ap.add_argument("--subset", choices=["pilot"])
args = ap.parse_args()

S = pd.read_csv(results(args.subset) / "summary.csv")
TAB = results(args.subset) / "tables"
laps = lp.load_laps(proc(args.subset))
r3 = lambda v: None if v is None or not np.isfinite(v) else round(float(v), 4)
# team colours for the timing-tower stripes (approximate liveries; colour marks the team, nothing else)
TEAM = {"FER": "#e8002d", "MER": "#27f4d2", "RBR": "#3671c6", "MCL": "#ff8000", "AMR": "#229971",
        "ALP": "#ff87bc", "WIL": "#64c4ff", "RB2": "#6692ff", "HAA": "#b6babd", "SAU": "#52e252"}


def row(exp, model, variant, split="R", metric="single"):
    r = ev.report_row(S, exp, model, variant, split, metric)
    if r is None:
        raise SystemExit(f"deck: no summary.csv row for {exp} {model} {variant} {split} {metric}")
    return r


def md_rows(name, first_col=None):
    """The rows of a markdown table our own scripts wrote (results/tables/<name>.md): list of cell lists."""
    out = []
    for line in (TAB / f"{name}.md").read_text().splitlines():
        if line.startswith("| ") and not line.startswith("|---"):
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if first_col is None or cells[0] != first_col:
                out.append(cells)
    return out


def ci_cell(c):
    """'0.781 [0.772, 0.790]' -> (0.781, 0.772, 0.790)."""
    v = [float(x) for x in c.replace("[", " ").replace("]", " ").replace(",", " ").split()[:3]]
    return v + [None] * (3 - len(v))


def meta():
    info = json.loads((proc(args.subset) / "BUILD_INFO.json").read_text())
    folds = splits.load_split("t1_folds.json")
    return dict(sessions=info["sessions"], relaxed=info["relaxed"], clean=info["clean"],
                pair_seasons=info["pair_seasons"], team_sessions=info["team_sessions"],
                folds=[sorted(f["test"]) for _, f in sorted(folds.items())])


LADDER = [("Lap time only", "E01", "C0", "style", "base"), ("Logistic regression", "E01", "C1-LR", "style", "cl"),
          ("LDA", "E01", "C1-LDA", "style", "cl"), ("RBF-SVM", "E01", "C1-SVM", "style", "cl"),
          ("Random forest", "E01", "C1-RF", "style", "cl"), ("One global model", "E02", "C2", "style", "cl"),
          ("LR + corner features", "E08", "C1-LR", "style_zf", "cl"),
          ("Eigen-braking-zones", "E09", "C3", "pca8", "cl"), ("1D CNN", "E03", "M1", "all", "mo"),
          ("Bidirectional GRU", "E04", "M7-GRU", "all", "mo"), ("Bidirectional LSTM", "E04", "M7-LSTM", "all_stem1", "mo"),
          ("Patch Transformer", "E04", "M2", "all_uncapped", "mo"), ("InceptionTime-lite", "E04", "M1b", "all", "mo"),
          ("Triplet embedding", "E13", "M5", "all", "mo"), ("Pretrained CNN, fine-tuned", "E11", "M4-ft", "all", "mo")]


TIER_NAME = {"Lap time only": "C0: lap time only", "Logistic regression": "C1-LR", "LDA": "C1-LDA", "RBF-SVM": "C1-SVM (RBF)",
             "Random forest": "C1-RF", "One global model": "C2: global masked LR", "LR + corner features": "C1-LR + zone features",
             "Eigen-braking-zones": "C3: eigen-braking-zones", "1D CNN": "M1: 1D CNN", "Bidirectional GRU": "M7-GRU: bidirectional GRU",
             "Bidirectional LSTM": "M7-LSTM, no stem", "Patch Transformer": "M2: patch Transformer, every lap",
             "InceptionTime-lite": "M1b: InceptionTime-lite", "Triplet embedding": "M5: triplet embedding + prototypes",
             "Pretrained CNN, fine-tuned": "M4: pretrained CNN, fine-tuned"}


def ladder():
    tiers = {r[1]: int(r[0]) for r in md_rows("tiers") if r[0].isdigit()}          # T21's tiers (paired differences)
    out = []
    for label, exp, model, variant, fam in LADDER:
        r, p, f = row(exp, model, variant), row(exp, model, variant, metric="pairs"), row(exp, model, variant, metric="f1")
        out.append(dict(label=label, fam=fam, v=r3(r.value), lo=r3(r.ci_lo), hi=r3(r.ci_hi), pairs=r3(p.value),
                        f1=r3(f.value), seeds=int(r.n_seeds), laps=int(r.n_laps), ps=int(r.n_pair_seasons),
                        tier=tiers[TIER_NAME[label]]))
    return sorted(out, key=lambda d: -d["v"])


def trap(season=2024, min_laps=100):
    """E10 (M1, N-way): the row-normalised confusion of one season, drivers grouped by team."""
    sc = ev.scored_laps(laps, splits.load_split("t1_folds.json"))
    R = sc[sc.split == "R"].merge(laps[["lap_uid", "driver", "pair_season", "year", "lineage"]], on="lap_uid")
    n = pd.crosstab(R.pair_season, R.driver == R.pair_season.str.split("_").str[2])
    keep = set(R.lap_uid[R.pair_season.isin(n.index[(n[True] >= 20) & (n[False] >= 20)])])
    p = pd.concat([pd.read_csv(f) for f in sorted((results(args.subset) / "preds").glob("E10__M1__*__s0.csv.gz"))])
    p = p[p.lap_uid.isin(keep)]
    m_all = ev.nway_metrics(p, laps)[0]
    assert abs(m_all["top1"] - row("E10", "M1", "all", metric="top1").value) < 1e-9   # the same laps as summary.csv
    ps = p[p.lap_uid.isin(set(R.lap_uid[R.year == season]))]
    m, C = ev.nway_metrics(ps, laps)
    team = R[R.year == season].groupby("driver").lineage.agg(lambda x: x.value_counts().index[0])
    drivers = [d for d in sorted(C.index, key=lambda d: (team.get(d, "ZZZ"), d)) if C.loc[d].sum() >= min_laps]
    C = C.reindex(index=drivers, columns=drivers, fill_value=0)
    M = C.div(C.sum(1), axis=0)
    return dict(season=season, drivers=drivers, teams=[team[d] for d in drivers], colors=[TEAM[team[d]] for d in drivers],
                matrix=[[r3(v) for v in M.loc[d]] for d in drivers], top1=r3(m["top1"]),
                mate_share=r3(m["teammate_share"]), chance=r3(m["chance_share"]), n=int(m["n"]),
                all_top1=r3(m_all["top1"]), all_mate=r3(m_all["teammate_share"]), all_chance=r3(m_all["chance_share"]))


def duel(sid="2023_08_R", drivers=("LEC", "SAI"), lap=51, k=4):
    """One lap of each teammate at Montréal 2023: traces (every k-th grid point), track shape, and the CNN's
    scores for both laps from E03 (fold 0 tests on Montréal)."""
    X = lp.load_X(proc(args.subset))
    s = laps[(laps.session_id == sid) & laps.driver.isin(drivers) & (laps.lap == lap)]
    ra, rb = (s[s.driver == d].iloc[0] for d in sorted(drivers))
    assert ra.clean and rb.clean, "the example laps must be clean"
    P = pd.read_csv(results(args.subset) / "preds" / "E03__M1__all__f0__s0.csv.gz").set_index("lap_uid").s
    x, y = plots.track_xy(sid, ra)
    out = dict(session=sid, lap=lap, event="Canadian Grand Prix 2023", circuit=ra.circuit, length_m=r3(ra.length_m),
               x=[round(float(v), 1) for v in x[::k]], y=[round(float(v), 1) for v in y[::k]], drivers=[])
    for r in (ra, rb):
        g = np.asarray(X[r.name], dtype=np.float64)[::k]
        out["drivers"].append(dict(code=r.driver, team=r.lineage, color=TEAM[r.lineage], lap_time=r3(r.lap_time_s),
                                   s=r3(P[r.lap_uid]), speed=[round(v, 1) for v in g[:, 0]],
                                   throttle=[round(v, 1) for v in g[:, 1]], brake=[round(v, 2) for v in g[:, 2]],
                                   gear=[int(round(v)) for v in g[:, 3]], rpm=[int(round(v)) for v in g[:, 4]]))
    return out


def pace():
    """F22's dots: per eligible pair-season, |pace gap| against C0 (lap time) and M1 single-lap accuracy."""
    def tab(exp, model, variant):
        files = sorted((results(args.subset) / "preds").glob(f"{exp}__{model}__{variant}__f*__s0.csv.gz"))
        e = ev.join_laps(pd.concat([pd.read_csv(f) for f in files])[["lap_uid", "s"]], laps)
        return ev.pair_table(e[e.ses == "R"]).set_index("pair_season")
    c0, m1 = tab("E01", "C0", "style"), tab("E03", "M1", "all")
    keep = c0.index[c0.eligible]
    assert abs(c0.single[keep].mean() - ev.summary_row(S, "E01", "C0", "style", "R").value) < 1e-9
    gap = lineups.pace_gaps(laps).gap.reindex(keep).abs()
    return [dict(ps=p, gap=r3(gap[p]), c0=r3(c0.single[p]), m1=r3(m1.single[p])) for p in keep if np.isfinite(gap[p])]


def laps_needed():
    """E33: accuracy when a decision pools n consecutive laps of one driver in one race (seed 0)."""
    b = pd.read_csv(TAB / "E33_blocks.csv"); b = b[(b.seed == 0) & (b.order == "consecutive")]
    return {m: [dict(n=int(r.n), v=r3(r.single), lo=r3(r.single_lo), hi=r3(r.single_hi)) for r in g.sort_values("n").itertuples()]
            for m, g in b.groupby("model")}


CONTROLS = [("Reference", [("All lap information", ("E01", "C1-LR", "style", "R"), ("E03", "M1", "all", "R"))]),
            ("Take information away", [("Pedals only", ("E07", "C1-LR", "pedal", "R"), ("E07", "M1", "stb", "R")),
                                       ("Gears and RPM only", ("E07", "C1-LR", "gear_rpm", "R"), ("E07", "M1", "gear_rpm", "R")),
                                       ("No session centring", ("E07", "C1-LR", "style_uncentred", "R"), ("E07", "M1", "all_uncentred", "R"))]),
            ("Change the test", [("Clean-air laps only", ("E05", "C1-LR", "style", "R_clean_air"), ("E05", "M1", None, "R_clean_air")),
                                 ("Trained on races, tested on qualifying", ("E06", "C1-LR", "style", "Q"), ("E06", "M1", None, "Q"))]),
            ("Add information", [("+ pace (lap time, speeds)", ("E07", "C1-LR", "style_pace", "R"), ("E07", "M1", "all_pace", "R"))]),
            ("Baseline", [("Lap time corrected for fuel and tyres", ("E01", "C0", "pace_adj", "R"), None)])]


def controls():
    out = []
    for group, rows in CONTROLS:
        for lab, kc, km in rows:
            rc = ev.report_row(S, *kc); rm = ev.report_row(S, *km) if km else None
            out.append(dict(group=group, label=lab, c=r3(rc.value), c_lo=r3(rc.ci_lo), c_hi=r3(rc.ci_hi), base=kc[1] == "C0",
                            m=r3(rm.value) if rm is not None else None, m_lo=r3(rm.ci_lo) if rm is not None else None,
                            m_hi=r3(rm.ci_hi) if rm is not None else None))
    return out


def seat():
    """E32 (a): per seat pair, the real arm (driver 1 against driver 2 in the seat) and the placebo arm."""
    t = pd.read_csv(TAB / "E32_seats.csv"); t = t[t.testable & t.real.notna()]
    return [dict(label=f"{r.d1} → {r.d2}", team=r.lineage, year=int(r.year), color=TEAM.get(r.lineage, "#888"),
                 real=r3(r.real), placebo=r3(r.placebo)) for r in t.itertuples()]


def attention(ps="2023_FER_LEC_SAI", sid="2023_08_R", k=4):
    """E20 and E21 at Montréal 2023: the CNN's attribution share per braking zone, and the readable differences."""
    m = pd.read_csv(TAB / "E20_zone_mass.csv.gz"); m = m[(m.pair_season == ps) & (m.session_id == sid)]
    z = pd.read_csv(proc(args.subset) / "zones.csv"); z = z[z.session_id == sid].set_index("zone_idx")
    d = pd.read_csv(TAB / "E21_differences.csv"); d = d[(d.pair_season == ps) & (d.session_id == sid) & (d.t.abs() > 3)]
    zones = [dict(idx=int(r.zone_idx), share=r3(r.share), at=int(round(z.zone_rel[r.zone_idx] * 1024 / k - 0.5)) % (1024 // k),
                  corner=None if pd.isna(z.corner_number[r.zone_idx]) else int(z.corner_number[r.zone_idx]))
             for r in m.itertuples() if r.zone_idx >= 0]
    words = {"brake_onset_m": ("starts braking", "m", "earlier", "later"), "v_apex": ("is", "km/h", "faster at the apex", "slower at the apex")}
    facts = []
    for r in d.reindex(d.t.abs().sort_values(ascending=False).index).itertuples():
        if r.feature in words:
            verb, unit, pos, neg = words[r.feature]
            facts.append(dict(corner=None if pd.isna(r.corner) else int(r.corner), zone=int(r.zone_idx),
                              text=f"{r.A} {verb} {abs(r.diff):.1f} ± {r.se:.1f} {unit} {pos if r.diff > 0 else neg} than {r.B}", t=r3(r.t)))
    outside = m[m.zone_idx < 0].share
    return dict(zones=zones, facts=facts[:4], outside=r3(outside.iloc[0]) if len(outside) else None)


def carriers():
    """T35, T38 and E32 (b): which channels carry the signal for the CNN, against the car's sensor quirks alone."""
    rows = [("Speed only", "speed"), ("Gear only", "gear"), ("Speed + gear", "speed_gear"), ("Speed, throttle, brake", "stb"),
            ("Gear + RPM", "gear_rpm"), ("Everything", "all"), ("Everything, throttle clipped at 100", "all_thrclip")]
    out = [dict(label=lab, v=r3(row("E07", "M1", v).value), lo=r3(row("E07", "M1", v).ci_lo), hi=r3(row("E07", "M1", v).ci_hi),
                kind="cnn") for lab, v in rows]
    art = next(r for r in md_rows("E32") if r[0].startswith("sensor artefacts only"))
    v, lo, hi = ci_cell(art[1])
    out.append(dict(label="The car's sensor quirks only (log. regression)", v=v, lo=lo, hi=hi, kind="artefact"))
    return out


def e18():
    """E18: a pair's classifier reused when one driver changes team or teammate."""
    return [dict(group=r[0], n=int(r[1]), v=float(r[2])) for r in md_rows("E18") if r[0] in ("moved team", "new teammate, same team", "same teammate (control)")]


def extras():
    """Small facts quoted on slides: 2026 clipping (E34), retention across 2021-22 (E27), and the negatives."""
    c = pd.read_csv(TAB / "E34_clip.csv").groupby("ses")[["2025", "2026"]].median()
    clip_acc = next(r for r in md_rows("E34") if r[0].startswith("clipping alone"))[2]
    ret = next(r for r in md_rows("E27") if r[0] == "1")
    e28 = next(r for r in md_rows("E28") if r[0].startswith("2. Mahalanobis"))
    auc = re.search(r"AUC (\d\.\d+) \[(\d\.\d+), (\d\.\d+)\]", (TAB / "E29.md").read_text())
    dtw = next(r for r in md_rows("hypotheses") if r[0] == "H4 DTW")[3]
    neg = [("Teammates converge over the years (E28)", f"{e28[3]} pairs move closer; sign test p = {e28[4]}"),
           ("A per-lap risk index (E29)", f"deleted laps should score higher; in qualifying AUC {auc.group(1)} [{auc.group(2)}, {auc.group(3)}], below 0.5"),
           ("Eigen-braking-zones (E09)", f"{row('E09', 'C3', 'pca8').value:.3f} single lap, below every other classical model"),
           ("Self-supervised pretraining (E11)", f"fine-tuned {row('E11', 'M4-ft', 'all').value:.3f} against the CNN's {row('E03', 'M1', 'all').value:.3f}; frozen probe {row('E11', 'M4-probe', 'all').value:.3f}"),
           ("Letting corners shift in time (DTW, E15)", dtw),
           ("The Transformer capped at 25 laps per session", f"{row('E04', 'M2', 'all').value:.3f}, against {row('E04', 'M2', 'all_uncapped').value:.3f} uncapped")]
    return dict(clip_q=r3(c.loc["Q", "2025"]), clip_q26=r3(c.loc["Q", "2026"]), clip_r=r3(c.loc["R", "2025"]), clip_r26=r3(c.loc["R", "2026"]),
                clip_acc=clip_acc, ret22=ret[4], negatives=[dict(what=a, line=b) for a, b in neg])


def portability():
    P = pd.read_csv(TAB / "portability.csv")
    keep = [("E19", "C1-LR", "12 lap features"), ("E16", "M1", "full"), ("E17", "M1", "full"), ("E25", "M1", "full")]
    out = []
    for src, model, inp in keep:
        r = P[(P.source == src) & (P.model == model) & (P.input == inp)].iloc[0]
        tc = P[(P.source == src) & (P.model == model) & (P.input == "team-centred") & P.share.notna()]
        out.append(dict(rung=r.rung, model=model, pairs=int(r.pairs), score=r3(r.score), bound=r3(r.bound),
                        share=r3(r.share), lo=r3(r.lo), hi=r3(r.hi), tc=r3(tc.share.iloc[0]) if len(tc) else None))
    return out


def follow():
    A = pd.read_csv(TAB / "E17.csv"); A = A[(A.model == "M1") & (A.variant == "full") & (A.split == "R") & A.eligible]
    B = pd.read_csv(TAB / "E25.csv")
    B = B[(B.model == "M1") & (B.variant == "full") & (B.split == "R") & B.eligible & (B.group == "continuing") & B.t1_2025.notna()]
    return dict(first=[dict(pair=r.pairing, season=int(r.season), dist=int(r.graph_distance), acc=r3(r.single),
                            t1=r3(r.t1_e03) if np.isfinite(r.t1_e03) else None) for r in A.itertuples()],
                reset=[dict(pair=r.pair, t1=r3(r.t1_2025), acc=r3(r.single)) for r in B.itertuples()])


def rain():
    arms = [("Logistic regression", "C1-LR", "dry"), ("CNN trained on dry laps", "M1", "dry"),
            ("CNN on all laps", "M1", "pooled"), ("CNN, dry then fine-tuned on wet", "M1", "wet_ft"),
            ("CNN on wet laps only", "M1", "wet")]
    out = []
    for lab, model, arm in arms:
        dry, wet = ev.report_row(S, "E30", model, arm, "R_dry"), ev.report_row(S, "E30", model, arm, "R_wet")
        out.append(dict(label=lab, dry=r3(dry.value) if dry is not None else None, wet=r3(wet.value), wet_lo=r3(wet.ci_lo),
                        wet_hi=r3(wet.ci_hi), seeds=int(wet.n_seeds), sd=r3(wet.sd)))
    return out


def seasons():
    c = pd.read_csv(TAB / "E34_cnn.csv")
    g = c.groupby(["year", "pair_season"])[["C1-LR", "M1"]].mean().reset_index()
    out = []
    for y, h in g.groupby("year"):
        out.append(dict(year=int(y), n=len(h), m1=r3(h.M1.mean()), m1_se=r3(h.M1.std(ddof=1) / np.sqrt(len(h))),
                        lr=r3(h["C1-LR"].mean()), seeds=int(c[c.year == y].seed.nunique())))
    return out


def curves():
    rows = md_rows("E12_curves", first_col="model")
    ks = [c for c in md_rows("E12_curves")[0][1:]]
    return dict(ks=ks, lines=[dict(model=r[0], pts=[ci_cell(c) for c in r[1:]]) for r in rows])


def cost():
    out = []
    for r in md_rows("E24", first_col="model"):
        nums = [float(v) for v in re.findall(r"\d+(?:\.\d+)?", r[4])]   # "67 + 346 pretraining" counts both
        out.append(dict(model=r[0], params=r[1], minutes=sum(nums) if nums else None,
                        ms=r[6], acc=float(r[7].split()[0])))
    return out


def scorecard():
    out = []
    for r in md_rows("hypotheses"):
        if r[0] in ("", "id") or not r[0].startswith("H"):
            continue
        v = next((c for c in r[3:] if "**" in c), r[4]).replace("*", "").lower()   # a |t| in a cell can shift the columns                # the category only: some notes in the cell predate T35/T36
        cat = ("as expected" if "as expected" in v else "not met" if "not met" in v else "partly" if v.startswith("partly")
               else "met" if v.startswith("met") else "other")
        out.append(dict(id=r[0], claim=r[1], verdict=cat))
    return out


DECK = dict(meta=meta(), ladder=ladder(), trap=trap(), duel=duel(), pace=pace(), laps=laps_needed(), controls=controls(),
            seat=seat(), attention=attention(), portability=portability(), follow=follow(), rain=rain(), seasons=seasons(),
            curves=curves(), cost=cost(), scorecard=scorecard(), carriers=carriers(), e18=e18(), extras=extras())
dst = ROOT / "report" / "slides" / "data.js"; dst.parent.mkdir(parents=True, exist_ok=True)
dst.write_text("// written by scripts/83_deck_data.py; do not edit\nwindow.DECK = " + json.dumps(DECK, separators=(",", ":")) + ";\n")
print(f"wrote {dst} ({dst.stat().st_size / 1024:.0f} kB): " + ", ".join(f"{k}" for k in DECK))
