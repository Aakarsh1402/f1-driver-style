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
