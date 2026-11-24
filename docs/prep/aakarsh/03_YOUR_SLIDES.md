# 03 · Your slides, 1–10

Open the deck in Chrome (`report/slides/deck.html`), press **N** for the notes. For each slide: what it
shows, a script (30–60 seconds), and the questions it invites. Say each script out loud until you don't need
to read it, then put it in your own words. (Slide numbers are as the deck stands on 24 Nov; if you add the
"since the mid-eval" slide after slide 3, everything after it moves up by one.)

**Your time budget:** if the slot is ~15 minutes, aim for **5–6 minutes for slides 1–10**.

---

## Slide 1 · Title: "Who's driving?"
**Shows:** F1 start lights (five columns, then a random hold, like a real start), then the title.

**Script:** wait for the lights to go out, then:
> "Formula 1 cars log speed, throttle, brake and gear many times a second. Two teammates drive the same car.
> We asked whether one lap of that data is enough to say which of them was driving."

## Slide 2 · "Same car, same lap, apart. One is Leclerc. Which one?"
**Shows:** Ferrari, Montréal 2023, lap 51: two laps replaying on the track at 6× speed, their traces, the time
interval between them. Build 1 reveals the names and the stretch where their speeds differ most; build 2 shows
the CNN's answer: both right.

**Script:**
> "Leclerc and Sainz, Canada 2023, lap 51. Both laps clean, three thousandths of a second apart. Lap time can't
> separate them. But look at the traces: braking points and throttle pick-up differ, even though the totals
> match. Our CNN, which never trained on Montréal, gets both laps right."

**Questions:**
- *"Cherry-picked?"* "We picked it because the two times are 3 ms apart, not for its score. Montréal is a test
  circuit of fold 1, so the model never trained there, and the numbers that matter are averages over every
  scored race lap."

## Slide 3 · "From one lap of telemetry, a model names the right teammate 94.7% of the time"
**Shows:** three bars racing to the chequered flag: lap time only (52.0%), logistic regression on 12 numbers
(87.2%), and the best model on the full traces (94.7%). On circuits never trained on, race laps.

**Script:**
> "Here's the whole talk in one picture. A model that only sees lap time is barely better than a coin, 52%.
> Twelve numbers describing how the lap was driven get 87%. The full traces get 95%. The rest of the talk is
> about whether to believe that: is it really the driver, how far does it carry, and which model to use."

**Questions:**
- *"Which model is 94.7%?"* "A CNN trained with a triplet loss, one run. Our main CNN is 93.2% over three
  seeds; we say 93 to 95% depending on the model."

## Slide 4 · "Ask a model to name the driver, and it mostly names the car"
**Shows:** a 2024 confusion matrix of a CNN choosing among all drivers (rows: true driver; columns: who the
model said), drivers grouped by team. Most errors sit inside the small team blocks.

**Script:**
> "First, the trap. Ask the same kind of model to name the driver out of the whole field and it's right
> about 87% of the time. Impressive? Look where the mistakes go: inside the team blocks. Almost half its
> mistakes name the teammate; by chance it would be about one in twenty. And a model asked only for the team
> gets 95%. The car is the strongest signal in the data. So from here on, every test is teammate against
> teammate: same car, same team, same races."

(Read the exact percentages off the slide; over all seasons it's 87.4% top-1, 46.4% of errors to the teammate
vs 4.9% by chance.)

**Questions:**
- *"Why not just do it N-way?"* "Because N-way rewards recognising the car. Teammates share the car, so
  separating them is the only test that has to use the driver."
- *"Is 46% of errors worse than the classical model's 17%?"* "No, the CNN makes far fewer errors overall (87%
  vs 48% top-1); what it still gets wrong is mostly the hard case, the teammate."

## Slide 5 · "Every lap becomes the same shape: five traces at 1024 points along the distance"
**Shows:** the data funnel (367 sessions 2018–25 → 181,865 laps with telemetry → 151,100 clean laps → 95
teammate pairs × season), the five traces, and the 12 numbers per lap.

**Script:**
> "Our data: every race, qualifying and sprint from 2018 to 2025, from FastF1. After removing pit laps, safety
> cars, lap 1 and slow laps, 151,000 clean laps from 95 teammate pairings. Every lap becomes five traces, speed,
> throttle, brake, gear and RPM, resampled to 1024 points along the distance, so the same corner sits at the
> same index for both drivers. Each lap is also centred on its session's average lap, which removes the
> circuit and the day. Or, for the classical models, 12 numbers per lap."

**Questions:**
- *"Why distance, not time?"* "So the same corner sits at the same index for both drivers; time would shift
  with speed."
- *"Why 1024 points?"* "About 5 m apart. The proposal's 200 points were coarser than the data in slow corners;
  the CNN loses 6 points at 200."
- *"Isn't centring leakage?"* "It uses the session's laps but never who drove them, and it works the same on a
  new circuit."

