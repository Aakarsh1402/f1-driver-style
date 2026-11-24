# 02 · Machine learning from zero (the classical methods)

This chapter explains what a classifier is and every classical method we used. Each section ends with
where it appears in our project. If something here feels obvious, read it anyway: the viva will ask you
to explain it in your own words.

---

## 1. What "classification" means

A **classifier** is a program that looks at an example and puts it into one of a few groups (**classes**).
- Example: an email → spam or not spam.
- **Ours:** a lap → "driver A drove it" or "driver B drove it". Two classes, so it's a **binary**
  classification.

The classifier is not written by hand. It **learns** from examples whose answer we already know:
1. **Training data:** many laps where we know who drove (the **label**).
2. The classifier adjusts its internal numbers (**parameters** or **weights**) until it gets the
   training laps right as often as possible. This is **training** or **fitting**.
3. Then we give it laps it has **never seen** and check how often it is right. This is **testing**.

The only number that matters is the one on **unseen** laps. Getting training laps right is easy: a
classifier could just memorise them. That failure is called **overfitting**: great on training data,
poor on new data.

### Features
A classifier needs numbers as input. A **feature** is one number that describes an example.
- For an email: "number of exclamation marks", "contains the word *free*".
- **For a lap (our classical branch):** 12 numbers such as "share of the lap at full throttle", "brake
  events per km", "mean RPM at upshifts" (all 12 are in chapter 05). These are **hand-built features**:
  someone decided what to measure.
- The **modern (deep learning) branch** skips the hand-built features and reads the raw traces
  (5 channels × 1024 points) directly. That is the main difference between the two branches.

### Score and decision
Most classifiers output a **score**, not just a class. In our project every model outputs one number
per lap, called **s**:
- s > 0 means "I think driver A", s < 0 means "driver B". The bigger |s|, the more confident.
- A is always the alphabetically first driver of the pair (for LEC/SAI, A = LEC).
- Every model, classical or deep, produces this same s, so one piece of code can score all of them
  (chapter 06).

---

## 2. Training, validation and test sets

We split the data into three parts that never overlap:

| Set | Used for | Analogy |
|---|---|---|
| **Training** | fitting the model's parameters | the textbook and the practice problems |
| **Validation** | choosing settings (e.g. how long to train, which learning rate) | a mock exam |
| **Test** | the final, reported number, used once | the real exam |

**Hyperparameters** are settings that you choose rather than learn: the strength of regularisation, the
learning rate, the number of layers. If you chose them by looking at the **test** set, the test number
would be optimistic: you would have tuned to the exam. So we choose them on the **validation** set only.
This is one of our written rules (AGENTS.md rule 9): "never use test-fold results to choose anything".

**Leakage** means information from the test set sneaking into training. Example: if laps from the same
race were in both training and test, the model could recognise "that race" (its weather, its rubber)
rather than the driver. That is why we split **by circuit** (chapter 06).

**Cross-validation (folds).** Instead of one train/test split, we cut the data into 5 parts (**folds**).
Each fold takes a turn as the test set while the others train. Every lap is tested exactly once, and the
final number uses all of them. Ours are 5 folds of whole circuits.

---

## 3. Standardising features

Features come in different units (RPM is ~11,000, a fraction is ~0.6). Many methods work better if every
feature is on the same scale. **Standardising** (also called z-scoring) does:

  z = (value − mean) / standard deviation

so every feature has mean 0 and spread 1. **The mean and standard deviation come from the training data
only**, then the same numbers are applied to the test data, or the test data would leak into training.

**Session centring** (our idea, chapter 05) is a different step that comes first: each feature has its
mean over that session's laps subtracted, which removes what all drivers share that day.

---

## 4. Logistic regression (LR): the most important classical model

**What it computes.** Take a weighted sum of the features, plus a constant:

  score = w₁·x₁ + w₂·x₂ + … + w₁₂·x₁₂ + b

Then squash it into a probability with the **sigmoid** function, σ(score) = 1 / (1 + e^(−score)), which
maps any number to between 0 and 1. If the probability is above 0.5, say "driver A".

- The **score** before squashing is called the **log-odds** or **decision function**. That is our s.
- The **boundary** between "A" and "B" is where the score is 0: a straight line (a flat plane in 12
  dimensions). So LR is a **linear** classifier.

