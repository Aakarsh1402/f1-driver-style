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

## 2026-10-13: the lap table is built per subset, and what the full build shows
- **What:** `scripts/02_build_dataset.py --subset pilot` writes to `data/processed/pilot/`, the full
  build to `data/processed/`, `--quick` to `data/processed/quick/`. Downstream scripts take the same
  `--subset` flag and read the matching folder (`paths.proc`).
- **Why:** the pilot can't be cut out of the full table afterwards. Membership (≥ 3 team-sessions)
  and therefore `pair_season` depend on which sessions are in the build, and Appendix G was measured
  on the 77 pilot sessions alone.
- **Pilot:** every Appendix G1 count matches exactly (54,064 relaxed, 47,230 clean, 768
  team-sessions, 35 pair-seasons). The lap table and `X_lap` are identical to the 7 Oct reference
  build, value for value. `load_laps` reads with `float_precision="round_trip"`; the default parser
  was off in the last digit.
- **Full data (367 of 369 sessions, 138 s on battery):** 181,865 relaxed and 151,100 clean laps,
  within 15% of the expected 195k. Two sessions give no laps:
  - 2018 R02 (Bahrain) R: the raw file has lap timing but no car data for any driver;
  - 2021 R12 (Spa) R: the rain race behind the safety car, so no lap passes the status check.
- **Clean R laps per race** against the plan's 843 (measured on 2023-25): 2023-25 at 1.00-1.02,
  2019 0.90, 2022 0.88, but 2018 0.80, 2020 0.81 and 2021 0.82, just outside the ±15% band. The
  funnel shows the gap comes from the `slow` filter (wet or mixed races, where the dry fastest lap
  makes whole stints "slow") and from more safety-car laps, not from the telemetry checks. The
  exceptions at the telemetry step are 2018 Bahrain (above) and 2021 R20 R, which loses 57% of its
  laps there; P1.4 looks at it.
- **Who:** Aakarsh.

## 2026-10-13: lineups on the full data (P2.4)
- **Pilot:** 35 pair-seasons, 35 edges and the 6 movers of Appendix G4, all in 2025; no
  predictable pairing, as expected.
- **Full data:** 95 pair-seasons, 30 movers (plan: ~26), 58 first-time pairings, 12 linked, **11
  predictable** (plan: ~16), 10 of them with a mover (plan: ~12). The plan's numbers were
  season-level estimates from v1. The per-session definitions in §3.5 give these instead:
  - Movers include drivers whose "previous season" was a substitute stint, because any
    team-sessions count towards the primary lineage: de Vries (2022 Williams, 2 team-sessions,
    then 2023 AlphaTauri) and Hülkenberg (2022 Aston Martin, 4, then 2023 Haas). Returning drivers
    who skipped a year count too (Alonso 2018 McLaren → 2021 Alpine; Kubica 2019 Williams → 2021
    Alfa Romeo).
  - Of the 46 unlinked first-time pairings, 10 are in 2018 (no earlier data) and 20 involve a
    rookie. The other 16 are unlinked because the early graph is sparse: each 2018 team is its own
    component, so e.g. 2019 Gasly/Verstappen and 2021 Leclerc/Sainz have no path yet.
  - One linked pairing has a driver with under 200 earlier clean laps.
- Hand checks pass: 2019 Gasly/Albon swap after R12; 2023 AlphaTauri de Vries R01-R10, Ricciardo
  R11-R22 (7 rounds, the wrist injury), Lawson R13-R17; 2025 Lawson/Tsunoda swap after R02.
- **Who:** Aakarsh.

## 2026-10-13: C2's λ = 1e-5
- **What:** E02's L2 strength, chosen once on fold 0's validation circuits by masked accuracy and
  then fixed for every fold: λ = 0 → 0.8220, **1e-5 → 0.8221**, 1e-4 → 0.8151, 1e-3 → 0.8044
  (pilot subset, the same as Appendix G3). `scripts/10_classical.py` repeats this choice on every
  run because it takes seconds; on the full data it is recorded again when E02 runs there.
- **Why:** §3.8; no test-fold number is used to choose it.
- **Who:** Aakarsh.

## 2026-10-13: frozen T2b and T3 split files (P2.5)
- **T2b:** 450 (pair, circuit, y → y+1) tests over 29 circuits, written from the full data with
  the §3.6 rule (both drivers have clean R laps at c in y and y+1; median clean R lap length within
  1%; 2020 Sakhir Outer out). By season pair: 2018→19 32, 2019→20 49, 2020→21 20, 2021→22 80,
  2022→23 66, 2023→24 162, 2024→25 41. A circuit raced twice in one season (2020-21 Spielberg)
  is one row; E15 draws its laps from both races.
- **Skipped as layout changes** (measured median clean R lap length, y → y+1):
  - Yas Island 2020→21: −5.20% (the 2021 redesign);
  - Singapore 2022→23: −2.48% (turns 16-19 removed);
  - Barcelona 2020→21: +1.16% (the turn 10 reprofile).
- **Not caught:** Barcelona 2022→23, the removal of the final chicane, measures +0.14%; the real
  change is about −0.4% and sits inside the noise of the integrated distance (Barcelona 2021→22
  measures −0.88% with no layout change). §1's table names "Barcelona 2023" as an example of a
  skip, but the 1% rule as fixed in §3.6 keeps it, and I did not change the rule. E15 can drop
  that row in a sensitivity check if it looks odd.
- **T3:** the 11 predictable first-time pairings of P2.4: 2021 NOR/RIC, PER/VER; 2022 ALB/LAT;
  2023 ALO/STR, GAS/OCO, RIC/TSU; 2025 ALB/SAI, HAM/LEC, LAW/VER, TSU/VER, COL/GAS. The pilot
  subset has none (it starts in 2023 with no earlier graph), so `--subset pilot` only prints.
- **Who:** Aakarsh.

## 2026-10-13: E01 and E02 on the full data; C2's λ = 0 there
- **λ:** on the full data, fold 0's validation picks λ = 0 (0.8341; 1e-5 → 0.8312, 1e-4 → 0.8236,
  1e-3 → 0.8063), not the pilot's 1e-5. The rule (§3.8) is the same, so the full-data E02 uses
  λ = 0. With ~97k training laps per fold, the L2 term has little left to do.
- **Results** (137,684 scored laps; R: 126,343 laps in 86 pair-seasons; 626 s on battery):
  C0 0.520, C1-LR 0.872 [0.862, 0.880] / 0.944 pairs, C1-LDA 0.874, C1-SVM 0.862, C1-RF 0.855,
  C2 0.836 [0.827, 0.843] / 0.922. Every §3.9 classical target holds: both branches ≥ 0.80,
  pace-only ≤ 0.60, p ≤ 0.001, clean air within 0.3 points of all laps, Q ≥ 0.75 (C1-LR 0.787,
  C2 0.775). All the C1 numbers are 1-3 points above the pilot's, which fits the larger
  training sets.
- **Who:** Aakarsh.

## 2026-10-13: classical controls E05-E07 (P4.3)
- **E05/E06 are views, not runs.** `summarise_exp` already scores every model on R, Q and R clean
  air, so E05 and E06 are E01/E02's clean-air and Q rows filed again under their own IDs
  (`evaluate.copy_split`). M1's E05/E06 rows (P5.3) are added the same way from E03.
- **E07's C2 λ** is chosen per feature family on fold 0's validation, as for E02. It is 0 for every
  family on the full data (and on the pilot, except `style`, 1e-5).
- **The uncentred variant** fills a missing feature with the session mean, as `centre` does.
- **Full-data results** (C1-LR / C2 single-lap on R, then Q):
  - `style` 0.872 / 0.836 (Q 0.787 / 0.775), equal to E01/E02 to every digit, as it should be;
  - `pedal` (9) 0.787 / 0.768, and it holds on Q (0.746 / 0.744);
  - `gear_rpm` (3) 0.789 / 0.716, but it drops most on Q (0.673 / 0.627): shift points depend
    on the engine mode, and quali and race modes differ;
  - `style_pace` (15) 0.876 / 0.843: pace adds under a point once style is in;
  - `style_uncentred` 0.816 / 0.784, and Q 0.687 / 0.689: session centring is worth about 5
    points on R and 10 on Q.
- **Who:** Aakarsh.

## 2026-10-13: mid-eval scope; E11 and E16 move after the freeze
- **What:** E11 (SSL pretraining) now starts after the Mon 26 Oct freeze, and E12 (learning
  curves, which needs E11) and E16 (unseen circuit + future season) move to W4. Gate 3 is
  E04, E08 and E09. The mid-eval slides drop the "transfer so far" slide; E11 and E16 go under
  "plan to the final".
- **Why:** the mid-eval answers Q1 and Q2 in full: classical vs modern on unseen circuits, plus the
  traffic, quali, feature and car controls. Transfer and data efficiency (E11, E12, E16, then Q3
  and the 2026 reset) form the second half of the project and are presented at the final. This
  also keeps W2 to the cards the mid-eval needs.
- **Who:** Aakarsh.

## 2026-10-14: four added questions (Q6–Q9) as phase P11
- **What:** the four "questions we could still add" in `research_questions.pdf` become cards
  P11.1–P11.5 (E27–E30):
  - style drift within a season and across years, including "same driver or same car?" (E27);
  - teammate convergence over long pairings (E28);
  - consistency against pace, with a per-lap risk index: commitment `C` from the zone features,
    plus atypical throttle lifts `K` (E29);
  - wet weather, with case studies of the best wet drives (E30).
- **When:**
  - E28 is in W2. It needs only E01 (and E03's predictions), and its first look goes on a
    mid-eval backup slide.
  - E29 and the E30 wet-lap work come in W3, after the freeze.
  - E27 comes in W4, next to E19, whose code it extends to gaps of 2 and 3 years.
  - The case studies come in W5, after the 2026 fetch.
  - All of them come before Gate 4.
- **Why the rest wait for the mid-eval:** they build on the zone features (P2.3), the T1 models
  and E19, and the mid-eval is about Q1 and Q2.
- **Measured to size them:**
  - 25 teammate pairs share ≥ 2 seasons and 9 share ≥ 3;
  - 35 sessions have ≥ 40 laps on intermediates or wets.
- **`wet_clean`.** Of 9,705 wet relaxed laps, §3.3 keeps 2,593 as clean. In a drying race the
  107% rule compares wet laps with a slick lap and drops them all (2019 German GP: 411 → 0;
  Canada 2024: 657 → 0; Silverstone 2025: 300 → 0). So E30 gets `wet_clean`, with `best` taken
  per tyre class. §3.3 itself is unchanged.
- **Found on the way:** `Deleted` is False on every lap. FastF1 fills it from the race-control
  messages, which P1.2 didn't load. So §3.3's `deleted` check never fires, and laps deleted for
  track limits are among the clean laps.
  - I left §3.3 as it is, since every result so far uses it.
  - P11.2 fetches the messages for the 2022–25 Q sessions only to validate the risk index:
    deleted laps should score higher.
- **2026:** §3.1 now also lets P11.5's descriptive case studies use the 2026 files. Those are the
  rain-hit race at Sepang on 4 Oct, and Antonelli's win from 19th at Monza on 6 Sep, which was dry
  and is kept as a contrast. T1–T4 stay 2018–25.
- **Who:** Aakarsh. Neel owns P11.4 and P11.5.

## 2026-10-14: the calendar is organised by week, with an "Understand" list per week
- **What:** §5's single table became a short overview plus one block per week (W0–W8). Each block
  has:
  - the to-dos per person (the §6 cards, which stay grouped by phase so the agents can find them);
  - the gate;
  - an **Understand** list: the theory behind that week's cards, with the SMAI lecture where there
    is one, the functions to read, and questions to answer out loud to each other.
- **STATUS.md** gets an "Understood" table, ticked per week by each of us.
- **Neel's W0 cards** (P0.2, P5.1, P5.2) are listed under W1 as carried over, since they hadn't
  started.
- **Why:** the agents write the code, so the risk is that we can't explain it. The AI policy treats
  code you can't explain as plagiarism (§9.5). Learning each week's material in the week it is
  built spreads the viva preparation over the project instead of leaving it for the end.
- **Who:** Aakarsh.

## 2026-10-20: data QA (P1.4): excluded sessions and the seasons outside ±15%
- **Excluded sessions:**
  - **2018 R14 Monza race:** `DataNotLoadedError` on both attempts; FastF1's archive has no timing
    for it.
  - **2018 R02 Bahrain race:** lap timing loaded, but the car-data file is empty (0 drivers), so
    every lap fails the telemetry check. It is a second failed session in practice.
  - **2021 R12 Spa race:** loaded, but it has no green-flag racing lap, so it adds 0 laps.
  - 2018 R01 Melbourne has no position data but full car data. It is kept, since nothing in the
    lap table needs position.
- **Funnel against the target** (clean laps per session ÷ 843 for R, ÷ 73 for Q):
  - R 2019 and 2022–25 are inside the band (0.88–1.02).
  - Q 2019–25 are inside the band (0.85–1.11).
- **Seasons outside the band, and why:**
  - **R 2018 (0.80):** Bahrain counts as zero; without it the mean is 712 (0.84). Also, 6% of
    2018's race laps have a blank TrackStatus, which §3.3 treats as not green (about half the laps
    in China and Germany 2018).
  - **R 2020 (0.81):** more safety-car laps (13% non-green), and more laps cut as slow (clean ÷
    relaxed 0.79 against 0.90 in 2023–25). Barcelona 2020 was dry but loses 798 of 1,150 laps to
    the 107% cut: a late fastest lap on fresh softs (78.2 s) put the limit at 83.7 s, below the
    median lap of 84.6 s.
  - **R 2021 (0.82):** Spa counts as zero. Qatar lost 52% of its laps to an outage of the whole
    car-data feed (every driver has the same 35 gaps over 2 s), which the 2-second rule (B3)
    correctly rejects. 2021 also has the most wet laps (7%).
  - **Q 2018 (0.60):** 22% of non-pit Q laps have a blank TrackStatus, against none from 2019
    on; only 8.5% are really under yellow or red.
- **Decision:** I keep §3.3 unchanged. A blank status may hide a yellow flag, and every result so
  far uses the rule. These seasons just contribute fewer laps.
- **Also checked:**
  - car data comes every ~240 ms in every season;
  - position data comes every 220–300 ms;
  - the throttle 104 code is >99% at speed 0 (garage and pit lane);
  - gears outside 0..8 essentially never occur;
  - no team-session has three drivers.
- **Who:** Aakarsh.

## 2026-10-20: braking zones (P2.3) on the full data, and a proposal for the apex search
- **What:** `zones.py` ports B4 and B4b as printed. `02_build_dataset.py --zones` runs them on a
  built lap table and writes `zones.csv`, `X_zone.npy`, `zone_index.csv.gz`, `zone_features.csv.gz`
  and the 10 `zf_*` columns of `laps.csv.gz`. Rebuilding the lap table drops `zf_*`, so `--zones`
  must run again after it.
- **Pilot = G4 exactly:**
  - 6–12 zones per race, mean 7.93 over 54 races;
  - on G4's 5 races: 31,162 windows; 4.9% cross the line; median onset 125 m; within-driver sd
    15.5 m (IQR 10.6–27.3);
  - the same NaN shares.
- **Full data** (367 sessions, 270 s):
  - 1,218,274 windows from all 151,100 clean laps;
  - mean 8.18 zones per race over 170 races; within-driver sd median 14.3 m (card: 12–20).
- **The card's checks that the full data misses, and why:**
  - **Races outside 6–12 zones.** 97% are inside. The 5 outside are circuit layouts, not errors:
    - Singapore 2018, 2019 and 2022 (14–15): the old 23-corner layout; 12 since the 2023 change;
    - Sakhir Outer 2020 (4): the short outer loop;
    - Austria 2020 R1 (5).
    - Yas Island drops from 11 to 6–7 zones after its 2021 redesign, so the detector follows the
      track.
  - **Windows crossing the line:** 2.5% over all sessions, against 4.9% on G4's 5 races. It depends
    on how many zones lie within 300 m of the line, which is high at Monaco and Spa.
- **Figure:** `results/figures/zones_map.png` (2023 Monaco, Silverstone, Monza). The zones sit at
  the ends of the braking runs, and their corner numbers rise in lap order.
- **Problem found (proposal, not applied):**
  - **The cause.** B4b takes the apex as the speed minimum of the whole 500 m window. When two
    zones are less than ~200 m apart, both windows find the slower corner. At Monaco, zones 2–4
    (Casino, Mirabeau, the hairpin) all report v_apex 44 km/h, the hairpin.
  - **The size.** In 26% of the windows the apex found is more than 50 m from the zone (almost all
    of those more than 100 m), so their 10 features describe a neighbouring corner.
  - **What is affected:** the `zf_*` means (E08), E21's single-zone accuracy, and E29's `C`.
    E09 uses the raw windows and is not affected.
  - **The proposal:** search for the apex only within ±50 m of the zone (window points 50–70), a
    one-line change to `zone_features`. Then rerun `--zones` (5 min) and E08.
  - **Decision:** I kept B4b as printed, because AGENTS.md says not to redesign Appendix B, and
    so that G4 still checks. To be decided by both of us, before E21 and E29 use the features.
- **Who:** Aakarsh.

## 2026-10-20: E08 and E09 (P4.4) on the full data
- **E08** (`STYLE` + the 10 `zf_*`, session-centred like `STYLE`):
  - **C1-LR:** 0.879 [0.871, 0.887] single / 0.952 pairs on R, against 0.872 / 0.944 for `STYLE`
    alone (E01). Q 0.795 (E06: 0.787).
  - **C2:** 0.853 / 0.937 on R (E02: 0.836 / 0.922), with λ = 0 again on fold 0's validation
    circuits. Q 0.789 (0.775).
  - So the corner features add about one point to the per-pair models and two to C2.
  - These use B4b's apex search, which mixes up close zones in about a quarter of the windows
    (previous entry). They may change if we adopt the ±50 m fix.
- **E09 (C3, eigen-braking-zones):** 0.660 [0.651, 0.671] single / 0.738 pairs on R, Q 0.620.
  - The 8 PCs explain 54% of the variance; PCs 1–4 explain 39%.
  - **PC1 (15%) is "brakes later":** at +2 sd the throttle stays on ~40 m longer, braking starts
    later, and entry speed is higher.
  - **PC2** is the approach speed. **PC3** (8%) is "brakes deeper into the corner": at +2 sd the
    brake comes off later and the throttle comes back later. PC4 has no obvious name.
- **Why eigen-zones alone are weak, from the per-driver table (`results/tables/E09_pcs.md`):** the
  teammates sit together on PC1.
  - LEC +4.0 and SAI +4.0; HAM +1.5 and RUS +1.7; NOR +0.5 and PIA −0.1.
  - So the biggest corner-shape direction mostly separates cars (all Ferrari laps brake later than
    the field), not teammates.
  - The teammates split on smaller PCs: HAM +0.5 against RUS −1.0 on PC3, LEC −0.8 against SAI
    −0.3 on PC4.
  - Averaging the scores over a lap's zones also loses which corner a difference came from. The
    lap aggregates keep more of the signal.
- **Who:** Aakarsh.

## 2026-10-20: the calendar follows the 2–4 Nov mid-eval
- **What we were told:**
  - the mid-eval runs Mon 2 – Wed 4 Nov;
  - at both evaluations we explain results and findings; we won't be asked about the code, but must
    know the theory of every method we used (a TA).
- **What moved (PLAN §5, §0.3 row 19):**
  - **The freeze** moved from Mon 26 to Thu 29 Oct.
  - **Fri 30 – Sat 31 Oct** are for understanding, from the list with time estimates in
    `docs/viva_notes.md`. We expect to do most of it then.
  - **Sun 1 Nov** is the rehearsal.
  - **The post-mid-eval cards** move one week later, and Gate 4 moves from Sun 15 to Wed 18 Nov.
    The full report draft stays on Sun 22 Nov.
  - **The optional extras** (E14, E26) are dropped by default. They needed Gate 3 on time, and the
    modern half is behind.
- **What was added:**
  - **P6.2** now also includes a short mid-eval report, in the final report's section order, so it
    becomes the base of the final report. Its drafts live in `report/midterm/` from today and are
    updated as results land.
  - **P6.4** builds the mid-eval figures V1–V6 from `docs/VISUALS.md`, which also plans the final's
    V7–V14.
- **Before the mid-eval:** 28 of the 50 cards (56%), about the share planned before.
- **Who:** Aakarsh.

## 2026-10-21: machine B (Neel)
- **CPU:** Intel(R) Core(TM) Ultra 7 155H, 22 threads.
- **RAM:** 30 GB.
- **GPU:** no NVIDIA GPU (integrated: Intel Corporation Meteor Lake-P [Intel Arc Graphics] (rev 08)).
- **Software:** Ubuntu 24.04 LTS, Python 3.10.22 (miniconda env `f1style`, from conda-forge), torch
  2.8.0 (the CPU build).
- **Power:** long runs on mains power with the performance profile, as on machine A. The pilot
  build took 34 s on battery with the balanced profile (G1: 30 s on mains).

## 2026-10-21: E28, teammate convergence (P11.1), first look
- **Result:** no clear convergence (`results/tables/E28.md`, F15). 25 pairs share ≥ 2 seasons;
  23 get a slope.
  - **Measure 1 (fixed-budget C1-LR accuracy):** the mean slope is −0.022 per season together
    [−0.045, +0.001]. 13 of 23 slopes are negative; sign test p = 0.68.
  - **Measure 2 (Mahalanobis distance):** −0.24 per season [−0.50, +0.03]. 15 of 23 are negative;
    p = 0.21.
  - **Measure 3 (M1)** waits for E03.
  - **The pairs disagree.** BOT/ZHO, GRO/MAG, PER/VER and HAM/RUS grow harder to tell apart.
    LEC/SAI, ALO/STR and GIO/RAI grow easier.
- **Within a season:** the second half is closer than the first in 45 of 85 pair-seasons, sign test
  p = 0.67.
- **A new teammate:** HAM, NOR, LEC and SAI were each *harder* to tell from their new teammate in
  the first season than from their old one in the last. That is the opposite of what convergence
  predicts. VER is the exception: PER 2024 0.767, then TSU 2025 0.919. These are 5 cases, so they
  are descriptive only.
- **Three choices the card did not spell out:**
  - **Measure 2 has a bias-corrected check (2b).**
    - The plain distance is inflated by the noise in the two drivers' means. The inflation is
      larger in shorter seasons: the bootstrap's own estimate of it is 0.13 at 22–24 races and
      0.40 at ≤ 9 races, with correlation −0.74 against the race count.
    - Seasons grew from 17 races (2020) to 24 (2024), so the plain distance alone would drift
      towards "convergence".
    - 2b = 2D − mean(D*) gives the same answer (−0.22 per season, p = 0.21), so the bias doesn't
      change the conclusion.
    - **To decide before the final:** whether 2b becomes the main measure 2.
  - **Every slope uses the pair-seasons that have measure 1.** This drops the two substitute
    pairings, HUL/STR (1 and 2 races) and LAW/TSU (3 and 5 races). With 1–5 races there is no
    250-lap budget and no meaningful bootstrap. On all 25 pairs the plain distance gave −0.37
    [−0.69, −0.07] and 17 of 25 (p = 0.11). That earlier run was inflated by exactly those
    partial seasons.
  - **"Seasons together"** counts the seasons as teammates: 1, 2, and so on. It only differs from
    the calendar year for HUL/STR (2020, 2022), which has no slope anyway.
- **The halves are equal in size** (the first h races against the last h), so both carry the same
  bias.
- **`scripts/60_tables.py` skips E28.** Its predictions train on a subsample and skip pair-seasons,
  so they don't cover T1's scored set. Its table comes from `evaluate.pair_table` in
  `scripts/70_questions.py`.
- **Who:** Aakarsh.

## 2026-10-22: M1 (CNN) settings: lr 2e-3, width 32, not the fold-0 winner
- **What:** E03 and every later M1 run (E07, E10, E23, E17, E25) use lr 2e-3 and width 32, the B13 recipe.
- **Tuning (§3.8, fold 0 validation, full data, seed 0, machine B on mains):**

  | lr | width | best val | at epoch | s/epoch | params |
  |---|---|---|---|---|---|
  | 1e-3 | 32 | 0.889 | 1 (stopped at 3) | 93 | 140,064 |
  | 1e-3 | 64 | **0.952** | 9 (stopped at 11) | 318 | 527,168 |
  | 2e-3 | 32 | 0.939 | 4 (stopped at 6) | 88 | 140,064 |
  | 2e-3 | 64 | 0.940 | 5 (stopped at 7) | 316 | 527,168 |
- **Why not the winner:** width 64 takes ~1 h per fold on machine B (~5 h per 5-fold run, ~60 h for the P5
  runs before the 29 Oct freeze), against ~9 min for width 32. Its lead, 0.013, is smaller than the
  epoch-to-epoch swings of the validation accuracy (0.03-0.06; lr 1e-3 / width 32 stopped at epoch 3 on that
  noise alone). The §8 fallbacks (25 laps per driver-session, Colab, machine A overnight) were weighed and
  not needed at width 32. The choice used fold-0 validation and cost only; no test fold was looked at.
- **Who:** Neel.

## 2026-10-26: one person may fix reference code; shared modules need no PR
- **What:**
  - AGENTS.md rule 3 and PLAN §0.2: a wrong Appendix B block may be fixed by one person alone, but
    only once the fix is fully verified. That means showing what the old code got wrong, rerunning
    the pilot and every full-data result the block feeds, and writing the change, the checks and
    the numbers that moved here. Anything less is still written up for both of us to decide.
  - PLAN §8: shared modules (`evaluate.py`, `splits.py`, `ids.py`) are changed directly on `main`,
    with no pull request. Pull first, run `tests/test_evaluate.py`, and say in the commit body what
    changed.
