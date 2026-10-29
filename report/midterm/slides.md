# Mid-eval deck (outline, draft of 20 Oct; numbers frozen 29 Oct)

The plan is 9–10 slides in about 10 minutes, roughly 1 minute a slide (PLAN §9.1). Aakarsh presents
1–5 and Neel 6–10; both take questions. Each slide's title is its finding. Figures are V1–V6
(`docs/VISUALS.md`). Numbers come from `results/tables/` (named in each row) and are re-checked
against `tables.md`, frozen on 29 Oct.

| # | Title (the finding) | Content and figure | Numbers (source) | Who | State |
|---|---|---|---|---|---|
| 1 | One lap is enough to tell teammates apart on an unseen circuit | The question in one line; V6's hero number | best single-lap 0.932 ± 0.002 over 3 seeds, same-lap pairs 0.987 (E03 M1); best classical 0.884 (E08) | A | ready (`V6_answer.png`, redrawn 29 Oct) |
| 2 | Name the driver from the whole grid and the car shows through | Why we only separate teammates; E10: the share of errors that go to the teammate, against chance | C2 all-driver: top-1 0.484, 17.2% of errors name the teammate vs 4.9% by chance; M1: top-1 0.874, top-3 0.984, 46.4% of errors to the teammate (E10) | A | numbers in (`tables.md` Table 3); figure F8 (`results/figures/F8.png`) or a small two-bar version |
| 3 | 151,100 clean laps from eight seasons, one lap on 1024 points | The data, the cleaning funnel (F2), the line-aligned grid; V1, the same-lap duel (LEC and SAI, Montréal 2023, lap 51, 0.003 s apart) | 370 sessions, 151,100 clean laps, ~4 Hz (`BUILD_INFO.json`, `data_qa.md`) | A | F2 ready; V1 ready (`V1_duel.png`, `anim/V1_duel.gif`) |
| 4 | Every number is on circuits the model never saw | 5 circuit folds; single-lap and same-lap pair accuracy; circuit bootstrap CI; permutation test; the pace-only row | 126,343 race laps, 86 pair-seasons; C0 0.520 (E01) | A | ready (needs a small fold diagram) |
| 5 | Simple features already separate teammates; the car shapes the corners | V6 ladder (classical rows); V3 per-pair spread; V5 eigen-corners | C1-LR 0.872 [0.862, 0.880] / 0.944; LDA 0.874; SVM 0.862; RF 0.855; C2 0.836; + zones 0.884; C3 0.663; pairs 0.64–0.99 (E01, E02, E08, E09) | A | V6, V3, V5 ready |
| 6 | A small CNN beats the bigger models: 93% against 92% and 90% | V6 ladder (modern rows); parameters and time per epoch | M1 0.932 ± 0.002 (140k params, ~80 s/epoch); M1b 0.915 (254k, ~340 s); M2 0.899 (635k, ~157 s, 25 laps per driver-session) (E03, E04) | N | numbers in; title is a draft for N |
| 7 | Take away pace, traffic, gears or the race: still far above chance | V4 controls ladder; M1 dots when they exist; the 200- vs 1024-point grid | C1-LR / M1: clean air 0.870 / 0.931; race→quali 0.787 / 0.863; pedals 0.787 / 0.844; gears/RPM 0.789 / 0.923; uncentred 0.816 / 0.879; 200 points — / 0.866; + pace 0.876 / — (E05–E07, E23) | N | V4 ready with both branches (redrawn 29 Oct) |
| 8 | What we changed from the proposal, and why | 4 lines: 1024 points, no DRS, one global masked model, DTW as a probe | — | N | ready (from PLAN §1) |
| 9 | Plan to the final | Q2's unseen season, Q3 through the teammate graph, the 2026 reset, SSL and learning curves, where style lives, Q6–Q9; the weeks to Gate 4 (Wed 18 Nov) | — | N | ready (from PLAN §5) |
| 10 | Backup: long-term teammates don't clearly converge | E28 first look (F15); V2 fingerprints | accuracy falls with seasons together for 13 of 23 pairs, slope −0.022/season [−0.045, +0.001], sign test p 0.68; distance 15 of 23, p 0.21 (`E28.md`) | A | F15 and V2 ready; M1 measure waits on E03 |

## Speaker notes (what to say, and the question to expect)
1. "Two teammates, same car, same race. From one lap of telemetry, we say who drove it 93% of the
   time, on a circuit the model has never seen; 99% if we have both drivers' version of the same
   lap." *Q: Is that just the faster driver?* No: lap time alone is at 52% (slide 4).
2. "If you ask the CNN for the driver out of all 20, it's right 87% of the time and almost always
   finds the right car: 46% of its mistakes are the teammate, against 5% by chance. The car is easy;
   the two drivers of one car are the hard part. So we only ever ask 'which of the two teammates?'"
   *Q: Isn't 46% worse than the classical 17%?* No: the CNN makes far fewer mistakes (about 6% of
   laps go to the teammate, against 9% for the classical model); what's left is the teammate.
   *Q: Do teammates have identical cars?* No: setups and engine modes differ. Slide 7's controls
   bound how much of the signal that is.
3. "Every lap goes on 1024 points from line to line, so the same index is the same place on track."
   Show V1: same lap time, different braking points. LEC is 0.26 s up after 1.9 km and SAI takes
   it back under braking for T8, T10 and T14. *Q: Why not time?* The same instant is a different
   place on track for each driver.
4. "Folds are whole circuits. Random lap splits would leak, because laps of one race look alike."
   *Q: Why is pair accuracy higher?* Two laps in identical conditions only need to be ranked.
5. "Logistic regression and LDA are best, so the boundary is close to linear. The global model costs
   3.6 points but serves every pair. The spread between pairs, 0.64 to 0.99, is bigger than between
   models. The biggest corner difference, braking later, is mostly the car's: 92% of its spread is
   between teams, and both Ferraris score the same. Braking deeper is less so, 65%: HAM and RUS split
   on it." *Q: What is PCA doing here?* The eigenfaces idea, for 500 m of braking zone.
6. [N to finalise] "We tried three deep models on the same input and splits. The smallest, a 1D
   CNN, is the best, 93%, and the same over three seeds to ± 0.2. InceptionTime is 92% and the
   Transformer 90%, with two and four times the parameters: about 100,000 laps per fold doesn't
   need more capacity." *Q: Why does the Transformer do worse?* It sees fewer laps (25 per
   driver-session, for time) and has no built-in locality, which the CNN's convolutions give for
   free.
7. "Traffic, fuel and tyres, gears: take each away and accuracy stays far above chance, for both
   branches. Centring is worth 5 points for both. The CNN on gears and RPM alone is at 92%, almost
   all of its 93%." *Q: Is gears/RPM the car?* Partly maybe: gearing and engine maps are the car's,
   but when to shift is the driver's, and this test can't separate them. *Q: Is centring leakage?*
   No labels are used, and it is the same operation on a new circuit.
8. Read the four lines; one sentence of why for each.
9. "After the mid-eval: does style follow a driver to a new team? We predict first-time pairings,
   like HAM–LEC in 2025, through their past teammates."
10. Only if asked. "With the same training budget every season, pairs split both ways: PER/VER get
    harder to tell apart, LEC/SAI easier. Over 23 pairs it's 13 down and 10 up, which is a coin
    flip." *Q: Why a fixed budget?* A season with more races gives more training laps, which
    alone makes a pair look more separable. If asked what an easy pair looks like, V2: LEC stays on
    the throttle longer than SAI into all six braking zones at Montréal, on almost every lap;
    HUL and MAG differ less, and not the same way at every corner.
