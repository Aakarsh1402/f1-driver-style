# Decisions

Every change to docs/PLAN.md §3, and every judgement call the plan leaves open, gets an entry here:
the date, what was decided, why, and who agreed.

## 2026-10-08: plan v2 adopted
- **What:** `docs/PLAN.md` (v2) is the plan; §0.3 lists its changes from v1.
- **Why:** v2 was re-verified end to end on the pilot data. Its Appendix B code runs as printed.
- **Who:** Aakarsh, Neel.

## 2026-10-08: machine A (Aakarsh)
- **CPU:** Intel(R) Core(TM) Ultra 9 185H, 22 threads.
- **RAM:** 30 GB.
- **GPU:** no NVIDIA GPU (integrated: Intel Corporation Meteor Lake-P [Intel Arc Graphics] (rev 08);Intel Corporation Device 7e3d (rev 20)).
- **Software:** Ubuntu, Python 3.10.16 (miniconda base), torch 2.8.0 (the CUDA build, running on the CPU).
- **Power:** long runs need mains power with the performance profile. On battery with power-saver,
  training was ~3× slower (PLAN §2.2 row 10).
- Machine B (Neel) is added here when his environment is set up.

## 2026-10-08: pilot files are hard-linked, and data/ is anchored at the repo root
- **What:** `scripts/00_manifest.py` hard-links the 77 pilot sessions into `data/raw/` (it copies only
  if they sit on a different filesystem). `paths.DATA` defaults to `<repo>/data`, not a path relative
  to the current folder.
- **Why:** the hard link saves 619 MB. The fixed path means scripts behave the same whatever folder
  they are run from.
- **Who:** Aakarsh.

## 2026-10-08: both download halves run on machine A tonight
- **What:** `scripts/01_download.py --machine A B` fetches all 293 remaining sessions on Aakarsh's
  laptop, newest season first, at the usual 350 calls/hour. It runs as one process, so the budget is
  never shared between two downloaders. P1.3 then reduces to giving Neel one tarball of `data/raw`.
- **Why:** it is simpler than coordinating two laptops tonight. About 10 h unattended fits overnight.
- **Who:** Aakarsh.
