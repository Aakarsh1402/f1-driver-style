# Rules for coding agents in this repository

1. Read docs/PLAN.md §3 (fixed decisions), §4 (conventions) and Appendix B (reference code) first.
   Do not change splits, metrics, lap filters, IDs or the input definition. If a change seems
   necessary, stop and write the proposal in docs/decisions.md for the humans to decide.
2. Work on one item of docs/TODO.md at a time, in its order (from 9 Nov it replaces the calendar and
   the card ownership; items point to the PLAN §6 cards for their spec). When its "Done when" checks
   pass, mark it done in docs/TODO.md, commit and push.
3. Port Appendix B code as printed; it was executed as written. Don't redesign it. If a block is
   wrong, one person may fix it alone, but only once the fix is fully verified: show what the old
   code got wrong, rerun the pilot (Appendix G) and every full-data result the block feeds, and
   write the change, the checks and the numbers that moved in docs/decisions.md.
4. Run every data/model script with --subset pilot first and compare with Appendix G. A mismatch
   beyond the stated tolerance is a bug: find it before running on full data.
5. Git: you commit as the human who owns this laptop, through the repository's git config
   identity only (PLAN §4.5). Either of us may do any item on either laptop; there is no limit on
   commits per day. Never add Co-Authored-By, Claude-Session, "Generated with ..." lines or emojis
   in commits; never use --author / --trailer / GIT_AUTHOR_* overrides or --no-verify. If the
   commit-msg hook rejects a commit, fix the message. Subject: imperative, <= 70 chars, names the
   task (e.g. "Add 2.3 braking-zone detection ..."). Body: wrapped at 80 columns, explains why.
   After every commit, push at once: `git pull --rebase origin main`, every test file in `tests/`,
   `git push origin main`. Work on main only: no branches, no pull requests.
6. Never commit data/, runs/, *.npz, *.npy, *.pt, FastF1 caches or notebook outputs over 1 MB.
   Never keep anything you need in /tmp (it is wiped on reboot).
7. Libraries: numpy, pandas, scipy, matplotlib, scikit-learn, torch, fastf1. Nothing else without a
   decision entry. Code should read like a strong student's: short functions, plain names, comments
   that say why, no framework layers.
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
