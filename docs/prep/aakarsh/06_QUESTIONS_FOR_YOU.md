# 06 · Questions for you (with short answers)

The questions most likely to land on you, during or after slides 1–10. Practise out loud on Sun 29 and Mon 30:
cover the answer, say yours, compare (or have a friend read you the questions). On the morning of 1 Dec, Neel
asks you ten of these and you ask him ten of his.

---

## The question and the trap

1. **Your project in one sentence?** From one lap of F1 telemetry we tell which of two teammates drove it, on
   circuits the model never saw: 93–95%, against 52% from lap time.
2. **Why teammates only?** A model over all drivers mostly learns the car: 46% of its errors are the teammate
   (5% by chance), and a team-ID model gets 95%. Teammates share the car.
3. **Do teammates have identical cars?** No: setups and engine modes can differ. That's why Neel's Part 2 runs
   controls, including a seat placebo.
4. **What's new since the mid-eval?** An RNN (level with the CNN), F1 and a proper lap-time baseline, weather
   routing (adds nothing), and a whole set of tests: controls, a seat placebo, portability, where in the lap.
5. **What's the most surprising finding?** The CNN beats hand-built features even with 10 laps per driver; and a
   new teammate hurts more than a new team (Neel's part).

## Data

6. **Where's the data from?** FastF1: official timing and car data, 2018–25, every race, qualifying and sprint
   (370 sessions); speed, throttle, brake on/off, gear, RPM at about 4 samples a second.
7. **Why not practice?** Fuel loads and test programmes are unknown.
8. **What's a clean lap?** No pit, green flag all lap, not lap 1, not deleted, good data, within 107% of the
   best (103% in qualifying). 151,100 of them.
9. **Why distance and not time?** At the same moment, two drivers are at different places; on distance, the same
   index is the same place on track.
10. **Why 1024 points?** ~5 m apart. 200 points is coarser than the data in slow corners; the CNN loses 6
    points at 200.
11. **Isn't centring leakage?** It subtracts the session's average lap, computed without knowing who drove which
    lap; the same step works on any new session.
12. **Why drop DRS?** In races it opens only within 1 s of the car ahead, so it tells you about traffic.

## How we score

13. **Why folds by circuit?** Laps of one race share weather, grip and traffic; a random split would let the
    model recognise the race. Every number is on circuits never trained on.
14. **What's single-lap accuracy?** For each pair-season, the average of the two drivers' hit rates (balanced),
    then averaged over pair-seasons.
15. **Why balanced?** Teammates have different lap counts; always guessing the one with more laps would look
    good otherwise.
16. **What's a same-lap pair?** Both drivers' lap n of the same race; right if the model scores A's lap higher
    than B's. In qualifying, each driver's k-th clean lap.
17. **Why is pair accuracy higher?** Same conditions for both laps: a two-way choice, a ranking.
18. **What does the interval mean?** The range the number would fall in 95% of the time with a different set of
    circuits: 1000 re-draws of whole circuits.
19. **What does p ≤ 0.001 mean?** We shuffled the driver names 1000 times; no shuffle scored as well as the real
    model. 0.001 is the smallest p possible with 1000 shuffles.
20. **How many laps are tested?** 126,343 race laps in 86 pair-seasons, the same for every model.

## Lap time and F1 (your items)

21. **Why does lap time fail?** Lap times vary by ~0.9 s within a race (fuel, tyres, traffic); half of teammate
    pairs differ by only 0.06–0.28 s.
22. **Where does it work?** Big gaps: TSU–VER 2025 (1 s/lap) 66% single, 92% on same-lap pairs; VER–HAD 2026
    65%.
23. **Did you correct for fuel and tyres?** Yes: 53.8%. Still near chance.
24. **What did F1 change?** Only the lap-time model: 52.0% → 50.1%, because it leans towards one driver. For
    every telemetry model, F1 = balanced accuracy.
25. **Why do same-lap pairs help lap time so much?** Comparing both drivers' same lap cancels the race's drift
    (fuel, tyre phase), leaving only the gap.

## Laps to identify, team ID (your items)

26. **How many laps do you need?** One gives 93–94%; three in a row from a race give 95–96%; it saturates.
27. **Why does it saturate?** Laps in a row are correlated, and errors cluster in particular races. Independent
    votes would give 99.98% at 10 laps; we get 95.4%; shuffled across races, 99.6%.
28. **Does pooling help lap time?** No: 52% however many laps; the information isn't there.
29. **What's the team-ID CNN?** The same CNN asked for the team: 94.6% vs 10% chance. The car is the loudest
    signal, which is why we only compare teammates.

## The models (short answers; hand over for more)

30. **Which model is best?** The triplet embedding (94.7%, one run); the GRU (94.0%) and the CNN (93.2%) are
    statistically level; we use the CNN as the best value. → Neel for details.
31. **Is 94% vs 93% meaningful?** No: paired, the GRU − CNN difference is +0.8 points with an interval from −0.3
    to +1.9: level.
32. **Did you try an RNN as we asked?** Yes, bidirectional LSTM and GRU; the GRU is level with the CNN. → Neel.
33. **Why does the small CNN beat the Transformer?** The Transformer has 4.5× the parameters for the same data and
    has to learn that nearby points matter; the CNN has that built in. → Neel.
34. **What's the classical model?** Logistic regression on 12 numbers per lap (throttle use, braking, shifts):
    87.2%; with per-corner features 88.4%.

## Process

35. **How do you make sure the numbers are right?** One evaluator for every model, the same test laps, frozen
    splits, every script checked on a small pilot dataset against expected numbers, tests before every push.
36. **Did you use AI tools?** Yes, Claude Code wrote much of the code under written rules; we directed it,
    checked the results, and can explain every choice.
37. **What hardware?** Two laptop CPUs, no GPU. The CNN trains in under an hour for all five folds.
38. **Who did what?** We both worked on everything; for the talk, I present the question and Part 1, Neel the
    tests, portability and model comparison.