**How it learns.** It picks the weights w that make the training labels as likely as possible
(**maximum likelihood**), which is the same as minimising the **log-loss** (also called cross-entropy):
a penalty that is large when the model is confidently wrong. There is no formula for the best w, so it
is found by an iterative optimiser (like walking downhill on the loss).

**Regularisation (C = 0.3).** To stop the weights growing huge to fit noise, LR adds a penalty on large
weights (an **L2 penalty**, the sum of squared weights). In scikit-learn the strength is set by **C**:
*smaller C = stronger penalty*. We use C = 0.3, fixed in the plan.

**Why it's good here:** simple, fast (seconds), and its weights are readable ("full throttle share
pushes towards LEC").

**In our project:**
- **C1-LR:** one LR per pair-season on the 12 lap features. **0.872** single-lap accuracy. One of our two
  main classical models.
- **C0:** LR on **lap time alone** (one feature). **0.520**: barely better than a coin. It is the "is it
  just pace?" baseline.
- **C2:** one big LR for all drivers at once, with a trick (the teammate mask, chapter 07). **0.836**.

### Softmax: logistic regression with more than two classes
With N classes, each class k gets its own weight vector w_k and score z_k = w_k·x. The **softmax** turns
the N scores into N probabilities that add to 1:

  P(class k) = e^(z_k) / (e^(z_1) + … + e^(z_N))

With just two classes A and B, softmax reduces exactly to the sigmoid of (z_A − z_B). Remember this: it is
why our "teammate-masked" models give s = z_A − z_B (chapter 07).

---

## 5. LDA (linear discriminant analysis)

