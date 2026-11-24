# 03 · Deep learning from zero

This chapter explains neural networks and every deep method in our project. Go slowly. The CNN (section
4) and the GRU (section 5) are the two you must be able to draw on a whiteboard.

---

## 1. A neural network, from one neuron up

**One neuron** does what logistic regression does: a weighted sum of its inputs plus a constant, then an
**activation function**. We use **ReLU**: ReLU(v) = max(0, v), so negative values become 0. The
activation is what lets a network bend: without it, stacking layers would still be one weighted sum.

**A layer** is many neurons side by side, each with its own weights, all reading the same inputs. **A
network** stacks layers: the outputs of one layer are the inputs of the next.
- The first layers turn raw inputs into simple patterns; later layers combine patterns into more abstract
  ones. Nobody hand-builds these patterns: the network learns them.
- **Parameters** = all the weights. Our CNN has 140,064 of them; our Transformer 634,624.

**The embedding.** In all our deep models, the last hidden layer is a list of **64 numbers** per lap,
called the **embedding**: a compact summary of the lap that the network learned. Then a final layer turns
the embedding into one score per driver (the **logits**).

---

## 2. How a network learns

1. **Forward pass:** feed a batch of laps through the network; get the scores.
2. **Loss:** compare the scores with the true drivers using **cross-entropy** (the same log-loss as
   logistic regression: large when the model is confidently wrong).
3. **Backward pass (backpropagation):** compute, for every weight, which direction to nudge it to reduce
   the loss (its **gradient**). The chain rule of calculus does this layer by layer, backwards.
4. **Update:** move every weight a small step in that direction. The step size is the **learning rate**
   (ours: 0.002 for the CNN and RNNs).
5. Repeat.

Vocabulary:
- **Mini-batch:** a group of laps processed together (ours: **256**). One update per batch.
- **Epoch:** one pass through all the training laps (~100,000 laps ≈ 390 batches for us).
- **Optimiser:** the rule for the update. Ours is **AdamW**: Adam keeps a running average of each
  weight's gradients and scales the step per weight (fast, robust); the "W" is **weight decay**, a
  small pull of every weight towards 0 each step (like the L2 penalty, value 0.01).
- **Early stopping:** after each epoch, check accuracy on the **validation** circuits. If it hasn't
  improved for **2** epochs (**patience 2**), stop, and go back to the best epoch's weights. At most
  15 epochs. This stops overfitting, and it uses validation data only.
- **Batch normalisation (BatchNorm):** inside the network, rescale each layer's outputs to a standard
  spread on each batch. It makes training faster and steadier.
- **Dropout** (Transformer only): randomly switch off 10% of the connections during training, so the
  network can't rely on any one of them.
- **Seed:** the random number that fixes the starting weights and the order of the laps. A different
  seed gives a slightly different model. We train our main models with **three seeds (0, 1, 2)** to see
  how much the result moves by chance. For the CNN: 0.930, 0.933, 0.933.

---

## 3. The input to every deep model

One lap is a table of **5 channels × 1024 points** (speed, throttle, brake, gear, RPM at 1024 evenly spaced
points along the lap; chapter 05 explains why 1024 and why distance). We feed it **twice**:
1. each channel standardised: (x − mean) / std, using statistics from 5,000 training laps;
2. each channel minus that session's **mean lap** (the average lap of every driver in that session),
   divided by its own spread. This is **session centring**: it shows how this lap differs from the
   field's typical lap that day.

So each lap enters as **10 channels × 1024 points**.

---

## 4. The 1D CNN (M1): our main model

**Convolution, in one picture.** Take a small window, say 9 points wide, and slide it along the lap.
At each position, multiply the 9 × 10 input numbers under the window by 9 × 10 learned weights and add
them up: that is one output number. The set of weights is a **filter** (or **kernel**). A filter might
learn to fire at "heavy braking followed by an early throttle pick-up". The same filter is used at every
position, so it finds that pattern **wherever it happens** on the lap.

- **Channels:** one convolution layer has many filters (32, then 64, then 128), each producing its own
  output trace.
- **Kernel size:** how wide the window is (ours: 9, 7, 5, 5, 3 points).
- **Stride 2:** move the window 2 points at a time, which halves the length. 1024 → 512 → 256 → 128.
- **"1D"** because the window slides along one axis (distance), unlike image CNNs that slide in 2D.

**Our CNN, layer by layer** (`f1style/models.py`, class `CNN`):