- **Why:** waiting for both of us held up two fixes we already knew were right (the apex search,
  and the scoring bugs Neel found in `evaluate.py` and `60_tables.py`). With three days to the
  freeze a PR round trip costs more than it catches. Gate 4 still has each of us review the other's
  code.
- **Who:** Aakarsh.

## 2026-10-26: the apex search looks within ±50 m of the zone (B4b fixed)
- **What:** `zones.zone_features` finds the apex (the speed minimum) only within ±50 m of the zone,
  window points 50–70, not anywhere in the 500 m window. This is the proposal of 20 Oct, applied
  under the new rule 3 (previous entry). B4b and G4 in the plan are updated to match.
- **What the old search got wrong** (full data, all 1,218,274 windows):
  - the apex was more than 50 m from the zone in 26.4% of windows (24.6% more than 100 m), and
    there its speed was a median 27 km/h lower than the speed found within ±50 m;
  - the apex speed was more than 15 km/h away from the session's mean speed at that zone in 21.6% of
    windows. With the fix: 1.9%;
  - at 2023 Monaco, 6 of the 10 zones took the apex speed of a slower corner nearby. Zones 2, 3 and 4
    (corners 5, 6 and 8: Mirabeau, the hairpin and Portier) all read the hairpin's 44 km/h. With the
    fix every zone's median apex speed is within 1 km/h of the session's mean trace;
  - the new apex is a median 5 m from the zone (90th percentile 15 m). It sits on the ±50 m edge in
    0.7% of windows, and in about 70% of those the speed is still falling just outside, so for about
    0.5% of windows the true minimum is slightly further away. We accept that.
- **What changes:** `v_apex`, `brake_onset_m`, `thr_on_m`, `thr_full_m` and `coast_m` (all measured from
  the apex), in 7–26% of windows. The windows themselves and the other five features don't change.
