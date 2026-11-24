# Aakarsh's guide: start here

You have two jobs from Sat 28 Nov to the morning of Tue 1 Dec:
1. **The deck:** editing, formatting and the final PDF. The deck already exists
   (`report/slides/deck.html`, 23 main slides + 4 backups). Chapter 04 is your to-do list for it, with the
   content for every slide to add or fix.
2. **Your 20% of the understanding:** the opening and Part 1 of the talk (slides 1–10), which you present.
   That includes four things we did since the mid-eval: the F1 score, the pace baseline, the team-ID CNN and
   "how many laps does it take". Neel takes the other 80% (Parts 2–4, design decisions, implementation) and
   backs you up.

This guide assumes you know nothing about the project's internals. Everything is explained from scratch.
Every number in it comes from `results/summary.csv` and `results/tables/`, the same files the deck reads.

## The chapters

| # | Chapter | Time |
|---|---|---|
| 00 | Start here (this file): the job and the schedule | 15 min |
| 01 | The project in simple words: F1, the question, the data, how we score, the models | 3 h |
| 02 | Your part: what we did since the mid-eval in Part 1, and the design decisions behind your slides | 2.5 h |
| 03 | Your slides, 1–10: what's on each, what to say, the questions it invites | 2 h |
| 04 | The deck job: how the deck works and the to-do list (with content) | 4–5 h of work |
| 05 | Neel's part in one page: enough to follow and to hand over | 45 min |
| 06 | Questions for you, with answers | 1.5 h |
| 07 | Numbers to know | 30 min |

## Your schedule

| When | What | Hours |
|---|---|---|
| **Sat 28, morning** | `git pull`. Open the deck (Chrome, `report/slides/deck.html`; N = notes, O = overview). Read 00 and 01 | 3.5 |
| **Sat 28, afternoon** | Deck tasks 1–4 of chapter 04 (TA slot length, the three speaker-note fixes, the "since the mid-eval" slide). Commit and push | 2.5 |
| **Sat 28, late afternoon** | Read 02 | 2 |
| **Sat 28, evening** | **1 h with Neel:** he tells you the story of Parts 2–4 in 15 minutes; you agree who presents which slide (suggested: you 1–10, Neel 11–23) | 1 |
| **Sun 29, morning** | Read 03; say your slides 1–10 out loud twice, timed | 3 |
| **Sun 29, afternoon** | Deck tasks 5–8 (backup slides: design decisions, implementation, model diagrams; cuts if the slot is short); re-export the PDF | 3 |
| **Sun 29, evening** | **With Neel:** first full run-through, timed. Note every place either of you reached for a whiteboard | 1.5 |
| **Mon 30, morning** | Read 05, 06, 07. Fix the deck from last night's notes | 3 |
| **Mon 30, afternoon** | **With Neel:** mock viva (each asks 20 questions from the other's question chapter), two more run-throughs, and the no-whiteboard test (each presents one of the other's slides using only the slide) | 3 |
| **Mon 30, 21:00** | **Freeze the deck.** Final PDF, committed, pushed, on a USB stick | 0.5 |
| **Tue 1, morning** | Chapter 07 again; one run of slides 1–10; laptop, charger, HDMI adapter, PDF on USB | 1 |

If a day slips, keep the order and cut practice time, not the deck freeze.

## The talk in one paragraph (learn this first)

> Formula 1 cars log speed, throttle, brake, gear and RPM several times a second. Two teammates drive the
> same car, in the same races and the same weather. We asked whether one lap of that data is enough to say
> which teammate drove it, on a circuit the model has never seen. Lap time alone is barely better than a coin
> flip (52%). The telemetry gets 93–95%. We then tested whether that is really the driver, not the car, the
> seat, the sensors, the tyres or the traffic: it survives every test. We measured how far it carries: most of
> it survives a new season, less of it a new teammate or the new 2026 cars. And we compared about fifteen
> models: every deep model beats every classical one, a small CNN is the best value, and a few ideas didn't
> help.

## Ground rules for the viva

1. **Never invent a number.** Say "about" and the size, or "Neel has that one".
2. **Hand over cleanly.** For questions on models, controls, portability, design or code: "Neel ran that part;
   Neel?" That's fine and expected, since you agreed the split.
3. **Short answers.** One or two sentences, then stop.
4. **If asked whether we used AI tools:** yes, Claude Code wrote much of the code under our written rules;
   we can explain every choice. Be plain about it.