## Slide 6 · "Two ways to score: a lap on its own, or against the teammate's same lap"
**Shows:** a lap goes into the model, which outputs a number s (positive = Leclerc, negative = Sainz). Single
lap: right if the sign points at the driver. Same-lap pair: right if s(LEC's lap) > s(SAI's lap).

**Script:**
> "Every model turns a lap into one number, s: positive means the first driver of the pair, negative the
> second. A single lap is right if the sign points at the driver who drove it: that's our headline. A same-lap
> pair takes both drivers' lap 51 of the same race: right if Leclerc's lap scores higher than Sainz's. Same lap,
> same fuel and tyres, so it's a two-way choice, and it scores higher: 98.7% against 93.2% for the CNN."

**Questions:**
- *"Is the pair score cheating?"* "No, it never sees a label; it just compares two laps under identical
  conditions, which is how an engineer would compare them."
- *"What's 'the same lap' in qualifying?"* "Each driver's k-th clean push lap in the session."

## Slide 7 · "Every number is measured on circuits the model has never seen"
**Shows:** the circuits in five folds, animated: the test circuits of each fold in red, three validation
circuits, the rest training. Each circuit tested exactly once.

**Script:**
> "We split by circuit, not by lap. Five folds: each time, one fold's circuits are the test, three circuits from
> another fold choose the settings, and the rest train. A random lap split would let the model memorise the
> track: a lap from the same race would be in training. So every number you'll see is on circuits the model
> never trained on."

**Questions:**
- *"Why not split by season?"* "We do that too, in Part 3: trained on 2018–23, tested on 2024–25. Within the
  benchmark, the circuit split is the hardest fair test."
- *"How were the folds made?"* "Balanced by expected lap count, written once on day one and never changed."

## Slide 8 · "Lap time alone gets 52%: it only works when one teammate is much faster"
**Shows:** one dot per teammate pair and season: lap-time accuracy against the pair's pace gap (rises with the
gap), and the CNN on the same pairs (high everywhere).

**Script:**
> "You asked at the mid-eval why lap time is so weak. Within one race a driver's lap times vary by almost a
> second, from fuel, tyres and traffic, but most teammates are only a tenth or two apart. So lap time only
> works when one teammate is much faster: Tsunoda next to Verstappen in 2025, a second a lap, gets 66% on
> single laps and 92% on same-lap pairs. The telemetry doesn't need a gap: pairs with identical pace are told
> apart almost as well as pairs a second apart. We also added an F1 score: it agrees with accuracy everywhere
> except lap time, which drops to 50%."

**Questions:**
- *"Did you correct lap time for fuel and tyres?"* "Yes: 53.8%. Still near chance."
- *"What about Verstappen and Hadjar in 2026?"* "0.83 s gap: lap time gets 65%."

## Slide 9 · "Every deep model beats every classical one; two share the top tier"
**Shows:** a "timing tower": every model on the same scored laps, classical (blue), deep (green), lap time
(grey); INT = gap to the leader in accuracy points.

**Script:**
> "Here's every model on exactly the same laps. Every deep model on the full traces beats every classical model
> on the 12 numbers: the jump is from about 87% to 93–95%. At the top, the triplet embedding and the GRU share
> the first tier; the GRU, the LSTMs and our CNN are statistically level, and we use the CNN as the best value.
> Neel will come back to the models in Part 4."

**Questions:**
- *"Is 94% vs 93% meaningful?"* "No: we compare them paired, on the same circuits; the GRU minus the CNN is
  +0.8 points with an interval from −0.3 to +1.9. We call them level."
- *"Why does the small CNN beat the Transformer?"* → "Neel has the details; in short, the Transformer has 4.5
  times the parameters for the same data and has to learn that nearby points matter."

## Slide 10 · "Pool three laps from one race and the best model goes from 94.3% to 96.1%"
**Shows:** accuracy against the number of consecutive laps pooled (1, 2, 3, 5, 10, 20) for the GRU, the CNN and
logistic regression.

**Script:**
> "And if you have more than one lap: averaging three laps in a row from one race takes the best model from 94
> to 96%. It saturates quickly, because the mistakes come in whole races, not single laps. Lap time stays at
> 52% however many laps you pool: the information isn't there. So one lap is enough, and it isn't pace.
> Neel will now try to explain it away."

(The last sentence is your handover to Neel.)

**Questions:**
- *"Why does it saturate?"* "Consecutive laps share fuel, tyres and traffic, so they're correlated; and errors
  cluster in particular races. If laps were independent, 10 laps would be 99.98%; we get 95.4%."

---

## Backup slide 25 (metrics) may also come to you
"Balanced accuracy and macro-F1 agree everywhere except where a model is guessing." Single-lap accuracy = ½
(A's laps called A / A's laps + B's laps called B / B's laps). Macro-F1 = the mean over the two drivers of
2·precision·recall/(precision + recall). Lap time: 0.520 against 0.501.