- **Pilot (G4's 5 races):** 31,162 windows; median brake onset 125 m (was 125 m); within-driver sd
  15.7 m, IQR 10.5–29.2 (was 15.5 m, 10.6–27.3). NaN shares: `brake_onset_m` 0.1% (was 3.7%),
  `thr_on_m` 0.0% (4.5%), `thr_full_m` 10.4% (15.6%), `downshift_rpm` 3.1% (3.1%). Most of the old
  "lift-only corners" were a wrong apex placed before the braking. The old features reproduce G4
  exactly from the 20 Oct files.
- **Full data:** 367 sessions in 316 s; 8.18 zones per race and 2.5% of windows crossing the line, as
  before; within-driver sd median 14.4 m (was 14.3 m).
- **A machine problem found on the way:**
  - The zone build on this laptop is not exactly repeatable. Two identical pilot builds differed in 3
    of 374,355 windows: one or two points of a window were scrambled (e.g. a speed of 32 km/h and a
    brake value of 2 at a point where the raw data says 80 km/h and 0).
  - Rebuilding those windows from the raw data by hand gives the uncorrupted values every time, and
    45 back-to-back rebuilds of three sessions gave identical results. So the code is deterministic,
    and the fault is in the machine (memory most likely), at about one window per 200k per build.
  - The 20 Oct full build has one such window (row 788156, 2023_17_R_PER_054, zone 3); today's full
    build matches a hand rebuild there and is byte-identical to the 20 Oct build everywhere else. The
    pilot files were repaired (row 52969 rebuilt by hand) and now match the 20 Oct pilot features in
    every column that doesn't depend on the apex.
  - One window in a million can't move any result here, but E09 is rerun on today's windows anyway.
- **Who:** Aakarsh.

## 2026-10-26: scoring fixes from Neel's review of `evaluate.py` and `60_tables.py`
- **What** (Neel's four notes, and a fifth found while checking them):
  1. **The commit stamp.** `git_commit()` now adds `-dirty` when `f1style/` or `scripts/` have
     uncommitted or new files. Before, results computed from uncommitted code were stamped with the
     previous commit.
  2. **N-way results had nowhere to go.** `summarise_nway` writes top1, top3, teammate_share and
     chance_share to `summary.csv` (with circuit-bootstrap CIs), and `60_tables.py` sends E10 there
     and writes an N-way table, instead of crashing on E10's files.
  3. **Seeds.** `report_row` returns the mean ± sd over seeds when a model has several (PLAN §3.10); the
     mid-eval tables, the per-experiment tables, V6 and V4 use it. With one seed nothing changes.
     The CI shown with a mean is the seeds' bootstrap bounds averaged: the CI is about which circuits
     were drawn, the sd about training noise, and we show both.
  4. **Fresh clones re-summarised everything** and
  5. **dates were read in the wrong time zone.** `summary.csv` dates are IST but pandas read them as
     UTC, 5.5 h too new, so prediction files rewritten within 5.5 h of a summary were silently skipped.
     Both came from comparing file dates. `60_tables.py` now compares a hash of each experiment's
     prediction files with the one recorded when it was summarised (`results/summary_inputs.json`).
- **Checks:** `tests/test_evaluate.py` gains a test for each (the hash survives a copy with new dates
  and changes on a rewrite; an oracle N-way file gives top-1 = 1 on all 43,313 scored pilot R laps;
  seeds 0.90/0.92/0.94 give 0.920 ± 0.020). The first `60_tables.py` run after this re-summarises every
  experiment once, since none has a recorded hash; the values must come out identical.
- **Who:** Aakarsh, after Neel's review. Changed directly on `main` (rule change above).

## 2026-10-26: E08 and E09 after the apex fix, and E10's classical half
- **E08** (rerun on the fixed zone features; `runs/P4_4_apex/log.txt`):
  - C1-LR: 0.884 [0.875, 0.893] single / 0.958 pairs on R (was 0.879 / 0.952), Q 0.803 (0.795);
  - C2: 0.854 [0.845, 0.864] / 0.939 (was 0.853 / 0.937), Q 0.791 (0.789), λ = 0 again;
  - so the corner features are worth 1.2 points to C1-LR (0.7 before) and 1.8 to C2. It is still
    a small gain, and the slide-1 hero is now 88.4%.
  - Pilot: C1-LR 0.863 (was 0.859), C2 0.848 (0.846).
- **E09:** 0.663 [0.654, 0.673] / 0.739, Q 0.618 (was 0.660 / 0.738, Q 0.620).
  - E09 doesn't use the zone features. It moved because the 20 Oct windows had the one corrupted
    window of the previous entries (a brake value of 10,720 at 2023 Qatar). That inflated the brake
    channel's standardisation in folds 0, 1 and 4, which train on Qatar. Fold 2 (Qatar in validation)
    is identical to the old run, and fold 3 (Qatar in test) changed only for 2% of laps.
  - The pilot, whose windows had no such fault, gives an identical E09.
  - `E09_pcs.md` moves by a few hundredths (LEC +4.01, SAI +3.94 on PC1; RUS −1.09 on PC3). V5's
    between-team shares are 92% for PC1 and 65% for PC3 (was 68%).
- **The rest of `summary.csv`:** `60_tables.py` re-summarised E01, E02 and E07 once, to record their
  hashes; every value came out identical, on the full data and the pilot.
- **E10, classical half (P5.5, step 3):** a multinomial LR (C = 0.3) over all drivers of the training
  laps, on standardised centred `STYLE`, no mask; candidates are the season's drivers.
  - Full data, the same 126,343 race laps as Table 1: top-1 0.484 [0.470, 0.496], top-3 0.776
    [0.762, 0.787]. 17.2% [15.9, 18.4] of the wrong guesses name the teammate, against 4.9% if they
    fell evenly on the season's other drivers.
  - Pilot: top-1 0.549, 21.4% vs 4.6%. The card's pilot reference (26% vs 7%) didn't say which model
    it was; ours is the same order.
  - A separate implementation, written from scratch over the prediction files, gives the same four
    numbers to 4 decimals.
  - **Reading it:** the car does make teammates look alike (3.5 times chance), which is why
    everything else compares teammates. But 83% of the confusions are with drivers in other cars,
    so on these centred features the car is not most of the signal. Slide 2's title is softened to
    say what was measured.
  - Scoring uses only pair-seasons with ≥ 20 laps per driver, like every T1 table (126,343 laps,
    not the 126,379 scored R laps).
  - The logits are stored to 4 decimals. At full precision the five files were 50 MB, more than every
    other experiment together; now they are 17.5 MB, and every metric is the same to 3 decimals.
- **Who:** Aakarsh.

## 2026-10-28: the mid-eval sprint (freeze moves to Sat 31 Oct)
- **What:** `docs/MIDEVAL_SPRINT.md` replaces PLAN §5 W3 for coding until Sun 1 Nov.
  - N runs P5.3, P5.5 (CNN half) and P5.4 until Sat 31 Oct; hard stop Sun 1 Nov 12:00. A freezes the
    mid-eval tables and figures after N's last push. Report, slides and rehearsal move to Sun 1 – Tue 3
    Nov (slot requested for Wed 4 Nov).
  - Files are split so neither person needs the other's review: N alone writes `summary.csv` until
    the freeze; `evaluate.py` and `plots.py` stay as they are.
  - Commit pacing is waived until 31 Oct. N commits after every unit and pushes after every commit.
  - P5.5 step 2, the team-ID CNN, moves to after the mid-eval: scoring it needs new `evaluate.py` code,
    and its files under E10 would break `summarise_nway`. It isn't in the card's "Done when".
- **Why:** P5.1 and P5.2 landed on 28 Oct instead of 22 Oct, so about 17 h of runs remain before
  the freeze. The scope stays at the plan's 28 of 50 cards by the mid-eval.
- **Who:** Aakarsh; Neel to read it before starting P5.3.

## 2026-10-28: E07's CNN "all" row is E03, not a retrained copy; the pilot checks of P5.3
- **What:** E07 `M1/all` is E03 at seed 0, filed again under E07 (`20_supervised.py` copies E03's
  prediction files when lr and width are the defaults). The other E07 variants and E23 are retrained.
- **Why:** same settings, same seed, and training is deterministic on the CPU: the fold-0 tuning run and
  E03's fold 0 gave the same validation accuracy at every epoch. Retraining would cost ~50 min for
  identical files.
- **Pilot checks** (5 folds, seed 0, R laps, single lap / pairs): `stb` 0.755 / 0.890, inside the card's
  0.79 ± 0.05 but at its low end (v1's pipeline differed); `grid200` 0.857 / 0.956; `speed` 0.664,
  `gear_rpm` 0.921, `all_uncentred` 0.912, `team_centred` 0.951 (no reference for these).
- **Pilot hashes:** `results/pilot/summary_inputs.json` keeps A's E07 hash. Pilot prediction files are not
  committed, and this laptop has only the M1 ones, so a hash from here would never match A's files.
- **Repeatability across reboots:** runs are identical within one boot, but not exactly across reboots.
  E03 `--quick` gave 0.628 (val 0.7385) on 21 Oct and 0.629 (val 0.7362) on 28 Oct with the same code;
  three runs on 28 Oct, one per script version, all gave 0.629. The E07 `all` copy is unaffected (it is
  E03's own files). The seed spread is the noise that matters: E03 R single lap is 0.930, 0.933 and
  0.933 over seeds 0-2 (0.932 ± 0.002).
- **E03 seed 1, fold 3 cost row:** 728 s per epoch because the laptop slept mid-fold; the other 14
  E03 folds take 77-95 s per epoch. Use those for timing.
- **Who:** Neel.

## 2026-10-29: E10's CNN pilot is far above the 26% vs 7% reference; that is the confound, not a bug
- **What:** M1 with the softmax over the whole season (pilot, 5 folds, seed 0, R laps): top-1 0.886
  [0.869, 0.903], top-3 0.990, and 52.4% of its errors name the teammate against 4.6% by chance. C2 on the
  same laps: top-1 0.549, 21.4% against 4.6%.
- **Why it is not a bug:** PLAN's pilot reference (26% vs 7%) comes from v1 and names no model; C2 is
  close to it. M1's share agrees with E03. Masked to the team, M1 is right on 0.924 of pilot R laps, so
  ~7.6% of laps are teammate errors even when the car is right. Here 0.524 x 11.4% = 6.0% of laps go to
  the teammate. The CNN nearly always finds the car, so what it gets wrong is mostly the teammate: the
  T4 confound in its plainest form, and the reason the masked head is the headline.
- **Pilot hash:** `results/pilot/summary_inputs.json` keeps A's E10 hash, as for E07 (28 Oct).
- **Who:** Neel.

## 2026-10-29: M2 and M1b settings from the fold-0 tuning (P5.4)
- **What:** E04 runs M2 (patch Transformer) at lr 2.5e-4 and M1b (InceptionTime-lite) at lr 2e-3, each
  the grid point with the best fold-0 validation accuracy. `runs/n_chain4.sh` picks it from the tune CSV
  with that rule alone; no test fold was looked at.
- **Tuning (§3.8, fold 0 validation, full data, seed 0, machine B on mains):**

  | model | lr | best val | at epoch | s/epoch | params |
  |---|---|---|---|---|---|
  | M2 | 2.5e-4 | **0.899** | 10 (stopped at 12) | 158 | 634,624 |
  | M2 | 5e-4 | 0.894 | 6 (stopped at 8) | 156 | 634,624 |
  | M1b | 1e-3 | 0.916 | 4 (stopped at 6) | 343 | 254,080 |
  | M1b | 2e-3 | **0.938** | 12 (stopped at 14) | 342 | 254,080 |
- **Notes:**
  - M2 trains on 59,131 laps of fold 0 (at most 25 per driver-session) against 97,159 for M1b and M1.
    At 158 s per epoch it is far below the sprint's ~10 min limit, so both grid points were tuned.
  - M2's margin (0.005) is inside the validation noise; the rule still picks the best value, and the
    two points cost about the same.
  - For comparison, M1 at its settings reached 0.939 on the same validation laps (22 Oct).
- **Who:** Neel.

## 2026-11-09: mid-eval feedback (Wed 4 Nov), and the plan becomes one ordered list
- **Feedback** from Prof. Sai Kiran Bulusu and our mentor TA Sai Aditya. Both follow F1; they liked the
  work overall. Three points, plus ours:
  1. **Try an RNN.** They think a recurrent model suits this data, and named one or two specific types,
     which we couldn't recall afterwards. We're confirming with the TA; until then the default is both
     gated RNNs, a bidirectional LSTM and GRU over the lap (TODO T04–T06).
  2. **The 52% lap-time baseline doesn't make sense as shown.** Use an F1 score, and show the pairs
     where the lap-time classifier does work (their example was a Verstappen–Hadjar type pair)
     (T02, T03, T13).
  3. **Weather, done properly.** Train classifiers separately per condition (rain etc.). The condition
     is known at test time, so a rain lap goes to the rain classifier (T01, T08–T10). Also: make sure
     we use the right type of Transformer (T06, T07).
  - Ours: the braking-zone features should have been on the slides (T17, T28); we needed a whiteboard,
    so the final deck has to explain itself (T28); and we couldn't define a same-lap pair on the spot
    (T28 slide 1).
- **What we checked today**, to plan against. Scratch scripts on the frozen prediction files and data;
  the numbers will be recomputed by the items' own code:
  - F1 changes only the degenerate baseline. Macro-F1 per pair-season, macro mean over the 86 R
    pair-seasons: C0 0.501 (balanced accuracy 0.520), C1-LR 0.872 (0.872), M1 seed 0 0.930 (0.930).
  - Why C0 is low: a driver's clean race lap times have a median SD of 0.89 s within a race (fuel,
    tyres, traffic), against teammate gaps of mostly 0.1–0.4 s. C0 follows the pace gap (Spearman 0.71
    with |median gap|). Where the gap is big it works, mostly on same-lap pairs: VER–TSU 2025 (1.01
    s/lap) 0.660 single / 0.915 pairs; VER–ALB 2020 0.597 / 0.838; VER–GAS 2019 0.635 / 0.819; VER–PER
    2024 0.592 / 0.776. Only 3 of 86 pair-seasons reach 0.60 single-lap; 24 are below 0.5.
  - RNN cost on machine A (8 threads, batch 256 × 10 × 1024, forward + backward + step): CNN 0.19 s;
    BiLSTM with a stride-4 conv stem, h 64, 0.23 s; BiGRU, same, 0.37 s; BiGRU over all 1024 steps,
    1.21 s. So an RNN with the stem costs about the same as the CNN per epoch.
  - Wet laps (inters/wets, relaxed): 9,705 in 35 sessions (R 6,709, Q 2,418, S 578). Per T1 fold:
    3.7k–6.8k training laps, 167–1,103 validation laps, 8–46 test pair-seasons with ≥ 10 wet laps per
    driver. Enough for a dry model fine-tuned on wet laps, thin for one trained only on wet laps, so
    T09 runs both.
  - No weather was ever downloaded (P1.2 loaded `weather=False, messages=False`), so T01 fetches it,
    together with the race-control messages P11.2 needs.
- **Metric change (AGENTS rule 1):** macro-F1 is added *next to* balanced accuracy, reversing PLAN §0.3
  row 15, because the feedback asked for it. Splits, filters, IDs and inputs are unchanged.
- **Process change:** the TA and the professor confirmed that the commit history doesn't count for the
  project. From today:
  - no commit pacing or per-day limit, and all work may come from one laptop;
  - every commit is pushed at once, to `main`, with no branches or pull requests;
  - no A/N card ownership: either of us asks Claude for the next item of `docs/TODO.md`, the single
    ordered list that replaces PLAN §5;
  - `docs/STATUS.md` is frozen as of today, and `docs/MIDEVAL_SPRINT.md` is history.
  - The authorship rules (no AI trailers, the repo's own identity) are unchanged.
- **The TA can advise more than we used him.** Open questions to him are in TODO §2 (T00), and his
  answers go here, dated.
- **Who:** Aakarsh (with Neel; feedback as we both remember it).

## 2026-11-09: the RNN encoders (T04), and denormal floats on the CPU
- **What:** `models.RNN` (M7): a stride-4 convolution (1024 points → 256 steps of ~20 m), then a
  bidirectional LSTM or GRU, mean + max pooling over the steps, the 64-d embedding and the usual masked
  head. `--model lstm|gru` in `20_supervised.py` (E04), with `--hidden`, `--stem` and `--pool`, and
  gradient-norm clipping at 1.0 for the RNNs only. M2 also gets an `all_uncapped` variant (T06).
- **Denormals:** `--pool last` (the final hidden states only) trained ~10× slower than mean + max
  pooling: 3.0 s against 0.24 s per batch for the LSTM. The profiler put all of it in oneDNN's RNN
  backward. When the gradient enters only at the ends of the lap, it shrinks over 256 steps into
  denormal floats, which the CPU processes very slowly. `torch.set_flush_denormal(True)` brings `last`
  to 0.24 s. It also speeds up `--stem 1` (23 → 7.5 s per quick epoch). It is set for the RNN runs only,
  so M1, M2 and M1b stay bit-for-bit as run. The CNN's `--quick` output is identical before and after
  the edit (val 0.5602, R single 0.509).
- **Runs:** the pilots, the fold-0 tuning grid (T05) and the 5-fold E04 runs (T06) are queued in one
  overnight chain on machine A, from this commit.
- **Who:** Aakarsh.

## 2026-11-10: the RNNs, piloted, tuned on fold 0 and run on 5 folds (T04–T06)
- **Pilots** (seed 0, pilot subset; Appendix G has no reference). R single / R pairs / Q single:
  LSTM 0.928 / 0.979 / 0.825; GRU 0.941 / 0.985 / 0.829; the CNN's pilot is 0.924 / 0.990 / 0.841.
  Both clear the chain's 0.80 guard.
- **Fold-0 tuning** (T05; fold 0's validation circuits only, 97,159 training and 12,403 validation
  laps; stem 4 and mean + max pooling unless the row says otherwise):

  | cell | lr | hidden | pool | stem | best val | best epoch | s/epoch | params |
  |---|---|---|---|---|---|---|---|---|
  | LSTM | 1e-3 | 64 | meanmax | 4 | 0.9270 | 7 | 87.6 | 72,352 |
  | LSTM | 1e-3 | 128 | meanmax | 4 | 0.9326 | 8 | 193.1 | 204,448 |
  | LSTM | **2e-3** | **64** | meanmax | 4 | **0.9378** | 7 | 93.1 | 72,352 |
  | LSTM | 2e-3 | 128 | meanmax | 4 | 0.9394 | 10 | 198.5 | 204,448 |
  | LSTM | 2e-3 | 64 | last | 4 | 0.9008 | 9 | 78.8 | 64,160 |
  | LSTM | 2e-3 | 64 | meanmax | 1 | 0.9437 | 10 | 308.4 | 58,112 |
  | GRU | 1e-3 | 64 | meanmax | 4 | 0.9315 | 8 | 119.8 | 59,808 |
  | GRU | 1e-3 | 128 | meanmax | 4 | 0.9326 | 9 | 243.3 | 162,976 |
  | GRU | **2e-3** | **64** | meanmax | 4 | **0.9359** | 6 | 104.6 | 59,808 |
  | GRU | 2e-3 | 128 | meanmax | 4 | 0.9398 | 7 | 242.8 | 162,976 |
  | GRU | 2e-3 | 64 | last | 4 | 0.9136 | 11 | 107.4 | 51,616 |

  - The rule (best validation; within 0.005 the cheaper) picked lr 2e-3, hidden 64 for both: hidden 128
    was 0.0016 (LSTM) and 0.0039 (GRU) better at 2.1–2.3× the time per epoch.
  - The textbook classifier (`last`: the two final states only) loses 2–4 points. It stays in the report
    as the first attempt.
  - **Open, for us:** the LSTM with no stem (all 1024 steps) is 0.006 above the stem-4 LSTM, just past
    the 0.005 noise band, at 3.3× the time per epoch. Strictly the rule says it should get the 5-fold run
    (~4 h). The GRU had no stem-1 check (T05 ran it for the better cell on fold 0 only).
  - **Open, for us: the main RNN** (seeds 1–2 in T25). T05's rule, fold-0 validation, gives the LSTM
    (0.9378 against 0.9359), a gap well inside the noise. The mean best-validation accuracy over all 5
    folds' validation circuits (still no test data) gives the GRU, 0.9483 against 0.9415 (per fold: GRU
    0.936, 0.962, 0.941, 0.956, 0.946; LSTM 0.938, 0.952, 0.930, 0.949, 0.939). Proposal: use the 5-fold
    validation mean, so the GRU.
- **5 folds, seed 0, T1 test** (`summary.csv`, circuit-bootstrap 95% CIs):

  | model | R single | R pairs | Q single | R clean air |
  |---|---|---|---|---|
  | M7-GRU | 0.943 [0.936, 0.950] | 0.986 | 0.872 [0.862, 0.881] | 0.943 |
  | M7-LSTM | 0.935 [0.929, 0.942] | 0.982 | 0.863 [0.853, 0.872] | 0.935 |
  | M1 CNN, seed 0 | 0.930 [0.921, 0.940] | 0.986 | 0.861 [0.849, 0.873] | 0.929 |
  | M1b InceptionTime-lite | 0.915 | 0.985 | 0.848 | 0.913 |
  | M2 Transformer (25-lap cap) | 0.899 | 0.968 | 0.829 | 0.895 |

  - The GRU is about a point above the CNN on R and Q single laps (the CNN over 3 seeds is 0.932 ±
    0.002). The marginal CIs overlap, so the claim needs the paired circuit-bootstrap difference, which
    T21 computes. On same-lap pairs the two are level (0.986).
  - Training time for 5 folds: LSTM 68 min (88 s/epoch), GRU 90 min (119 s/epoch), against 8–14 min
    per fold for the CNN.
- **E07 `stb` seed 1** (T25): R single 0.864 [0.856, 0.873], against 0.844 at seed 0. That is a 2-point
  seed spread, ten times E03's ±0.002, so the car-agnostic CNN is seed-sensitive. Seed 2 has folds 0–3.
- **The chain was stopped by hand at 09:30 on 10 Nov** (the laptop had to go in a bag). Left to run:
  E07 `stb` seed 2 fold 4 (it has no prediction file, so `--resume` redoes it) and M2 `all_uncapped`.
  Restart from the repo root with the command in the header of `runs/chain_t05_t06.sh`; every finished
  step is skipped.

## 2026-11-11: E28 measure 3, M1's accuracy per pair-season (T03c)
- `python scripts/70_questions.py --exp E28` on the full data, reading E03's seed-0 M1 predictions
  (no retraining). Measures 1, 2 and 2b came out unchanged to the printed digits, and so did F15 and
  the five E28 prediction files.
- **Measure 3 (M1):** the mean slope is −0.0013 per season together [−0.0209, +0.0178]. 10 of 23
  slopes are negative; sign test p = 0.68.
- **So M1 agrees with C1-LR: no clear convergence.** M1's slope is about a tenth of C1-LR's, and it
  leans the other way on the sign count (10 of 23 negative, against 13 of 23). The C1-LR drift
  doesn't show up in the stronger model, which makes "no convergence" the safer reading. One reason
  could be that M1 is near its ceiling for most pairs, so its accuracy has less room to move than
  the 250-lap C1-LR's does.

## 2026-11-11: E07 `stb` seed 2, and the restarted chain (T06, T25)
- The chain was restarted at 12:10 on mains. Every finished step was skipped or only re-scored, and
  only E07 `stb` seed 2 fold 4 trained (11.9 min). The re-scoring rewrote the E04 and E07 rows of
  `results/summary.csv` with new stamps but the same values. I committed only the six new seed-2
  rows.
- The seed-1 step logged a FAIL. Its re-scoring covers all of E07, and seed 2 was still missing
  fold 4, so `summarise_exp` refused to score it (the guard against partial coverage). Nothing was
  written; seed 1's rows are the ones committed on 10 Nov.
- **E07 `stb`, R single over three seeds:** 0.844, 0.864, 0.846 (mean 0.851, sd 0.011). Q single:
  0.797, 0.811, 0.795.
  - The spread is about five times E03's (0.932 ± 0.002).
  - Even the best seed is 6.6 points below the CNN on all channels, so the conclusion stands: the
    car-agnostic inputs keep most of the signal but not all of it.
  - The per-fold best epochs range from 3 to 12 at the same settings (`results/tables/E07_folds.csv`).
    Early stopping on a noisy validation curve is the likely source of the spread.
  - T21 should use the three-seed mean for this row.
- Next in the chain: M2 `all_uncapped` (~4 h).

## 2026-11-11: F1's data API needs a sign-in now; FastF1 3.8.3 → 3.9.2 (T01)
- **What happened.** T01's measuring run (`01_download.py --what extra --quick`) failed on all three
  sessions with "no weather and no messages". FastF1's debug log showed `SessionNotAvailableError`, even
  for the session info, and `livetiming.formula1.com/static/...` answers **401 Unauthorized** for every
  path, 2018 and 2025 alike. Our P1.2 download on 9 Oct still worked.
- **Why.** FastF1 3.9.0 (24 Oct) says Formula 1 added an authentication requirement to its data APIs
  in October 2026. It needs an **F1TV Access account or higher**. 3.9.0 adds the sign-in; its token is
  stored in the user data dir (`~/.local/share/fastf1/f1auth_token.json`) and lasts about four days.
- **What I changed.**
  - FastF1 is upgraded to 3.9.2 with `pip install --no-deps`, and `requirements.txt` pins it.
    - Its dependency list is the same as 3.8.3's, apart from requests-cache ≥ 1.3.0, and we have
      1.3.3. So numpy, pandas, scipy and torch are unchanged.
    - `req._SessionWithRateLimiting.send`, which our call counter wraps, still exists.
    - Only `f1style/download.py` and `f1style/manifest.py` import FastF1, so no model or evaluation
      code is affected.
    - The other laptop needs the same upgrade before it fetches anything.
  - The token lives outside our per-session temp caches, so every child process of the downloader
    reuses one sign-in.
- **What it blocks.** All of T01: weather (T08's `rain` column, T10's track temperature), the
  race-control messages (T18's track-limits check), and the 2026 sessions (T13: E25 and VER–HAD).
  - Our raw laps have no `Deleted` flags (they come from the messages, which P1.2 didn't load). I
    checked 2023_01_R, 2024_10_R and 2025_05_Q: all None.
  - T08's routing label for T09 comes from the tyre compound, which we already have, so T09 doesn't
    wait on this.
- **Next.** Aakarsh has F1TV Access and will sign in in about a day:
  `python -m fastf1 auth f1tv --authenticate`, then `--status`. Then the measuring run is redone, and the
  fetch is committed and started.
  - The three failed measuring rows in `data/wx_manifest.csv` are retried automatically, because only
    a `_wx.pkl` counts as done.
  - The failed attempts cost 10 calls each (schedule and fallbacks), so the full fetch may take more
    than the 5.3 h estimate if a signed-in session also costs ~10.

## 2026-11-11: the Q3 code (T12: E17–E19), and four choices it makes
- `scripts/40_q3.py` does all three experiments. `--quick` (25 s on full data) and the pilot pass.
- **The pairing list is checked, not recomputed.** On the full data the script stops if
  `lineups.q3_pairings` disagrees with the frozen `splits/t3.json`. They agree: 11 pairings, in 2021 (2),
  2022 (1), 2023 (3) and 2025 (5).
- **Choices:**
  1. **E = 4 epochs.** That's the median best epoch of E03's folds at seed 0 (4, 4, 5, 8, 4; `best_epoch`
     counts from 1). The script reads it from `E03_folds.csv`.
  2. **C2's λ = 0.** Q3 has no validation circuits, so T1's fold-0 choice stays. It was 0 for STYLE
     (E02) and for every E07 family, PEDAL included.
  3. **Tables, not `summary.csv` rows**, as for E28. None of the three experiments scores T1's scored
     set, so `scripts/60_tables.py` now skips E17 as well as E28. E17's prediction files carry the
     season in the fold slot (`E17__M1__full__f2021__s0.csv.gz`).
  4. **E18's "main pair-season"** is the driver's pair-season with the most clean R laps that year,
     because a mid-season swap gives two. Same-lap pairs use clean R laps, keyed on (team-session, lap).
- **The pilot:**
  - **E17:** no predictable pairings, as PLAN G4 expects (the pilot has no earlier seasons).
  - **E18:** RUS vs ANT 0.083, against the PLAN's 0.10 from `q3_probe.py`. That's the same confound. The
    probe's code isn't in the repo, so I can't say where the small gap comes from; the random sign
    flips are one candidate. By group: same teammate (control) 0.844,
    moved team 0.826, new teammate in the same team 0.629.
  - **E19** (gap 1): 13 eligible stayers, 0.785 [0.731, 0.845], against 0.811 for the same pairs on
    T1 in the same season.
- **Order.** The full run comes after T02, so that E17's per-pairing tables get macro-F1 without a
  rerun. On full data E17's M1 is 4 seasons × 2 variants × 4 epochs, about 1 h; TODO §5 had ~6 h.

## 2026-11-11: M2 without the 25-lap cap (T06)
- 5 folds at seed 0, lr 2.5e-4 (M2's tuned lr), on every training lap (~98k per fold, against ~58k with
  the cap). It took 3 h 52 min, at 238–348 s per epoch. Fold 4's epochs were slower because the laptop was
  in use. The first attempt was stopped by hand at 14:57 and restarted from fold 0.
- **Result:**

  | | R single | R pairs | Q single | R clean air |
  |---|---|---|---|---|
  | M2, every lap | 0.912 [0.903, 0.921] | 0.974 | 0.840 [0.827, 0.851] | 0.910 |
  | M2, capped at 25 laps (E04) | 0.899 | 0.968 | 0.829 | 0.895 |

  - The cap cost M2 1.3 points on R single laps and 1.1 on Q.
  - Even uncapped, M2 stays below the CNN (0.930), the GRU (0.943) and the LSTM (0.935). So its last
    place among the deep models wasn't only the capped data.
  - That leaves the open question for T07: whether this encoder-only patch Transformer is "the right
    type".
- `runs/m2_uncapped.sh` ran this step on its own, without the chain, so that the chain's earlier steps
  weren't re-scored for nothing. The restart briefly started a second copy, which was killed within a
  minute before it wrote anything (chain log, 14:58–14:59).

## 2026-11-11: macro-F1 next to balanced accuracy (T02)
- **Definition** (per pair-season, A positive, ties counted ½ as everywhere else): F1_A = 2cA / (2cA +
  (nA − cA) + (nB − cB)), F1_B the same way round, macro-F1 = ½(F1_A + F1_B). It's pooled over eligible
  pair-seasons like the other metrics, with the same circuit bootstrap and its own permutation p.
- **Code:** `evaluate._f1`; `summarise` returns `f1`, `f1_lo`, `f1_hi` and `f1_perm_p`; `summarise_exp`
  writes `f1` rows; `pair_table` has an `f1` column. F1 reuses the same bootstrap draws and permutations,
  so no single or pairs number can move.
- **Re-summarised every experiment** with `scripts/60_tables.py --force`. E05 and E06 are copied again
  from E01–E03.
  - Every old row is unchanged, value, CI, p and counts alike (largest difference 0.0).
  - All 126 single rows have an `f1` row. The rows carry the new code's commit, 79fb2c7.
- **Scratch numbers reproduced exactly** (R): C0 lap time 0.501 [0.495, 0.505] (balanced accuracy 0.520),
  C1-LR 0.872, M1 seed 0 0.930.
  - F1 only changes the story for the lap-time baseline. It sends laps to one driver more often than to
    the other, and F1 punishes that.
  - C0's F1 permutation p is still 0.001.
- **The pilot** has F1 only for the models whose pilot prediction files are on this laptop (the classical
  ones and the RNNs). The pilot CNN, M2 and M1b files are on machine B; their pilot rows keep single and
  pairs only.

## 2026-11-11: the pace baselines, and the grid and lap-time controls (T03; T03b steps 1 and 4)
- Run from f84e85f (`runs/chain_t03_t12.sh`, 19:17–19:24), full data, then the pilot. That's 81 new rows in
  each `summary.csv` (E01, E05, E06, E23). No old row moved, and the old rows keep their old stamps.
- **T03, R single [95% CI] / same-lap pairs / macro-F1:**

  | baseline | R |
  |---|---|
  | C0 lap time (`style`) | 0.520 [0.517, 0.525] / 0.589 / 0.501 |
  | C0 `pace3` (lap time, top and mean speed) | 0.540 [0.533, 0.549] / 0.597 / 0.534 |
  | C0 `pace_adj` (lap time after the per-session fuel and tyre fit) | 0.538 [0.533, 0.543] / 0.586 / 0.520 |
  | C2 `lap_time` (global masked LR, T03b step 4) | 0.527 [0.523, 0.532] / 0.587 / 0.509 |

  - Better pace baselines move C0 by 2 points. Removing fuel, tyre age and compound doesn't rescue lap
    time, because most teammates are too close in pace.
  - `pace_adj` does help where the gap is big: TSU–VER 2025 goes from 0.660 to 0.830 single-lap.
- **The facts in TODO T03 reproduce** in `E01_pace.md`, computed by the script: SD 0.89 s, ρ = 0.71,
  3 of 86 pair-seasons at 0.60 or more, 24 below 0.5, and the four big-gap rows to three decimals.
  - One difference: the TODO said "most teammate gaps are 0.1–0.4 s". The interquartile range of
    |gap| over the 86 pair-seasons is 0.06–0.28 s, and that's what the table states. The gaps are
    smaller than the TODO said, which only makes the point stronger.
- **F22:** the LEC–SAI 2023 and NOR–PIA 2024 labels sit on dots in the crowded left part. I'll move them in
  T26 if F22 goes into the report.
- **T03b step 1, the 12 features on the grid (E23), R single:**

  | | raw ~4 Hz samples | 1024-point grid | 200-point grid |
  |---|---|---|---|
  | C1-LR | 0.872 (E01) | 0.872 | 0.854 |
  | C2 | 0.836 (E02) | 0.839 | 0.820 |
  | M1 | – | 0.930 (E03) | 0.866 |

  - Computing the features on the 1024-point grid instead of the raw samples changes nothing.
  - Going to 200 points costs the classical models about 2 points, and the CNN 6.
- **T03b step 4:** C2 on lap time alone gets 0.527, against C0's 0.520. The M1 cell is "n/a (shared
  baseline)" by design.
- **Pilot** (no Appendix G reference, so recorded here), R single:
  - C0 pace3 0.534 and pace_adj 0.551;
  - C2 lap time 0.531;
  - C1-LR grid1024 / grid200 0.848 / 0.842;
  - C2 grid1024 / grid200 0.830 / 0.824.
- **No pilot `E01_pace.md`.** It needs M1's pilot prediction files, which are on machine B, so
  `60_tables.py --subset pilot` stops at that table. The full-data table is unaffected.

## 2026-11-11: the CNN fusion pilots (T03b steps 2 and 3)
- Run from f84e85f in the same chain (19:24–19:58), pilot subset, 5 folds at seed 0, E03's recipe (lr
  2e-3, width 32). The 64-d CNN embedding is concatenated with the fused features before the driver head.
- **Pilot, R single / pairs / macro-F1** (Q single in brackets):

  | | M1 | C1-LR | C2 |
  |---|---|---|---|
  | plain (`all` / `style`) | 0.924 / 0.990 / – (0.841) | 0.851 | 0.834 |
  | + pace (`all_pace` / `style_pace`) | 0.929 / 0.992 / 0.929 (0.842) | 0.857 | 0.835 |
  | + corner features (`all_zf` / `style_zf`) | 0.936 / 0.990 / 0.936 (0.855) | 0.863 | 0.848 |

  - The order is the same for the CNN as for the classical models: pace adds a little, corner features
    a little more.
  - On the CNN, both gains are within one seed's spread (E07 `stb`'s three seeds had an SD of 0.011), so
    the full runs decide. The plain CNN's pilot macro-F1 is missing because its pilot prediction files are
    on machine B (decisions, T02).
- **Missing zone features:** the run logs "6834 laps have a missing one" (12.6% of the 54,064 pilot laps).
  - All 6,834 are laps outside the clean set. Zone features aren't computed for them, so all 10 are NaN
    together.
  - Not one clean R or Q lap has a NaN zone feature, on the pilot or on the full data (30,958 unclean laps
    there). So the NaN → training-mean rule touches no lap that E08 trains on or scores.
  - The pace features have no NaN.
- The full runs (`--exp E07 --variant all_pace`, `--exp E08`, ~1 h each) go in the next chain, followed by
  the V4 and Table 2 rebuild.

## 2026-11-11: Q3 on full data (T12: E17–E19)
- Run from f84e85f in the same chain (19:58–20:29). E17's M1 took 31 min for 4 seasons × 2 variants × 4
  epochs, against the ~1 h I had estimated.
- Macro-F1 came afterwards: `--rescore` (2129104) scores E17's saved prediction files again. Every old
  number in E17, E18 and E19 came out identical (E18's files byte for byte; E17's and E19's tables on every
  old column). Only the `f1` columns are new.
- **E17, R single-lap over the 11 pairings in `splits/t3.json`** [95% CI over pairings], sign-flip p,
  macro-F1:

  | | full | car-agnostic |
  |---|---|---|
  | M1 | 0.750 [0.628, 0.858], p = 0.005, F1 0.718 | 0.658 [0.586, 0.738], p = 0.001, F1 0.613 |
  | C2 | 0.694 [0.610, 0.782], p = 0.004, F1 0.680 | 0.664 [0.579, 0.747], p = 0.011, F1 0.655 |

  - The same pair-seasons score 0.908 on T1 (E03's M1), where the model has seen both drivers together.
  - On Q, 8 pairings have ≥ 20 laps per driver: M1 full 0.766, C2 full 0.649.
- **What it says:**
  - Some style follows a driver into a pairing that training never saw. All four model/variant cells
    are above chance on R.
  - It's far below the seen-pairing bound: M1 full loses 16 points.
  - The pairings vary a lot. M1 full gets 0.94–0.95 on GAS/OCO 2023, ALB/SAI 2025, COL/GAS 2025 and
    HAM/LEC 2025, but about 0.5 on ALB/LAT 2022, RIC/TSU 2023 and LAW/VER 2025.
  - The car-agnostic inputs don't help on average (M1 is 9 points lower), and per pairing they go both ways
    (ALB/LAT 2022: 0.842 car-agnostic against 0.503 full). With 11 pairings I won't claim a difference
    between the variants.
  - Macro-F1 falls further below single-lap accuracy than on T1 (M1 car-agnostic 0.613 against 0.658). On
    a new pairing, the model leans towards one of the two drivers.
- **The `non_movers` column is a single pairing, LAW/VER 2025.**
  - A mover is a driver whose primary lineage (most team-sessions in the year, B10's
    `lineups.season_tables`) changes between seasons.
  - LAW's primary lineage is RB2 in both 2024 and 2025, because he drove only two 2025 races for RBR. So
    he doesn't count as a mover, although the pairing with VER is new.
  - It has 50 + 54 R laps and 3 + 9 Q laps, and even E03, which has seen the pairing, gets 0.417 on it.
  - Mover against non-mover can't be read from this split. I've left B10's definition alone (AGENTS
    rule 1); the report should say this rather than quote the `non_movers` number.
- **E18:**
  - RUS vs ANT 0.191 (pilot 0.083, PLAN 0.10).
  - By group: same teammate (control) 0.884 (66 drivers), moved team 0.739 (25), new teammate in the same
    team 0.605 (31).
  - The confound shows: a new teammate in the same team scores lowest, below the drivers who moved
    team. The extreme cases are VET 2019 with LEC at 0.039 and TSU 2023 with DEV at 0.020.
- **E19, gap 1:**
  - 36 eligible stayers score 0.806 [0.771, 0.839] (F1 0.804), against 0.854 for the same pairs on T1 in
    the same season. The mean drop is 0.048.
  - VER–PER across the 2022 regulation change: 0.767 against 0.829, a 0.062 drop, about the average.
  - The largest drops are BOT/ZHO 2023 (0.148) and LAT/RUS 2021 (0.125).
  - A rough comparison only, since the models and pairs differ: a pair trained on its own previous
    season keeps most of its accuracy, while a first-time pairing loses much more. So most of Q3's loss
    comes from the new pairing, not from the season that passed.

## 2026-11-11: E04's clean-air and Q rows under E05 and E06 (T06 step 5)
- `copy_split` now takes E04 as a source too (897d9a3), so E05 and E06 list every deep model. That adds 30
  rows on full data and 20 on the pilot. They are copies, so they keep E04's stamps, and no old row moved.
- **R clean air / Q, single-lap:**
  - GRU 0.943 / 0.872;
  - LSTM 0.935 / 0.863;
  - CNN (seed 0) 0.929 / 0.861;
  - M1b 0.913 / 0.848;
  - M2 uncapped 0.910 / 0.840;
  - M2 capped 0.895 / 0.829.
- The order of the models is the same on clean-air laps and on Q laps as on all R laps. The GRU leads
  on all three.

## 2026-11-11: the CNN with pace and corner features on full data (T03b steps 2–3, T06 step 4)
- Run from e0bd4bb (`runs/chain_t03b_full.sh`, 20:53–22:50): E07 `all_pace` took 66 min, E08 `all_zf` 51 min,
  5 folds each at seed 0, E03's recipe. Both summaries carry e0bd4bb, clean: they were scored before the
  T11/T14/T16 code went onto main.
- **R single [95% CI] / Q single / R clean air:**

  | CNN | R | Q | R clean air |
  |---|---|---|---|
  | plain (E03, seed 0; mean of 3 seeds) | 0.930; 0.932 ± 0.002 | 0.861 | 0.929 |
  | + pace (`all_pace`) | 0.937 [0.930, 0.944] | 0.864 | 0.936 |
  | + corner features (`all_zf`) | 0.939 [0.932, 0.946] | 0.862 | 0.939 |

  - The order matches the classical models' and the pilot's: pace adds a little, corner features a
    little more.
  - Against the 3-seed mean, the gains are +0.5 and +0.7 points. That's more than the seeds' SD (0.002),
    but these are one seed each, so the report says "small".
  - The CNN already sees speed along the whole lap, so stating lap time adds little, as T03b expected.
  - Q gains nothing.
- `60_tables.py --mid` rebuilt `report/midterm/tables.md` from `summary.csv`.
  - Table 1 now lists the GRU, the LSTM and both M2 runs, plus a macro-F1 column.
  - Every cell of Table 2 holds a number or an explicit "n/a".
  - The file also gains the per-pair macro-F1 section from T02.
  - Checked against the committed version, row by row. Every old number is unchanged except one: the
    pedals-only CNN cell is now the mean of 3 seeds, 0.851 ± 0.011, where it was seed 0's 0.844. E07
    `stb` seeds 1–2 ran on 11 Nov.
  - Two rows were renamed: M2 now says which of its two runs it is, and the lap-time row says its C1-LR
    column is C0.

## 2026-11-12: the main RNN is the GRU, and the no-stem LSTM gets its 5-fold run (Aakarsh)
Two questions left open on 10 Nov, decided by Aakarsh at 02:10 on 12 Nov.
- **Main RNN: the GRU.** It gets seeds 1–2 in T25, and the optional E16 run and learning curve.
  - T05's rule, fold 0's validation circuits, gave the LSTM by 0.002 (0.9378 against 0.9359). That's
    far inside the 0.005 noise band.
  - The mean over all 5 folds' validation circuits gives the GRU, 0.948 against 0.942, ahead in 4 of the
    5 folds. That's still validation data only, so it's allowed by AGENTS rule 9; it's just 5× the
    evidence.
  - The GRU also has the best T1 test score (0.943), but that played no part in the choice.
- **The LSTM with no stem (all 1024 steps) gets its 5-fold run.**
  - It was 0.006 above the stem-4 LSTM on fold-0 validation, just past the 0.005 band, at 3.3× the time
    per epoch. The tuning rule says a setting outside the band gets the full run, so we follow it.
  - It's a new E04 variant, `all_stem1` (18e6926), so the stem-4 files stay as they are.
  - It runs in `runs/chain_rnn_extra.sh` after E11 (about 4.5 h), followed by the GRU's E16.
  - Table 1 then shows both LSTM rows. Which one is "the LSTM" is decided by the 5-fold validation mean,
    the same way as the main RNN, never by test.
  - The GRU never had a stem-1 check. The report says so next to the LSTM's no-stem row.

## 2026-11-11: Q2, unseen circuit and future season (T11, E16)
- Code 2a285c9 and 4c034ba. Run in `runs/chain_t11_t14.sh` from 42cc0d5 (pilot) and d899f90 (full),
  22:53–23:33. The pilot and full stamps differ only by V4 commits that don't touch E16's code.
- **The scored set:** T1's scored laps of 2024–25 whose two drivers each have ≥ 200 clean R+S training
  laps from 2018–23 in that fold, and are linked in the 2018–23 teammate graph (`scored_laps(t2a=...)`).
  - Two checks confirm that cutting T1's set equals the spec's set. First, no 2024–25 pair-season passes
    the 200-lap and graph tests but fails T1's 100-lap rule. Second, no pair-season passes in some folds
    and fails in others.
  - Full data: 15 pair-seasons, 28,682 R laps. The dropped 2024–25 pairs all involve a rookie (ANT, BEA,
    BOR, COL, DOO, HAD) or LAW, who has under 200 laps before 2024.
- **Training:** 2018–23 laps of T1's training circuits; early stopping and C2's λ on 2018–23 laps of the
  validation circuits (λ = 0, the same as E02). The T1 side ("on the same laps") is E02's and E03's
  prediction files restricted to these laps, filed as `style_t1` / `all_t1`.
- **Full data, single-lap [95% CI] / same-lap pairs / macro-F1:**

  | | T2a (never saw the season or circuit) | T1 on the same laps | drop |
  |---|---|---|---|
  | M1 (CNN), R | 0.871 [0.856, 0.886] / 0.963 / 0.869 | 0.953 / 0.993 / 0.953 | 0.082 |
  | C2, R | 0.751 [0.741, 0.761] / 0.858 / 0.744 | 0.826 / 0.914 / 0.825 | 0.075 |
  | M1, Q | 0.789 / 0.897 | 0.844 / 0.926 | 0.055 |
  | C2, Q | 0.700 / 0.795 | 0.752 / 0.826 | 0.052 |

  - Both models still tell the teammates apart in a season they never saw, at a circuit they never saw.
    The CNN does so on 87% of single laps and 96% of same-lap pairs.
  - Both lose 7–8 points against a model that has seen the season.
- **Why the drop isn't the season alone:**
  - The T2a models train on about two thirds of the laps (65–70k against 97k per fold).
  - Some scored pairs are also first-time pairings in their season (e.g. HAM–LEC, ALB–SAI and TSU–VER
    2025). E17 shows those are harder on their own.
  - So the report gives the drop as an upper bound on what a new season costs.
- **Pilot** (only 2023 to train on; the pilot CNN's T1 files are on machine B, so M1 has no T1 row there):
  C2 0.745 against 0.797, M1 0.848.
- `results/tables/E16.md` is written by the `60_tables.py` step at the end of the night's chain. Running it
  now would stop on E11, whose folds aren't all done.

## 2026-11-12: Q6, does a driver's style drift? (T19, E27)
- Code 41429c3 (`70_questions.py --exp E27`). Run on the pilot and on full data at 02:58, at 2 threads beside
  E11. It takes about a minute, all per-pair C1-LR scored with `evaluate.pair_table`.
- **(a) Within a season.** 81 pair-seasons qualify (≥ 8 races in which both drivers have ≥ 10 clean R laps);
  all 81 are scored.
  - Training on odd races and testing on even ones (and back) beats training on one half of the season
    and testing on the other.
  - Drift = interleaved − time-gapped = **+0.026 [+0.017, +0.035]**. It's positive in 63 of 81 pair-seasons
    (sign test p < 0.001). Mean accuracy: forward 0.833, backward 0.842, interleaved 0.863.
  - Forward and backward lose about the same, so it's change over the season, not a learning effect in
    one direction.
  - Caveat for the report: the car develops over a season too (upgrades), so this says the lap-feature
    signature that separates two teammates shifts over a season. It doesn't say the drivers alone
    changed.
- **(b) Across years, pairs that stay together.** 50 of the 52 (pair, k) cases are scored.
  - The two that aren't are HUL/STR 2020→2022 and LAW/TSU 2023→2024. HUL and LAW drove only a few races
    in the training year, under E28's 250 laps per driver per fold.
  - Retention (accuracy ÷ E28's same-season accuracy):

    | k | pairs | retention [95% CI] | across 2021→2022 |
    |---|---|---|---|
    | 1 | 35 | 0.925 [0.906, 0.943] | 6, retention 0.924 |
    | 2 | 12 | 0.905 [0.867, 0.937] | 2, retention 0.917 |
    | 3 | 3 | 0.926 [0.921, 0.931] | 2, retention 0.924 |

  - A model from an earlier season keeps about 92% of the separation, and it doesn't fall further with k.
  - The 2022 regulation change costs nothing extra.
  - So the within-season shift in (a) doesn't build up across years. E19, with every lap and C1-LR, lost
    5 points at k = 1, which agrees.
- **(c) Same driver, or same car?** Profiles are driver-seasons with ≥ 200 clean R laps; 29 drivers have
  ≥ 2 seasons.
  - Self-similarity minus teammate similarity is **+0.117 [+0.033, +0.194]**. Self beats car for 20 of 29
    drivers (sign test p = 0.061), and for 11 of the 17 who changed teams.
  - The bootstrap CI excludes 0, but the sign test misses 0.05. The report calls it suggestive: a
    driver's profile is a little more like their own other seasons than like their teammate's.
  - The pilot (3 seasons) gives 20 of 21, but with mostly the same cars.
  - F19 shows VER, LEC, HAM, NOR, ALO and RUS. NOR (self 0.38, teammate 0.67) and RUS (0.39 against
    0.42) go the other way.
  - The M5 view of (c) waits for T22, which sits below the cut line.

## 2026-11-12: single-corner accuracy and readable differences (T17, E21)
- Code c3366ec and 6d57515 (`50_attribution.py --exp E21`). It needs only the zone features, so it doesn't wait
  for T16's E03 checkpoints. Run on the pilot and on full data at 2 threads beside E11. E22 and F3 (agreement
  with integrated gradients) wait for T16; F24 (the zone-feature figure) is still to do.
- **Single-zone accuracy** (C1-LR per pair-season on one sample per (lap, braking zone), the 10 F-zone
  features centred by (session, zone); each test zone scored on its own, ≥ 10 laps a driver):
  - 11,518 (pair-season, circuit, zone) cells from 87 pair-seasons;
  - median **0.716** (IQR 0.588–0.851); 73% of zones reach 0.60 and 54% reach 0.70;
  - pilot: median 0.690 over 3,637 cells.
  - So one braking zone alone tells the teammates apart on most corners, but well below the whole lap
    (C1-LR 0.884 on the lap-mean zone features, E08).
  - The best zone per (pair-season, circuit) gets 0.900. But it's the best of about 8, picked on the test
    laps, so the table calls it biased upward and gives the median zone as the fair number.
- **Readable differences** (`E21_differences.md`): A − B means over clean R laps with Welch's t.
  - Apex speed and throttle-on read plausibly. For example, "PER carries 7.5 ± 0.3 km/h less apex speed
    than VER through Singapore T11 (2024)" and "GAS is back on the throttle 8.9 ± 0.7 m earlier than VER
    out of Sakhir T8 (2019)".
  - The braking list is led by 120–170 m gaps. They're consistent from lap to lap (SE 3–8 m), so they're
    real in the data, but the brake channel is on/off. "Starts braking" means the start of the last
    continuous brake-on run, so a light early touch that runs into the main braking counts. The table
    says so.
  - Zones where a driver's median onset is beyond 200 m are left out of the ranking (215 cells). There
    the run reaches back into the previous corner.
- **A data issue found on the way:** in 16 of 6,581 driver-sessions, the zone windows sit at the wrong
  corners. More than 25% of their clean (lap, zone) samples have an apex speed more than 25% off the
  field's median for that zone.
  - RUS at 2023_13_R (Zandvoort): 75% of samples, e.g. 200 km/h where the field has 105.
  - 15 drivers at 2020_01_R (Austria R1).
  - E21 leaves them out and lists them. They may also mean those laps' 1024-point grids are shifted
    along the lap, which would only add noise to the T1 models.
  - **Open:** check the raw distance alignment for those two sessions (B3b) before T26; nothing else
    has been changed.

## 2026-11-12: masked-reconstruction pretraining (T14, E11)
- Code 4dcc5b1 (`30_ssl.py --exp E11`). Run in `chain_t11_t14.sh`: the pilot 23:33–01:11; full-data fold 0
  01:11–02:17; folds 1–4 02:17–08:13, after the chain's check that fold 0's loss had fallen.
  - Pretraining took 178–267 s per epoch on 123–132k relaxed R/Q/S laps per fold, about 60–90 min per fold.
    That's more than PLAN's ~2 min per epoch: E15, E21 and E27 ran at 1–2 threads alongside. It was
    20 epochs, as the PLAN says.
  - The summary is stamped 05cb656. Nothing E11 runs changed between 4dcc5b1 and 05cb656.
- **The reconstruction loss falls in every fold** (T14's check): 0.444, 0.449, 0.455, 0.443, 0.434 in the
  first epoch, down to 0.338, 0.341, 0.346, 0.337, 0.333 in the 20th.
- **T1, R single [95% CI] / same-lap pairs / Q single:**

  | | R | Q | R clean air |
  |---|---|---|---|
  | M4 fine-tuned (pretrained trunk, B13 recipe, lr 5e-4) | 0.915 [0.899, 0.929] / 0.975 | 0.837 | 0.913 |
  | M4 probe (C2 on the frozen 128-d pooled trunk) | 0.690 [0.674, 0.705] / 0.861 | 0.622 | 0.688 |
  | M1 from scratch (E03, 3 seeds) | 0.932 ± 0.002 / 0.987 | 0.863 | 0.931 |

  - With every label available, pretraining doesn't help: fine-tuning ends 1.7 points below the CNN
    trained from scratch, at one seed.
  - Fold 0's fine-tune stopped after 3 epochs with its best at epoch 1 (validation 0.888, against
    0.92–0.95 in folds 1–4). That's the same early-stopping rule as every model (patience 2), so it
    stays, but it pulls the mean down.
  - The frozen trunk alone carries real driver information without ever seeing a label (0.690, 0.86 on
    same-lap pairs), but far less than supervised training. λ = 1e-5 in every fold, picked on validation.
  - Whether pretraining helps when labels are scarce is E12's question (T15). That code is ready and
    queued in `runs/chain_e12.sh`, after the RNN extras.
- **Pilot:** fine-tuned 0.927 (the pilot CNN gets 0.924), probe 0.747.

## 2026-11-12: nearest neighbours and DTW windows on T2b (T20, E15), and an exact faster DTW
- Code 0bde08f (`10_classical.py --exp E15`, `f1style/dtw.py`, `tests/test_dtw.py`). Run on the pilot at 02:55
  and on full data 02:58–04:31, on one core at low priority beside E11.
- **A faster DTW, the same to the bit (AGENTS rule 3).**
  - B8 as printed allocates and fills a whole (pairs × L + 1) array with inf at every step i. At 1024
    points and ~12k lap pairs per row, that's about 100 GB of memory writes per call: 20 s even at w = 0,
    60 s at w = 50. The 1024-point sweep alone would have taken about 17 h.
  - `dtw_all` keeps B8's recurrence, but sweeps the anti-diagonals, whose cells don't depend on each
    other. Every cell gets the same operands in the same order.
  - `tests/test_dtw.py` checks it against `dtw_all_b8` (B8 as printed, kept in the file) with
    `np.array_equal`, for 30, 200 and 1024 points and windows up to and past L. G4's "w = 0 is squared
    Euclidean" still holds.
  - The whole sweep now takes about 25 s per row. B8 feeds nothing else, so no other result moves.
  - `dtw_all_multi` (P4.5 step 4, dependent DTW) is the same recurrence, with step costs summed over
    channels.
- **Full data:** 403 of the 450 T2b rows are scored. The other 47 have < 20 laps for a driver on the y + 1
  side, or a missing side.

  | | w = 0 (Euclidean) | ±25 m | ±50 m | ±125 m | ±250 m |
  |---|---|---|---|---|---|
  | speed, 200 points | 0.611 [0.592, 0.630] | 0.604 | 0.593 | 0.572 | 0.562 [0.550, 0.575] |
  | speed, 1024 points | 0.612 [0.593, 0.630] | 0.610 | 0.596 | 0.573 | 0.561 [0.551, 0.573] |
  | speed + throttle + brake, 200 points | 0.672 [0.651, 0.695] | | | | 0.649 [0.635, 0.667] |

  - Warping never helps, and every extra metre of window costs accuracy. Where things happen on the lap
    is part of the signal, so lining laps up throws it away.
  - The 1024-point grid gives the same curve as 200 points.
  - A nearest-neighbour probe on raw traces stays far below the trained models, even with throttle and
    brake added (0.67 against M1's 0.87 on a new season and circuit in E16, which is a harder split).
- **Pilot against the PLAN's v1 numbers:** speed at 200 points goes 0.617 → 0.571 (159 rows), where v1
  had 0.572 → 0.549 (157 pair-circuits).
  - The shape matches; the level is about 4.5 points higher.
  - A check on the same rows: centring each session on the two drivers' own mean lap (P4.5 step 2, what
    the code does) gives 0.617; centring on the whole field's mean lap gives 0.601; no centring gives
    0.587.
  - So about 1.6 points come from the centring the card asks for. The rest is probably v1's older lap
    table and pair list (157 rows against 159); the probe's code isn't in the repo.
  - No tolerance is stated for this reference, and the finding it was quoted for (warping hurts)
    reproduces, so I ran the full data.

## 2026-11-12: three corrections and one question for the humans (morning check)
- **E11: no gain, not worse.** Per fold, M4 fine-tuned minus E03 seed 0 is −0.057, −0.001, +0.008, −0.012,
  +0.002 (R single, from the prediction files).
  - The whole 1.7-point gap is fold 0, whose fine-tune stopped at epoch 3 with its best at epoch 1.
  - Folds 1–4 are level with the CNN trained from scratch.
  - So the report says pretraining brings no gain at full data, not that it hurts.
- **The misaligned zone windows (E21 entry) aren't just noise.** They shift a whole driver's grid for one
  race, which is systematic for that pair at that race.
  - E03 gets 0.971 on HAM–RUS at 2023 Zandvoort, against a median of 0.94 over their other circuits. A
    shifted RUS may be easier to tell from HAM, so the misalignment could inflate accuracy there.
  - At 2020_01_R, 15 of about 20 drivers are flagged. That points at that session's zone positions or field
    median, not the drivers.
  - Still open: check the raw distance alignment for both sessions (B3b) before T26.
- **Cost rows measured with other jobs running.** E11's `pre_sec_per_epoch` (178–267 s) and the fine-tunes'
  `sec_per_epoch` were measured while E15, E21 and E27 ran at 1–2 threads beside them. T21's cost table
  (E24) should re-time E11's pretraining on a quiet laptop.
  - From now on nothing runs beside the no-stem LSTM and the GRU, because the no-stem decision rests on
    their time per epoch.
- **For Aakarsh and Neel: E12's step budget.**
  - E12 trains M1 and M4-ft with the same recipe at every k (≤ 15 epochs, patience 2). At k = 10 an epoch
    is a handful of batches of 256, so the CNN gets at most ~100 gradient steps, against ~380 per epoch on
    the full set. C2 and the probe are fitted to convergence at every k.
  - The curves' crossing point could then measure the step budget, not data efficiency.
  - `runs/chain_e12.sh` now runs only the pilot (after the RNN extras). Its `E12_folds.csv` will show
    whether the small-k CNNs stop within a few epochs or hit 15 still improving.
  - **Proposal**, if they do: give every k the same number of gradient steps (e.g. as many epochs as
    E03's full-data best epoch × 97k / n_train, capped), still with early stopping on the full validation
    set.
  - Deciding this changes P7.2's recipe, so it's for the humans (AGENTS rule 1). The full E12 run waits
    for it.
- **There are three test files now** (`tests/test_dtw.py` since 0bde08f). AGENTS.md rule 5 and CLAUDE.md
  said "both test files"; both now say every file in `tests/`.

## 2026-11-12: T01 can run now; its measuring run, and the session results added to it
- **Sign-in.** Aakarsh signed in with `python -m fastf1 auth f1tv --authenticate --method password`, in
  his own terminal, so the password never went through an agent. The password method sends it straight to
  F1's own login (`id.formula1.com`); the browser method goes through a page run by the FastF1 developers,
  so we don't use it. Only the token is kept, in `~/.local/share/fastf1/f1auth_token.json` (mode 600,
  outside the repo, about four days). `--status` says the subscription is active.
- **Measuring run** (`01_download.py --what extra --quick`): 3 of 3 sessions ok, **6 calls each** (the
  failed tries of 11 Nov cost 10).
  - All three have `Rainfall` and `TrackTemp`. There's one weather row a minute (111, 72 and 75 rows)
    and 55, 24 and 53 race-control messages.
  - So the full fetch is about 369 × 6 ≈ 2,200 calls, about 6.5 h at 350 calls an hour.
- **Added: the session results.** `Session.load` always fetches them, whatever the flags, and P1.2 didn't
  keep them. So `fetch_extra` now saves `results` in the same `_wx.pkl`: grid position, finishing
  position, status (finished, or the retirement reason), Q1–Q3 times and points, 20 rows a session.
  - The measuring run above already included them and still cost 6 calls each, so they're free.
  - `wx_manifest.csv` gets an `n_results` column.
- **For T08: `rained` is loose.** It means any `Rainfall` sample in the session's weather, and the weather
  covers more than the laps.
  - 2018_01_R comes out `rained=True` because of 5 samples in minutes 107–111 of the feed, after the
    race. Every lap was on slicks.
  - So T08's wet label must use the rain samples inside each lap's time window, not this flag.
- **Load.** The fetch runs beside the LSTM all_stem1 run (and later the GRU E16 run). It spends most of
  its time waiting for the call budget, and it uses at most one core of 22, so it shouldn't move their
  seconds per epoch much. Those cost rows are flagged as measured with the fetch running all the same.

## 2026-11-12: the no-stem LSTM (E04 `all_stem1`), 5 folds
- **Result.** R single 0.939 [0.932, 0.946], pairs 0.984; Q single 0.862. The stem-4 LSTM has 0.935 and
  0.863, and the GRU 0.943 and 0.872.
- **"The LSTM" for Table 1 is the no-stem one, by the 12 Nov rule** (the 5-fold validation mean, never
  test). It has 0.9429, against 0.9415 for the stem-4 LSTM.
  - The gap is 0.0014, far inside the 0.005 noise band. So the honest reading is that the stem costs the
    LSTM nothing measurable, while dropping it costs 3.8× the time per epoch (≈ 340 s against 89 s) and
    4× the inference time (1.1–1.3 ms against 0.27 ms a lap).
  - The GRU (0.948 validation, stem 4) stays the main RNN.
  - Table 1 shows both LSTM rows, as decided on 12 Nov. The row is added to `60_tables.py` separately.
- **Fold 1's time per epoch is wrong in `E04_folds.csv`** (839.9 s). Its epoch 6 includes the 56-minute
  pause while Aakarsh was unplugged (10:02–10:58, `runs/power_guard.log`).
  - Taken from the log's per-epoch times without that epoch, fold 1 is about 358 s.
  - T21's cost table must use those times, not the CSV's mean. Folds 0 and 2–4 are 375, 332, 355 and 337 s.
  - These rows were also measured with the T01 fetch running (from 11:16), which used at most one core of
    22.

## 2026-11-12: the GRU on T2a (E16)
- R single 0.861 [0.845, 0.876], pairs 0.945; Q 0.805. The same GRU with T1's training on the same laps
  (`all_t1`) gets 0.957. So the gap is 0.096, against 0.082 for the CNN (0.871 against 0.953).
- The GRU loses a little more than the CNN when both the circuit and the season are new, but it's the same
  picture. Every caveat of the 11 Nov E16 entry holds: fewer training laps, and some pairs new.

## 2026-11-12: E12's step budget, decided by the pilot (Aakarsh)
- Aakarsh chose "let the pilot decide". The rule was fixed at 14:30, before the pilot's numbers existed:
  - **Switch if** at k = 10, 25 or 50, most of the folds of M1, or of M4-ft, run all 15 epochs with the
    best epoch in the last two (14 or 15), i.e. stopped by the cap while still improving.
  - **Equal updates** then means the same number of gradient steps at every k. Validation is checked every
    380 steps (one full-data epoch of E03), with the same 15-check cap and patience of 2 checks. A small k
    just cycles through its laps more often.
  - **Otherwise** P7.2's recipe stays as written.
- With equal updates, the pilot is rerun under the new recipe before the full run (AGENTS rule 4).

## 2026-11-12: two laptops at once, with no shared code files (Aakarsh)
- From about 15:00 Neel's laptop (machine B) works from `docs/NEEL_TASKS.md`:
  - T16 (E20);
  - T17's E22 and F3;
  - T22 (E13).
  - T24 was considered and left out: it needs team labels in `data_torch.py` and a scorer in `evaluate.py`,
    which are machine A's.
- **Why these.** T16 and T22 start from E03's checkpoints, which exist only on machine B. Every other open
  item above the cut line waits on machine A's data (T01: T08–T10, T13, T18) or its runs (T15, then T21).
- **No code conflicts.** NEEL_TASKS.md lists the code files machine B may edit:
  - `50_attribution.py`, `attribution.py`, and the new `metric.py` and `31_metric.py`.
  - Machine A edits none of them while that file has open items.
- **Shared result files.** `.gitattributes` sets `merge=union` on `results/summary.csv`,
  `results/summary_inputs.json` and `docs/decisions.md`, so concurrent appends survive
  `git pull --rebase`. This was tested on a scratch repo: one side's row deletion plus both sides' appends
  merged cleanly.
  - The same goes for their `results/pilot/` copies.
  - Union can keep two versions of one line, so the new `tests/test_results_files.py` fails on a duplicate
    summary key, a duplicate key in summary_inputs.json (which `json.load` would accept silently), or
    conflict markers. Both laptops run it before every push.
  - Machine B doesn't run `60_tables.py` and doesn't edit TODO.md. Its status lives in NEEL_TASKS.md, and
    machine A copies it over.
- **One exception to AGENTS rule 11.** E13's 10-NN accuracy and mAP go in machine B's new
  `f1style/metric.py`, written to summary.csv through `evaluate._save_rows`, because `evaluate.py` has no
  retrieval metrics yet (PLAN §4.1 lists one, but it was never written). Machine A may move them into
  `evaluate.py` later.

## 2026-11-12, 14:55: E12's rule gets a second arm, still before the pilot's numbers are read
- The 14:30 rule only catches a CNN that is stopped by the 15-epoch cap while still improving. At k = 10 an
  epoch is a handful of batches, so patience 2 can also stop a run after only a few dozen steps. That's the
  same step-budget problem, only worse, and the 14:30 rule would have filed it under "plan stays".
- **Second arm: also switch if** at k = 10, 25 or 50, most of the folds of M1, or of M4-ft, stop by patience
  having taken fewer gradient steps in all than one epoch of the same run's k = all model.
  - Steps = epochs × ⌈n_train / 256⌉, from `E12_folds.csv`.
  - One k = all epoch is ~380 steps on the full data, and fewer on the pilot.
- The equal-updates recipe uses that same yardstick: check validation every (steps of one k = all epoch).
- The pilot's `E12_folds.csv` hadn't been opened when this was written.

## 2026-11-12: E12's pilot under P7.2's recipe, and the rule says switch to equal updates
- The pilot ran 14:07–15:05 (`results/pilot/tables/E12_curves.md`, `E12_folds.csv`, committed as the
  first attempt).
  - R single at k = 10 / 25 / 50 / 100 / 200 / all:
    - M1: 0.758 / 0.767 / 0.823 / 0.851 / 0.896 / 0.924;
    - M4-ft: 0.607 / 0.840 / 0.860 / 0.902 / 0.914 / 0.927;
    - C2: 0.768 / 0.802 / 0.818 / 0.827 / 0.830 / 0.834.
- **The rule of 14:30 and 14:55, applied as written.** On the pilot one k = all epoch is 112–132 steps (E03
  pilot folds).

  | model | k | capped and still improving | stopped by patience in < one k = all epoch |
  |---|---|---|---|
  | M1 | 10 | 0/5 | **5/5** (24–42 steps) |
  | M1 | 25 | 0/5 | **5/5** (28–77 steps) |
  | M1 | 50 | 0/5 | **5/5** (56–130 steps) |
  | M4-ft | 10 | **4/5** (45 steps, best at epoch 15) | 1/5 |
  | M4-ft | 25 | **3/5** (105 steps) | 0/5 |
  | M4-ft | 50 | 0/5 | 0/5 |

  - Both arms fire: M1's first arm at k = 10, 25 and 50, and M4-ft's at k = 10 and 25.
  - So the small-k CNNs were under-trained in both ways. M1 gave up after a few dozen steps, and M4-ft was
    still improving when the cap stopped it.
  - The pilot's M4-ft dip at k = 10 (0.607, below the probe's 0.647) is that cap at work, not a data effect.
- **So E12 switches to equal updates.** Validation is checked every S steps, where S is one k = all epoch of
  the same fold (⌈n_train(all) / 256⌉). The cap is 15 checks and the patience 2 checks, for M1 and M4-ft at
  every k.
  - At k = all that is exactly P7.2's recipe, so the k = all points (copies of E03 and E11) stand.
  - C2 and the probe are fitted to convergence and don't change.
- **Next.** The change goes in `train.py` as an option whose default leaves every other run bitwise
  unchanged, then `--quick`, then the pilot again (M1 and M4-ft only), then the full run.
  - The first pilot's M1/M4-ft prediction files move to `runs/E12_pilot_v1/` (pilot predictions aren't
    committed). Their summary rows are in this commit.

## 2026-11-12: E12's pilot again, with equal updates
- Ran 15:14–17:21 at ec41fdf, with T01's fetch running alongside. Only M1 and M4-ft at k < all were rerun.
  C2, the probe and the k = all points (copies of E03 and E11) are unchanged.
- R single at k = 10 / 25 / 50 / 100 / 200 / all (first attempt in brackets):
  - M1: 0.843 / 0.906 / 0.928 / 0.939 / 0.937 / 0.924 (0.758 / 0.767 / 0.823 / 0.851 / 0.896);
  - M4-ft: 0.805 / 0.881 / 0.910 / 0.921 / 0.932 / 0.927 (0.607 / 0.840 / 0.860 / 0.902 / 0.914).
- **The rule's two checks, again:**
  - No run stopped by patience inside one k = all epoch. The fewest steps were 336 (M1, k = 10, fold 1),
    against 112–132 steps for one epoch.
  - One run hit the 15-check cap: M4-ft, k = 200, fold 2, whose best check was the 14th of 15. None did at
    k ≤ 50.
  - So the step budget no longer decides the small-k points.
- **M1 at k = 100 and 200 tests above its k = all point** (0.939 and 0.937 against 0.924). Validation reads
  it as a plateau, not a drop: mean best validation accuracy 0.930 at k = 100, 0.931 at k = 200, 0.929 at
  all. With one seed, we read the pilot as flat from k ≈ 100 on, not as "less data is better".
- **M4-ft is below M1 at every k up to 200 on the pilot** (−0.038 at k = 10, −0.005 at k = 200). So on the
  pilot, pretraining doesn't buy data efficiency. The full run decides it.
- Cost: small k now trains about as long as k = all. M1 and M4-ft at k < all took 7383 s of training on the
  pilot.
- The full run started at 17:21 and should take ~9 h. Its first folds overlap the fetch, so their seconds are
  a little high.
- **Correction, same day:** "no run stopped by patience inside one k = all epoch" can't fail under equal
  updates. Validation runs every S steps and patience is 2, so the earliest stop is after 3 checks (3S steps).
  The real evidence that the step budget no longer decides is the cap count: 1 run of 50 (M4-ft, k = 200,
  fold 2).

## 2026-11-12: the grid alignment check (E21's open item), and a proposal for T26
- `scripts/02_grid_check.py` measures it without changing anything (`results/tables/grid_shift.md`, `.csv`).
  - For every clean lap, it finds the circular shift that best lines its speed trace up with its session's
    median trace (cross-correlation on the 1024 grid).
  - Per driver-session, it reports the shift of the mean trace, the spread of the per-lap shifts, and the
    correlation after shifting.
  - A driver-session is flagged at |shift| > 8 points (~35 m), r after the shift < 0.95, or a per-lap spread
    > 8 points.
- **32 driver-sessions in 5 sessions, 1,126 clean laps (0.75%).** The median driver-session has r 0.999
  after the shift.

  | session | what | clean laps |
  |---|---|---|
  | 2020_01_R (Austria R1) | every driver's clock drifts during the race: about −330 points on laps 3–5, about 0 on lap 8, then up to about +100 points (~420 m, ~4–5 s) from lap 35. Each lap still matches the Styria race a week later, at r ≈ 0.99 after its own shift | 532 (the whole session) |
  | 2019_18_R (Mexico) | 9 of 20 drivers shifted by a constant 10 points (~44 m) | 507 |
  | 2023_13_R (Zandvoort) | RUS shifted by a constant 43 points (~178 m); r 0.999 after the shift | 38 |
  | 2021_02_R (Imola) | OCO shifted by 16 points | 23 |
  | 2018_04_R (Baku) | STR shifted by 11 points | 26 |

  - E21's 16 (RUS at Zandvoort and 15 drivers at 2020_01_R) are inside this list.
  - Mexico 2019, OCO and STR are new. Their shifts are constant and smaller (about 44–77 m). E21's test only
    flags apex speeds more than 25% off the field, and the ±50 m apex search absorbs part of a shift that
    size. That's the likely reason E21 missed them; it wasn't checked further.
- **What it means:**
  - A constant shift rotates every lap of that driver the same way. A CNN pools over position and partly
    absorbs it, but it's systematic for that driver at that race, so it can make teammates easier or
    harder to tell apart there (E21 entry: HAM–RUS 0.971 at Zandvoort).
  - The drift at 2020_01_R makes that whole session noise for every grid-based model. The lap-level
    features (C1) don't use position along the lap, so they're unaffected.
- **Proposal, for us to decide** (AGENTS rule 1: the input definition is fixed, so nothing has changed):
  1. Keep the frozen data for every result. A fix means a per-lap re-alignment in B3b and rerunning every
     experiment, all for 0.75% of the clean laps.
  2. In T26, add one sensitivity line to the main table: each main model's R single and pairs accuracy with
     these 32 driver-sessions left out of scoring. It comes from the existing prediction files through
     `f1style.evaluate`, with no retraining. If a number moves by more than its CI, the report says so.
  3. E22 (machine B) keeps E21's 16 exclusions, so it stays comparable with E21. The longer list is for T26.

## 2026-11-12: T01's weather and messages fetch is complete; the 2026 manifest and fetch options
- **2018–25 extras:** ran 11:16–18:41 in `runs/fetch_chain.sh` at 350 calls/hour.
  - All 369 `ok` sessions are `ok` in `data/wx_manifest.csv`, and every one has non-empty weather with
    `Rainfall` and `TrackTemp`. The card asked for ≥ 95%.
  - 2,400 calls: 321 sessions took 6, the 47 sessions of 2022 (and one 2025) took 10, and 2 took 7. No
    failures, so there's no failure list.
  - It rained at some point in 86 sessions. The session results came in the same pass (19–20 rows per
    session, at no extra calls).
- **2026, P1.5 steps 1–2:** `00_manifest.py --season 2026` and `01_download.py --manifest
  data/manifest_2026.csv` (`--what telemetry` or `extra`).
  - The manifest holds the R/Q/S sessions that started before today (UTC): 46 sessions over 20 rounds
    (20 Q, 20 R, 6 S), up to São Paulo. It's written in the D1 schema, with in_pilot False and machine A.
    No split file is written.
  - FastF1's schedule has no Saudi Arabian round before 12 Nov. It lists round 16 as "Bahrain Grand Prix"
    at Kuala Lumpur, which is the Sepang race P11.5 calls the rain-hit race of 4 Oct, so the circuit key
    is Kuala Lumpur.
  - Two new circuits: Madrid and Kuala Lumpur, as PLAN P1.5 expected.
  - The 2026 weather outcomes go to `data/wx_manifest_2026.csv`, so neither 2018–25 manifest is touched;
    both files' modification times are unchanged.
  - The extras are fetched for 2026 too, because P11.5's Sepang case study needs the weather and E29's
    track-limit messages.
- `--quick` worked on both paths. 2026 R01 Q and R are `ok` (353 and 1,006 laps, 22 drivers, positions and
  corners, 11 and 13 calls), and their extras took 6 calls each.
- The remaining 44 sessions run in `runs/fetch2026_chain.sh` (telemetry, then extras, about 2.5 h), under
  the sign-in that's active until about 16 Nov.

## 2026-11-12: T08, lap weather, wet-clean laps and the condition label
- Code: `f1style/wet.py`, `scripts/02_weather.py`, `tests/test_wet.py`. The full run took 30 s, 18:48–18:49,
  with E12 running beside it. It writes only new files in `data/processed/`: `lap_weather.csv.gz`,
  `wet_laps.csv.gz`, `session_weather.csv`, `zone_features_wet.csv.gz` with `X_zone_wet.npy`, and
  `WEATHER_INFO.json`. `laps.csv.gz`, the zone files and `BUILD_INFO.json` are untouched.
- **Gates, checked in the script before anything is written:**
  - re-deriving §3.3's flags from the raw pkl laps reproduces `clean` on all 181,865 rows;
  - every clean lap is wet-clean;
  - in single-tyre-class sessions, `wet_clean == clean` and `push_k_wet == push_k`;
  - the zone features of 30 clean laps, recomputed by the new path, equal their `zone_features.csv.gz` rows
    exactly.
- **The card's checks:**
  - wet relaxed laps 9,705 (R 6,709, Q 2,418, S 578), as measured before;
  - wet-clean wet laps 5,737, between 2,593 (clean today) and 9,705. Wet-clean adds 3,144 laps, all on
    inters or wets. No slick lap is wet-clean without being clean;
  - 2019 German GP R 0 → 258, Canada 2024 R 0 → 355, Silverstone 2025 R 0 → 250. São Paulo 2024 (652) and
    Turkey 2020 (325) don't change, since they were wet all race;
  - rain = True on 35.8% of inter/wet laps and 2.3% of slick laps (3,922 slick laps in the rain);
  - sessions with no weather: 0. Laps with no weather: 53, all in 2020_01_R, the race whose car-data clock
    drifts (grid check, same day).
- **Rules, as decided here:**
  - **Condition label (TA question 4):** `wet` if the compound is INTERMEDIATE or WET, else `dry`. A slick
    lap in the rain stays `dry`, because the car is on dry tyres.
    - The rain flag is a weak proxy for a wet track. Inters run on a wet track after the rain has stopped,
      which is why only 36% of inter laps see a rain sample.
    - The clocks do line up: at Canada 2024 the rain samples sit on laps 0–9, which are all on inters, and
      at Silverstone 2024 every inter lap has rain.
  - **Missing or UNKNOWN compound** (735 laps): treated as slick, so §3.3 judges them as before. 88 of them
    are in sessions with wet laps (2022_07_R 32, 2025_13_R 53, and 3 in two Q sessions).
  - **Weather window:** the samples inside [t_start, t_end]. If none falls inside, which happens on 0.1% of
    laps (median age 12 s), the last earlier sample is used, but only if it's at most 180 s old; otherwise
    the lap gets NaN. 15 feeds end before the last lap, by at most 38 s.
  - **wet_clean's length check:** §3.3 step 5 is left as built. Its median comes from the clean laps, and a
    wet lap is as long as a dry one, so every relaxed lap already passed it.
  - **Temperature strata (T10):** each session's median track temperature over the samples inside its laps'
    span. The tertile edges over all 367 sessions, label-free, are **30.5 °C and 38.5 °C** (cool 122, mid
    118, hot 127 sessions; the medians run from 12.5 to 59.7 °C).
- **Why §3.3 throws the rain away:** `best` is the session's fastest lap, which in a drying race is on
  slicks. 107% of a slick lap is quicker than almost any inter lap, so nearly every wet lap fails `slow`.
  With `best` per tyre class, an inter lap is compared with the best inter lap.
- **Why the label isn't leakage:** the compound is in the timing data and the weather feed is the same for
  every car. Both are known while the lap is driven, at test time too, and neither says who the driver is.

## 2026-11-12, ~19:00: correction to the two-laptop entry: the retrieval metrics exist
- The 14:15 entry and `docs/NEEL_TASKS.md` §3 said `evaluate.py` had no retrieval metrics. That was wrong.
  `evaluate.retrieval_metrics` (10-NN accuracy and mAP, cosine similarity) has been there since 26 Oct, and
  `tests/test_evaluate.py` checks it.
- So there's no exception to AGENTS rule 11. Machine B calls `evaluate.retrieval_metrics` and only saves
  the rows through `evaluate._save_rows`. `metric.py` holds the embedding training only.
- NEEL_TASKS §3 is corrected. Neel hadn't pushed anything when it was fixed.

## 2026-11-12: the 2026 fetch is complete, so T01 is done
- `runs/fetch2026_chain.sh` ran 18:47–21:09: telemetry 18:47–20:21, then the weather and messages until 21:09,
  under `runs/power_guard2.sh`. The laptop was on battery 20:38–20:39; both guards paused their jobs and
  resumed them on mains.
- **Telemetry:** all 46 sessions of `data/manifest_2026.csv` are `ok`, with 32,476 laps and 552 calls. One
  failure: 2026 R09 R (British GP) raised FastF1's DataNotLoadedError on its first attempt and loaded on its
  second (1,113 laps, 13 calls).
- **Weather and messages:** all 46 are `ok` in `data/wx_manifest_2026.csv`, every one with weather (276
  calls).
  - Rain fell in 9 sessions: 2026_04_R, 05_Q, 12_S/Q/R, 16_R (the Sepang race P11.5 picks), 17_S, 20_Q and
    20_R.
- T01's done-when holds:
  - every 2018–25 `ok` session has its `_wx.pkl`, 100% of them with weather;
  - every 2026 row is `ok`;
  - no raw file is committed.
- The 2026 lap table (P1.5 step 3) is T13's.
## 2026-11-12, 19:15: E30 (T09) setup, fixed before any E30 number exists
- **The wet pool, recounted on wet-clean laps** (the card's counts were on relaxed laps), per T1 fold:

  | fold | dry training | wet training (sessions) | wet validation (sessions) | eligible wet test pair-seasons, R / Q |
  |---|---|---|---|---|
  | 0 | 94,951 | 3,469 (14) | 804 (3) | 16 / 0 |
  | 1 | 95,636 | 2,530 (13) | 308 (1) | 35 / 0 |
  | 2 | 96,035 | 4,794 (20) | 134 (1) | 7 / 0 |
  | 3 | 96,085 | 3,879 (16) | 571 (4) | 8 / 0 |
  | 4 | 99,631 | 4,075 (14) | 380 (2) | 15 / 0 |

  - **No wet Q pair-season reaches 10 wet-clean laps per driver**, so `Q_wet` has no eligible rows, and Q9
    is answered on race laps only.
  - Fold 0's wet validation, which picks `wet_ft`'s λ and the routed arm, is the largest (804 laps, 3
    sessions). Fold 2's is the thinnest (134 laps, one session), but it only stops training early, so the
    rule stays as it is.
- **The small arms get E12's equal updates** (decisions 12 Nov).
  - One pass over the wet pool is 10–19 batches, so B13's 15 passes would be at most 150–285 updates. That's
    less than one epoch of the dry model (S = ⌈n_dry / 256⌉ = 371–390 steps). E12's pilot showed what that
    budget does: the small runs stop or cap before they've learnt.
  - So `wet` and `dry_small` (M1) check validation every S steps, with S from the same fold's dry pool, a
    cap of 15 checks and patience 2. It's one recipe for both, which keeps Q9's same-size comparison fair.
  - `wet_ft` keeps the card's lr of 5e-4 and its 10-check cap, also at S steps per check.
  - `pooled` and `dry` are full-size, so they keep B13 as printed.
  - Cost: the three small arms now take minutes per check instead of seconds per epoch, about 1–1.5 h for
    all of them, instead of the card's "minutes each".
- **Fine-tuning uses the dry arm's normalisation:** the dry `LapData` statistics for M1, and the dry
  `StandardScaler` for C2, whose W starts from the dry W.
- **Centring** is per (session, condition): the mean over that condition's usable laps (clean dry, or
  wet-clean wet). A one-condition session's mean is its usual session mean, which the script checks.
- **Shared tables:** `60_tables.py` leaves E30 alone, as it does E28 and E17. `72_wet.py` writes E30's
  summary rows (splits R_dry, Q_dry, R_wet, Q_wet, R_all, Q_all) and `results/tables/E30.md`.
- **Gates in `72_wet.py`, run before anything is written:**
  - the E30 scored set restricted to clean laps equals T1's scored set, lap for lap, fold and split included;
  - a one-condition session's (session, condition) mean trace equals its session mean;
  - C2 through the script's own code, with clean laps, session centring and the same λ rule, reproduces
    E02's fold-0 prediction file exactly (pilot: max |diff| 0, λ 1e-5).
    - That gate first failed by up to 0.03 in s. The cause was memory layout, not logic: 10_classical fits
      the scaler on DataFrame slices (column-major), and a row-major array gives last-bit-different means.
      With λ near 0, L-BFGS amplifies that.
    - The script now slices DataFrames the same way, and the file matches exactly.
- **Dry run (fold 0 of the pilot, worktree, not committed):** every arm runs and every arm scores its
  domain exactly once, in 15 min at 4 threads beside E12.
- **The report half** (E30.md's questions 1–4) uses a new `evaluate.paired_diff`.
  - It gives a − b in single-lap accuracy, pairs and macro-F1, with one circuit bootstrap drawn for both
    arms, over the pair-seasons eligible in both. It's tested: a model against itself gives 0 [0, 0].
  - Q4 (wet laps by the wet arm against dry laps by `dry_small`) uses the same function on the two lap sets.
  - E28's measure 2, wet against dry: per team-session of a race with both conditions, with the same number
    of laps per driver in both conditions (≥ 15), because the distance grows with noise on fewer laps.

## 2026-11-12: the 2026 lap table (T13 step 1, P1.5 step 3)
- `02_build_dataset.py --season 2026` builds `data/manifest_2026.csv`'s 46 sessions with the same code as
  2018–25, in 24 s.
- **One change from P1.5's file names:** the files go to their own folder, `data/processed/2026/`, under the
  usual names (`laps.csv.gz`, `X_lap.npy`, `session_means.npz`, `BUILD_INFO.json`), instead of `_2026`
  suffixes next to the 2018–25 files.
  - Every loader then takes `proc("2026")` as it takes `proc("pilot")`, and `laps.py` needs no suffix
    option.
  - It also can't overwrite the frozen files by mistake.
- **Checks:**
  - 22,069 relaxed and 18,246 clean laps; R 15,076 clean, Q 1,319, S 1,851.
  - Clean laps per race: 2026 R01 has 778, exactly as P1.5 measured. The mean is 754 because of the wet
    races: R06 533, R11 386, Sepang (R16) 543, R20 614.
  - Every 2026 team maps in `LINEAGE`: Audi → SAU, Cadillac → CAD, Racing Bulls → RB2, and the rest as
    before.
  - 504 team-sessions and 13 pair-seasons, VER–HAD (`2026_RBR_HAD_VER`) among them.
  - No NaN in `X_lap`; `lap_uid` is unique.
- **E25's code** (`40_q3.py --exp E25`):
  - C2 and M1 train exactly as E17 does, on every clean R+S lap of 2018–25 (M1: E03's median best epoch;
    C2: λ = 0; full and car-agnostic variants).
  - They score 2026's clean R and Q laps. M1's 2026 inputs are centred on 2026's own session means
    (label-free, as m_s always is) and normalised with the training laps' statistics.
  - Quick run: 11 of the 13 2026 pair-seasons are eligible, 9 continuing and 2 first-time (VER–HAD, BOT–PER).
    The two Racing Bulls pairs with the rookie LIN have no 2018–25 laps for him.
  - `60_tables.py` leaves E25 alone, as it does E17.
- **VER–HAD and the other 2026 pairs (T13 step 3):** `10_classical.py --exp E01 --season 2026` runs E01's C0
  (lap time, pace3, pace_adj) and C1-LR within 2026, leave-one-circuit-out over the 20 circuits.
  - That's a different split from T1: the models have seen the same cars and drivers that season. So
    `E01_pace.md` gets it as a separate block, and F22 draws it with its own marker.
  - All 13 pair-seasons are eligible.
  - **HAD–VER 2026: pace gap +0.83 s a lap; C0 lap time 0.653 single-lap, pace3 0.657, pace_adj 0.639;
    C1-LR 0.762.** It's one of the few pairs where lap time alone does something, as with TSU–VER 2025
    (+1.01 s, 0.660) and GAS–VER 2019 (+0.88 s, 0.635) in T1. LAW–VER 2026 (+0.93 s) reaches 0.672, and 0.842
    with pace_adj.
  - The pairs with small gaps sit at 0.47–0.58 for C0, as in T1.

## 2026-11-12: T18 (E29), consistency, pace and a per-lap risk index
- Code: `f1style/risk.py` and `70_questions.py --exp E29`. The full run takes 94 s and writes
  `data/processed/lap_risk.csv.gz` (C, K and risk for all 151,100 clean laps), `results/tables/E29.md`,
  `E29_pole_laps.md` and `E29_team_sessions.csv`, and figures F16 and F17.
- **Questions 1 and 2** (faster = the lower median clean-air clean lap time in the team-session; ties left
  out of the shares; sign test over pair-seasons):
  - **sd_lap:** the faster driver is the steadier one in 45 of 81 pair-seasons (p = 0.37), ρ = 0.02
    [−0.04, 0.08]. So faster isn't more consistent in lap time.
  - **sd_corner:** 51 of 85 (p = 0.08), ρ = 0.06 [−0.01, 0.13]. At most a weak lean.
  - **K:** 35 of 82 (p = 0.22). 1,312 of the 2,780 team-sessions are ties, mostly both drivers at 0, so they
    were left out of the shares. The first run counted ties as "not lower" and showed a spurious 0.25 share.
  - **risk and C:** the faster driver has the higher value in 75 of 91 and 82 of 88 pair-seasons (p < 0.001),
    ρ −0.29 and −0.34. C is partly pace by construction (later braking and more apex speed are faster), as
    P11.2 says, which is why C, K and risk are all kept and reported.
- **Validation:**
  - **Track limits**, from the messages of every session (T18's change):
    - 2,563 deletion messages; 2,518 matched to a lap by driver and lap time; 2,199 of those laps are in the
      lap table.
    - **1,603 of them are clean laps.** §3.3's `deleted` flag reads FastF1's `Deleted` column, which FastF1
      fills from the race-control messages, and P1.2 loaded sessions with `messages=False`. So the flag
      rarely fired, and laps deleted for track limits sit in the clean set: 237 of 11,563 clean Q laps
      (2%), and 1,366 in R and S.
    - That's a known limitation now. AGENTS rule 1 keeps the lap filters frozen, so it's recorded, not
      changed. Any future rebuild should load messages, or use these matches.
  - **The test as specified fails:** within the same driver and Q session, a deleted lap has the higher risk
    with AUC 0.307 [0.245, 0.372], and 0.396 in R and S.
    - The reason is that most deleted laps that aren't clean are abandoned: in Q their median lap time is
      1.18 of the driver's best, since the driver knows the lap is gone, so their C is low.
    - The deleted laps driven at pace (clean) are no different: AUC of risk 0.497 [0.438, 0.550] in Q,
      0.437 in R and S. The race ones have a slightly lower C.
    - So the risk index doesn't pick out track-limit laps. The report says so.
  - **Pole laps:** the median pole lap ranks 5th of 18 Q3 clean laps by risk (168 sessions). The riskiest is
    VER at Canada 2023 (a wet Q).
- **Line margin: dropped**, after the check P11.2 asks for. One driver's lateral scatter along the longest
  straight was 0.22 m at Bahrain 2024 and 0.03 m at Monza 2023, but 1.08 m at Silverstone 2023 and 4.4 m at
  Spa 2022.
  - The 0.03 m is too small to be real driving lines. It suggests the position feed is snapped to a track
    model, so the data can't resolve a line to about 1 m.
  - On the curved straights, a straight-line fit can't separate the line from the curvature.
- F17 (C against K per driver, ≥ 1,000 clean laps): VER is highest on both; LEC and HAM have a high C with
  few corrections; ALO and GRO have the most corrections.

## 2026-11-13: machine B's checks for docs/NEEL_TASKS.md; E03's seed-0 checkpoints are linked, not retrained (Neel)
- **Checks (§0):** every test file passes after the pull. `BUILD_INFO.json` matches machine A: 367 sessions,
  181,865 relaxed, 151,100 clean, 1,218,274 zone windows, 151,100 laps with zone features, zones built
  2026-10-28 19:02 (after the apex fix).
- **Checkpoints:** E03's seed-0 models are on this laptop as `runs/E03/model_f<k>_s0.pt` and
  `runs/E03_pilot/model_f<k>_s0.pt`, the names `20_supervised.py` used on 21–22 Oct, before the variant
  options. `50_attribution.py` reads `model_M1_all_f<k>_s0.pt`, so those names are now symlinks to the old
  files. Nothing was retrained.
- **They are E03's models:** loaded into today's `LapData` and scored on each fold's validation circuits,
  all 10 (5 full, 5 pilot) give E03_folds.csv's `best_val_acc` to 4 decimals (full: 0.9390, 0.9466,
  0.9286, 0.9508, 0.9372). So T16 and T22 start from the models behind E03's seed-0 predictions.

## 2026-11-13: E20, integrated gradients of the CNN (T16) (Neel)
- Run on machine B from E03's own seed-0 checkpoints (entry above), with the code as machine A wrote it (42cc0d5):
  B9, the session-mean baseline, 32 steps, s = logit_A − logit_B, on all 126,379 scored R test laps. 32 min at
  8 threads, ~16 ms per lap.
- **Completeness, full data:** 20 of 20 laps within 5% (median relative error 1.9%, largest 2.4%). Passes.
- **Completeness, pilot: 19 of 20.** One lap (2023_02_R_ALB_022) was 17.5% off. Its f(x) − f(base) is only
  0.36 (most laps: 1.4–7.5 on the pilot, 8–15 on the full data), so a small absolute error (0.06) is a large
  relative one. Checked on the same 20 pilot laps: that lap is 12.2% off at 64 steps, 3.8% at 128 and 2.6% at
  256, and every other lap is within 5% at 32. So it's the 32-step Riemann sum, not a code fault.
  - P9.1 fixes 32 steps, and the full-data check passes at 32, so the full run stays at 32. The zone masses
    are sums of |IG|, which the 2% error doesn't change materially.
  - If a figure ever relies on single laps where the logit gap is small, rerun those with `--steps 128`.
- **Where the attribution goes:** the zone windows (apex −300 m to +195 m) cover 64.8% of the lap and get 95.3%
  of each lap's |IG| (median lap 96.3%). Per circuit, the zones' share is 1.1–2.1 times their share of the lap:
  from 87.6% at Shanghai (windows 55.9% of the lap) to 98.9% at Singapore (86.2%).
  - The CNN looks almost only at the braking zones, and very little at the straights.
- Outputs: `results/tables/E20.md`, F11, and `results/tables/E20_zone_mass.csv.gz` (193 KB), a copy of
  `data/processed/ig_zone_mass.csv.gz` for machine A (T21, T23, T26). `ig_profiles.npz` (6.2 MB) stays on
  machine B.

## 2026-11-13: E22, the CNN's attributions against single-corner accuracy, and F3 (T17, machine B's part) (Neel)
- Code ef5f0d3 (`50_attribution.py --exp E22`). Per (pair-season, circuit) with ≥ 5 zones: Spearman ρ across its
  zones between E20's zone mass and E21's single-zone accuracy.
- **Exclusions, kept as E21's:** E20's mass is a mean over both drivers' laps, so a (pair-season, race) where
  either driver is one of E21's 16 misaligned driver-sessions is dropped from E20's side (58 rows). Zones
  flagged `merged_run` in E21_differences are dropped (212 of 11,518). The longer list from the grid check
  (12 Nov) is left for T26, as that entry proposes.
- **Full data: 1,396 cells from 87 pair-seasons, median 8 zones each. Median ρ +0.184 (IQR −0.143 to +0.478),
  mean +0.154; ρ > 0 in 900 (64%), sign test p = 2.6e-29.** Pilot: +0.167, 283 of 456 (62%).
  - The zone with the most mass is at or above its cell's median single-zone accuracy in 60% of cells.
  - 30 of 31 circuits have a positive median ρ; Silverstone is highest (+0.48, 82% > 0), São Paulo the only
    negative one (−0.03).
  - So the agreement is real but weak: the corners the CNN leans on tend to be the ones whose hand-built
    features separate the pair, with a lot of spread from cell to cell (~8 zones per cell makes each ρ noisy).
  - Not separated here: both sides may follow how hard a corner is (heavy braking zones are both easier to
    read and bigger in |IG|). A partial correlation on braking length would test that; not run.
- **F3:** F11's three pairs, at the race with the most scored R laps, the two zones with the most mass, picked by
  mass alone (E22.md lists them). All six have a single-zone accuracy of 0.78–0.95, and five of six have a
  readable difference with |t| > 3 (e.g. HAM brakes 8.2 ± 1.9 m earlier than LEC into Budapest T12, 2025).

## 2026-11-13: E13, the triplet style embedding (T22) (Neel)
- Code c4aaaea and f423c62 (`f1style/metric.py`, `scripts/31_metric.py`), P7.3 as written: each fold's E03
  seed-0 CNN trained on for 5 epochs with TripletMarginLoss(0.2) on its unit-length 64-d embedding (AdamW,
  lr 5e-4, 256 anchors a batch, teammate negative with p = 0.7, no early stopping). Scored by driver-season
  prototypes from the fold's training laps: s = cos(z, p_A) − cos(z, p_B). About 28 min a fold at 8 threads.
- **Bug found and fixed (f423c62):** `files()` looked for each fold's prediction file as `..._f{k}_s{seed}`,
  but `evaluate.write_preds` writes `..._f{k}__s{seed}`. So after training every fold the script stopped
  with "not every fold has its files yet" and didn't summarise. The models, prediction files and retrieval
  rows were right; only the check was wrong (`--quick` skips it, so the quick runs didn't show it). Pilot and
  full data were both summarised with `--resume` after the fix, which skips folds already trained; nothing
  was retrained.
- **Full data, seed 0 (E03 M1 at the same seed in brackets):**
  - R single 0.947 [0.938, 0.955], pairs 0.988 (0.930 [0.921, 0.940], 0.986).
  - Q single 0.887 [0.877, 0.897], pairs 0.964 (0.861 [0.849, 0.873], 0.955).
  - R clean air 0.946 / 0.988 (0.929 / 0.984). No test lap needed a fallback prototype.
  - Pilot: R 0.943 / 0.990 (0.924 / 0.990), Q 0.867 (0.841).
  - These CIs are separate bootstraps, not a paired test of M5 against M1.
- **What the gain is from:** M5 is E03 trained 5 more epochs and scored another way (prototypes, not the
  head). The validation log (log only, nothing chosen from it) separates the two: on the validation
  circuits, prototype accuracy on E03's own embedding was 0.936, 0.940, 0.915, 0.944, 0.931 (folds 0–4), and
  0.952, 0.950, 0.938, 0.968, 0.942 after the triplet training. So the triplet loss adds 0.010–0.024 with
  the scoring held fixed.
- **Retrieval** (cosine, all drivers, pooled over folds; no CI): R knn10 0.664, mAP 0.359; Q knn10 0.522,
  mAP 0.307. Folds agree within 0.02 on R knn10 (0.647–0.668).
  - Lower than the pilot (R 0.730 / 0.457) because the full gallery has 43 drivers over 8 seasons where the
    pilot has 28 over 3. The pair task (choose between two teammates) is far easier than naming the driver
    among all of them, which is what knn10 and mAP ask.
- Training: loss fell from 0.054–0.069 in epoch 1 to 0.024–0.033 in epoch 5, and the share of active
  triplets (loss > 0) from 26–32% to 13–16%. Both were still falling at epoch 5; P7.3 fixes 5 epochs.
- n_laps: the knn10 and map rows count every scored test lap (R 126,379), the single and pairs rows only
  `summarise_exp`'s eligible pair-seasons (R 126,343). The pilot's Q rows have the same kind of gap.
- **F9** (PCA of fold 0's 172 prototypes, PC1 31%, PC2 16%): a driver's seasons mostly sit together (GAS,
  ALO and TSU; HAM, RUS, VET and BOT; SAI; STR, PER and HUL), and most of the lines joining teammates are long.
  So the embedding sets teammates apart rather than grouping by team, which is what the teammate negatives
  ask for.
- Outputs: summary rows E13/M5/all, prediction files, `results/tables/E13_embedding.md`,
  `results/tables/E13_prototypes.csv` (476 KB, all 5 folds, for T19(c)), F9. The M5 checkpoints and
  `runs/E13/prototypes.csv` stay on machine B.
## 2026-11-12: T24, the team-ID CNN (E10b), code
- `20_supervised.py --model cnn --exp E10b`: the same CNN, inputs and B13 trainer as E03. Only the target
  changes, to the lap's lineage, among the lineages with laps in its season (`data.y` and `data.mask` are
  replaced, as E10 replaces the mask).
- Its files are filed under E10b, so `summarise_nway` keeps reading E10 as driver heads only (decisions
  28 Oct). The files hold one `logit_<LINEAGE>` column per lineage.
- **Scoring:** new `evaluate.summarise_team` (`TEAM = {"E10b"}`). It gives top-1 and top-3 among the season's
  lineages, and chance_top1 = mean 1/(lineages that season), on the same race laps as summarise's R rows,
  with circuit-bootstrap CIs.
  - `60_tables.py` dispatches to it and writes its own table.
  - Test: one-hot logits on the lap's lineage give top-1 = 1, with chance 0.100.
- The quick run (1 epoch, 3 sessions) gives top-1 0.163 against chance 0.100.
- The pilot and the full 5 folds run after E12, with E30 and E25.

## 2026-11-12: T10, track-temperature strata for dry laps (E31), code
- `72_wet.py --exp E31`, run after E30, because it starts from E30's dry model of each fold
  (`runs/E30/model_M1_dry_f<k>_s0.pt`).
- **Strata:** each session's median track temperature against T08's tertile edges (30.5 and 38.5 °C;
  label-free).
- **Arms:** `dry` (E30's dry model) and `temp_routed`. The second is three specialists, each fine-tuned from
  the dry model on its stratum's dry training laps, with each test lap scored by its stratum's specialist.
  - M1: lr 5e-4, at most 10 epochs, B13's one pass per epoch. A stratum is a third of the dry pool (about 30k
    laps, ~120 batches a pass), not a small pool, so E12's equal-updates rule isn't needed.
  - Early stopping uses the stratum's own validation laps, or the fold's whole dry validation if a stratum has
    none there; `E31_folds.csv` records which.
  - C2: W starts at the dry W, with the pull λ‖W − W_dry‖². λ ∈ {1e-4, 1e-3, 1e-2, 1e-1} is chosen once on
    fold 0's validation laps of all strata.
- **Scored:** the dry laps of E30's scored set, in summary splits R_cool … Q_hot plus R_all and Q_all.
  E31.md gives temp_routed − dry per stratum, through `evaluate.paired_diff`.
- The quick run works; a stratum with no training laps keeps the dry model.

## 2026-11-16: E12 on full data, the learning curves (T15)
- The full run started on 12 Nov at 17:21 (ec41fdf) and was stopped at 22:14, when the laptop came off mains,
  with folds 0–2 and part of fold 3 written. It was resumed with `--resume` on 15 Nov, 19:09–20:58 (108.9 min,
  at 19ab96b). `git diff ec41fdf 19ab96b` over `30_ssl.py` and every `f1style` module it imports is empty, so
  both halves ran the same code. The summary rows were written at the end, so all carry 19ab96b.
- R single at k = 10 / 25 / 50 / 100 / 200 / all laps per driver-season (`results/tables/E12_curves.md`, F7):
  - C2, 12 lap features: 0.781 / 0.811 / 0.819 / 0.831 / 0.832 / 0.836;
  - C2 + zone features: 0.788 / 0.820 / 0.829 / 0.846 / 0.852 / 0.854;
  - M1, from scratch: 0.844 / 0.900 / 0.920 / 0.922 / 0.926 / 0.930;
  - M4 probe: 0.598 / 0.639 / 0.659 / 0.672 / 0.682 / 0.690;
  - M4 fine-tuned: 0.776 / 0.840 / 0.879 / 0.901 / 0.917 / 0.915.
- **There's no crossing point between the branches.** The CNN is above C2 at every k, by +0.063 at k = 10 and
  +0.09 to +0.10 from k = 25 on. So the classical model doesn't win even with 10 laps a driver-season.
- **Pretraining doesn't buy data efficiency.** M4 fine-tuned is below the CNN from scratch at every k (−0.068
  at k = 10, −0.009 at k = 200, −0.015 at all), and the frozen probe is below C2 everywhere. This is the
  pilot's reading, now on full data.
- **The CNN is nearly flat from k = 50** (0.920, against 0.930 with every lap, median 587 a driver-season in
  fold 0). The pilot's "k = 100 tests above all" didn't repeat: the full curve rises all the way.
- One seed. The rewrite of `summary.csv` also reprinted the last digits of some E08, E11 and E16 rows (same
  values, same commits and dates).

## 2026-11-16: the 15 Nov design review, and what it changes in the plan (Aakarsh)
On 15 Nov evening the whole design was reviewed against the final evaluation (Tue 1 Dec), which is about what
we did, why, what we found and why it's surprising, not about the repo. The review ran read-only checks on the
prediction files and the lap data. Its write-up and scripts are on machine A, outside the repo
(`../review_pilots_2026-11-15/`). **Every number it produced is a scratch estimate that never went through
`f1style.evaluate`.** They're quoted below only as the reason for an item, never as a result.

- **Verdict.** The design holds: the teammate control, one evaluator, folds by circuit, the pace baseline, the
  controls. The weak point is the story. "A CNN gets 93%" is the least surprising number we have, because
  every deep model lands between 0.90 and 0.95, and the better findings are spread over nine questions.
- **What didn't run on 15 Nov night.** Machine A's chain (E30, E31, E25, E10b) never started, and machine B
  didn't start its list. E12 did finish (entry above). So T09 and T13 are still the first things to run.
- **The story (TODO §3.2).** Four parts: can you tell teammates apart; is it really the driver; how portable is
  it; which approach. T27 and T28 follow it. Q7, Q8 and E09 become backup slides.
- **New items, T32–T38,** in the review's order, each with its setup fixed before its first number:
  - T32 (E32), the seat placebo and the artefact ceiling. "Same team, so it's the driver" was never tested
    against "it's that car or seat". Scratch: two successive drivers of one seat separate at about 0.83, a
    placebo split of the stayer at about 0.59; sensor artefacts alone reach about 0.61.
  - T33, the portability ladder, with the team-centred input on E16 (machine B) and E17.
  - T34 (E33), laps-to-identify and pair difficulty, from the prediction files.
  - T35, gear-only and speed + gear CNNs (machine B), because gear + RPM alone gives 0.923.
  - T36, E20's zone share by one counting rule, with the input-deviation null (machine B). Until then we
    don't quote "64.8% of the lap gets 95.3% of the attribution".
  - T37 (E34), 2026 against 2018–25: teammate separability by season, and clipping.
  - T38, full throttle clipped to 100, one CNN rerun (machine B).
  - The review asked for a stop on Thu 19 Nov for anything new. We don't take that: experiments may run as
    late as Sat 28 Nov, and 29–30 Nov and part of 1 Dec are for presentation prep (Aakarsh, 16 Nov). The
    order above is the priority if time runs short.
- **Cut or moved down, to pay for them:**
  - **E11's seeds 1 and 2 are cut.** PLAN P10.1 lists E11 among the experiments whose seeds are never cut,
    so this goes against the plan and is written here on purpose. They cost about 7 h each, and the result
    they'd confirm is negative and already agreed by E11 at full data and by all six k of E12. The report
    says "one seed" next to E11 and E12.
  - **E31 (T10) moves below the cut line.** The TA's answer to question 4 decides: wanted, then it runs
    straight after T09; rain alone was meant, then it's cut; no answer, then only if the laptop is idle.
  - **The wet case studies (T23) become one race.**
  - **No second Transformer** unless the TA names one (T07's step 4 already said this).
- **T21 changes:** the models are reported in tiers decided by `evaluate.paired_diff`, not as a ranking.
- **Things we stop saying:** "car-bound" (E18's own table has 0.739 after a move to a new team against 0.605
  with a new teammate in the same team, so we say "partly portable"); a model ladder by third decimal.
- **A research question that's ruled out:** style predicting tyre degradation. On the scratch check the
  degradation difference between teammates wasn't a stable trait, so there's nothing to predict.
- **After 1 Dec (TODO §6):** which habits pay (T39), unseen-driver enrolment as the GPU request (T40), and the
  prior work to read before calling anything new.
- **Machine B's list** (`docs/NEEL_TASKS.md`) is now one ordered list, B0–B7, with no dates: the GRU and E17
  seeds, E16 team-centred, T35, T36, E10b (T24) and T38. It may edit `20_supervised.py`, `attribution.py`,
  `50_attribution.py` and, for T38, `data_torch.py`. Machine A stays out of those.
- **The TA.** T00 is in progress on WhatsApp. The export and his answers come here as their own entry.

## 2026-11-16: E30's pilot stopped on the pilot subset's empty wet cells; the fix (T09)
- The chain started at 11:41 (2aa6c97). E30's pilot stopped after 10 s in `run_c2`, fold 1: `StandardScaler`
  was given 0 laps. E25's pilot had started; the chain was stopped by hand two minutes in, so no result exists
  from it.
- **Cause.** The 12 Nov dry run covered fold 0 of the pilot only. On the pilot subset, fold 1 has no wet
  validation laps and fold 2 has no wet test laps (wet R+S training / validation, and wet R/Q test laps):

  | fold | pilot: train / val / test | full data: train / val / test |
  |---|---|---|
  | 0 | 1044 / 361 / 375 | 3469 / 804 / 780 |
  | 1 | 1249 / 0 / 511 | 2530 / 308 / 2363 |
  | 2 | 1626 / 134 / 0 | 4794 / 134 / 326 |
  | 3 | 866 / 108 / 823 | 3879 / 571 / 884 |
  | 4 | 1297 / 355 / 131 | 4075 / 380 / 842 |

  The full data has laps in every cell, so none of this touches the full run.
- **Fix** (`scripts/72_wet.py`), the same rule E31 already has for a stratum without validation laps:
  - an arm with no validation laps of its own stops early on the fold's dry validation laps, and
    `E30_folds.csv` says so in a new `val_from` column (`arm` or `all dry`);
  - C2's logged validation accuracy is NaN there;
  - an arm with no test laps in a fold writes an empty prediction file.
- Checked: `--quick` passes (59 s), and the pilot's C2 arms now run through folds 1 and 2. That check's
  partial pilot rows were discarded; the chain's own pilot writes the real ones.

## 2026-11-16: E30's pilot stopped a second time, on a race with no dry laps (T09)

- The restarted chain (11:46, 5187c96) trained every arm of E30's pilot in 51 min, wrote its prediction files
  and summary rows, and then stopped in the report: `evaluate.pair_table` was given the dry laps of
  2024_21_R, and there are none. That race was wet from start to finish (537 scored wet laps, 0 dry), and
  `evaluate._counts` needs a lap of each driver somewhere in the frame.
- This race is in the full data too, so the full run would have stopped at the same line after about 4 h of
  training. The chain skipped E30's full run because its pilot failed, and went on to E25.
- **Fix** (`scripts/72_wet.py` only, the evaluator is untouched): the per-session table asks for a session's
  mean only when the frame has laps of both sides, and prints "–" otherwise. Such a frame had no eligible
  pair-season anyway, so no number changes.
- Checked with `--subset pilot --report`, which rebuilds the summary rows, E30.md and F23 from the prediction
  files without training: it finishes (149 s) and the 2024_21_R row reads 537 wet laps, 0 dry, wet single
  0.855, dry "–".
- **A thing to know about the C2 gate.** My first `--report` used `--threads 2` so as not to slow E25, and the
  gate against E02's fold-0 file failed (max |diff| 0.047, against 2.7e-15 in the chain an hour before). C2 is
  a float32 L-BFGS fit with λ = 1e-5, and where it stops depends on the thread count. At the default 8
  threads the gate passes again. So `--threads` stays at 8 for anything that is reported; its help text now
  says so.

## 2026-11-16: E25 on full data, the 2026 regulation reset (T13)

- Run in the 16 Nov chain on machine A, `scripts/40_q3.py --exp E25` as it stood at 5187c96 (pilot 4 min, full
  run 12 min; M1 6.2 and 5.4 min for the two variants on 139,537 training laps). Like E17 to E19 it reports
  through `E25.md` and `E25.csv`, built from its prediction files, and has no `summary.csv` rows.
- 13 pair-seasons in the 2026 table, 11 eligible (9 continuing, 2 first-time), 14,226 test laps. The two
  that are not eligible are the Racing Bulls pairs with LIN, who has no lap in 2018-25.
- **Continuing pairs, race laps, single-lap accuracy** (mean over 9 pairs, CI from resampling pairs):

  | model | full | car-agnostic |
  |---|---|---|
  | M1 | 0.746 [0.645, 0.840] | 0.683 [0.610, 0.760] |
  | C2 | 0.667 [0.583, 0.747] | 0.621 [0.586, 0.655] |

  All 9 pairs are above 0.5 with M1 full (sign-flip p = 0.004), from 0.505 (LAW/VER) to 0.952 (BEA/OCO). The
  same pairs' 2025 T1 accuracy in E03 is 0.912, and 8 of the 9 score lower in 2026 than they did in 2025. So
  a classifier trained before the reset still works on the new cars, with a clear loss.
- The 0.746 is close to E17's 0.750 for first-time pairings inside the old rules. They are different pairs,
  so this is a thing to look at in T33's ladder, not a result on its own.
- **Car-agnostic is lower again**, as in E17: 0.683 against 0.746 for M1 (full is the better input in 6 of the
  9 pairs), 0.621 against 0.667 for C2. Dropping gear and RPM doesn't make a model more portable across a
  change of car.
- **First-time pairs: nothing to conclude.** Two pairs only (BOT/PER 0.954, HAD/VER 0.600 with M1 full), so
  the sign-flip test can't go below p = 0.5. E25.md prints them, the slides shouldn't lean on them.
- Qualifying has 6 continuing pairs with >= 20 laps per driver: M1 full 0.768 [0.671, 0.870].
- Done-when check of P8.3: each of the 11 eligible pairs has a row for both models and both variants.
- T13 is done: its lap table and the 2026 pace block were finished on 12 Nov.

## 2026-11-16: E30 on full data, classifiers per weather condition (T09)

- Full run on machine A, 13:40 to 16:36 (2 h 56 min; M1's five arms took 2 h 46 min of it), then `--report`
  again at 9a8c206, which is the commit the summary rows carry. Every arm has 5 folds for C2 and M1; the 885
  older rows of `summary.csv` are unchanged and no key is duplicated.
- **Choices on fold-0 validation.** C2 λ: pooled 0, dry 0, dry_small 0, wet 1e-4, wet_ft 0.01. `routed` uses
  `wet_ft` for both models (fold-0 wet validation: C2 0.815 against 0.756 for `wet`, M1 0.949 against 0.842).
- **Single-lap accuracy on race laps** (86 pair-seasons dry, 59 wet):

  | arm | M1 dry laps | M1 wet laps | C2 dry laps | C2 wet laps |
  |---|---|---|---|---|
  | pooled | 0.932 | 0.918 | 0.837 | 0.792 |
  | dry | 0.937 | 0.921 | 0.836 | 0.792 |
  | wet (from scratch) | – | 0.780 | – | 0.737 |
  | wet_ft | – | 0.914 | – | 0.796 |
  | dry_small | 0.890 | – | 0.800 | – |
  | routed | 0.937 | 0.914 | 0.836 | 0.796 |

- **Questions 1 to 3 are all nulls.** Paired differences, circuit bootstrap:
  - Q1, wet laps, the wet arm − pooled: M1 −0.003 [−0.021, +0.020], C2 +0.003 [−0.008, +0.016].
  - Q2, dry laps, dry − pooled: M1 +0.005 [−0.005, +0.013], C2 −0.000 [−0.001, +0.001].
  - Q3, every lap, routed − pooled: M1 +0.005 [−0.004, +0.013], C2 +0.000 [−0.001, +0.001].

  So the professor's design (one classifier per condition, each lap sent to its own) does not beat ignoring
  the weather. It doesn't lose either.
- **What does come out:** the `dry` model has never seen a wet lap and scores 0.921 on wet laps, the same as
  `pooled` (0.918). Wet training laps aren't needed to recognise a driver in the rain. A model trained on
  wet laps alone is clearly worse (0.780), because there are only about 3.7k of them per fold.
- **Q4 (Q9: is style more distinctive in the rain?) as T09 wrote it is not a fair comparison, and I added
  two rows after seeing the result.** T09 compares wet laps scored by the arm `routed` uses with dry laps
  scored by `dry_small`, "the same training size". But `routed` chose `wet_ft`, and that is the dry model
  (about 96k laps) fine-tuned on about 3.7k wet laps, against 3.7k laps for `dry_small`. The row is kept, and
  9a8c206 adds the two that are like for like (58 pair-seasons eligible in both):

  | comparison, wet laps − dry laps | M1 | C2 |
  |---|---|---|
  | T09's row: wet_ft − dry_small | +0.021 [+0.008, +0.053] | −0.010 [−0.023, +0.032] |
  | one model: dry − dry | −0.010 [−0.033, +0.009] | −0.041 [−0.055, +0.000] |
  | same training size: wet − dry_small | −0.118 [−0.140, −0.056] | −0.071 [−0.084, −0.032] |

  Read together: no sign that drivers are easier to tell apart in the rain. With one model, wet laps are
  about as identifiable as dry laps (M1) or a little less (C2). The "wet beats dry in 46 of 58 pair-seasons"
  line in E30.md belongs to T09's row and has the same problem; E30.md now says so above that table. The
  per-session table's dry column is `dry_small` too, so its wet and dry columns shouldn't be compared either.
- The same-size row has its own handicap: the wet training laps come from 13 to 20 sessions per fold, while
  `dry_small` samples every dry session, and fold 0 has 2 wet test drivers with no wet training lap.
- **The wet intervals are lopsided**, with the point estimate near the lower end (M1 wet_ft 0.914
  [0.906, 0.945]). Wet laps sit at few circuits, so a bootstrap draw can leave a pair-season with no wet
  laps at all. I wouldn't call anything on wet laps significant from a bound that is 0.008 from zero.
- E28's distance, wet against dry in the same race: 5 team-sessions only, wet − dry +1.28 [−0.95, +3.60].
  Nothing to conclude.
- Four of the 16 wet races in the per-session table have no dry laps at all (2020_14, 2021_16, 2022_18,
  2024_21), which is the case this morning's second fix was for.
- F23's legend sits on the last M1 point of the wet panel; to fix when the figures are redrawn for the report.

## 2026-11-16: the tier rule for the T1 models, written before the table is built (T21 step 0)

- `scripts/61_tiers.py` reads the prediction files on disk and calls `evaluate.paired_diff` on R single. No
  training and no change to the evaluator. It checks that every model scores T1's scored race laps exactly
  once and that its accuracy equals its `summary.csv` row.
- **The rule.**
  - A model's value is its R single, the mean over the seeds it has.
  - The seed noise floor is the largest paired difference between two seeds of one model. Today only the
    CNN has three seeds.
  - Two models differ when the 95% interval excludes 0 on the same side for **every** pair of their seeds,
    and the mean of those differences is outside the floor. Otherwise they are in one tier.
  - Walk down the ranking by value. A model joins the current tier unless it differs from the tier's first
    model; then it starts the next tier.
- **Why every seed.** The CNN's seed 0 (0.930) is the lowest of its three (0.933, 0.933). Comparing with seed
  0 alone would flatter every model above the CNN. The same rule covers the GRU once machine B's seeds 1 and
  2 land; the script uses whatever seeds are on disk, and the table is provisional for one-seed models until
  then.
- **Which models.** Table 1's 16 rows, plus the triplet model (E13) and the pretrained CNN, fine-tuned and
  probed (E11), since T1 scores them too. The CNN with another input (team-centred, + zone features, + pace)
  is compared with the CNN in a separate block and not ranked: those are inputs, not models.
- The file also gives what T21 asks for by name: every model against the CNN, and each model against the
  one above it. `tiers.csv` has every paired difference.
- **What I had already seen when writing this:** every point value in `summary.csv`, and the review's scratch
  tiers (GRU, triplet and team-centred CNN together at the top; LSTM and CNN inside seed noise; Transformer
  and Inception below). The rule isn't changed after the run, whatever it gives.

## 2026-11-16: the tier table, as the rule gave it (T21 step 0)

- `scripts/61_tiers.py` at a8264a6, full data, 1000 draws, 42 s. Every model scores T1's 86 pair-seasons and
  reproduces its `summary.csv` row. Output: `results/tables/tiers.md` and `tiers.csv`.
- **Seed noise floor: 0.0031** (CNN seed 0 − seed 2; the three seed pairs give −0.0029, −0.0031, −0.0002, and
  every one of their intervals includes 0).
- **The deep models against the CNN** (0.932, three seeds), mean over the CNN's seeds, widest interval:

  | model | R single | − CNN | by the rule |
  |---|---|---|---|
  | M5 triplet | 0.947 | +0.015 [+0.006, +0.023] | above |
  | M7-GRU | 0.943 | +0.011 [+0.002, +0.019] | above |
  | M7-LSTM, no stem | 0.939 | +0.007 [−0.001, +0.014] | same |
  | M7-LSTM, stride-4 stem | 0.935 | +0.003 [−0.006, +0.011] | same |
  | M4 fine-tuned | 0.915 | −0.017 [−0.033, −0.003] | below |
  | M1b Inception | 0.915 | −0.018 [−0.032, −0.006] | below |
  | M2 Transformer, every lap | 0.912 | −0.020 [−0.030, −0.011] | below |
  | M2 Transformer, capped | 0.899 | −0.033 [−0.042, −0.025] | below |

  The triplet model and the GRU don't differ from each other (−0.004 [−0.010, +0.002]), and neither do M4
  fine-tuned, Inception and the uncapped Transformer. The GRU has one seed, so its row is provisional until
  machine B's B1 lands.
- **The walk gives 13 tiers, and two things about that should be said, not fixed.**
  - It puts the no-stem LSTM alone in tier 2 and the other LSTM with the CNN in tier 3, because the two
    LSTMs differ by −0.004 [−0.008, −0.000]: a bound that just clears 0 and a difference just outside the
    floor. Yet both LSTMs are "same" against the CNN. "Not different" isn't transitive, so a walk that only
    looks at the tier's first model can split two models that a third one joins.
  - The classical models fall into seven tiers of one or two, because they share their 12 features and
    their errors move together, so the paired intervals are very tight (C1-LR − C1-LDA: −0.002
    [−0.004, −0.000]). Those tiers are real differences of about 0.01, not noise.
- I'm not changing the rule after seeing this. **Proposal for the two of us to decide:** the deck shows the
  deep models in three groups relative to the CNN (above: triplet, GRU; same: both LSTMs; below: fine-tuned
  pretraining, Inception, both Transformers), which is the "− CNN" column and doesn't depend on the walk,
  and the classical models as one block below, with tiers.md as the backing table.
- **Inputs:** the team-centred CNN is above the plain CNN (+0.011 [+0.001, +0.019]); adding zone features
  (+0.007 [−0.001, +0.015]) or pace (+0.004 [−0.004, +0.012]) is not.
- This agrees with the review's scratch reading (triplet, GRU and team-centred above; LSTM inside noise;
  Transformer and Inception below), now from the pipeline and against all three CNN seeds.
- T21 stays open: steps 1 to 3 (cost table, the summary table, the hypothesis scorecard) are still to do.

## 2026-11-16: the cost table, the five axes and the hypothesis scorecard (T21 steps 1 to 3)

- `scripts/62_compare.py` writes `results/tables/E24.md`, `five_axes.md` and `hypotheses.md`. It trains and
  scores nothing: every number is read from `summary.csv`, a `*_folds.csv` cost file, or a results table, and
  the script stops if one can't be found. A verdict that rests on a threshold is computed from the number.
- **Five axes, in one line:** the modern branch wins accuracy (CNN 0.932 against 0.884 for the best classical
  model), data efficiency (above C2 at every k, +0.063 at 10 laps), transfer (E16, E17 with the full input,
  E25) and the level on wet laps; the classical branch wins interpretability and cost (about 15 s against 48
  min for five folds).
- **Scorecard:** 13 rows met, 5 not met, the rest partial or descriptive. Not met: hand-built features
  matching the CNN at 10 to 50 laps (H5), pretraining narrowing the gap (H5), a driver's profile being closer
  to their own seasons than to the teammate's (Q6 c, p = 0.061), teammates converging (Q7), the faster
  teammate being steadier (Q8).
- **Things the tables say that we should both read before they go on a slide:**
  - H1′ "the car" is met by its threshold (pedals-only CNN 0.851), and the row also says that gear and RPM
    alone give 0.923. T35 on machine B is what answers that.
  - H3 was planned on about 16 pairings and has 11.
  - H3′ can't be tested for first-time pairs: there are 2.
  - §3.9 asks for a sign test over pairs for E27 (b). E27.md has the retention and its interval, no sign
    test, so the row says "not tested as written". I didn't compute one outside the pipeline.
  - "Across seasons" in H5's triplet claim was never tested as written.
- **Verdicts that are my judgment, not a threshold, for the two of us to check:**
  - interpretability goes to the classical branch (the features are the explanation; the CNN needs
    attribution and agrees with them only weakly, ρ median +0.184);
  - weather goes to the modern branch on the level only (0.918 against 0.792 on wet laps). Neither branch
    clearly loses accuracy in the rain, since both wet − dry intervals reach 0;
  - H4 "where" is "partly" until T36 gives the corrected baseline;
  - H5 accuracy is "met in direction": the pilot said +7 to 9 points, the full data gives 5 to 10 depending
    on the classical model.
- **Cost gaps, left as gaps.** C2's own T1 fit was never timed, so its row is E30's `dry` arm (the same model
  on 96.5k laps a fold). The per-pair models and the triplet model have no recorded time. The CNN's seed 1
  took 2.6 times as long per epoch as seeds 0 and 2, so seed 0 is the cost row.
- **To rerun:** `61_tiers.py` and then `62_compare.py` after machine B's GRU seeds (B1) and the IG baseline
  (T36) land. Table 1 showing tiers waits on the proposal in the entry above being accepted.

## 2026-11-16: E32 (a), the seat placebo: the setup, written before the pipeline run (T32)

- **Question.** T1 says "same team, so the difference is the driver". Each driver still has his own chassis,
  engine allocation and sensors. Does a classifier tell two drivers apart when they sat in the *same* seat?
- **Seat pair.** In one (year, lineage): two drivers D1 and D2 who each have clean race laps in at least 3
  race sessions of that team-year and never share a race session in it (one replaced the other). The stayer
  T is a third driver of the team-year with clean race laps in sessions of both D1's and D2's periods; if
  there are several, the one with the most such sessions. A seat pair without a stayer, or with a driver
  under 3 sessions, is listed as not testable.
- **Two arms, one classifier.**
  - Real: D1's laps against D2's laps.
  - Placebo: T's laps in D1's sessions against T's laps in D2's sessions.
  - Both: E01's C1-LR (standardise, logistic regression with C = 0.3) on the 12 `STYLE` features, centred on
    the session's clean laps as everywhere else, clean R laps only, leave one circuit (`fold_group`) out.
  - Scored by `evaluate.pair_table` as single-lap balanced accuracy, >= 20 test laps per class.
- **What the placebo holds.** Everything that changes between the two periods and isn't the driver in that
  seat: the car's development, the circuits, the weather. Real − placebo is what the driver adds.
- **Not T1.** A circuit holds one class only (D1 and D2 never raced there together), so the classifier can
  also use anything that differs between the two periods. That's why the placebo exists, and why neither
  number is comparable with E01's. The table says so.
- **Summary.** Every seat pair is reported. The mean gap is taken over team-years (seat pairs in one
  team-year share a stayer, so they are averaged first), with a bootstrap interval over team-years and a
  two-sided sign test. With about six team-years the sign test can't go below p = 0.03, and I'll say that.
- **What I've seen already.** The review's scratch run of the same idea (`review_pilots_2026-11-15/confound/
  a3_seats.py`): 8 testable seat pairs in 6 team-years, real about 0.83, placebo about 0.59, the 2023
  AlphaTauri seat much weaker than the rest. The 3-session minimum and the stayer rule are the scratch
  script's, kept as they were so that I'm not choosing them after seeing the result. If the pipeline run
  differs from the scratch, the pipeline run is the result. A weak seat is shown as the weak case.

## 2026-11-16: E32 (a), the seat placebo: the result (T32)

- `scripts/74_seat.py`, full data, 3 s. 13 seat pairs exist; 8 are testable, in 6 team-years. The other 5
  have a driver with 2 race sessions (FIT 2020, KUB 2021, HUL 2022, BEA 2024, and the 2025 LAW/TSU swap seen
  from both teams).
- **Real 0.825 against placebo 0.585**, means over the 8 seat pairs. Real − placebo, mean over team-years:
  **+0.283 [+0.186, +0.378]**, positive in 6 of 6. The sign test gives p = 0.031, which is the lowest it can
  give with six team-years, so the interval is the better summary.

  | seat | stayer | real | placebo | gap |
  |---|---|---|---|---|
  | 2019 RBR, ALB/GAS | VER | 0.936 | 0.485 | +0.451 |
  | 2019 RB2, ALB/GAS | KVY | 0.995 | 0.619 | +0.377 |
  | 2024 WIL, COL/SAR | ALB | 0.984 | 0.632 | +0.351 |
  | 2025 ALP, COL/DOO | GAS | 0.766 | 0.505 | +0.261 |
  | 2023 RB2, DEV/RIC | TSU | 0.768 | 0.596 | +0.172 |
  | 2024 RB2, LAW/RIC | TSU | 0.732 | 0.581 | +0.151 |
  | 2023 RB2, DEV/LAW | TSU | 0.764 | 0.669 | +0.095 |
  | 2023 RB2, LAW/RIC | TSU | 0.655 | 0.596 | +0.059 |

- **Reading.** Two drivers in the same seat are told apart far better than the stayer's laps from the same
  two periods, so there is a driver signal that the seat can't explain. The placebo is above 0.5 in 6 of 8
  (up to 0.669): the period itself is partly recognisable, which is what the placebo is for.
- **The weak case is the 2023 AlphaTauri seat** (three drivers, gaps +0.06 to +0.17), and the 2024 Racing
  Bulls seat is next. They go on the slide as the weak case, not in a footnote. The LAW stints there are
  short (5 and 6 sessions), so fewer training laps is one plain reason; I haven't tested that.
- **Limits to say out loud.** Six team-years, and the 2019 Red Bull and Toro Rosso seats are the same two
  drivers swapped. This is a classical model on lap features, so it shows a driver signal exists within a
  seat; it doesn't show the CNN isn't also reading the seat. The artefact ceiling (part b) and machine B's
  T38 are aimed at that.
- The pipeline numbers equal the review's scratch numbers for every seat pair, as they should: same laps,
  same classifier.
- F25: `results/figures/F25`, one row per seat pair.

## 2026-11-16: E32 (b), the artefact ceiling: the setup, written before the pipeline run (T32)

- **Question.** How far does a classifier get on things that aren't driving at all, only how one car's
  sensors read? That number is a ceiling on what a per-car sensor constant could be giving T1.
- **Five features per lap, all from the 1024-point grid and the lap table** (the review's scratch used the
  raw car feed; the grid is what our models see, so the control is measured there):
  1. `art_sh100`: of the grid points with throttle >= 95, the share that read 100 (>= 99.95 after
     interpolation). Some cars' full throttle reads 99.
  2. `art_plateau`: the mean throttle over the points >= 95.
  3. `art_rpm_kmh`: the median of RPM / speed over points in 8th gear (|gear − 8| < 0.05) above 150 km/h at
     full throttle; missing if the lap has fewer than 5 such points. This is the gearing, not the driver.
  4. `art_len`: the lap's length over the session's median length, minus 1 (the speed sensor's scale).
  5. `art_shift`: the shift, in grid points, that best lines the lap's speed trace up with the session-mean
     trace (least squares over −8 to +8 points, refined between points).
- **Protocol: E01's, unchanged.** Centred on the session's clean laps (a missing value becomes the session
  mean), C1-LR per pair-season on the clean R+S laps of the fold's training circuits, scored on T1's scored
  laps, summarised by `evaluate.summarise_exp` into `summary.csv` as E32 / C1-LR / `artefacts`.
- **Beside it, not in it:** `art_thr0`, the share of points with throttle <= 5 that read 0. Row
  `artefacts_thr0` is the five plus this one. It's kept apart because a lift to exactly zero can be how a
  driver uses the pedal. To check that and not assume it, the table gives, for each feature, the Spearman
  correlation of a driver's season median with his next season's, for drivers who stayed in the team and
  for drivers who moved: a car artefact should hold for stayers and break for movers.
- **One more number:** the Spearman correlation over pair-seasons between the CNN's accuracy (E03, mean of
  its seeds) and the two drivers' difference in `art_sh100`. Near 0 means the CNN's accuracy doesn't track
  the artefact.
- **What I've seen already** (scratch, raw feed): the five together about 0.61, with the zero-throttle share
  about 0.68; `sh100` year to year ρ 0.92 for stayers and −0.27 for movers; CNN accuracy against the `sh100`
  difference ρ −0.06. The feature list is the one written in TODO T32 this morning, before any pipeline
  number. Whatever the grid versions give is the result.

## 2026-11-16: E32 (b), the artefact ceiling: the result (T32)

- `scripts/74_seat.py` at 3f408b9, full data, 71 s. 18 new rows in `summary.csv` (E32 / C1-LR / `artefacts`
  and `artefacts_thr0`); the other 1047 rows are unchanged.
- **Sensor artefacts alone: 0.601 [0.592, 0.611]** on race laps (86 pair-seasons, permutation p <= 0.001),
  0.581 on qualifying laps. Beside it: lap time alone 0.520, the 12 style features 0.872, the CNN 0.932.
  So how a car's sensors read does separate teammates a little, about 8 points above lap time, and it is
  nowhere near what the style features or the CNN get.
- **With the zero-throttle share added: 0.691 [0.679, 0.703].** That feature is not a car artefact, and the
  table shows why it was kept apart:

  | feature | year to year, stayers | year to year, movers |
  |---|---|---|
  | full throttle reads 100 | +0.90 | −0.18 |
  | mean of the full-throttle plateau | +0.90 | −0.18 |
  | RPM per km/h in 8th gear | +0.54 | +0.03 |
  | lap length against the session's | +0.70 | −0.04 |
  | shift against the session-mean trace | +0.81 | +0.35 |
  | low throttle reads 0 | +0.85 | +0.79 |

  (98 stayer and 26 mover driver-season steps.) The first four hold while a driver stays in the team and
  vanish when he moves: they belong to the car. The zero-throttle share goes with the driver to the new
  team, so it is how he uses the pedal.
- **The shift feature is partly the driver too** (+0.35 for movers): a driver who brakes later sits later
  against the mean trace. So 0.601 is a little generous as a sensor-only number, which is the safe side for
  a ceiling.
- **The CNN's accuracy doesn't track the throttle artefact:** over 86 pair-seasons, ρ = −0.014 (p = 0.90)
  between the CNN's accuracy and the two drivers' difference in the full-throttle share.
- **What this does and doesn't show.** A linear model on these five features is a ceiling for *these*
  artefacts, not for every artefact a CNN could find in the traces. Machine B's T38 (clip the throttle
  above 95 to 100 and retrain the CNN) is the direct test of the biggest one.
- The grid versions agree with the review's scratch numbers from the raw feed (0.607 and 0.684 there).
- 89.8% of clean laps have an 8th-gear full-throttle stretch; the rest take the session mean for that
  feature, as E01's centring does for any missing value.
- T32 is done. The controls table and V4 get the "sensor artefacts only" row when the final tables are
  built (T26); I didn't add it to `60_tables.py`'s mid-eval control rows, which would change the mid-eval
  table on a rerun.

## 2026-11-16: E17 with the team-centred input: the setup (T33 step 2)

- E17's "car-agnostic" input dropped gear and RPM and lost accuracy on first-time pairings (0.658 against
  0.750), so it removed the wrong thing. The team-centred input keeps all five channels and subtracts the
  team-session's mean lap, which is what the two cars share. On T1 it is above the plain CNN (tiers.md).
- `scripts/40_q3.py` gets a third variant, `team_centred` (M1 only: the 12 lap features have no team-centred
  version), with the same recipe as the other two: every clean R+S lap of the seasons before s, 4 epochs,
  lr 0.002, width 32, seed 0.
- **A `--variant` option, default `full car_agnostic`.** A plain `--exp E17` run trains exactly what it did
  before, so machine B's seed runs (NEEL_TASKS B2) are unchanged whether or not it has pulled this. A run of
  `--variant team_centred` trains only that and scores the other variants again from their saved files, so
  E17.md keeps all three and the seed-0 files of `full` and `car_agnostic` aren't touched.
- E25 keeps its two variants (P8.3). The ladder's 2026 cell for the team-centred input will say "not run".
- TODO T33 says the result should be "in `summary.csv`". E17 never wrote summary rows (it reports through
  E17.md and E17.csv from `evaluate.pair_table`, decisions 11 Nov), so that is where this goes too.
- **No prediction** for whether the team-centred input keeps more than the full one. The comparison is the
  11 pairings' R single, and with 11 pairings a difference of a few points won't be distinguishable.


## 2026-11-16: the GRU at seeds 1 and 2 (B1, T25) (Neel)
- Run on machine B at 75af959 with seed 0's settings from T05 (lr 2e-3, 64 units per direction, stem 4, mean
  and max pooling); only `--seed` changed. The code has changed since seed 0's run only by additions whose
  defaults leave this path as it was (E12's `steps_per_epoch`, the fused heads, condition centring), and every
  fold has the same training and validation laps as seed 0 (`E04_folds.csv`).

  | seed | R single [95% CI] | R pairs | Q single [95% CI] | Q pairs |
  |---|---|---|---|---|
  | 0 | 0.943 [0.936, 0.950] | 0.986 | 0.872 [0.862, 0.881] | 0.956 |
  | 1 | 0.938 [0.930, 0.945] | 0.986 | 0.867 [0.858, 0.876] | 0.960 |
  | 2 | 0.939 [0.932, 0.945] | 0.986 | 0.865 [0.855, 0.874] | 0.956 |

- **Mean over the three seeds (sd): R single 0.940 (0.003), Q single 0.868 (0.003); R pairs 0.986 (0.0004),
  Q pairs 0.957 (0.003).**
- Seed 0 is the best of the three on both single-lap scores, so "GRU 0.943" is the top of its range; 0.940 is
  the fairer figure.
- Against the CNN's three seeds (E03 R single 0.930, 0.933, 0.933; Q 0.861, 0.868, 0.859): the GRU's lowest R
  seed (0.938) is still above the CNN's highest, while on Q the ranges overlap (GRU 0.865–0.872, CNN
  0.859–0.868). Whether that makes a tier is T21's call through `evaluate.paired_diff`, not this entry's.
