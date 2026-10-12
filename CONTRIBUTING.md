# Working rules for this repository

1. Read docs/PLAN.md §3 (fixed decisions), §4 (conventions) and Appendix B (reference code) first.
   Do not change splits, metrics, lap filters, IDs or the input definition. If a change seems
   necessary, stop and write the proposal in docs/decisions.md for both of us to decide.
2. Work on one task card (docs/PLAN.md §6) at a time. When its "Done when" checks pass, update
   docs/STATUS.md and commit.
3. Port Appendix B code as printed; it was executed as written. Don't redesign it.
4. Run every data/model script with --subset pilot first and compare with Appendix G. A mismatch
   beyond the stated tolerance is a bug: find it before running on full data.
5. Git: commit only your own cards, from your own laptop, under the repository's git config
   identity (PLAN §4.5). No Co-Authored-By or other trailer lines, "Generated with ..." lines or
   emojis, in commits or PR descriptions; no --author / --trailer / GIT_AUTHOR_* overrides and no
   --no-verify. If the commit-msg hook rejects a commit, fix the message. Subject: imperative, <= 70 chars, names the task (e.g. "Add 2.3
   braking-zone detection ..."). Body: wrapped at 80 columns, explains why.
6. Never commit data/, runs/, *.npz, *.npy, *.pt, FastF1 caches or notebook outputs over 1 MB.
   Never keep anything you need in /tmp (it is wiped on reboot).
7. Libraries: numpy, pandas, scipy, matplotlib, scikit-learn, torch, fastf1. Nothing else without a
   decision entry. Code stays plain: short functions, plain names, comments that say why,
   no framework layers.
8. Every script supports --quick (finishes in < 2 min) and --subset pilot. Run --quick before any
   full run.
9. Never use test-fold results to choose anything. Hyperparameters and early stopping use the
   validation circuits in splits/.
10. Seed everything (numpy Generator, torch.manual_seed) and write the seed into outputs.
11. Reported numbers come only from f1style.evaluate via results/summary.csv, never from ad hoc
    notebook code. Every model is scored on the same scored-lap set.
12. Long runs: nohup, mains power, log to runs/<exp_id>/log.txt, at most 8 CPU threads.
13. FastF1: never run two downloaders on one machine; never raise the budget above 350 calls/hour.
14. Report results faithfully, including bad ones. Do not keep tuning until a number "looks right".
