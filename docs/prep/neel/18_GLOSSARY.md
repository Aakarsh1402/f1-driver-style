# 18 · Glossary

Alphabetical. Codes (E, T, M, C) are at the end.

| Term | Meaning |
|---|---|
| **AdamW** | the optimiser we use for neural networks: Adam (per-weight adaptive steps) plus weight decay |
| **apex** | the slowest point of a corner |
| **artefact (sensor)** | a quirk of how one car's sensors read (e.g. full throttle logged as 99), not driving |
| **attribution** | how much each input point contributed to a model's decision (from integrated gradients) |
| **AUC** | probability that a random member of one group scores higher than one of the other; 0.5 = no relation |
| **balanced accuracy** | the mean of the two drivers' recalls; our single-lap accuracy per pair-season |
| **baseline (IG)** | the reference input integrated gradients starts from; ours is the session mean lap |
| **batch / mini-batch** | a group of laps processed together in one training step (256) |
| **BatchNorm** | rescaling a layer's outputs per batch to steady training |
| **bidirectional** | an RNN run both forwards and backwards along the lap, outputs joined |
| **bootstrap** | resampling with replacement many times to estimate uncertainty |
| **bound** | in the portability ladder, what the normal model gets on the same pairs |
| **braking zone** | a stretch where cars brake hard before a corner; found as minima of the session mean speed |
| **C (regularisation)** | in scikit-learn, the inverse penalty strength: smaller C = stronger penalty |
| **car-agnostic** | input without gear and RPM: speed, throttle, brake (or the 9 pedal features) |
| **centring (session)** | subtracting the session's mean lap / mean feature value |
| **centring (team)** | subtracting the team-session's mean lap (both teammates' average that day) |
| **channel** | one measured quantity over the lap: speed, throttle, brake, gear, RPM |
| **clean lap** | a lap passing all filters (no pit, green flag, not lap 1, not deleted, not slow, …) |
| **clean air** | ≥ 2 s behind the car ahead at both line crossings |
| **clipping (2026)** | the car slowing at full throttle when the battery has no energy left to deploy |
| **cluster bootstrap** | bootstrap that resamples whole groups (our circuits), not single laps |
| **completeness** | IG property: attributions sum to the score change from baseline to input |
| **compound** | tyre type: soft, medium, hard (slicks), intermediate, wet |
| **confidence interval (95% CI)** | range that would contain the true value 95% of the time |
| **convolution / filter / kernel** | a small learned window slid along the lap; kernel size = its width |
| **cross-entropy / log-loss** | the training loss: large when the model is confidently wrong |
| **deleted lap** | a lap struck off for exceeding track limits |
| **DRS** | the rear-wing flap; dropped from our data (encodes traffic) |
| **DTW** | dynamic time warping: a distance that lets sequences stretch to align |
| **early stopping** | stop training when validation accuracy stops improving (patience 2) |
| **embedding** | the 64-number summary of a lap the network learns |
| **encoder-only** | a Transformer used to read and summarise (not to generate) a sequence |
| **epoch** | one pass over all training laps |
| **F1 / macro-F1** | harmonic mean of precision and recall; macro = averaged over both drivers, then pairs |
| **feature** | one number describing an example (e.g. share at full throttle) |
| **fine-tuning** | continuing to train a pretrained network on the real task |
| **fold** | one of the 5 groups of circuits; each takes a turn as the test set |
| **fold group** | a circuit for splitting purposes (31; Sakhir Outer counted with Sakhir) |
| **global average pooling** | averaging each channel over the whole lap |
| **GRU** | gated recurrent unit: an RNN with update and reset gates |
| **hyperparameter** | a setting chosen, not learned (learning rate, width, C) |
| **integrated gradients (IG)** | attribution: average gradient along a path from a baseline to the input, × (input − baseline) |
| **lap_uid** | a lap's ID, e.g. `2023_08_R_LEC_051` |
| **leakage** | information from test data reaching training |
| **learning rate** | the step size of each weight update (0.002 for the CNN) |
| **lineage** | a team across name changes (RB2 = Toro Rosso/AlphaTauri/RB/Racing Bulls) |
| **linear probe** | a simple linear classifier on frozen pretrained features |
| **logits** | the raw per-driver scores before softmax |
| **LSTM** | long short-term memory: an RNN with forget, input and output gates and a cell state |
| **macro mean** | average over pair-seasons, each counting once |
| **Mahalanobis distance** | distance between averages, measured in units of the data's spread |
| **masked head / teammate mask** | one weight row per driver; softmax restricted to the lap's team-session drivers |
| **member** | a driver with ≥ 3 sessions for a team in a year |
| **null (hypothesis / baseline)** | what you'd see with no real effect; the comparison point |
| **overfitting** | fitting training data (noise included) so well that new data suffers |
| **paired difference** | difference between two models computed on the same bootstrap draws |
| **pair-season** | two teammates in one season, e.g. `2023_FER_LEC_SAI` (95 in 2018–25) |
| **patch** | a chunk of 16 points the Transformer treats as one token |
| **patience** | how many epochs without improvement before early stopping (2) |
| **PCA** | principal component analysis: the directions of greatest variation |
| **permutation test** | shuffle labels to see what accuracy chance gives; p-value from that |
| **pilot subset** | 77 sessions used to test every script against expected numbers first |
| **placebo** | a test that should give nothing if the effect is real (the stayer split in two) |
| **portability / share kept** | (score − 0.5)/(bound − 0.5): share of signal surviving a change |
| **precision / recall** | of laps called A, share truly A / of A's laps, share called A |
| **prediction file** | one row per scored lap: lap_uid, score s, split |
| **prototype** | a driver-season's average embedding (triplet scoring) |
| **push_k** | the k-th clean lap of a driver in a session (qualifying pair key) |
| **receptive field** | how much of the lap one output can see (~300–350 m for our CNN) |
| **relaxed lap** | passes pit, status, lap-1, telemetry and length checks; used for training |
| **ReLU** | max(0, x): the activation function |
| **RNN** | recurrent neural network: reads a sequence step by step with a memory |
| **routing** | sending each lap to a dry or wet model according to its tyres |
| **s (score)** | score(A) − score(B); > 0 means "driver A"; A = alphabetically first |
| **same-lap pair accuracy** | right if s(A's lap n) > s(B's lap n) in the same race |
| **scored set** | the test laps every model is scored on (126,343 R laps, 86 pair-seasons) |
| **seed** | the random number fixing initial weights and data order |
| **seed noise floor** | the largest gap between two seeds of one model (0.005) |
| **self-attention** | each token weighs every other token by query–key similarity |
| **self-supervised pretraining** | learning from unlabelled data with a made-up task (fill in masked parts) |
| **session mean lap** | the average 1024-point lap over all clean laps of a session |
| **sign test / sign-flip test** | tests whether directions (or signed values) are more one-sided than chance |
| **single-lap accuracy** | balanced accuracy per pair-season, macro-averaged; the headline metric |
| **softmax** | turns N scores into N probabilities summing to 1 |
| **Spearman ρ** | rank correlation, −1 to +1 |
| **standard error (SE)** | uncertainty of an average |
| **standardise / z-score** | (value − mean)/std, statistics from training data |
| **stem** | a strided convolution that shortens the lap before an RNN or Inception |
| **stride** | how many points a convolution window moves each step (2 halves the length) |
| **team-session** | one team in one session (3,654) |
| **teammate graph** | drivers as nodes, a line between each pair of past teammates |
| **tier** | a group of models whose paired differences include 0 |
| **tokens** | the units a Transformer reads (our patches) |
| **transductive** | using unlabelled test data in a label-free step (our centring) |
| **triplet loss** | pull anchor and positive together, push the negative away by a margin |
| **validation set** | data for choosing settings and early stopping, never the reported number |
| **variant** | a model with one change to its input or training (e.g. `stb`, `team_centred`) |
| **Welch's t** | a t-test for two means with unequal spreads |
| **wet-clean** | a wet lap kept by the 107% rule against the best lap on the same tyre class |