- Best epochs 3–9 (seed 0: 5–8). 112 and 117 min on machine B, about 135 s an epoch; a few epochs of seed 2
  took up to 313 s, cause not logged. Machine B's timings don't go into T21's cost table.
- `summarise_exp` re-summarised every E04 row. The 54 existing rows came out numerically identical, so only
  the 18 new rows (seeds 1 and 2) are committed and seed 0's rows keep their old commit stamp.

## 2026-11-16: E17 with the team-centred input: the result (T33 step 2)

- `scripts/40_q3.py --exp E17 --variant team_centred` at bff2141, full data, seed 0, 14.6 min (4 epochs a
  season, 2.8 to 5.8 min of training each). Only the four `E17__M1__team_centred` prediction files are new.
- **The other variants didn't move.** The 88 rows of `E17.csv` that existed before (C2 and M1, `full` and
  `car_agnostic`, R and Q) are identical after the run (largest difference in single, pairs and f1: 0), and
  git shows no change to their prediction files. E17 has no rows in `summary.csv`, so there was nothing to
  check there.

  | M1 input | R single [95% CI], 11 pairings | R pairs | Q single [95% CI], 8 pairings |
  |---|---|---|---|
  | full | 0.750 [0.628, 0.858] | 0.811 | 0.766 [0.621, 0.882] |
  | car_agnostic | 0.658 [0.586, 0.738] | 0.816 | 0.660 [0.589, 0.720] |
  | team_centred | 0.779 [0.673, 0.882] | 0.861 | 0.813 [0.700, 0.915] |

