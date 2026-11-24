# Neel's guide: start here

You are going to present most of the final talk and answer most of the questions. This guide takes you
from zero to that, in eight days. It assumes you know nothing about the project, very little machine
learning, and only what everyone knows about Formula 1. Every term is explained the first time it
appears, and chapter 18 is a glossary if you forget one.

## How to use this guide

- **Read the chapters in order.** Each one builds on the ones before. Don't skip chapters 01–04 even if they
  feel basic: the later chapters use their words without explaining them again.
- **Every chapter ends with "Check yourself" questions.** Answer them out loud, as if to the professor,
  before you open the answer. If you can't, re-read that section. Being able to *say* it is the goal,
  not having read it.
- **Say things out loud.** The evaluation is spoken. Explaining something to a wall is ten times better
  practice than reading it again.
- **Keep the deck open beside you** from chapter 08 on: `report/slides/deck.html` in Chrome.
  - → or space: next; ←: back; **N**: speaker notes; **O**: overview of all slides; **F**: full screen;
    **Q**: jump to the questions slide (↑ ↓ pick a question there); **C**: colour scheme.
  - The numbers on the slides fill in when a slide is shown. They come from `report/slides/data.js`,
    which a script writes from our result files. Nobody types numbers into the deck.
- **The boxes that start with "Say it like this"** are sentences you can use in the viva as they are.

## The chapters

| # | Chapter | What you get from it | Time |
|---|---|---|---|
| 00 | Start here (this file) | the plan | 15 min |
| 01 | F1 and the question | the F1 you need, the question, why teammates, the nine research questions | 1.5 h |
| 02 | Machine learning from zero | classification, training and testing, logistic regression, LDA, SVM, random forest, PCA, nearest neighbours, DTW | 3 h |
| 03 | Deep learning from zero | neural networks, training, CNN, LSTM, GRU, Transformer, InceptionTime, pretraining, triplet loss, integrated gradients | 3.5 h |
| 04 | Statistics from zero | balanced accuracy, F1, confidence intervals, bootstrap, permutation test, sign test, paired differences, Spearman, seeds | 2 h |
| 05 | The data pipeline | from FastF1 to the 1024-point lap, clean laps, centring, the features, the braking zones, the weather | 2.5 h |
| 06 | How we score a model | folds by circuit, the scored laps, single-lap and same-lap pair accuracy, the rules we kept | 1.5 h |
| 07 | Our models, one by one | every model, its exact settings and its number | 2 h |
| 08 | Since the mid-eval | the feedback, what we did about it, the 15 Nov review, the four-part story, every item | 1.5 h |
| 09 | Part 1 (Aakarsh presents it) | the facts you need to back him up | 1 h |
| 10 | Part 2: is it really the driver? | every control, the seat placebo, the sensor artefacts, where in the lap | 3 h |
| 11 | Part 3: how portable is it? | next season, later seasons, new teammates, 2026, rain | 3 h |
| 12 | Part 4: which approach? | tiers, cost, learning curves, pretraining, the negatives | 2 h |
| 13 | Design decisions | 30 decisions: what we chose, what else we could have done, why | 2 h |
| 14 | Implementation | the code, the files, how a number gets from the data to the slide | 2 h |
| 15 | Slide by slide | what each slide shows, your script, the questions it invites | 3 h |
| 16 | Viva questions | 120 likely questions with short answers | 3 h |
| 17 | Numbers to know | one page to memorise | 1 h |
| 18 | Glossary | every term and code (E01, T1, M1, C2, ...) | reference |

That is about 38 hours. The schedule below fits it into eight days with time to practise.

## Your schedule, Tue 24 Nov to Tue 1 Dec

If your exams take a day, move that day's chapters to the next day and drop practice time, never the
chapters. The order matters more than the dates.

| Day | Read | Do | Hours |
|---|---|---|---|
| **Tue 24** (today) | 00, 01, 02 (first half: up to and including logistic regression) | Say the elevator pitch from chapter 01 out loud three times | 3–4 |
| **Wed 25** | 02 (rest), 03 | Draw a 1D CNN and a GRU on paper from memory | 6 |
| **Thu 26** | 04, 05, 06 | Explain "same-lap pair" and "folds by circuit" out loud with no notes | 6 |
| **Fri 27** | 07, 08, 09 | Go through the deck once with the speaker notes on (N), slides 1–23 | 6 |
| **Sat 28** | 10, 11 | **Evening, 1 h with Aakarsh:** tell him the story of Parts 2–4 in 15 minutes, then answer his questions. Agree who presents which slide | 6 |
| **Sun 29** | 12, 13, 14 | Present slides 11–23 to yourself twice, timed. **Evening with Aakarsh:** first full run-through, timed | 6 |
| **Mon 30** | 15, 16, 17 | **With Aakarsh:** mock viva (each asks the other 20 questions from chapter 16 and his chapter 06), then two more run-throughs. Each of you presents one of the other's slides once, using only the slide (the "no-whiteboard test") | 6 |
| **Tue 1 Dec, morning** | 17 again | One calm run-through. Check the laptop, the charger, the PDF on a USB stick. Eat. | 1–2 |

**Milestones.** By Thu night you should be able to explain the project and how we score it. By Sat night,
every result. By Mon night, every slide and the common questions without notes.

## The talk in one paragraph (learn this first)

> Formula 1 cars log speed, throttle, brake, gear and RPM several times a second. Two teammates drive
> the same car, in the same races and the same weather. We asked whether one lap of that data is enough
> to say which teammate drove it, on a circuit the model has never seen. Lap time alone is barely better
> than a coin flip (52%). The telemetry gets 93–95%. We then tested whether that is really the driver and
> not the car, the seat, the sensors, the tyres or the traffic; it survives every test. We measured how far
> it carries: most of it survives a new season, less of it a new teammate or the new 2026 cars. And we
> compared about fifteen models: every deep model beats every classical one, a small CNN is the best
> value, and a few ideas (pretraining, warping, a Transformer) didn't help.

## Who presents what (suggested; agree it with Aakarsh on Sat 28)

| Slides | Part | Who |
|---|---|---|
| 1–5 | Opening: title, the duel, the headline, the trap, the pipeline | Aakarsh |
| 6–10 | Part 1: two ways to score, folds, lap time, the model ladder, laps to identify | Aakarsh |
| 11–14 | Part 2: is it really the driver? | Neel |
| 15–19 | Part 3: how portable is it? | Neel |
| 20–22 | Part 4: which approach, the questions slide | Neel |
| 23 | Close | Neel |
| 24–27 + new backups | Backup: scorecard, metrics, negatives, the CNN's window | whoever is asked |

Aakarsh is adding a "what you asked for at the mid-eval" slide after slide 3, plus backup slides on design
decisions, the implementation and the models (his chapter 04). After that your slides are 12–24. Check his
new slides on Sun 29: the design and implementation backups are yours to answer from.

Questions on models, design and implementation are yours, even when they come up during Aakarsh's
slides. Questions on the basics (what a same-lap pair is, why folds by circuit, why lap time fails) can be
his.

## Ground rules for the viva

1. **Never invent a number.** If you don't remember it, say "about" and the rough size, or say where it
   is ("it's in the portability table; it was around 60%"). Every number you need is in chapter 17.
2. **Say what a result does *not* show.** The evaluators liked that we were honest at the mid-eval. Many of
   our results have a "but": one seed, wide intervals, few pairs. Saying it first makes you look careful.
3. **Answer the question asked, in one or two sentences, then stop.** If they want more, they ask.
4. **"We don't know, and here's how we would test it"** is a good answer when it's true.
