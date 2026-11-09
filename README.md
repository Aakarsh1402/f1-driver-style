# Telling Drivers Apart from F1 Telemetry: Driving Style vs. Car Performance

SMAI Monsoon 2026 course project · Aakarsh Mishra (2024111007) · Neel Rajesh (2024102007) · TA: Sai Aditya

Two teammates drive the same car in the same session. If a model can still tell from one lap's telemetry
which of the two drove it, the difference is the driver, not the car. We test this on FastF1 telemetry
(2018–2025 races, qualifying and sprints) with classical feature-based models and modern deep models,
on the same splits and with the same evaluation code:

- **Q1:** can one lap tell two teammates apart, and is the signal really style?
- **Q2:** does it carry over to unseen circuits and seasons?
- **Q3:** does a driver's style follow them into a new car?
- **Q4:** where in a lap does style live?
- **Q5:** which approach would we actually use?

## Status

Work in progress. `docs/PLAN.md` is the full plan; from 9 Nov the remaining work is the ordered list in
`docs/TODO.md`, which also tracks progress.

## How to reproduce

Install `requirements.txt`, then run the scripts in the order given in Appendix E of `docs/PLAN.md`.
Every script accepts `--quick` (a smoke test of under two minutes) and `--subset pilot`.

## AI tool usage

We use Claude Code, the terminal CLI, for planning, feasibility checks and implementation support.
It has no shareable conversation link, so the full history will be committed to this repository as
`claude_code_chat_history.md`. Every prompt and reply will be reproduced in full. Both of us review
and can explain every piece of code that ends up here.