- **Team-centred minus full, over the same pairings:** R +0.030 [−0.008, +0.075], higher in 8 of 11; Q +0.047
  [−0.006, +0.108], higher in 6 of 8 (bootstrap over pairings, 10,000 draws). Both intervals include zero.
  As the setup entry said, 11 pairings can't separate a difference of three points, and this is one seed.
- What can be said: the team-centred input is not worse than the full one on first-time pairings, and unlike
  the car-agnostic input it doesn't cost accuracy (R +0.122 [−0.025, +0.264] against car_agnostic).
- The per-pairing picture is mixed. The largest gains are RIC/TSU 2023 (0.536 to 0.747) and PER/VER 2021
  (0.798 to 0.882); the largest loss is NOR/RIC 2021 (0.748 to 0.673). LAW/VER 2025 stays below chance for
  both (0.406, 0.377), as it does for E03 itself (0.417).
- Machine B's E17 seeds 1 and 2 (NEEL_TASKS B2) run the default two variants, so the team-centred row will
  have one seed unless B2 is extended.

## 2026-11-16: the portability ladder (T33 steps 1, 3 and 4)

- `scripts/77_portability.py` writes `results/tables/portability.md`, `portability.csv` and F26. It trains and
  scores nothing: each rung is read from prediction files with `evaluate.pair_table`, or from the experiment's
  own per-pair table (E19 kept no prediction files; E25's bound is on 2025 laps). 5 s on the full data.
- **Share kept** = (mean score − 0.5) / (mean bound − 0.5), race laps, single-lap accuracy, seed 0.

  | rung | model, input | pairs | score | bound | share kept [95% CI over pairs] | [over circuits] |
  |---|---|---|---|---|---|---|
  | next season, same pair (E19) | C1-LR | 36 | 0.806 | 0.854 | 87% [82%, 90%] | – |
  | later seasons (E16) | CNN, full | 15 | 0.871 | 0.953 | 82% [74%, 90%] | [79%, 85%] |
  | later seasons (E16) | GRU, full | 15 | 0.861 | 0.957 | 79% [68%, 89%] | [76%, 82%] |
  | later seasons (E16) | C2 | 15 | 0.751 | 0.826 | 77% [66%, 87%] | [75%, 79%] |
  | first-time pairing (E17) | CNN, full | 10 | 0.784 | 0.957 | 62% [40%, 82%] | [58%, 66%] |
  | first-time pairing (E17) | CNN, team-centred | 10 | 0.820 | 0.957 | 70% [52%, 87%] | [66%, 74%] |
  | first-time pairing (E17) | CNN, speed + throttle + brake | 10 | 0.661 | 0.957 | 35% [17%, 56%] | [32%, 39%] |
  | 2026 cars (E25), continuing pairs | CNN, full | 8 | 0.776 | 0.974 | 58% [39%, 78%] | – |
  | 2026 cars (E25), continuing pairs | CNN, speed + throttle + brake | 8 | 0.694 | 0.974 | 41% [23%, 56%] | – |

- **What it supports.** Every rung keeps some of the signal and none keeps all of it (no interval reaches 0 or
  100%). The order is the expected one: 87%, 82%, 62%, 58%. But the intervals of the last two rungs are 40
  points wide and overlap the first two, so the order itself isn't established, only that the first two rungs
  lose a little and that dropping gear and RPM loses a lot (35% and 41%).
- The rungs don't share pairs or seasons, so two rungs are two experiments and not a paired test.
- **Which interval.** T33 asked for a circuit-bootstrap interval on every share. I quote the interval over
  pairs, because the pairs are the small sample (8 to 36) and the circuit bootstrap holds them fixed, which
  makes it three to five times narrower. The circuit interval is in the table where both sides are prediction
  files on the same laps (E16, E17), from the same draws as `evaluate.paired_diff` (the script checks its point
  values against `paired_diff`). E19 and E25 can't have one.
- **LAW/VER 2025 has no T1 bound, and two older tables average it in.** Lawson drove two races for Red Bull.
  E03 scored only 5 of the pair's race laps (2 and 3; in Shanghai's fold the pair has under 100 training
  laps, so its 99 laps there aren't in the T1 scored set). Its "T1 accuracy" of 0.417 is from those 5 laps.
  - The ladder leaves the pair out of both rungs it would be in, so E17 is 10 pairings (not 11) and E25 is 8
    continuing pairs (not 9), each on the laps both models scored.
  - `E17.md`'s `t1_e03` mean (0.908) and `E25.md`'s `t1_2025` mean (0.912) include the 0.417. Without it they
    are 0.957 and 0.974. So "0.750 against 0.908" (TODO, NEEL_TASKS) compares 11 pairings with a bound that
    has one 5-lap cell; like for like it is 0.784 against 0.957 on 10 pairings.
  - The shares hardly move (61% with the pair, 62% without), because the pair is near chance on both sides.
  - **Proposal, not done:** `40_q3.py`'s `t1_tables` should blank a bound that comes from fewer than 20 laps
    per driver, the rule every score already follows. E17 can be rebuilt with `--rescore`; E25 has no rescore
    path and would retrain (12 min). Until then, quote the ladder's numbers for the bound.
- **The team-centred input, two denominators.** In the main table its rows are divided by the plain CNN's
  bound, so the inputs of a rung are on one scale: 70% against 62% on first-time pairings. Against its own T1
  model (E07 `team_centred`, 0.968 on the same laps) it keeps 68% [50%, 86%]. Either way the interval covers
  the full input's 62%, which agrees with the E17 entry above: not worse, not shown to be better.
- **E16 `team_centred` isn't in yet** (machine B, NEEL_TASKS B3). The script picks its files up when they
  exist, so after B3 it only needs running again. The 2026 rung has no team-centred row (P8.3).
- **E18's split (step 3).** Moved team 0.739 (25 rows, 17 drivers), new teammate in the same team 0.605 (31
  rows, 20 drivers), same teammate 0.884 (66 rows, 26 drivers). A row is a driver in one season, and a driver
  has up to seven, so the bootstrap draws drivers with all their rows: moved − new teammate = +0.134 [+0.002,
  +0.276]. The lower end touches zero. "A new teammate hurts more than a new car" is what the means say, and
  the interval only just supports it; E18 is also confounded by who the new teammate is (E18.md).