**Idea:** assume each class's examples form a bell-shaped cloud (a **Gaussian**) in feature space, with
its own centre but the **same shape** (same covariance) for both classes. Given a new point, ask which
cloud it more likely came from (Bayes' rule).

- Because the clouds share a shape, the boundary between them is a straight line, like LR's.
- LR learns the boundary directly; LDA gets it from the two clouds. With enough data they usually agree.

**Ours: C1-LDA 0.874**, essentially the same as LR (0.872). That they agree tells us the boundary between
teammates is close to linear.

---

## 6. SVM with an RBF kernel

**Support vector machine (SVM), linear version:** find the line that separates the two classes with the
widest possible gap (**margin**). Only the points closest to the line (the **support vectors**) decide
where it goes. A **soft margin** (parameter C) allows some points on the wrong side.

**The kernel trick (RBF):** instead of a straight line, measure how similar each new point is to the
training points with a bump-shaped similarity (the **radial basis function**: similar = close in feature
space). This lets the boundary curve. **gamma** sets how wide the bumps are.

**Ours: C1-SVM 0.862** (C = 1, gamma = "scale"). Slightly *below* LR: the curved boundary doesn't help,
which again says a linear boundary is enough.

---

## 7. Random forest (RF)

**A decision tree** asks a series of yes/no questions ("is full-throttle share > 0.6? is upshift RPM >
11,200?") and ends in a leaf that says A or B. One tree overfits easily.

**A random forest** trains many trees (we use **300**), each on a random resample of the training data
(**bagging**) and with a random subset of features at each split, then lets them vote. The randomness makes
the trees different, and the vote is steadier than any one tree. `min_samples_leaf = 5` stops leaves
being too small.

**Ours: C1-RF 0.855**, the lowest of the four. Trees cut the space into boxes; when the true boundary is a
smooth slanted line, boxes approximate it less well.

> **Say it like this:** "The four per-pair classical models agree within two points, 0.855 to 0.874, and the
> linear ones are best. So the difference between teammates in these 12 numbers is close to linear; the
> spread between pairs (0.64 to 0.99) is far bigger than between models."

---

## 8. PCA (principal component analysis)

**Idea:** you have data with many numbers per example (e.g. a braking zone of 100 speed points). PCA finds
the **directions** along which the examples vary the most. The first direction (**PC1**) explains the most
variation, PC2 the next most, and so on, each at right angles to the ones before. You can then describe
each example by a few numbers: how far it lies along PC1, PC2, …

**Analogy: "eigenfaces".** In face recognition, PCA on face images gives a handful of "typical
variations" (lighting, smile, head tilt). Any face ≈ average face + a bit of each.

**Ours: eigen-braking-zones (C3, E09, before the mid-eval).** PCA on 500 m braking windows (speed,
throttle, brake). PC1 turned out to be "brakes later" and mostly separates *cars* (both Ferraris score
+4, both Mercedes +1.5), while teammates differ more on smaller components (PC3, "brakes deeper"). Alone
it gets **0.663**, the weakest real classical model. It is a backup-slide result.

---

## 9. Nearest neighbour (1-NN) and DTW

**1-NN:** to classify a new example, find the single most similar training example and copy its label.
"Similar" needs a **distance**:
- **Euclidean distance** between two laps on the same grid: subtract point by point, square, add up.
  Point k is the same place on track for both laps, so this compares like with like.

**DTW (dynamic time warping):** a distance that lets one sequence stretch or squeeze against the other
before comparing, so a braking event at 300 m can be matched to one at 320 m. It is computed by dynamic
programming over a grid of possible alignments. A **band** (window) limits how far the alignment may shift
(±w points).

**Why we expected DTW to *hurt*, and it did (E15):** in our problem, *where* a driver brakes is the
signal. Warping erases exactly that. 1-NN on the speed trace (same circuit, next season): **0.612** with no
warping, falling steadily to **0.561** when the path may shift by ±250 m. This was a hypothesis in the
proposal ("warping makes matching worse") and it held. It is a backup result ("what didn't work").

---

## 10. Summary table: the classical models in our project

| Code | Model | Input | R single-lap accuracy |
|---|---|---|---|
| C0 | LR on lap time only | 1 number | 0.520 |
| C0 pace3 | LR on lap time, top speed, mean speed | 3 numbers | 0.540 |
| C0 pace_adj | LR on lap time corrected for fuel, tyre age, compound | 1 number | 0.538 |
| C1-LR | LR per pair-season | 12 lap features | **0.872** |
| C1-LDA | LDA per pair-season | 12 lap features | 0.874 |
| C1-SVM | RBF SVM per pair-season | 12 lap features | 0.862 |
| C1-RF | Random forest per pair-season | 12 lap features | 0.855 |
| C1-LR + zones | LR per pair-season | 12 + 10 corner features | **0.884** (best classical) |
| C2 | one global teammate-masked LR | 12 lap features | 0.836 |
| C2 + zones | the same | 12 + 10 | 0.854 |
| C3 | PCA eigen-zones + LR | 8 PCA scores | 0.663 |
| C4 | 1-NN, Euclidean / DTW | speed trace | 0.612 → 0.561 (different test, chapter 12) |

"R single-lap accuracy" is explained in chapter 04. For now: the share of race laps put with the right
teammate, on circuits the model never saw; 0.5 is a coin flip.

---

## Check yourself

1. What is overfitting, and how does a test set protect us from it?
2. Why do we pick hyperparameters on the validation set and not the test set?
3. What does logistic regression compute, and what is its decision boundary?
4. What does C = 0.3 do in our logistic regression?
5. Why do LR and LDA get almost the same number here?
6. Why would DTW be a bad idea for our problem?
7. What is softmax, and what does it become with two classes?
8. What is the difference between our classical and modern branches, in one sentence?

### Answers (try first, then look)

1. Fitting the training data so closely (noise included) that the model does badly on new data. Reporting
   the number on data it never saw shows whether it generalises.
2. Choosing settings by the test score would tune the model to the test set, so the reported number would
   be optimistic. Validation is a separate "mock exam" for choices.
3. A weighted sum of the features (the log-odds), squashed by a sigmoid into a probability. The boundary is
   where the weighted sum is 0: a straight line / flat plane.
4. Sets the strength of the L2 penalty on the weights (smaller C = stronger). It stops the weights fitting
   noise.
5. Both draw a linear boundary; with enough data they find nearly the same one. It suggests the boundary
   between teammates in these features is close to linear.
6. Warping lets braking events shift position, but *where* a driver brakes is the signal. Measured: 0.612
   → 0.561 as the window widens.
7. A function that turns N scores into N probabilities summing to 1. With two classes it is the sigmoid of
   the difference of the two scores.
8. The classical branch uses hand-built features (12 numbers per lap) with classic classifiers; the modern
   branch feeds the raw traces (5 × 1024) to neural networks.