| Block | Filters | Kernel | Stride | Output length |
|---|---|---|---|---|
| input | 10 channels | | | 1024 |
| 1 | 32 | 9 | 2 | 512 |
| 2 | 64 | 7 | 2 | 256 |
| 3 | 64 | 5 | 1 | 256 |
| 4 | 128 | 5 | 2 | 128 |
| 5 | 128 | 3 | 1 | 128 |

Each block is convolution → BatchNorm → ReLU. Then:
- **Global average pooling:** average each of the 128 channels over the 128 positions → 128 numbers.
  This makes the model look for patterns *anywhere* in the lap and summarise how much of each it found.
- A linear layer: 128 → **64-number embedding**.
- **The driver head:** one row of 64 weights per driver; score of driver d = (row d)·(embedding). Only
  the two teammates' scores are compared (chapter 07, "the teammate mask"). s = score(A) − score(B).

**Receptive field:** how much of the lap one output of the last layer can "see". For our layers it is 69
grid points, which is about **300–350 m** of track: roughly one corner with its braking and exit. That's
the right scale for driving style.

**Why the CNN suits this problem:**
- Style shows up as **local** patterns (how you brake into a corner, how you get on the throttle out of
  it). Convolutions are built to find local patterns, and the same pattern anywhere on the lap.
- It is small (140k parameters) and fast (~10 min per fold on a laptop CPU).

**Result: 0.932 ± 0.002 over three seeds** (0.930, 0.933, 0.933) single-lap; **0.987** on same-lap pairs.

---

## 5. Recurrent networks: LSTM and GRU (M7), added after the mid-eval

The evaluators said at the mid-eval: "try an RNN, it suits this kind of data". So we did.

**An RNN (recurrent neural network)** reads a sequence one step at a time, keeping a **hidden state**: a
list of numbers that acts as its memory. At each step: new hidden state = f(old hidden state, current
input). After the last step, the hidden state summarises the whole sequence.

**The problem with plain RNNs:** over long sequences, the learning signal has to pass back through every
step, and it shrinks (or explodes) on the way: **vanishing gradients**. So plain RNNs forget the start of
long sequences.

**LSTM (long short-term memory)** fixes this with a separate **cell state** (a conveyor belt of memory) and
three **gates**, each a small learned sigmoid that outputs numbers between 0 (closed) and 1 (open):
- the **forget gate** decides what to erase from the cell;
- the **input gate** decides what new information to write;
- the **output gate** decides what part of the cell to show as the hidden state.
Because the cell is updated by addition rather than repeated multiplication, information and gradients
can survive many steps.

**GRU (gated recurrent unit)** is a simpler version with **two gates** and no separate cell:
- the **update gate** decides how much of the old state to keep vs replace with the new candidate;
- the **reset gate** decides how much of the old state to use when making that candidate.
Fewer parameters than an LSTM, often just as good.

**Bidirectional:** run one RNN forwards along the lap and another backwards, and join their outputs. Each
point then "knows" what came before *and* after it (e.g. a braking point knows the corner that follows).

**Our RNNs** (`models.RNN`):
1. A **stem**: a convolution with stride 4 turns 1024 points into **256 steps of ~20 m** (32 channels). Why:
   an RNN over all 1024 steps is about 6× slower on a CPU, and gradients would have to cross 1024 steps.
2. A **bidirectional GRU or LSTM** with 64 hidden units per direction → 128 numbers per step.
3. **Pooling:** the mean and the max over the 256 steps → 256 numbers → linear → 64-d embedding → the
   same driver head.
4. Gradient clipping at 1.0 (a standard safety for RNNs: caps the size of an update).

**What we tried and chose (on validation only):**
- Learning rate {0.001, 0.002} × hidden size {64, 128} on fold 0's validation circuits: 0.002 and 64 for
  both (128 was ≤ 0.4 points better at twice the time).
- **"last" pooling** (the textbook RNN classifier: use only the final hidden states) lost 2–4 points, so
  mean + max pooling it is.
- **GRU vs LSTM as the main RNN:** chosen by the mean validation accuracy over all 5 folds (GRU 0.948,
  LSTM 0.942). Never by test.
- An LSTM with **no stem** (all 1024 steps) was 0.6 points better on validation, so by our rule it got
  its own 5-fold run: 0.939, at 4.4× the GRU's training time.

**Results (R single-lap):** GRU **0.940** over 3 seeds (0.943, 0.938, 0.939); LSTM with stem 0.935; LSTM
no stem 0.939. **The GRU is level with the CNN** statistically (+0.008, interval −0.003 to +0.019, chapter
12), with 60k parameters against the CNN's 140k, but about twice the training time.

---

## 6. The patch Transformer (M2)

