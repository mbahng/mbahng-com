---
name: clean-notes
description: >-
  Clean up labels, links and indentation in the LaTeX notes at ~/mbahng-com. Labels every definition/theorem/example/figure box, makes labels kebab-case, repairs broken \hyperref links, replaces \ref, \eqref, hardcoded numbers and vague phrases like "this result" with descriptive \hyperref text, converts straight quotes, standardizes proof-direction arrows and operator macros (\Var), removes mixed tabs and spaces, and reports unfinished proofs and math mistakes. Use when the user asks to clean up, lint, tidy or standardize his notes, fix broken links/references/labels, asks why links or references show as ?? in a note's PDF or as undefined in paper.log (even if he just says "fix the ??"), or invokes /clean-notes. Not for writing proofs or rewriting the math.
---

# Clean notes

The script does the mechanical work and finds the rest. You make the edits that need reading. The user's prose stays as it is, apart from the words of a reference. The math stays as it is too, apart from trivial typos (see [Math mistakes](#math-mistakes)).

```bash
S=~/mbahng-com/.claude/skills/clean-notes/scripts/clean_notes.py
python3 $S check PATH                     # findings by kind; --kind K --limit 0 lists all of one kind
python3 $S names PATH --out <scratchpad>/names.json    # boxes and figures with no usable title
python3 $S fix PATH [--names <scratchpad>/names.json]  # dry run; add --apply to write
```

`PATH` is a note, a subject folder, one `.tex` file, or the repo root. Labels are renamed only under `PATH`, but references to them are updated in every note, so other notes may show up in the diff.

## Standards

The standards are [notation.md §10](~/.claude/skills/_shared/notes-style/notation.md) ("LaTeX source conventions"); "standard N" below means item N there. The script checks items 1–10, except the `\P` spelling in item 9; apply item 11 (hand-sized delimiters) and `\P` by hand, only on lines you already edit. Items 12–15 are for writing new text: use 13 when repairing a cross-note link, but don't reflow or re-indent the user's paragraphs to meet 15. Read §10 before running the script, and §0–1 plus the topic's section before fixing a math typo, so a fix uses the user's symbols. When rewriting link text or vague prose, follow the voice in [style-guide.md](~/.claude/skills/_shared/notes-style/style-guide.md) §8.

The second standard is [notes-dag.md](~/.claude/skills/_shared/notes-dag.md): a note links only to earlier boxes in itself and to its ancestor notes. Read it before repairing or adding any link. Every link you write or redirect must point backward, and the script's `forward-link` finding reports the links that don't.

## Workflow

1. **Scope.** Use the note the user names. If he doesn't name one, use the note of the current directory. Do the whole repo only when asked. If files in scope have uncommitted changes, tell the user before writing, because the two sets of changes would be mixed.
2. **Check.** Run `check PATH` and keep the counts for the final report. Note the note's ancestors in notes-dag.md: they bound every link repair below.
3. **Name what has no title.** Run `names`, writing to the scratchpad. Read each figure or box in its context and replace the suggestion with 2 to 5 words on what it shows (`fig:left-deep-join-plan`, not `fig:diagram-2`). Suggestions from captions are often cut off mid-phrase.
4. **Fix.** Dry-run, read the log, then `--apply`. Read every `relink` line: the script relinks when exactly one label has the same name, so confirm it is the same concept and that the target note is an ancestor; a relink into a later note trades a broken link for a forward one, so revert it and report the link instead.
5. **Edit the rest by hand**, using the table below. Rerun `check` for current line numbers.
6. **Verify** (below) and report.

## Findings that need reading

| Kind | What to do |
|---|---|
| `broken-ref` | Search all notes for the concept, including under another name. If it exists in this note before the link or in an ancestor note (notes-dag.md), link it (to the most general version, in the earliest note, per the define-once rule there), adding an `\externaldocument` line if the prefix isn't declared. If it exists only in a later or non-ancestor note, don't link there: report it as a forward reference, and if the note genuinely depends on it, propose the missing dependency with its reason (notes-dag.md). If it doesn't, keep the words, leave the link, and list it for the user as a missing definition. Never point it at something merely similar. |
| `bare-ref` | Replace `Theorem \ref{thm:x}` or `\eqref{eq:x}` with a `\hyperref` in words. |
| `vague-link` | Rewrite the link text to name the target. |
| `hardcoded-number` | If it refers to these notes, find the target and link it. "By (5)" for a list item becomes the item's name, linked to its box. A numbered `\tag{1}` becomes a short name, or goes away if nothing uses it. Leave a book's own numbering (Folland, Munkres, exercise statements) and inline "(1) …, (2) …" lists. Outside exercise statements, name the book if the text doesn't. |
| `vague-prose` | Replace it when the reader would have to search for what it means. Leave it when the noun is in the same or previous sentence. |
| `straight-quote-review` | The quotes in the paragraph don't pair up, or sit in math. Convert by hand, and leave literal characters such as the empty string `""` or a character table. |
| `proof-arrow-review` | Use `\Rightarrow`/`\Leftarrow` if it labels a proof direction; otherwise leave it. |
| `monotone-word` | Nondecreasing becomes increasing, and nonincreasing becomes decreasing; fix the article too ("a nondecreasing" → "an increasing"). Then read every plain "increasing" and "decreasing" in the note, which the script can't judge: if the argument needs strict inequality, add "strictly". In an exercise quoted from a book, first check which meaning the book uses. |
| `operator-review` | The note's preamble lacks the macro. Add the `\DeclareMathOperator` line that other notes use (search for it), then rerun `fix`. |
| `unfinished` | Report only: empty proofs, "Trivial." proofs, empty captions, TBD. Never fill them in. |
| `duplicate-label` | Rename one after checking which box each reference means. |
| `forward-link` | A link into a note that isn't an ancestor in [notes-dag.md](~/.claude/skills/_shared/notes-dag.md). Report only, with whether the text explicitly previews a later result (allowed) or depends on it (to be reworked by the user). Don't relink or delete it. |
| `not-included`, `missing-include`, `missing-external` | Report only. These may be drafts or retired notes. |