## Codes

| Code | Meaning |
|---|---|
| **R, Q, S** | race, qualifying, sprint |
| **T1** | unseen circuit (5 circuit folds): the main benchmark |
| **T2a** | unseen circuit and future season (train 2018–23, test 2024–25) |
| **T2b** | same circuit, next season (DTW / 1-NN) |
| **T3** | first-time pairings |
| **T4** | car confound (all drivers / teams) |
| **T5** | 2026 reset |
| **C0** | lap-time-only logistic regression |
| **C1** | per-pair classical models (LR, LDA, SVM, RF) on 12 features |
| **C2** | global teammate-masked logistic regression |
| **C3** | eigen-braking-zones (PCA) |
| **C4** | 1-NN with Euclidean distance / DTW |
| **M1** | the 1D CNN |
| **M1b** | InceptionTime-lite |
| **M2** | the patch Transformer |
| **M4** | the pretrained CNN (probe / fine-tuned) |
| **M5** | the triplet embedding |
| **M6** | integrated gradients on M1 |
| **M7** | the bidirectional LSTM / GRU |
| **E01–E35** | experiments; see the table in chapter 07 §5 |
| **T00–T41** | to-do items since 9 Nov (`docs/TODO.md`); see chapter 08 §5 |
| **H1–H5** | hypotheses of 8 Oct (scorecard, backup slide 24) |
| **Q1–Q9** | research questions (chapter 01 §5) |
| **machine A / B** | Aakarsh's laptop / Neel's laptop |
