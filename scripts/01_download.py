"""P1.2: fetch every `todo` session of the given machine's seasons, paced under the call budget.

Run it in the background:  nohup python scripts/01_download.py --machine A > runs/download_A.log 2>&1 &
Machine A = 2022-25, machine B = 2018-21. `--machine A B` fetches both halves, newest season first.
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from f1style import download                                                   # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--machine", nargs="+", choices=["A", "B"], default=["A"])
ap.add_argument("--budget", type=int, default=350, help="API calls per hour (at most 350)")
ap.add_argument("--quick", action="store_true", help="fetch only 2 sessions (smoke test)")
args = ap.parse_args()
download.run(args.machine, args.budget, args.quick)