### Writing the link text

Read the target before describing it, and make the sentence work when printed without links.

- `by Theorem \ref{thm:<label>}` → `since \hyperref[thm:<label>]{absolutely continuous functions have bounded variation}`
- `by \hyperref[thm:<label>]{the lemma}` → `by \hyperref[thm:<label>]{the lemma for Egorov's theorem}`
- `This result gives` → `\hyperref[thm:<label>]{Tonelli's theorem} gives`
- `combining (1) and (2)` → `combining the upper bound with the lower bound`

Use the theorem's usual name if it has one, otherwise its claim in a few words. Keep it lowercase mid-sentence unless it is a proper name. If the target doesn't support the sentence that cites it, don't smooth it over: leave it and report it.

## Links showing as ?? in a PDF

`check` reads the source, so it only sees labels that don't exist. A `??` (or `Reference ... undefined` in `paper.log`) has one of these causes; work through them in order:

0. **Nearly everything undefined** (every `\hyperref` and `LastPage`, or errors at `paper.out`/`.aux`) means corrupt build state, not broken labels: use the `fresh-build` skill instead.
1. **List the undefined references** from the note's `paper.log`: `Reference `<prefix>-<label>' on page N undefined`. Log lines wrap at 79 characters, so join them before searching. If the user is compiling the note, his `-pvc` keeps this log current; don't rebuild it to get one.
2. **Missing or renamed label.** Run `check NOTE --kind broken-ref` (and `--kind missing-external`). Every undefined reference it lists is a real broken link: fix it per the `broken-ref` row above.
3. **Stale linked note.** If the label exists in the linked note's source, that note's `.aux` is missing or older than its `.tex` (after a pull, a fresh clone, or a relabel in that note; see `~/mbahng-com/CLAUDE.md` §Traps). Build the linked note: `python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/build_notes.py <Subject>/<LinkedNote>`. latexmk tracks linked `.aux` files, so the user's `-pvc` on the citing note reruns by itself when the linked `.aux` changes; if nobody is compiling the citing note, build it too.
4. **Label outside the build.** If the linked note is up to date and the label still doesn't resolve, the label sits in a file that isn't `\include`d (the `not-included` finding) or in a part of the note that failed to compile (`build_notes.py` prints a nonzero exit). Report it; don't move the user's files.

Report which references fell under which cause and what you built.

## Math mistakes

The script can't see these. Watch for them in the passages you read; don't audit the whole note unless asked.

**Fix it only if it is a trivial typo**, meaning all of these hold:
- the statement is false as written, and you checked that yourself;
- it is a small slip: a flipped inequality or fraction, a wrong index, a dropped prime, a wrong constant (`\epsilon` for `2\epsilon`), a mismatched variable name (`N` for `n`), or a swapped word ("increasing" for "decreasing");
- the surrounding text, the proof or a standard result makes the intended meaning clear. If several small edits would work, make the smallest one;
- the argument still goes through unchanged. Repeating the same slip's fix on nearby lines is fine.

Example: "if $X \leq Y$ then $\mathbb{E}[X] \geq \mathbb{E}[Y]$", listed under Monotonicity. Flip the inequality. Another: intervals of length $2\epsilon/2^k$ said to sum to $\epsilon$. Write $2\epsilon$.

**Report everything else and leave it alone:** gaps in a proof, missing hypotheses, a wrong argument, or a correction that changes what is claimed or how it is proved. For example, `[K:E] = [K:E][E:F]` looks like a wrong index, but its proof uses E and F the other way round, so the statement and proof have to be reconciled. Give the file and line, what is wrong, and a proposed fix. When unsure which side a mistake falls on, report it.

## Verify

1. `check PATH` again. Remaining findings should be ones you chose to leave, and no `forward-link` may be one you introduced.
2. `git diff --ignore-all-space` on the hand edits: only reference wording and the math typos you list changed.
3. **Build.** Build per `~/mbahng-com/CLAUDE.md` §Builds: `python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/build_notes.py NOTE…` (runs from any directory; `--all` when a change touched many notes). If it prints `skipped … another latexmk is running there`, the user's `-pvc` build owns that note: wait for its `paper.log` to update and read that instead of building. Then search the log for undefined references and `multiply defined` (log lines wrap; join them before searching). The user may be editing at the same time, so re-read a line before changing it.
4. Building rewrites tracked files such as `paper.pdf`. Mention them in the report.

Report the counts before and after, what was left and why, missing definitions, and the `forward-link` findings grouped by target note, each marked as an explicit preview (fine) or a dependency. For each dependency, either propose a fix (state it locally, move it) or propose adding the dependency to notes-dag.md with the reason; the user decides. List every math typo you fixed as before → after with file and line, then the mistakes and unfinished proofs you only report. Don't commit unless asked.

## Gotchas

- **Never strip trailing spaces** or report them; they don't matter here and stripping them pollutes diffs.
- **`names` files are single-use:** line numbers shift after `fix --apply`, so regenerate before reusing.
- **If the script refuses to write**, it stops when a fix would change anything besides labels, reference targets, whitespace and the spellings in standards 7 to 9 (notation.md §10), or would add a broken link or duplicate label. That is a bug in the script or an unusual construct in the note. Find the cause; don't bypass the check. After editing the script, run `python3 scripts/test_clean_notes.py` from the skill folder and add a case for what broke.
