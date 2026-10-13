"""Where data, runs and results live. Data can sit outside the repo by setting $F1STYLE_DATA."""
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("F1STYLE_DATA", ROOT / "data"))
RAW = DATA / "raw"
PROC = DATA / "processed"
RUNS = ROOT / "runs"
RESULTS = ROOT / "results"
SPLITS = ROOT / "splits"
# the 77 sessions fetched during the feasibility study (Aakarsh's laptop; Neel gets them as a tarball)
PILOT = Path(os.environ.get("F1STYLE_PILOT", Path.home() / "ff1_pilot_research" / "pilot"))


def proc(subset=None):
    """Built tables for a subset: data/processed/ for the full data, data/processed/pilot/ for the pilot.
    The pilot is built separately, not filtered from the full table, because membership and pair-seasons
    depend on which sessions are present (§3.5) and Appendix G was measured on the pilot alone."""
    return PROC / subset if subset else PROC


def results(subset=None):
    """Results for a subset: results/ for the full data, results/pilot/ for the pilot regression check."""
    return RESULTS / subset if subset else RESULTS
