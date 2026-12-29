---
name: fresh-build
description: >-
  Rebuild one note in ~/mbahng-com from scratch when its compile has gone wrong: stop the user's VimTeX latexmk -pvc in that folder, delete the build state (.aux, .out, .fdb_latexmk, …), rebuild with build_notes.py, verify paper.log is clean, and tell him to restart VimTeX. Use when the user says the compile is weird, broken, or stuck, asks for a fresh, clean, or full recompile or rebuild, pastes a log where nearly every \hyperref and LastPage is undefined, or shows errors that point into paper.out or paper.aux (e.g. "Undefined control sequence \BO", "\@@BOOKMARK"), even if he doesn't say "fresh". Not for a handful of undefined references caused by missing or renamed labels or a stale linked note (use clean-notes), or for errors in the note's own .tex source (fix the source).
---

# Fresh build

A note's build state is corrupt when LaTeX errors point at generated files (`paper.out`, `paper.aux`, `sec/*.aux`) or when *every* reference reads undefined. Rebuilding on top of that state doesn't help; deleting it and building once from nothing does. This needs the user's `-pvc` stopped first, because two builds in one folder corrupt each other's `.aux` files (`~/mbahng-com/CLAUDE.md` §Builds), which is usually how the state got corrupt in the first place.

Run this in the main session, not a subagent. The output is small: `build_notes.py` captures latexmk's output and prints one summary line per note, and verification is `grep -c`. Killing the user's `-pvc` is a decision the main session should own. And both ways this fails (a source error, or undefined references into a linked note that need `clean-notes`) lead straight into the next task, so the diagnosis belongs in the main context.

Progress:
- [ ] 1. Diagnose
- [ ] 2. Stop the `-pvc` in that folder
- [ ] 3. Delete the build state
- [ ] 4. Build
- [ ] 5. Verify
- [ ] 6. Report

## 1. Diagnose

`NOTE` is the note folder, e.g. `Math/<Note>`. Read `NOTE/paper.log` (and what the user pasted) before touching anything:
- Errors at `paper.out|N` or in an `.aux`, or hundreds of `undefined` warnings including `LastPage` on every page: corrupt build state. Continue.
- Errors at a line of `paper.tex` or `sec/*.tex` (not an `.aux`/`.out`): a source problem. Report it; a fresh build won't fix it.
- A few undefined references: use `clean-notes` (§"Links showing as ?? in a PDF") instead.

## 2. Stop the `-pvc` in that folder

Stopping VimTeX's build is part of this skill's job, so the user's request for a fresh build authorizes it. Kill only the latexmk whose working directory is this note, never another note's:

```bash
cd ~/mbahng-com/NOTE
for p in $(pgrep latexmk); do lsof -a -p $p -d cwd -Fn | grep -qx "n$PWD" && echo $p; done   # PIDs building this note
kill <pid>; sleep 2
pgrep -fl 'latexmk|lualatex'   # confirm none is left in this folder (check cwd with lsof as above)
```

If nothing is running there, skip to step 3.

## 3. Delete the build state

```bash
cd ~/mbahng-com/NOTE
latexmk -c paper.tex >/dev/null
rm -f -- paper.aux paper.out paper.toc paper.fdb_latexmk paper.fls sec/*.aux(N)
```

`-c` keeps `paper.pdf` (tracked, served by the website). Never use `-C`, and never delete `.tex` files.

## 4. Build

```bash
python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/build_notes.py NOTE
```

It uses VimTeX's flags, reruns until latexmk has nothing left to do, and also rebuilds stale notes this one links to. About 30 s for a ~200-page note. If it prints `skipped … another latexmk is running there`, step 2 missed a process: go back.

## 5. Verify

```bash
cd ~/mbahng-com/NOTE
grep -c '^!' paper.log                              # errors: must be 0
grep -cE 'undefined|Rerun to get' paper.log          # must be 0
```

Undefined references into other notes after a clean build are a stale or broken linked note, not this note's state: hand them to `clean-notes`. Errors that survive a clean build come from the source: report the file and line.

## 6. Report

- The diagnosis (what was corrupt and the likely cause), the result (exit code, page count, error and undefined counts).
- Every tracked PDF the build rewrote, from `git -C ~/mbahng-com status --short '*.pdf'`, including linked notes it rebuilt. He decides whether they get committed.
- Tell him to restart his continuous build in Neovim: `:VimtexCompile`.

## Gotchas

- **`Undefined control sequence \BO` at `paper.out|N`** means `paper.out` was cut off partway through a `\BOOKMARK` line, usually by a second build writing the same folder. The same mix of engines on one `.out` gives `\@@BOOKMARK` errors (see `latexmkrc.common`).
- **One LaTeX error stops latexmk from rerunning,** so the pass that would resolve references never happens and every `\hyperref` and `LastPage` reads undefined. That flood is a symptom of the error, not hundreds of broken labels; don't send it to `clean-notes`.
- **A run that looks clean can still be one pass short.** If the latest log has no `!` lines but still says `Label(s) may have changed. Rerun`, the `-pvc` stopped after an earlier failed pass. Deleting the state and rebuilding (this skill) is the reliable fix.
- **zsh aborts the whole command on a glob with no matches,** so `rm -f paper.out sec/*.aux` deletes nothing once `latexmk -c` has already removed the section `.aux` files. Use the `(N)` qualifier as above.
- **Never build with `-outdir` or copy a PDF into the folder** (`~/mbahng-com/CLAUDE.md` §Builds): his latexmk would see stale state and recompile everything.
