@AGENTS.md

## From Mon 9 Nov 2026: the end-eval to-do list
`docs/TODO.md` is the plan from now to the final. It's one ordered list with no per-person ownership.
When Aakarsh or Neel says "do the next item", read `docs/TODO.md` §0 first, then take the first `todo`
row whose Needs are done. Implement it, run it, commit and push.

Git, from 9 Nov (TA and professor confirmed at the mid-eval that commit history doesn't count):
- No limit on commits per day, and all work may come from one laptop. The SMAI-wide rule that commits
  should look spread over days applies to the assignments, not to this project.
- **Every commit is pushed at once:** `git pull --rebase origin main`, every test file in `tests/`, then
  `git push origin main`. A failed push is fixed before anything else.
- Work on `main` only: no branches, no pull requests.
- The authorship rules in AGENTS.md rule 5 are unchanged (no AI trailers of any kind).

## Neel's laptop (machine B) from Thu 12 Nov: `docs/NEEL_TASKS.md`
If `git config user.email` is `224919053+neel-r-3@users.noreply.github.com` and `docs/NEEL_TASKS.md` still has
open items, do those instead of "the first `todo` row". That file says which code files machine B may edit, so
the two laptops never conflict. On Aakarsh's laptop, don't edit the files it gives to machine B.

`docs/MIDEVAL_SPRINT.md` and the A/N ownership in PLAN §4.3/§5/§6 are history; don't follow them.

## First session on Neel's laptop (temporary)
If `git config user.email` is not `224919053+neel-r-3@users.noreply.github.com`, or
`data/manifest.csv` does not exist, this laptop is not set up yet: walk Neel through
`docs/NEEL_SETUP.md`, one step at a time, before any task card.
