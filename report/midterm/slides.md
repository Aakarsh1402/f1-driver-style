# Mid-eval deck (outline, draft of 20 Oct)

The plan is 9–10 slides in about 10 minutes, roughly 1 minute a slide (PLAN §9.1). Aakarsh presents
1–5 and Neel 6–10; both take questions. Each slide's title is its finding. Figures are V1–V6
(`docs/VISUALS.md`). Numbers come from `results/tables/` (named in each row) and are re-checked
against `tables.md` at the freeze (Thu 29 Oct).

| # | Title (the finding) | Content and figure | Numbers (source) | Who | State |
|---|---|---|---|---|---|
| 1 | One lap is enough to tell teammates apart on an unseen circuit | The question in one line; V6's hero number | best single-lap 0.884, same-lap pairs 0.958 (E08 C1-LR); updated if a deep model beats it | A | ready (`V6_answer.png`) |
| 2 | Name the driver from the whole grid and the car shows through | Why we only separate teammates; E10: the share of errors that go to the teammate, against chance | C2 all-driver: top-1 0.484, top-3 0.776; 17.2% of errors name the teammate vs 4.9% by chance (E10) [M1's head pending] | A | C2 numbers in (`E10.md`, `tables.md` Table 3); needs a small figure; M1 row on rerun |
| 3 | 151,100 clean laps from eight seasons, one lap on 1024 points | The data, the cleaning funnel (F2), the line-aligned grid; V1, the same-lap duel (LEC and SAI, Montréal 2023, lap 51, 0.003 s apart) | 370 sessions, 151,100 clean laps, ~4 Hz (`BUILD_INFO.json`, `data_qa.md`) | A | F2 ready; V1 ready (`V1_duel.png`, `anim/V1_duel.gif`) |
| 4 | Every number is on circuits the model never saw | 5 circuit folds; single-lap and same-lap pair accuracy; circuit bootstrap CI; permutation test; the pace-only row | 126,343 race laps, 86 pair-seasons; C0 0.520 (E01) | A | ready (needs a small fold diagram) |
| 5 | Simple features already separate teammates; the car shapes the corners | V6 ladder (classical rows); V3 per-pair spread; V5 eigen-corners | C1-LR 0.872 [0.862, 0.880] / 0.944; LDA 0.874; SVM 0.862; RF 0.855; C2 0.836; + zones 0.884; C3 0.663; pairs 0.64–0.99 (E01, E02, E08, E09) | A | V6, V3, V5 ready |
| 6 | [N: the finding from E03/E04] | V6 ladder with the modern rows; parameters and training time | [pending E03, E04] | N | waits on E03, E04 |
| 7 | Take away pace, traffic, gears or the race: still far above chance | V4 controls ladder; M1 dots when they exist; the 200- vs 1024-point grid | clean air 0.870; race→quali 0.787; pedals 0.787; gears/RPM 0.789; uncentred 0.816; + pace 0.876 (E05–E07) [M1 rows, E23 pending] | N | V4 ready with the C1-LR rows; M1 dots appear on rerun |
| 8 | What we changed from the proposal, and why | 4 lines: 1024 points, no DRS, one global masked model, DTW as a probe | — | N | ready (from PLAN §1) |
| 9 | Plan to the final | Q2's unseen season, Q3 through the teammate graph, the 2026 reset, SSL and learning curves, where style lives, Q6–Q9; the weeks to Gate 4 (Wed 18 Nov) | — | N | ready (from PLAN §5) |
| 10 | Backup: long-term teammates don't clearly converge | E28 first look (F15); V2 fingerprints | accuracy falls with seasons together for 13 of 23 pairs, slope −0.022/season [−0.045, +0.001], sign test p 0.68; distance 15 of 23, p 0.21 (`E28.md`) | A | F15 and V2 ready; M1 measure waits on E03 |

## Speaker notes (what to say, and the question to expect)
1. "Two teammates, same car, same race. From one lap of telemetry, we say who drove it 88% of the
   time, on a circuit the model has never seen." *Q: Is that just the faster driver?* No: lap time
   alone is at 52% (slide 4).
2. "If you ask a model for the driver out of all 20, it confuses teammates three and a half times
   more often than chance: 17% of its mistakes are the teammate, against 5%. The car shows through.
   So we only ever ask 'which of the two teammates?'" *Q: Do teammates have identical cars?* No: setups and engine modes
   differ. Slide 7's controls bound how much of the signal that is.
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
6. [N]
7. "Traffic, fuel and tyres, gears: take each away and accuracy stays far above chance. Centring is
   worth 5 points in races and 10 in qualifying." *Q: Is centring leakage?* No labels are used, and
   it is the same operation on a new circuit.
8. Read the four lines; one sentence of why for each.
9. "After the mid-eval: does style follow a driver to a new team? We predict first-time pairings,
   like HAM–LEC in 2025, through their past teammates."
10. Only if asked. "With the same training budget every season, pairs split both ways: PER/VER get
    harder to tell apart, LEC/SAI easier. Over 23 pairs it's 13 down and 10 up, which is a coin
    flip." *Q: Why a fixed budget?* A season with more races gives more training laps, which
    alone makes a pair look more separable. If asked what an easy pair looks like, V2: LEC stays on
    the throttle longer than SAI into all six braking zones at Montréal, on almost every lap;
    HUL and MAG differ less, and not the same way at every corner.