- F26 shows the classical rung and the CNN's full and team-centred inputs, with the intervals over pairs.

## 2026-11-16: E33, laps to identify a driver and what makes a pair hard (T34)

- `scripts/78_laps_needed.py` with `evaluate.block_accuracy` (4250dff); no training, 86 pair-seasons at every n.

  | R single, seed 0 | n = 1 | n = 5 | n = 10 | n = 20 |
  |---|---|---|---|---|
  | C0 lap time | 0.520 | 0.524 | 0.521 | 0.523 |
  | C1-LR | 0.872 | 0.910 | 0.921 | 0.934 |
  | CNN | 0.930 | 0.950 | 0.954 | 0.961 |
  | GRU | 0.943 | 0.966 | 0.970 | 0.971 |
  | CNN, scores shuffled within the pair's season | 0.930 | 0.991 | 0.996 | 0.998 |

- **Averaging saturates.** Ten independent votes at 0.930 would be right 0.9998 of the time; ten consecutive
  laps of the CNN give 0.954.
- **The errors belong to races, not only to pairs.** This corrects the item's guess. With each driver's scores
  shuffled within his pair-season, ten laps give 0.996, so a pair's errors aren't spread evenly over its
  season: they sit in particular races, where averaging more laps of the same race doesn't help. The shuffled
  row is my addition to the spec (one seed).
