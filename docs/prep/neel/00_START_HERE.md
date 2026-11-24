# Neel's guide: start here

You are going to present most of the final talk and answer most of the questions. This guide takes you from
zero to that. It assumes you know nothing about the project, very little machine learning, and only what
everyone knows about Formula 1. Every term is explained the first time it appears, and chapter 18 is a
glossary if you forget one.

**Your study window is four days: Tue 24 to Fri 27 Nov.** You have exams on 28–30 Nov, so nothing is planned
then. The last session is the morning of Tue 1 Dec, before the evaluation, with Aakarsh.

## What the evaluation is

Same format as the mid-eval (Wed 4 Nov, Prof. Sai Kiran Bulusu and our mentor TA Sai Aditya). We have to:
1. explain the project;
2. explain what we have done since the mid-eval;
3. explain our design decisions (what we chose and why);
4. show a brief idea of how it is implemented.

The deck is `report/slides/deck.html` in the repo (open it in Chrome); a PDF copy is
`report/slides/final.pdf`.

## Who does what

| | Aakarsh | You (Neel) |
|---|---|---|
| The deck (editing, formatting, the PDF) | all of it, 28–30 Nov | nothing to edit; check his new slides on 1 Dec |
| Understanding the work since the mid-eval | 20%: the opening and Part 1 | **80%**: Parts 2, 3 and 4, design decisions, implementation |
| Presents | slides 1–10 (plus a new "since the mid-eval" slide) | slides 11–23 |
| Viva questions | his slides and the basics | everything else; you back him up on his slides |
| Study window | Sat 28 Nov – Tue 1 Dec morning | **Tue 24 – Fri 27 Nov**, then Tue 1 Dec morning |

Because you can't meet during 28–30 Nov, this split *is* the agreement: Aakarsh's guide says the same. Send
him one message before Friday night to confirm it.

## Do these today

1. **Ask the TA how long our slot is** (and how much of it is questions). Tell Aakarsh the answer. The deck has
   23 main slides, about 20 minutes at a minute each; if the slot is ~15 minutes he moves 3–4 slides to
   backup (his guide lists which).
2. **Open `report/slides/deck.html` in Chrome** on your laptop and check it works offline (the fonts are in
   `report/slides/fonts/`). On 1 Dec, have `final.pdf` on your laptop as a backup to Aakarsh's.

## How to use this guide

- **Read the chapters in order.** Each one builds on the ones before. Don't skip chapters 01–04 even if they feel
  basic: later chapters use their words without explaining them again.
- **Every chapter ends with "Check yourself" questions.** Answer them out loud, as if to the professor, before
  you read the answers. If you can't, re-read that section. Being able to *say* it is the goal.
- **Say things out loud.** The evaluation is spoken.
- **Keep the deck open beside you** from chapter 08 on. Keys: → or space next; ← back; **N** speaker notes;
  **O** overview of all slides; **F** full screen; **Q** the questions slide (↑ ↓ pick a question); **C**
  colour scheme. The numbers on the slides fill in when a slide is shown; they come from
  `report/slides/data.js`, which a script writes from our result files. Nobody types numbers into the deck.
- **The boxes that start with "Say it like this"** are sentences you can use in the viva as they are.

## The chapters

| # | Chapter | What you get from it | Time |
|---|---|---|---|
| 00 | Start here | the plan | 15 min |
| 01 | F1 and the question | the F1 you need, the question, why teammates, the nine research questions | 1 h |
| 02 | Machine learning from zero | classification, training and testing, logistic regression, LDA, SVM, random forest, PCA, nearest neighbours, DTW | 2 h |
| 03 | Deep learning from zero | neural networks, training, CNN, LSTM, GRU, Transformer, InceptionTime, pretraining, triplet loss, integrated gradients | 2.5 h |
| 04 | Statistics from zero | balanced accuracy, F1, intervals, bootstrap, permutation test, sign test, paired differences, Spearman, seeds | 1.5 h |
| 05 | The data pipeline | FastF1 to the 1024-point lap, clean laps, centring, features, braking zones, weather | 1.5 h |
| 06 | How we score a model | folds by circuit, the scored laps, single-lap and same-lap pair accuracy, the rules | 1 h |
| 07 | Our models, one by one | every model, its settings and its number | 1 h |
| 08 | Since the mid-eval | the feedback, what we did, the 15 Nov review, the four-part story, every item | 1 h |
| 09 | Part 1 (Aakarsh presents it) | the facts to back him up | 30 min, optional |
| 10 | Part 2: is it really the driver? | every control, the seat placebo, the sensor artefacts, where in the lap | 2 h |
| 11 | Part 3: how portable is it? | next season, later seasons, new teammates, 2026, rain | 2 h |
| 12 | Part 4: which approach? | tiers, cost, learning curves, pretraining, the negatives | 1.5 h |
| 13 | Design decisions | 34 decisions: what we chose, the alternative, why | 1 h |
| 14 | Implementation | the code, the files, how a number gets from the data to the slide | 1 h |
| 15 | Slide by slide | what each slide shows, your script, the questions it invites | 2 h |
| 16 | Viva questions | 120 likely questions with short answers | 2 h |
| 17 | Numbers to know | one page to memorise | 30 min |
| 18 | Glossary | every term and code (E01, T1, M1, C2, ...) | reference |

