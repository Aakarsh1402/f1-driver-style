# 04 · The deck job

The deck exists and works. Your job is to finish it for the evaluation: fix three speaker notes, add the slides
the evaluators will want (what changed since the mid-eval, design decisions, implementation, the models),
fit it to the slot, and export the final PDF. Each task below has the exact content to put in.

---

## 1. How the deck works (read before touching it)

| File | What it is | Edit it? |
|---|---|---|
| `report/slides/deck.html` | the slides: one `<section class="slide …">` per slide, with an `<h1>` title, a body, and `<aside class="notes">` speaker notes | **yes**: titles, text, notes, new slides |
| `report/slides/deck.css` | the look (F1 style, colours, fonts) | only for layout fixes |
| `report/slides/deck.js` | the drawing code: each slide's `data-draw="name"` calls a function `DRAW.name` that draws its chart from the data | for new charts |
| `report/slides/data.js` | **every number the deck shows**, written by `scripts/83_deck_data.py` from `results/summary.csv` and `results/tables/` | **never by hand** |
| `report/slides/final.pdf` | the printed deck | re-export after edits |
| `report/slides/fonts/` | local fonts, so the deck works offline | no |

**The one rule:** no number is typed into the deck. If a slide needs a number that isn't in `data.js`, add it to
`scripts/83_deck_data.py` (which reads it from a result table) and rerun
`python scripts/83_deck_data.py`. When you ask Claude to build a slide, tell it this rule; it's AGENTS.md
rule 11.

**Keys while presenting:** → / space / click: next; ←: back; **N**: speaker notes; **O**: overview; **F**: full
screen; **C**: colour scheme; **Q**: jump to the questions slide (↑ ↓ pick a question).

**After every change:** open the deck, step through the changed slides, then commit and push (`git pull --rebase
origin main`, the tests in `tests/`, `git push origin main`). Neel doesn't edit the deck; if he wants a change,
he tells you.

---

## 2. The to-do list

### Task 1 · Ask the TA for the slot length (Sat 28 morning, if nobody has yet)
Message Sai Aditya: how long is our slot, and how much of it is questions? Our default assumption was ~14
minutes plus questions. The deck has 23 main slides, which is ~20 minutes at a minute a slide. Task 7 says
what to cut.

### Task 2 · Fix the speaker note on slide 12 ("Gear choice carries much of it")
The note says: *"In a known gear RPM is just speed, so gear + RPM is speed plus gear choice."* That was our
hypothesis, and our own result (17 Nov) says it's only half right. Replace that sentence with:

> Our hypothesis was that in a known gear RPM is just speed, so gear + RPM would be speed plus gear choice.
> Half of it held: gear alone (82%) beats speed alone (71%), so when and into which gear a driver shifts
> carries identity on its own. Half didn't: speed + gear (89%) is below gear + RPM (92%), so RPM adds
> something beyond speed and gear, which we haven't identified.

### Task 3 · Fix the speaker note on backup slide 27 ("What the CNN sees")
The note says *"Four convolution blocks with pooling"*. Our CNN has **five** convolution blocks and shortens
the lap by **stride**, not pooling. Replace the first sentence with:

> Five convolution blocks; three of them use stride 2, so the lap goes from 1024 to 128 points. Each output of
> the last block sees 69 points, about 300–350 m: roughly one corner with its braking and exit.

