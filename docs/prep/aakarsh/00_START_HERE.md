# Aakarsh's guide: start here

You have two jobs from Sat 28 Nov to the morning of Tue 1 Dec:
1. **The deck:** editing, formatting and the final PDF. The deck already exists (`report/slides/deck.html`,
   23 main slides + 4 backups). Chapter 04 is your to-do list for it, with the content for every slide to add
   or fix.
2. **Your 20% of the understanding:** the opening and Part 1 of the talk (slides 1–10), which you present.
   That includes four things we did since the mid-eval: the F1 score, the pace baseline, the team-ID CNN and
   "how many laps does it take". Neel takes the other 80% (Parts 2–4, design decisions, implementation) and
   backs you up.

**Neel has exams on 28–30 Nov**, so you won't meet until the **morning of Tue 1 Dec**. You work alone until
then. Everything you need is in this guide, and the split below is already agreed in both guides.

This guide assumes you know nothing about the project's internals. Every number in it comes from
`results/summary.csv` and `results/tables/`, the same files the deck reads.

## What the evaluation is

Same format as the mid-eval (Wed 4 Nov, Prof. Sai Kiran Bulusu and our mentor TA Sai Aditya). We have to:
1. explain the project;
2. explain what we have done since the mid-eval;
3. explain our design decisions (what we chose and why);
4. show a brief idea of how it is implemented.

## Who does what

| | You (Aakarsh) | Neel |
|---|---|---|
| The deck (editing, formatting, the PDF) | **all of it** | nothing; he sees your new slides on 1 Dec |
| Understanding the work since the mid-eval | **20%**: the opening and Part 1 | 80%: Parts 2, 3 and 4, design decisions, implementation |
| Presents | **slides 1–10, plus your new "since the mid-eval" slide** | slides 11–23 |
| Viva questions | your slides and the basics | everything else; backs you up |
| Study window | **Sat 28 Nov – Tue 1 Dec morning** | 24–27 Nov, then Tue 1 Dec morning |

Neel will have asked the TA for the slot length before the 28th; check your messages for the answer. If you
don't have it, ask the TA yourself first thing on Saturday (chapter 04, task 1).

## The chapters

| # | Chapter | Time |
|---|---|---|
| 00 | Start here (this one): the job and the schedule | 15 min |
| 01 | The project in simple words: F1, the question, the data, how we score, the models | 2.5 h |
| 02 | Your part: Part 1 since the mid-eval, and the design decisions behind your slides | 2 h |
| 03 | Your slides, 1–10: what's on each, what to say, the questions it invites | 1.5 h + practice |
| 04 | The deck job: how the deck works and the to-do list, with content | 5–6 h of work |
| 05 | Neel's part in one page: enough to follow and to hand over | 45 min |
| 06 | Questions for you, with answers | 1.5 h |
| 07 | Numbers to know | 30 min |

## Your schedule

| When | What | Hours |
|---|---|---|
| **Sat 28, morning** | `git pull`. Open the deck in Chrome (N = notes, O = overview). Read 00 and 01 | 3 |
| **Sat 28, afternoon** | Deck tasks 1–5 of chapter 04: slot length, the three speaker-note fixes, the "since the mid-eval" slide. Commit and push | 3 |
| **Sat 28, evening** | Read 02 | 2 |
| **Sun 29, morning** | Read 03. Say slides 1–10 out loud twice, timed (target 5–6 minutes) | 3 |
| **Sun 29, afternoon** | Deck tasks 6–8: the backup slides on design decisions, implementation and the models; cut slides if the slot is short; export the PDF | 3 |
| **Sun 29, evening** | Read 05 and 06 | 2 |
| **Mon 30, morning** | Read 07. Slides 1–10 out loud, timed, twice; once to a friend if you can. The no-whiteboard test, alone: present them from the PDF with no notes, and every time you wish you had a whiteboard, fix the slide or add a line to your script | 2.5 |
| **Mon 30, afternoon** | Click through the whole deck once, reading chapter 05 beside Neel's slides so you know the flow. Last deck fixes. Answer chapter 06's questions out loud | 2.5 |
| **Mon 30, 21:00** | **Freeze the deck.** Final PDF, committed, pushed, on a USB stick | 0.5 |
| **Tue 1, morning** | 20 min: chapter 07. 15 min: show Neel your new slides. 45 min **with Neel**: one full run-through, timed. 20 min: ask each other 10 questions. Check laptop, charger, HDMI adapter, PDF on USB | 2 |

If a day slips, keep the order and cut practice time, not the deck freeze.

## The talk in one paragraph (learn this first)

> Formula 1 cars log speed, throttle, brake, gear and RPM several times a second. Two teammates drive the same
> car, in the same races and the same weather. We asked whether one lap of that data is enough to say which
> teammate drove it, on a circuit the model has never seen. Lap time alone is barely better than a coin flip
> (52%). The telemetry gets 93–95%. We then tested whether that is really the driver, not the car, the seat,
> the sensors, the tyres or the traffic: it survives every test. We measured how far it carries: most of it
> survives a new season, less of it a new teammate or the new 2026 cars. And we compared about fifteen models:
> every deep model beats every classical one, a small CNN is the best value, and a few ideas didn't help.

## Ground rules for the viva

1. **Never invent a number.** Say "about" and the size, or "Neel has that one".
2. **Hand over cleanly.** For questions on models, controls, portability, design or code: "Neel ran that part;
   Neel?" That's fine and expected.
3. **Short answers.** One or two sentences, then stop.
4. **If asked whether we used AI tools:** be honest. We used Claude Code, an AI coding assistant, to write and
   run much of the code under written rules; we can explain every choice.
