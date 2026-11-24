# Preparation for the final evaluation (Tue 1 Dec 2026)

Two guides, one for each of us. They are written for someone who has never looked inside this
project. Read them in order, one chapter at a time. Every number in them comes from
`results/summary.csv` and `results/tables/`, the same files the deck reads, so they match the slides.

## What the evaluation is

Same format as the mid-eval (Wed 4 Nov, Prof. Sai Kiran Bulusu and our mentor TA Sai Aditya). We have
to:
1. explain the project;
2. explain what we have done since the mid-eval;
3. explain our design decisions (what we chose and why);
4. have a brief idea of how it is implemented.

The deck is `report/slides/deck.html` (open it in Chrome). A PDF copy is `report/slides/final.pdf`.

## Who does what

| | Aakarsh | Neel |
|---|---|---|
| The deck (editing, formatting, the PDF) | **all of it** | checks his own slides |
| Understanding the work since the mid-eval | **20%**: the opening and Part 1 of the talk | **80%**: Parts 2, 3 and 4, design decisions, implementation |
| Presents (suggested) | slides 1–10: the question, the data, how we score, lap time against telemetry | slides 11–23: is it really the driver, how portable it is, which approach, the close |
| Questions in the viva | his slides, and the basics | everything else; backs Aakarsh up on his slides |
| Starts | Sat 28 Nov | today, Tue 24 Nov |

## Where to start

- **Neel:** `docs/prep/neel/00_START_HERE.md`. Chapters 00–18, with a day-by-day schedule from 24 Nov to the
  morning of 1 Dec.
- **Aakarsh:** `docs/prep/aakarsh/00_START_HERE.md`. Chapters 00–07, with a schedule from 28 Nov to the
  morning of 1 Dec, including the deck work.

## Three things to do now (either of us, today)

1. **Ask the TA for the slot length.** The deck has 23 main slides. At about a minute each that is
   20+ minutes. TODO §2 question 5 has been open since 9 Nov; our default was ~14 minutes plus
   questions. If the slot is short, Aakarsh moves slides to backup (his chapter 04 lists which).
2. **Book three joint sessions:** Sat 28 evening (Neel explains the story to Aakarsh, 1 h), Sun 29
   evening (first timed run-through), Mon 30 (mock viva and two more run-throughs).
3. **Check that both laptops open `report/slides/deck.html` offline.** The fonts are in
   `report/slides/fonts/`, so no internet is needed. Keep `final.pdf` on a USB stick as a backup.

## If you are asked whether you used AI tools

Be honest. We used Claude Code, an AI coding assistant, to write and run much of the code, under
written rules (`AGENTS.md`). The question, the design, the checks and the interpretation are what these
guides teach, and the point of the guides is that we can explain every choice ourselves. The
evaluators said before the mid-eval that they ask about results, findings and the theory of the
methods, not the code.