**Self-attention** is the core of a Transformer. The input is a sequence of **tokens** (vectors).
1. From each token compute three vectors: a **query** Q ("what am I looking for?"), a **key** K ("what do
   I contain?") and a **value** V ("what do I pass on?").
2. Each token compares its query with every token's key (dot products), scales by √d, and turns the
   scores into weights with a softmax: softmax(QKᵀ/√d).
3. Its new representation is the weighted sum of all tokens' values.

So every token can **look at every other token** and decide which ones matter. **Multi-head** attention
does this several times in parallel (we use **4 heads**), each free to look for different things. A
Transformer **layer** = attention + a small feed-forward network, each with a skip connection and
normalisation. We stack **3 layers**.

**Positions.** Attention itself ignores order, so each token gets a learned **position embedding** added
to it.

**Patches.** We cut the 1024-point lap into **64 patches of 16 points** (16 points × 10 channels = 160
numbers), and a linear layer turns each patch into a 128-number token (d = 128). After 3 layers, we average
the 64 tokens → 64-d embedding → driver head. This is an **encoder-only** Transformer (like BERT or a
Vision Transformer), which is the right kind for classifying a whole sequence; the decoder half of a
Transformer is for generating sequences, which we don't do.

**Size:** 634,624 parameters, 4.5× the CNN.

**Results:** first trained on at most 25 laps per driver per session to keep epochs short: **0.899**.
After the mid-eval ("make sure you use the right type of Transformer") we reran it on every lap: **0.912**.
Still below the CNN (−0.020, a real difference).

**Why it loses:** about 100,000 training laps per fold is not a lot for 635k parameters; and a CNN has
**locality built in** (it only looks at nearby points, which is where braking patterns live), while a
Transformer has to *learn* that nearby points matter. With modest data, the built-in assumption wins.

---

## 7. InceptionTime-lite (M1b)

A CNN variant built for time series. Its **inception block** runs several convolutions with different
window sizes **in parallel** (9, 19 and 39 points) plus a max-pool branch, and joins their outputs, so one
block sees short, medium and long patterns at once. A 1×1 **bottleneck** convolution first shrinks the
channels to keep it cheap. A **residual (skip) connection** adds the block's input to its output, which
helps training. Ours: a stride-4 stem (1024 → 256), 3 inception blocks, one residual connection; 254,080
parameters. **Result: 0.915**, below the CNN.

---

## 8. Self-supervised pretraining (M4, E11), after the mid-eval

**The idea:** first teach the network about laps *without labels*, then teach it the drivers.
1. **Pretraining by masked reconstruction:** hide 30% of each lap (in spans of 32 points) and train the
   CNN plus a small decoder to **fill in the hidden parts**. To do that, the network has to learn what
   laps look like. 20 epochs; the reconstruction error fell from 0.44 to 0.34 in every fold.
2. Then use the pretrained CNN two ways:
   - **linear probe:** freeze it, and fit a plain linear classifier (our C2) on its features. Tests how
     much driver information it learned with no labels at all;
   - **fine-tune:** keep training the whole network on the driver labels (learning rate 0.0005).

**Results:** probe **0.690** (it learned *something* about drivers without labels), fine-tuned **0.915**,
which is **below** the CNN from scratch (0.932). And in the learning curves (E12, chapter 12) it is
below the from-scratch CNN **at every data size**, even with only 10 laps per driver. So pretraining
didn't help. One honest negative line in the talk.

---

## 9. The triplet embedding (M5, E13), after the mid-eval

**Metric learning** trains the embedding so that **distance means similarity**: laps of the same driver
close together, laps of different drivers far apart.

**Triplet loss:** take three laps:
- an **anchor** (a lap of driver d),
- a **positive** (another lap of d, from a different session),
- a **negative** (a lap of someone else; we pick **the teammate** 70% of the time, the hardest case).

The loss pushes the anchor closer to the positive than to the negative by at least a **margin** (0.2):
loss = max(0, dist(anchor, positive) − dist(anchor, negative) + 0.2). Embeddings are scaled to length 1,
so distance is about the **cosine similarity** (the angle between them).

**Ours:** start from each fold's trained CNN, train 5 more epochs with this loss. To classify a lap, compare
its embedding with each driver's **prototype** (the average embedding of that driver's training laps in
that season): s = cos(lap, prototype A) − cos(lap, prototype B).

**Result: 0.947**, the highest single number in the project (one seed). It is clearly above the CNN
(+0.015, interval +0.006 to +0.023). Caveat: it is the CNN trained for 5 extra epochs *and* scored a
different way; on validation, the triplet training alone added 1–2.4 points with the scoring held fixed.
**Retrieval** (look up a lap's 10 nearest training laps among *all* drivers, not just the pair, and take
the majority driver): right for 66.4% of race laps, where guessing would be right only a few percent of
the time.

