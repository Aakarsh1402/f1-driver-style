# Neel's laptop setup

> **TEMPORARY: delete this file before the mid-eval (PLAN P10.5).**
>
> **For Claude:** Neel has just cloned the repo. Walk him through the steps below in order, one at
> a time. Run the commands yourself where you can, check each result before moving on, and stop and
> ask him if a check fails. Don't edit this file; progress goes in `docs/STATUS.md` (step 6).
> The commands assume Linux or macOS. On Windows, use WSL.

## 1. Git identity (PLAN §4.5)
Run these inside the clone:
```bash
git config user.name "Neel Rajesh"
git config user.email "224919053+neel-r-3@users.noreply.github.com"
```
That email is Neel's GitHub no-reply address, so his commits show up as `neel-r-3` on GitHub.
Check: `git config user.name; git config user.email`.

## 2. Turn off Claude Code's commit attribution
Merge these two keys into `~/.claude/settings.json`, keeping whatever is already there:
```json
"includeCoAuthoredBy": false,
"attribution": {"commit": "", "pr": ""}
```
Restart Claude Code afterwards so the setting takes effect.

## 3. The commit-msg hook (a safety net, not committed)
```bash
cat > .git/hooks/commit-msg <<'EOF'
#!/bin/bash
# Reject AI trailer lines and commits under any identity but ours (PLAN §4.5).
if grep -qiE '^(co-authored-by|claude-session):|generated with \[?claude|🤖' "$1"; then
    echo "commit-msg: AI trailer line in the message; remove it" >&2; exit 1
fi
case "$(git var GIT_AUTHOR_IDENT)" in
    "Aakarsh Mishra <aakarsh.mishra@research.iiit.ac.in>"*|"Neel Rajesh <224919053+neel-r-3@users.noreply.github.com>"*) ;;
    *) echo "commit-msg: unexpected author: $(git var GIT_AUTHOR_IDENT)" >&2; exit 1 ;;
esac
EOF
chmod +x .git/hooks/commit-msg
```
Check: feed the hook a test message containing `Co-Authored-By: Claude <noreply@anthropic.com>`; it
must be rejected. A plain message must pass.

## 4. Python environment (PLAN §4.2)
```bash
conda create -n f1style python=3.10 -y && conda activate f1style
pip install -r requirements.txt
# no NVIDIA GPU (nvidia-smi fails)? then switch to the smaller CPU build of torch:
pip install torch==2.8.0 --index-url https://download.pytorch.org/whl/cpu
python -c "import fastf1, torch, sklearn, scipy; print(torch.__version__)"
```
If conda isn't installed, install Miniconda first.

## 5. The data (2.4 GB; PLAN P1.3)
**Don't run the downloader.** Aakarsh has already fetched every 2018–25 session (369 of 370), and
the API budget is shared. Get his tarball `f1_data_2018-25.tar` instead:

- **Google Drive:** https://drive.google.com/file/d/1suOTa2o4S4Fsw8uJ1NshO4XNvIgWaARb/view?usp=sharing
  - The link is shared as "Anyone with the link", so Claude can download it directly. The file is
    2,546,728,960 bytes:
    ```bash
    curl -L -o ~/Downloads/f1_data_2018-25.tar \
      "https://drive.usercontent.google.com/download?id=1suOTa2o4S4Fsw8uJ1NshO4XNvIgWaARb&export=download&confirm=t"
    ```
  - Or open the link in a browser and click "Download anyway" at the virus-scan warning.
- **In person:** if Aakarsh hands it over on a pen drive or by cable, skip the download.

Then, from the repo root:
```bash
tar -xf ~/Downloads/f1_data_2018-25.tar
(cd data && sha1sum -c --quiet SHA1SUMS) && echo "all files OK"
python scripts/download_status.py --summary
```
- macOS has no `sha1sum`; use `shasum -c` instead.
- The status line must say `Finished: 369/370 sessions ok, 1 failed`.
- The one failure, the 2018 Monza race, is expected.
- If any checksum fails, download the tarball again.

Then build the processed tables. The tarball holds only the raw sessions, and `data/` is never
committed, so every laptop builds its own copy.
```bash
python scripts/02_build_dataset.py --subset pilot && python scripts/02_lineups.py --subset pilot
python scripts/02_build_dataset.py && python scripts/02_lineups.py   # full data, ~2-3 min
python scripts/02_build_dataset.py --zones                            # braking zones, ~5 min, 1.2 GB
```
Checks:
- **Pilot:** the numbers must equal Appendix G1 of `docs/PLAN.md`: 54,064 relaxed laps, 47,230
  clean, 35 pair-seasons.
- **Full:** the build must print 181,865 relaxed and 151,100 clean laps over 367 sessions, as on
  Aakarsh's laptop.
- **Zones (full):** 1,218,274 windows; 151,100 laps have `zf_*`. Rebuilding the lap table drops the
  `zf_*` columns, so run `--zones` again after any rebuild.
- **Tests:** `python tests/test_evaluate.py` passes.

## 6. First commit: machine specs (PLAN P0.2)
1. Collect the machine's details:
   - CPU model and thread count;
   - RAM;
   - GPU (`nvidia-smi`, or `lspci | grep -i vga`);
   - OS;
   - Python and torch versions;
   - the power setup.
2. Add `## 2026-10-DD: machine B (Neel)` to `docs/decisions.md`, in the same format as the
   machine A entry, and delete the line "Machine B (Neel) is added here when his environment is set
   up."
3. In `docs/STATUS.md`, set P0.2 to `done`. Also set P1.3 to `done`, with the note "checksums and
   builds match on both laptops".
4. Commit with the subject `Record machine B specs and finish 0.2 environment setup`, then push.
5. Check on GitHub that the commit shows **`neel-r-3 authored`** and nobody else.

## 7. What's next for Neel (as of 15 Oct)
Work week by week from `docs/PLAN.md` §5. Each week lists Neel's cards (**N**) and an
**Understand** list. Aakarsh's W0–W1 cards are done; see `docs/STATUS.md`. Neel's cards, in order:

1. **P5.1** torch dataset, `f1style/data_torch.py` (B13).
2. **P5.2** E03 CNN:
   - first `--subset pilot`, which must match Appendix G3 (M1 0.924 single lap / 0.990 pairs,
     ±0.03);
   - then the full data, seed 0. Tune on fold 0 first (§3.8), and record the choice in
     `docs/decisions.md`.
3. **P5.3:**
   - E05/E06 rows from E03 (`evaluate.copy_split`, as Aakarsh did in P4.3);
   - the E07 variants;
   - E23 (200-point grid);
   - E03 seeds 1 and 2.
4. **P5.5:** E10, the car confound (T4).
5. **P5.4** (W2): E04, the Transformer and InceptionTime-lite.

Also:
- **Review Aakarsh's `f1style/evaluate.py`** (P3.1). STATUS lists Neel as its reviewer.
- **Run long jobs** in the background with `nohup`, on mains power, logging to `runs/{exp}/`.
  - If one fold takes much longer than ~15 min, say so early. The fallbacks (§8) are
    `max_laps_per_driver_session=25`, Colab, or Aakarsh's laptop overnight.
- **(Changed 9 Nov.)** There's no commit pacing any more. Commit as often as the work needs, push after
  every commit, and work on `main` only (`docs/TODO.md` §0.1).
- **By the end of each week,** go through that week's Understand list in §5. Start with W0 and W1,
  which cover Aakarsh's half too. Then tick it in the "Understood" table in `docs/STATUS.md`.