- **Difficulty doesn't follow pace.** Spearman between a pair-season's accuracy and its |pace gap|: C0 +0.71
  (as T03), CNN −0.21 (p = 0.052), GRU −0.20, C1-LR −0.16. The CNN's error rate is flat across lap-time
  deciles within a driver's race (0.060 to 0.068; fastest tenth 0.068, slowest 0.068).
- The ten hardest pair-seasons are in `E33.md`. Five are the Toro Rosso / AlphaTauri seat of 2019–22
  (GAS/KVY twice, GAS/TSU twice, ALB/KVY), the weakest at 0.749. Some move a lot between seeds (PER/STR 2020:
  0.757, 0.858, 0.811), so the order below the first few isn't stable.
- F27 (accuracy against n) and F28 (accuracy against |pace gap|, C0 and the CNN).

## 2026-11-16: E17 at seeds 1 and 2 (B2, T25) (Neel)
- Run on machine B at 8496a80, `40_q3.py --exp E17 --seed 1` and `--seed 2`: the two variants E17 always had
  (full, car_agnostic), M1 for E03's fixed number of epochs, C2 refitted. About 32 min a seed. Tables in
  `results/tables/E17_s1.*`, `E17_s2.*`, figures `F10_s1`, `F10_s2`; seed 0's files are untouched.
- **NEEL_TASKS B2's "Done when" asks for E17 rows in `summary.csv`, but E17 has never written any:** it scores
  pairings outside T1's scored set, so `40_q3.py` writes per-pairing tables and prediction files only (its
  docstring says so). B2 is counted done on those.
- **C2 is the same at every seed,** as it should be (no random part in its fit): single, pairs and macro-F1
  are equal to the third decimal; only the bootstrap CIs move by up to 0.009.