---

## 10. Integrated gradients (M6, E20): where is the model looking?

We want to know **which parts of the lap** drove the model's decision.

**Gradient** = how much the score s would change if one input point changed slightly. Gradients alone are
noisy. **Integrated gradients (IG)** does better:
1. Pick a **baseline**: a "neutral" input. Ours is the **session's mean lap** (the field's typical lap that
   day), so the question becomes "what in *this* lap, compared with a typical lap, made the model say A?"
2. Walk in a straight line from the baseline to the real lap in **32 small steps**.
3. At each step compute the gradient; average them; multiply by (real lap − baseline).

The result is one **attribution** number per channel per grid point. **Completeness:** the attributions add
up to (score of the real lap − score of the baseline). We checked it on 20 laps: all within 5% (largest
error 2.4%). That proves the computation is right.

**What we found (Q4):** sum |IG| over the channels → one number per point → how much of it falls inside the
**braking-zone windows** (from 300 m before each corner's apex to 195 m after). Details in chapter 10.

---

## 11. Summary: every deep model

| Code | Model | Parameters | R single-lap | Note |
|---|---|---|---|---|
| M1 | 1D CNN | 140,064 | **0.932** ± 0.002 (3 seeds) | main model, best value |
| M7-GRU | bidirectional GRU | 59,808 | **0.940** ± 0.003 (3 seeds) | level with the CNN |
| M7-LSTM | bidirectional LSTM, stem 4 | 72,352 | 0.935 | |
| M7-LSTM | no stem (1024 steps) | 58,112 | 0.939 | 4.4× slower than the GRU |
| M1b | InceptionTime-lite | 254,080 | 0.915 | below the CNN |
| M2 | patch Transformer, every lap | 634,624 | 0.912 | below the CNN |
| M2 | the same, ≤ 25 laps per driver-session | 634,624 | 0.899 | first attempt |
| M4 | pretrained CNN, fine-tuned | 140,064 | 0.915 | pretraining didn't help |
| M4 | pretrained CNN, linear probe | — | 0.690 | no labels in pretraining |
| M5 | triplet embedding + prototypes | 140,064 | **0.947** (1 seed) | highest number |

---

## Check yourself

1. What does one convolution filter do, and why is "the same filter everywhere" useful for laps?
2. What does stride 2 do? How long is the sequence after our CNN's five blocks?
3. What is global average pooling, and why do we use it?
4. What problem do the LSTM's gates solve? How does a GRU differ?
5. Why did we put a stride-4 convolution in front of the RNN?
6. Explain self-attention in three sentences.
7. Why might a Transformer do worse than a small CNN on our data?
8. What is early stopping, and which data does it use?
9. Pretraining: what is the pretext task, and did it help?
10. What is a triplet, and why is the negative usually the teammate?
11. Integrated gradients: what is our baseline, and what does "completeness" check?

### Answers (try first, then look)

1. It multiplies a small window of the input by learned weights and adds them up, at every position. A
   braking pattern can happen anywhere on the lap; the same filter finds it wherever it is.
2. It moves the window 2 points at a time, halving the length. 1024 → 512 → 256 → 256 → 128 → 128.
3. Averaging each channel over all positions, giving one number per channel. The model then measures how
   much of each pattern the lap contains, without needing corners at exact positions.
4. Vanishing gradients: memory of early steps fading. The LSTM keeps a separate cell state updated by
   gates (forget, input, output). The GRU has two gates (update, reset) and no separate cell: simpler,
   fewer parameters.
5. To shorten 1024 points to 256 steps of ~20 m: 6× faster on a CPU, and shorter paths for the gradients.
6. Each token makes a query, a key and a value. It compares its query with every key to get weights
   (softmax of the scaled dot products). Its new value is the weighted sum of all values, so every token
   can use information from every other token.
7. It has many more parameters for ~100k laps per fold, and no built-in locality, which the CNN gets for
   free; it must learn from data that nearby points matter.
8. Stop training when validation accuracy hasn't improved for 2 epochs and keep the best epoch. It uses
   the validation circuits only.
9. Fill in the hidden 30% of a lap. No: fine-tuned 0.915 against 0.932 from scratch, and below at every
   data size.
10. Anchor, positive (same driver, other session), negative (someone else). The teammate is the hardest
    negative: same car, so the model must separate them by driving.
11. The session's mean lap. That the attributions add up to the change in score from baseline to lap;
    all 20 checked laps were within 5%.
