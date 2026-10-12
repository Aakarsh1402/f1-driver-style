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

## 2026-10-09: the downloader waits out network drops
- **What:** before each session `download.run` waits until livetiming.formula1.com is reachable.
  If a session fails while the network is down, it is retried without counting as an attempt. The
  overnight run is also wrapped in `gnome-session-inhibit --inhibit suspend`.
- **Why:** at 00:19 GNOME suspended the laptop after 15 idle minutes on battery. `systemd-inhibit`
  does not stop this, because logind ignores a block held by the same user who asks for the suspend.
  On waking, the wifi switched networks and 7 sessions failed in 5 s, each losing one of its 3
  attempts.
- **Then:** on the iPhone hotspot every session hung for the full 15-minute timeout. The hotspot
  hands out an IPv6 address that routes nowhere, and Python waits on the IPv6 connect forever. curl
  falls back to IPv4, so it looked fine. The child now sets `urllib3.util.connection.HAS_IPV6 = False`,
  and `online()` checks over IPv4. I reset `attempts` to 0 for the 5 sessions that failed this
  way, since nothing was wrong with their data. Paused at 02:40 with 172/370 ok; I resume in the
  morning with `bash runs/start_download.sh`.
- **Who:** Aakarsh.
- **Result:** finished on 12 Oct after two more pauses: 369/370 sessions ok, 2.4 GB. Only 2018 R14 R
  (Monza) fails, twice, with DataNotLoadedError, as the feasibility check predicted; it is excluded.
  The progress window's time estimate now counts only the current run, because a pause read as a
  slow hour and showed 98 h.