- **M1, R single over the 11 eligible pairings** (seed 0 / 1 / 2; mean, sd over seeds):
  - full: 0.750 / 0.763 / 0.750; mean 0.754 (0.008);
  - car_agnostic: 0.658 / 0.715 / 0.694; mean 0.689 (0.029).
  - Q (8 pairings): full 0.766 / 0.776 / 0.699, mean 0.747 (0.042); car_agnostic 0.660 / 0.721 / 0.680, mean
    0.687 (0.031).
- **The car-agnostic drop is real but seed 0 shows it at its largest.** Full minus car_agnostic on R is 0.092,
  0.048 and 0.056 for seeds 0–2 (mean 0.065). The full input wins on 7, 5 and 7 of the 11 pairings, so the
  gap comes from a few pairings, not all of them. T33's ladder should quote the three-seed means (0.754 and
  0.689), not seed 0's 0.750 and 0.658.
- Full M1 is the steadier of the two across seeds (sd 0.008 against 0.029 on R). Both stay well under the
  same pair-seasons' T1 bound (0.908).

## 2026-11-16: the wet-race case study, one race (T23)
- The race is picked by a rule, before any model is looked at: the race where a teammate pair has the most
  wet-clean laps (the smaller of the two counts, ties by the pair's total). That is the 2021 Turkish Grand
  Prix, PER / VER (50 and 51 laps; the whole race was on intermediates). `scripts/73_wet_case.py`, its own
  file and not `72_wet.py --cases` as P11.5 said: it trains nothing.
- On the 49 laps both drove wet-clean VER was 0.19 s a lap faster (mean; median 0.34 s, faster on 67%).
  From the speed traces that is 0.22 s, all of it inside the braking-zone windows (+0.23 s; the rest of the
  lap -0.01 s): T14 +0.15 s, T7 +0.09 s, T9 +0.08 s, against T4 and T8 at -0.08 s each.
- E30's models on these 101 laps (seed 0): M1 `dry` 0.950, `pooled` 0.970, `wet_ft` 0.665, `wet` 0.459;
  C1-LR `dry` 0.930; C2 `dry` 0.790. So in this race the model that never saw a wet lap still tells the two
  apart, and the wet-only one doesn't. It is one race and one pair: an example for the slide, not a result.
- Out: `results/tables/E30_case.md`, F21 (position by lap, and the time gain on the track map).


## 2026-11-16: the ladder quotes E17's three seeds (T33, after B2)
- Neel's entry above asked for it. `77_portability.py` keeps seed 0's rows and intervals, and adds the mean
  over seeds 0-2 under the table (each seed against its own E03 seed, on the same laps): full input 0.784 of
  0.955, 62% kept (seed 0: 62%); speed + throttle + brake 0.693 of 0.955, 42% kept (seed 0: 35%). So the
  car-agnostic row was low at seed 0; the first-time-pairing rung itself doesn't move.
- The team-centred row has seed 0 only.
## 2026-11-16: the team-centred CNN on later seasons (B3, T33, E16 `team_centred`) (Neel)
- Code d79f041: E16 runs `team_centred` when `--variant` names it, and its other side, `team_centred_t1`, is
  E07's team-centred T1 model on the same laps (as `all_t1` is E03's). A plain E16 run is unchanged. Run on
  machine B: trained and stopped early on 2018–23 laps of each fold's training and validation circuits,
  tested on 2024–25 at its test circuits; 15 pair-seasons, 28,682 R laps; 24.6 min. Pilot: R single 0.855
  against 0.939 for `team_centred_t1` (no eligible Q pairs on the pilot, as for E16 `all`).
- **Single-lap accuracy, and the share of the above-chance signal kept, (score − 0.5) / (T1 on the same laps
  − 0.5):**

  | split | team_centred | team_centred_t1 | share kept | all | all_t1 | share kept |
  |---|---|---|---|---|---|---|
  | R | 0.874 [0.859, 0.888] | 0.957 | 0.819 | 0.871 | 0.953 | 0.821 |
  | Q | 0.791 [0.773, 0.807] | 0.857 | 0.814 | 0.789 | 0.844 | 0.840 |
  | R clean air | 0.878 | 0.959 | 0.825 | 0.865 | 0.952 | 0.808 |

- **Reading: on later seasons the two inputs keep the same share (82% on R).** Taking out what the two cars
  share neither helps nor hurts the move to new seasons at new circuits: the team-centred CNN scores 0.003
  higher, and its T1 model 0.004 higher, so the share doesn't move. Q and clean air differ by 0.02–0.03 in
  opposite directions, within what 15 pair-seasons can tell apart.
- The portability ladder (`77_portability.py`, machine A's script, run as B3 asks) now has the row: 83%
  [73%, 92%] against the plain CNN's bound, 82% [72%, 91%] against the team-centred T1 model.
  - On the first-time-pairing rung the ladder has team-centred above full (68% against 62%), from E17 at seed
    0 only. B2 showed E17's M1 moving by up to 0.06 between seeds, so that gap needs E17 team-centred's own
    seeds before it is read as a difference.
- `summarise_exp` re-summarised every E16 row; the 54 existing rows came out numerically identical, so only
  the 18 new rows are committed.

## 2026-11-16: E34, 2026 against 2018-25 (T37)
- C1-LR within each season, leave one circuit out, clean race laps, budget matched to 2026 (rounds <= 20,
  <= 609 laps per driver, seed 0), mean over pair-seasons ± SE over pairs: 2018 0.914, 2019 0.857, 2020
  0.825, 2021 0.878, 2022 0.846, 2023 0.852, 2024 0.839, 2025 0.872, 2026 0.765 ± 0.033. 2026 is the lowest,
  but only 1.1 SE of the difference below 2020 (0.825 ± 0.042), so by the rule fixed before the run the
  slide says **"no clear change yet"**, not "lowest of nine seasons".
- The 9 pairs that drove together in 2025 and 2026: change -0.075 ± 0.065 (median -0.079), lower in 8 of 9.
- Clipping (threshold = 99th percentile on 2025 race laps, 4.48 km/h per 100 m), share of full-throttle
  distance at the 18 circuits both seasons raced: races 0.87% -> 4.46% (5.1x, higher at 17 of 18),
  qualifying 1.02% -> 9.74% (9.5x, 18 of 18). As a teammate classifier within 2026 it is at chance
  (0.502 ± 0.013), and adding it to the 12 features leaves 0.767 unchanged: the car clips, not the driver.
- Step 4, the CNN within one season (`79_season_cnn.py`; 5 folds over the season's circuits, E03's M1
  recipe, a check every 380 batches, seed 0): 2025 0.977 ± 0.006, 2026 0.879 ± 0.017; C1-LR on the same
  folds 0.907 and 0.759. The 2025 -> 2026 drop is 0.098 ± 0.018 for the CNN and 0.148 ± 0.039 for C1-LR,
  so it isn't only a feature problem. Deviation: the spec ran the CNN on 2026 alone; I ran 2025 too,
  because a 2026 number by itself has nothing to compare with. Whether the CNN puts 2026 below every
  season waits for 2018-24 and seeds 1-2 (overnight, `runs/chain_overnight.sh`); same two-SE rule.
- With E27: E27 asks whether a classifier trained before the 2021-22 change still works after it (mostly
  yes); E34 asks how separable teammates are inside one season. Both can hold at once.

## 2026-11-17: gear-only and speed + gear CNNs (B4, T35, E07 `gear` and `speed_gear`) (Neel)
- Code d0eec81: two `VARIANTS` entries, channels (3,) and (0, 3), which E07 runs only when `--variant` names
  them, so a plain E07 run doesn't train them. Same CNN, learning rate, width and early stopping as E07's
  other inputs. Run on machine B, seed 0, all 5 folds: 128.8 min (gear 52 min, speed_gear 67 min; best epochs
  2–8 and 5–9). Pilot: R single gear 0.805, speed_gear 0.861 (pilot speed 0.664, gear_rpm 0.921).
- **M1, seed 0, single lap [95% CI] / same-lap pairs:**

  | input | channels | R | Q | R clean air |
  |---|---|---|---|---|
  | speed | speed | 0.709 [0.693, 0.724] / 0.835 | 0.653 / 0.756 | 0.708 |
  | **gear** | gear | **0.822** [0.808, 0.834] / 0.925 | 0.745 / 0.863 | 0.821 |
  | **speed_gear** | speed, gear | **0.888** [0.878, 0.898] / 0.969 | 0.797 / 0.915 | 0.884 |
  | gear_rpm | gear, RPM | 0.923 [0.914, 0.932] / 0.984 | 0.852 / 0.960 | 0.923 |
  | all | all five | 0.930 [0.921, 0.940] / 0.986 | 0.861 / 0.955 | 0.929 |

- **The readings fixed in NEEL_TASKS B4 before the run:**
  - *"speed_gear within the CNN's seed spread of gear_rpm: RPM adds nothing beyond speed and gear"* does
    **not** hold. speed_gear is 0.035 below gear_rpm on R (0.055 on Q); the CNN's seed spread on the full
    input is 0.003 (0.930 / 0.933 / 0.933), and the two intervals don't overlap. So "RPM in a known gear is
    just speed" is too simple: RPM carries something the speed trace and the gear don't. This run doesn't
    say what.
  - *"gear alone well above speed: the shift pattern carries identity on its own"* **holds.** Gear alone is
    0.822 against speed's 0.709 (+0.113 on R, +0.092 on Q), with the intervals far apart.
- So the slide line: the gear trace alone tells teammates apart better than the speed trace (0.82 against
  0.71), and gear + RPM (0.92) beats speed + gear (0.89), so RPM is not standing in for speed. Clean air
  matches R for both new inputs, so traffic doesn't explain either.
- One seed, as for E07's other inputs. `summarise_exp` re-summarised every E07 row; the 1,101 existing rows
  of summary.csv came out numerically identical, so only the 18 new rows are committed.

## 2026-11-17: E20's zone share by one counting rule, with the input-deviation null (B5, T36) (Neel)
- Code 6aba58c: `attribution.zone_share`, the share of a per-point map inside the union of the zone windows,
  every grid point counted once. `50_attribution.py --exp E20` applies it per lap to three maps (a uniform map,
  the input deviation |x − base| over the channels of both input halves, and |IG| over channels), and keeps
  the old summed share beside each. `zone_mass` is unchanged (E22 and F11 use its per-zone masses). Per-lap
  maps weren't kept on 13 Nov, so E20 was rerun on machine B from E03's seed-0 checkpoints: 32.8 min at 8
  threads on the same 126,379 scored R test laps, then E22 (0.1 min). Pilot: 10.9 min.
- **Where the double count was.** The 64.8% coverage was already counted once per grid point
  (`zone_mask(...).any(0).mean()`), so it has none. The 95.3% came from `zone_mass`, which sums each window
  on its own, so a point in two overlapping windows counted twice, in the zones' total and in the lap's. The
  old headline set a share by one rule against a coverage by the other.
- **The old numbers reproduce exactly** before anything new is read: coverage 64.8%, |IG| 95.3% by the
  summed rule (median lap 96.3%), completeness 20 of 20 (median error 1.9%, largest 2.4%). The zone masses
  and profiles are numerically identical to the 13 Nov files (and to `results/tables/E20_zone_mass.csv.gz`),
  and F11 is byte-identical. Pilot: 64.4% and 94.5%, as on 13 Nov.
- **The windows' share of each map, mean over laps:**

  | map | every grid point once | windows summed one by one |
  |---|---|---|
  | uniform (the coverage) | 64.8% | 69.0% |
  | input deviation \|x − base\| | 79.0% | 81.9% |
  | \|IG\| | **94.4%** | 95.3% |

  Pilot, every point once: 64.4%, 78.6%, 93.5%.
- **Reading.**
  - The input deviation already puts 79.0% of itself in the windows, before any model looks: a lap differs
    from its session-mean lap mostly in the braking zones.
  - |IG| puts 94.4% there: **15.4 points above that null** (median lap +15.1). It is the higher of the two on
    99.9% of laps (159 of 126,379 are not).
  - The old comparison (95.3% against 64.8%, 30.5 points) mixed the two rules and had no null, so it showed
    about twice the concentration that survives. The sentence to keep: the CNN's attribution sits in the
    braking zones 15 points more than the laps' own differences do, at every circuit.
- **Per circuit** (32 circuits; E20.md has the table): |IG| minus the input deviation is positive at every
  circuit.
  - It is smallest where the windows already cover most of the lap: Monaco +4.8 (coverage 87.5%, deviation
    92.6%, |IG| 97.4%), Singapore +6.1, Budapest +6.8.
  - It is largest at the long-straight circuits: Las Vegas +25.0 (45.5%, 69.6%, 94.6%), Monza +24.8,
    Silverstone +24.4.
- **E21 and E22 don't move.** E22 rereads the same zone masses: median ρ +0.184 (IQR −0.143 to +0.478),
  ρ > 0 in 900 of 1,396 cells. E22.md, E22.csv, F12 and F3 came out byte-identical; the pilot E22 too
  (+0.167, 283 of 456).
- Outputs: `results/tables/E20.md` (the three shares overall and per circuit, and the old figure labelled
  "windows summed one by one"); `data/processed/ig_lap_share.csv.gz`, the per-lap shares (not committed).
- Machine A's tables still quote 95.3% (`hypotheses.md` H4, and the TODO T16 row); request under NEEL_TASKS
  "Requests for machine A".
## 2026-11-17: E35, matched tyres (T41, new)
- Added on 17 Nov at Aakarsh's request: part 2 had no tyre control. `scripts/81_tyres.py` uses E01 C1-LR and
  E03 CNN prediction files (seed 0), race laps, no training. Matched = the teammate drove a lap of the same
  race on the same compound with tyre age within ±3 laps (82% of laps); same-lap matched = both cars on the
  same lap on that footing (41%).
- CNN: all 0.930 [0.921, 0.940]; matched 0.933 (+0.003 [+0.001, +0.004]); not matched 0.922 (-0.007
  [-0.013, -0.000]); same-lap matched 0.929, pairs 0.982. C1-LR: 0.872, matched 0.871, same-lap matched 0.870.
- Matched accuracy is inside the full set's interval for both models, so by the rule fixed in T41 tyres are
  ruled out as a shortcut. If the model leaned on strategy, the unmatched laps (different tyres) would be the
  easy ones; they are slightly harder. The CNN's per-lap error is flat in tyre age (0.060-0.067, 0.073 in the
  oldest decile, 31+ laps) and in compound (hard 0.063, medium 0.063, soft 0.071).


## 2026-11-17: the team-ID CNN (B6, T24, E10b) (Neel)
- No code: E10b has been on main since 3fed85d. E03's CNN and recipe with the team lineage as the class, each
  lap scored among the lineages that have laps in its season (10 in every season, so chance is 0.100). Trained
  on the clean R+S laps of each fold's training circuits, early-stopped on its validation circuits, scored on
  the same scored R laps as every other model, at circuits it never saw. Run on machine B, seed 0: quick
  (top-1 0.161 after one epoch on three sessions; machine A had 0.163), pilot 15 min, full data 51 min (best
  epochs 3–5, validation accuracy 0.915–0.965 by fold).
- **Full data, R, 126,343 laps in 86 pair-seasons: top-1 0.946 [0.928, 0.961], top-3 0.992, chance 0.100.**
  Pilot: top-1 0.962 [0.954, 0.968], top-3 0.999 (43,313 laps).
- **Reading:** yes, easily. From one lap at a circuit it never trained on, the CNN names the team out of ten
  95% of the time. The car is very visible in these traces, which is why every other result compares
  teammates only (the trap slide, V7). The numbers aren't on one scale: this is 10-way, E03's 0.930 is
  2-way between teammates, and E10's 0.874 picks one driver of about 20. They show what is easy to read from
  a lap, not which task is harder.
- Outputs: the E10b rows in `results/summary.csv` (top-1, top-3, chance) and its pilot copy, the prediction
  files, `results/tables/E10b_folds.csv`.
## 2026-11-17: E31, track-temperature strata for dry laps (T10)
- Ran with no answer from the TA, as T10's default allows (laptop idle overnight). Full data, seed 0, 5 folds,
  race laps; strata = session-median track temperature against T08's tertiles (30.5, 38.5 C).
- Two fixes on the way: E31 looked for E30's dry models under `runs/E31*` (now `runs/E30*`), and the 12 pilot
  sessions without weather have no stratum, so their laps are left out of E31 (none in full data).
- Added a control arm, M1 `dry_ft`: the same fine-tune (lr 5e-4, up to 10 epochs, early stopping) on every
  dry training lap, no strata. Without it the specialists' gain can't be told apart from the extra epochs.
- M1, all strata: dry 0.937, dry_ft 0.952, temp_routed 0.952. Routed − dry +0.015 [+0.009, +0.023], but
  routed − dry_ft +0.000 [-0.002, +0.002] (cool -0.003, mid -0.001, hot +0.001, all inside 0). C2: routed −
  dry -0.001 [-0.002, +0.000]. So **track temperature adds nothing**; the whole gain is the extra fine-tune.
- Side finding, not acted on: a short low-lr fine-tune adds +0.015 to E30's dry CNN on dry laps, so E03's
  recipe stops a little early. E30's `wet_ft` gain over `dry` on wet laps may carry part of the same effect;
  the clean comparison there would be against a `dry_ft` scored on wet laps. Noted for the report's limits.


## 2026-11-17: E34, the CNN on every season (T37)
- Ran overnight: scripts/79_season_cnn.py on 2018-24 (seed 0), and seeds 1-2 on 2025 and 2026.
  Same recipe as the 16 Nov run; results/tables/E34_cnn.md.
- M1 within a season: 2018 0.957, 2019 0.899, 2020 0.873, 2021 0.923, 2022 0.942, 2023 0.938,
  2024 0.932, 2025 0.974 (3 seeds), 2026 0.886 (3 seeds).
- 2026 is not the lowest: 2020 is, and 2026 sits 0.5 SE above it. By the two-SE rule fixed in T37,
  no clear change for the CNN either. The 2025 -> 2026 drop I flagged on 16 Nov is mostly 2025
  being the easiest season, not 2026 being unusual.
- The CNN beats C1-LR in every season (+0.044 to +0.127). The margin is largest in 2026, so the
  shallow features lose more of the teammate signal in 2026 than the CNN does.

## 2026-11-17: full throttle clipped to 100 (B7, T38, E07 `all_thrclip`) (Neel)
- Code fe38308: E07 `all_thrclip` runs only when `--variant` names it. It gives LapData an in-memory copy of X
  with every throttle reading >= 95 set to 100, so the session means LapData takes are clipped the same way;
  LapData itself is unchanged (no test change). Checked on the pilot data: only the two throttle input
  channels change, in both halves. Full data: 60% of throttle samples are >= 95, and exactly 99 is 8.9% of
  all samples against 46.7% at exactly 100 (a 3,000-lap sample), so the clip touches a large share of
  the trace. Run on machine B, seed 0: quick, pilot 19.2 min, full data 84.7 min (best epochs 4–8).
- **M1, seed 0, single lap [95% CI] / same-lap pairs, against E03 (the same CNN, unclipped) at seeds 0 / 1 / 2:**

  | split | all_thrclip | E03 seeds 0 / 1 / 2 |
  |---|---|---|
  | R | 0.935 [0.926, 0.943] / 0.987 | 0.930 / 0.933 / 0.933 |
  | Q | 0.863 [0.849, 0.878] / 0.960 | 0.861 / 0.868 / 0.859 |
  | R clean air | 0.934 / 0.985 | 0.929 / 0.934 / 0.931 |

  Pilot: R 0.923 against 0.924 for the unclipped input, Q 0.834 against 0.841.
- **The reading fixed in NEEL_TASKS B7:** inside the three-seed range means the CNN doesn't lean on the
  artefact; a clear drop means part of the 0.93 was calibration. **There is no drop.** On R the clipped CNN
  is 0.002 above the top of the range (0.935 against 0.933), on Q it is inside it, and on clean air it equals
  the top. So the throttle calibration (99 against 100 at full throttle) is not what the CNN separates
  teammates by; the 0.93 stands without it. This is one seed, and 0.002 above the range is within what a
  seed moves, so we don't read it as a gain.
- `summarise_exp` re-summarised every E07 row; the 1,242 existing rows of summary.csv came out numerically
  identical, so only the 9 new rows are committed. The rebase of the pilot commit had duplicated 24 pilot
  rows; f9c1aa0 rebuilt that file from origin plus the 9 new rows.
- This was the last item of machine B's 16 Nov list (B0–B7).
## 17 Nov 2026: E30 seeds 1-2 for M1 (T25)

- Seeds 1 and 2 of every M1 arm, folds 0-4. Two fixes to `72_wet.py`: extra seeds return after
  training (the report step needs all arms), and the wet-arm choice and λ read seed 0 rows only
  (the folds table now holds three seeds and the fold-0 lookup broke). E30.md is unchanged.
- R single on wet races, seeds 0/1/2: dry 0.921 / 0.888 / 0.881, pooled 0.918 / 0.900 / 0.907,
  wet_ft 0.914 / 0.917 / 0.913. Seed 0 was a lucky draw for the dry arm; with three seeds wet_ft
  is level with or ahead of the dry arm on wet laps, which the seed-0 table hid.

## 17 Nov 2026: T1 bounds follow the 20-lap rule (the 16 Nov proposal, agreed)

- `40_q3.py`'s `t1_tables` now blanks a pair-season's T1 accuracy when either driver has under 20
  laps, the rule every score already follows. The only cell it removes is LAW/VER 2025 (5 laps,
  0.417). E25 gained a `--rescore` path, so nothing was retrained.
- E17's `t1_e03` mean 0.908 -> 0.957 (10 pairings), E25's `t1_2025` 0.912 -> 0.974 (8 continuing
  pairs), matching the ladder. Model accuracies, intervals and p-values are unchanged; F10 loses
  the LAW/VER tick.
- E18 and E19 were left as committed: rescoring them only moved random draws (they share one
  generator with E17), and neither uses an E03 bound.

## 18 Nov 2026: T26 report figures, and what "from results/ only" can mean

- P10.2 wants every figure rebuilt "from `results/` only". No figure script does that: all load
  the lap table in `data/processed/`, and 18 of the 30 report figures are drawn at the end of the
  run that trains their model. `notebooks/07_final_figures.ipynb` keeps the rule that matters,
  no training: it redraws the 12 figures whose scripts only read files (F1, F4-F6, F10, F14,
  F22-F24, F26-F28, 13 min) and checks that the other 18 exist, naming the run that rebuilds each.
- Run on 18 Nov: every redrawn figure and table came out byte-identical to the committed one,
  apart from the new F1 and the changed V6. So the committed figures match the frozen results.
- F4 is V6's report version. Its ladder gained the GRU (3 seeds, 0.940), the no-stem LSTM, the
  uncapped M2 and the capped M2 as a first attempt, plus a macro-F1 column. The GRU is now the
  hero number, but its interval overlaps the CNN's (0.932), so the report calls them level.
- F5 is V3 and F6 is V4 (they replaced the mid-eval F5 and F6). `tiers.md` replaces Table 1's
  ranking.

## 18 Nov 2026: the final deck is HTML, and T26's tiers and ladder are corrected

- Aakarsh asked for the final deck in HTML with an F1 look instead of matplotlib slides. The
  slide charts are drawn in the browser (SVG), so they can animate. To keep AGENTS rule 11,
  the deck draws only what `scripts/83_deck_data.py` writes to `report/slides/data.js`, from
  summary.csv through `evaluate.report_row` and from the result tables. The report keeps the
  matplotlib figures. `report/slides/final.pdf` is the deck printed from `deck.html?print`.
- V6 (the report's F4) and the deck's ladder had left out M5 (triplet embedding, 0.947, one
  seed) and M4 fine-tuned (0.915). Both are in now, so the best row is M5, as in tiers.md.
- tiers.md was from 16 Nov, before the GRU's seeds 1-2. Rerun: tier 1 is M5 and the GRU
  (0.940, 3 seeds); the GRU no longer differs from the CNN (+0.008 [-0.003, +0.019]), so the
  CNN, the LSTMs and the GRU are level and only M5 is clearly above the CNN.
- hypotheses.md still has notes from before T35 and T36 in two verdict cells (H1' the car,
  H4 where). The deck shows only each verdict's category; the text is for T27 to update.

## 2026-11-18: the deck's questions slide, and the rain headline

- Slide 22 now answers every question of research_questions.pdf (Q1–Q9) on one click each:
  the answer, the 8/14 Oct threshold, a small chart and the slides with the evidence. Its
  numbers are `rq` in data.js, read by `83_deck_data.py` from the tables; nothing is typed in.
  The scorecard it replaces is a backup slide.
- The rain slide said rain costs the dry-trained CNN 3.3 points. That compared every dry race
  with every wet race, which are different pair-seasons. Like for like (E30 Q4, the same 58
  pair-seasons, seed 0) the gap is -1.0 [-3.3, +0.9], so the headline is now that.
- The controls slide gains E35's matched-tyres row (seed 0, read from E35.md, which has no
  summary.csv row). The cost chart shows the GRU's 3-seed mean, as the ladder does.


## 2026-11-21: 62_compare rerun after B1 and T36

- T36 reworded E20, so 62_compare's regex stopped matching and hypotheses.md, five_axes.md and
  E24.md were last written on 16 Nov. The parse now reads the counted-once coverage (64.8%), the
  input-deviation null (79.0%) and |IG| (94.4%).
- H4 where: partly → met, since |IG| sits 15.4 points above the null (the check T36 was for).
  The rerun also picked up what landed after 16 Nov: the GRU's 3 seeds (0.940 ± 0.003), E30's
  seeds 1-2 (CNN wet 0.908, dry 0.930) and E25's corrected T1 bound (0.974, 17 Nov). No model
  was retrained.
