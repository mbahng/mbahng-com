Rules learned from corrections in this repo, kept by `learn-from-correction`.

## Traps

- **Cross-note links break until the linked note is built.** `.aux` files are gitignored, so after a pull or on a fresh clone every `\hyperref` into another note shows as undefined until that note builds. That's expected, not a broken label.
- **I may be editing at the same time.** Re-read lines right before changing them, and check `git status` for uncommitted changes in files you're about to touch.
- **Building rewrites tracked `paper.pdf` files.** Mention them when reporting; I decide whether rebuilt PDFs get committed.
- **Transcribed textbook exercises** (Rudin, Munkres, Durrett, Folland, …) keep the book's notation and numbering; don't "fix" them to my notation, and don't copy their notation into my own text.
- **Older notes are rougher** (Set_Theory, Number_Theory, Differential_Geometry, the ODE and DSA notes, older ML notes): empty proofs and inconsistent notation are known. Match a note's own conventions when editing it (notation.md §0).
- **Public repo:** nothing private goes in here.