About 25 hours in all.

## Your schedule

| Day | Read | Do | Hours |
|---|---|---|---|
| **Tue 24** (today) | 00, 01, 02 | Message the TA (slot length). Say the one-paragraph talk below out loud three times | 3.5 |
| **Wed 25** | 03, 04, 05, 06 | Draw the CNN and the GRU on paper from memory. Explain "same-lap pair" and "folds by circuit" out loud with no notes | 6.5 |
| **Thu 26** | 07, 08, 10, 11 (09 if time) | Go through slides 11–19 with the speaker notes on (N) | 6.5 |
| **Fri 27** | 12, 13, 14, 15, 16 | Present slides 11–23 out loud twice, timed. Answer 30 questions from chapter 16 out loud. Message Aakarsh to confirm the split | 8 |
| **Sat 28 – Mon 30** | — | **Exams. Nothing planned.** (If you have 15 spare minutes on Mon evening, read chapter 17.) Aakarsh edits the deck meanwhile | 0 |
| **Tue 1 Dec, morning** | 17 | 30 min: chapter 17. 15 min: Aakarsh's new slides (the "since the mid-eval" slide and the backups on design, implementation and the models). 30 min: your slides once aloud, timed. 45 min **with Aakarsh**: one full run-through, timed. 20 min: ask each other 10 questions. Check laptop, charger, PDF backup | 2.5 |

**Milestones.** By Wed night you can explain the project and how we score it. By Thu night, every result. By
Fri night, every slide and the common questions without notes.

**If a day slips:** keep the order and drop practice time, never the chapters. If you must drop something,
drop 09 (Aakarsh covers it) and the second half of 16 (read only the sections D–H you're weakest on).

## The talk in one paragraph (learn this first)

> Formula 1 cars log speed, throttle, brake, gear and RPM several times a second. Two teammates drive the same
> car, in the same races and the same weather. We asked whether one lap of that data is enough to say which
> teammate drove it, on a circuit the model has never seen. Lap time alone is barely better than a coin flip
> (52%). The telemetry gets 93–95%. We then tested whether that is really the driver and not the car, the seat,
> the sensors, the tyres or the traffic; it survives every test. We measured how far it carries: most of it
> survives a new season, less of it a new teammate or the new 2026 cars. And we compared about fifteen models:
> every deep model beats every classical one, a small CNN is the best value, and a few ideas (pretraining,
> warping, a Transformer) didn't help.

## Who presents which slide

| Slides | Part | Who |
|---|---|---|
| 1–5 | Opening: title, the duel, the headline, the trap, the pipeline | Aakarsh |
| new | What you asked for at the mid-eval (Aakarsh adds it after slide 3) | Aakarsh |
| 6–10 | Part 1: two ways to score, folds, lap time, the model ladder, laps to identify | Aakarsh |
| 11–14 | Part 2: is it really the driver? | **you** |
| 15–19 | Part 3: how portable is it? | **you** |
| 20–22 | Part 4: which approach, the questions slide | **you** |
| 23 | Close | **you** |
| backups | scorecard, metrics, negatives, the CNN's window; new: design decisions, implementation, the models | whoever is asked |

Slide numbers are as the deck stood on 24 Nov. After Aakarsh adds his slide your slides become 12–24; go by
the titles. Questions on models, design and implementation are yours, even when they come up during his
slides. Questions on the basics (what a same-lap pair is, why folds by circuit, why lap time fails) can be his.

## Ground rules for the viva

1. **Never invent a number.** If you don't remember it, say "about" and the rough size. Every number you need
   is in chapter 17.
2. **Say what a result does *not* show.** Many of our results have a "but": one seed, wide intervals, few pairs.
   Saying it first makes you look careful.
3. **Answer the question asked, in one or two sentences, then stop.** If they want more, they ask.
4. **"We don't know, and here's how we would test it"** is a good answer when it's true.
5. **If asked whether we used AI tools:** be honest. We used Claude Code, an AI coding assistant, to write and
   run much of the code under written rules (`AGENTS.md`). The question, the design, the checks and the
   interpretation are what this guide teaches, and you can explain every choice.