(Keep the second sentence about global pooling; it's right.)

### Task 4 · Add the team-ID CNN to slide 4's speaker notes
Add one sentence to slide 4 ("Ask a model to name the driver…"):

> A CNN asked for the team instead of the driver (E10b) gets 94.6% [92.8, 96.1] from one lap, against 10% by
> chance.

### Task 5 · Add a slide: "What you asked for at the mid-eval, and what we found"
**Where:** right after slide 3 (the headline), so the evaluators see early that we acted on their feedback.
**Who presents:** you, in ~40 seconds; Neel covers the details later.

**Content (a 4-row table plus one line):**

| You asked | We did | We found |
|---|---|---|
| Try an RNN | bidirectional LSTM and GRU over the lap | GRU 94.0% (3 seeds): level with the CNN's 93.2% |
| Make the lap-time baseline make sense; use F1; show where it works | macro-F1 for every model; the pace gap explained | lap time 50.1% in F1; works only with a big gap: TSU–VER 2025, 66% single, 92% same-lap pairs |
| Weather: a classifier per condition, routed | wet label from the tyres; dry, wet, pooled and fine-tuned models | routing adds +0.5 points [−0.4, +1.3]: nothing; rain doesn't change separability (−1.0 points like for like) |
| The right type of Transformer | reran ours on every lap | 91.2% (was 89.9%): still below the CNN |

One line under it: *"And the slides now explain the metrics, the folds and the same-lap pair, and show the
braking-zone features."*

**Where its numbers are** (they must come from `data.js`):
- GRU and CNN: `ladder` ("Bidirectional GRU" 0.94, "1D CNN" 0.9324);
- lap time F1: `ladder` ("Lap time only", f1 0.501);
- routing and like-for-like rain: `rq.wet.routed` (+0.005 [−0.004, +0.013]) and `rq.wet.same` (−0.010);
- Transformer: `ladder` ("Patch Transformer" 0.912);
- **TSU–VER (0.660 single, 0.915 pairs) is not in `data.js` yet:** add it in `83_deck_data.py` from
  `results/tables/E01_pace.md` (row `2025_RBR_TSU_VER`, column "C0 lap time": single / pairs / F1).
- The capped Transformer 0.899: `extras.negatives` (the last row's text) or summary.csv E04 M2 `all`.

**Speaker note:**
> You gave us three points at the mid-eval. RNN: a GRU is level with our CNN. Lap time: it only works when one
> driver is much faster, like Tsunoda next to Verstappen; F1 makes it look even weaker. Weather: a lap's tyres
> tell us its condition, so we routed wet laps to a wet model; routing added nothing. Details come in each part.

### Task 6 · Add three backup slides (after slide 27)

**6a · "Design decisions, and why"** (a table; numbers from `data.js` where they appear):

| Decision | Why | Evidence |
|---|---|---|
| Compare teammates only | a model over all drivers learns the car | 46% of its errors are the teammate (5% chance); team ID 95% |
| Laps on distance, 1024 points | same index = same place; 200 points is coarser than the data | CNN 86.6% at 200 points vs 93.0% |
| Centre each lap on its session's average lap | removes the circuit and the day; uses no labels | worth 5–6 points |
| Folds by whole circuit | random lap splits leak race conditions | every number on unseen circuits |
| One model with a weight vector per driver, softmax over the two teammates | one model for every pair; predicts pairings never seen | needed for first-time pairings |
| Drop the DRS channel | in races it opens only within 1 s of the car ahead: it encodes traffic | — |
| Tiers by paired differences, not a ranking | third-decimal differences are noise | GRU − CNN +0.8 [−0.3, +1.9]: level |
| Write the reading rule before each test | no moving goalposts | 14 hypotheses met, 5 not |

**6b · "How it's built"** (a pipeline diagram, left to right):

FastF1 (370 sessions, 2018–25) → clean laps + 1024-point traces (151,100 clean laps) → features and braking
zones → 15 models (classical and deep) → **one evaluator** (same laps, same metrics, bootstrap over circuits,
permutation test) → `summary.csv` → tables, figures, **this deck**.

Facts for a side panel: Python with numpy, pandas, scikit-learn, PyTorch, FastF1; a library of 22 modules and
29 scripts; 5 test files run before every push; frozen split files; every script checked on a pilot subset
against expected numbers first; two laptop CPUs, at most 8 threads, no GPU; the CNN trains five folds in 48
minutes.

**6c · "The models: one head, different encoders"** (three small diagrams):
- **The shared head:** lap → encoder → 64 numbers z → one weight row per driver → softmax over the two
  teammates → s = (W_A − W_B)·z.
- **GRU:** 10 × 1024 lap → stride-4 convolution (256 steps of ~20 m) → bidirectional GRU (64 per direction) →
  mean and max over the lap → 64 numbers → head.
- **Transformer:** 10 × 1024 lap → 64 patches of 16 points → linear to 128 + position → 3 layers × 4 attention
  heads → average → 64 numbers → head.
(The CNN already has slide 27.)

### Task 7 · Fit the deck to the slot
Aim for about 40 seconds a slide. If the slot is **~15 minutes**, keep ~20 main slides; move to backup, in this
order, until it fits:
1. slide 10 (laps to identify): one sentence on slide 9 instead;
2. slide 16 (new teammate vs new team): one sentence in slide 15's notes;
3. slide 19 (2026 within each season): one sentence on slide 17;
4. slide 20 (cost): one sentence on slide 21.

Never cut: 2, 3, 4, 6, 7, 8, 9, 11, 12, 13, 14, 15, 17, 18, 21, 22, 23, and your new mid-eval slide. If the slot
is 20+ minutes, cut nothing.

### Task 8 · Export the final PDF
1. Open `report/slides/deck.html?print` in Chrome (every slide drawn in its final state).
2. Ctrl+P → Destination "Save as PDF" → Layout landscape → Margins none → tick "Background graphics" → Save as
   `report/slides/final.pdf`.
   (Or ask Claude to run Chrome headless with `--print-to-pdf`, as the comment at the top of `deck.js` says.)
3. Open the PDF and check every page: nothing cut off, no overlapping labels, numbers filled in.
4. Commit and push. Copy it to a USB stick.

### Task 9 · Freeze (Mon 30, 21:00)
After the last run-through: final PDF, committed and pushed. No edits after that.

---

## 3. On the day

- Use your laptop with Chrome; open `deck.html` from the repo (it works offline). Press **F** for full screen.
- **Don't show the notes (N) to the room**: print chapter 03's scripts or keep them on your phone.
- If the projector washes out the dark theme, press **C** to switch colour scheme; test it beforehand if you
  can.
- Bring: charger, HDMI/USB-C adapter, the PDF on a USB stick, and the PDF on Neel's laptop as a second backup.
- Slide 1's start lights wait a random 0.2–3 s before the title appears: wait for the lights to go out before
  speaking.

---

## Check yourself

1. Where do the deck's numbers come from, and what's the rule?
2. Which three speaker notes need fixing, and why?
3. What goes on the "since the mid-eval" slide?
4. Which slides would you move to backup first if the slot is short?
5. How do you export the PDF?

### Answers (try first, then look)

1. From `data.js`, written by `scripts/83_deck_data.py` from summary.csv and the result tables. Never type a
   number in; add it through the script.
2. Slide 12 (says RPM is just speed; our result says it's only half right), slide 27 (says four blocks with
   pooling; it's five blocks with stride), slide 4 (add the team-ID CNN).
3. The four feedback points (RNN, lap-time baseline/F1, weather routing, Transformer type), what we did and what
   we found.
4. 10, then 16, then 19, then 20.
5. Open `deck.html?print` in Chrome, print to PDF (landscape, no margins, background graphics), check every page.
