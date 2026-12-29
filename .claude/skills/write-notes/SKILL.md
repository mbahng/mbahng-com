---
name: write-notes
description: >-
  Draft or extend a section of the user's LaTeX notes at ~/mbahng-com in his style: motivation, labeled definition/theorem/example boxes, proofs with justified steps, \hyperref links to prerequisites in the same or other notes, and his exact notation. Use when the user asks to write, draft, add, extend, or fill in a section, subsection, definition, theorem, proof, or example in his notes, or to turn an explanation or a paper he studied into notes ("add the derivation from that paper to my notes"), even when it's unclear what "that" refers to: the skill finds the earlier explanation file. Not for cleaning up existing notes (use clean-notes) or for explaining without writing to the notes (use explain).
---

# Write notes

The notes are the user's permanent reference (his "personal Wikipedia"): he learns each subject at the highest rigor once, then come back to the notes to recall derivations. So what goes in must be complete and rigorous at the level of the note, with no step a future reader would have to reconstruct. Write new material into the user's notes so it reads as if they wrote it: same structure, voice, notation, LaTeX conventions, and the same habit of linking every prerequisite to the note that defines it. The user's existing text stays as it is.

## References

All shared with the other notes skills; read them before writing:
- **Style:** [style.md](~/.claude/skills/_shared/style.md) §1–5 and §8 (shape, motivation, definitions, proofs, examples, voice); §6 for the field.
- **Notation:** [notation.md](~/.claude/skills/_shared/notation.md) §0–1 plus the topic's section.
- **LaTeX source conventions:** [notation.md §10](~/.claude/skills/_shared/notation.md). New text must already pass every item.
- **Note dependencies:** [knowledge-dag.md](~/.claude/skills/_shared/knowledge-dag.md). It decides which notes the new text may link to and which note new material belongs in (§"Placing a new box"); read it every time.
- **Finding boxes in the notes:** [notes.md](~/.claude/skills/_shared/notes.md) (layout, grep recipe, citation format, reading traps).

## 1. Locate and read

- **Find the source when the request points back** ("that paper", "the derivation we went over", "what you explained"). It is usually an `explain` file, `paper-<title>.explanation.md` for a paper or `<topic>.explanation.md` for a topic, often in another directory. Look before asking:
  ```bash
  find ~ -maxdepth 4 -name '*.explanation.md' -not -path '*/Library/*' -not -path '*/node_modules/*' -not -path '*/.Trash/*' -print0 | xargs -0 ls -t | head -20   # newest first
  ```
  Match by the name and the file's Paper block or title. If it has a study header, take its `Best place:` and prerequisites as the starting point for §1–2 (re-grep every label first; the notes change between sessions). Ask the user only when nothing matches or several do.
- **Find the target.** Each note is `<Subject>/<Note>/paper.tex` with sections in `sec/*.tex` pulled in by `\include`. If the user doesn't say where the material goes, pick the section where it fits logically and say where you put it.
- **Read the surrounding section**, not just the insertion point: what has been defined so far, the running setting (spaces, hypotheses), the naming of objects, and how the section is paced.
- **Place the note in the DAG.** Look up the target note in [knowledge-dag.md](~/.claude/skills/_shared/knowledge-dag.md) and write down its ancestors: those notes, plus the material before the insertion point in this note, are everything the new text may use and link. If the material needs something that lives only in a later or non-ancestor note, it belongs in a different note, needs that prerequisite stated here, or needs a dependency the DAG doesn't have yet (propose it to the user as knowledge-dag.md says: the edge and the reason); say so before writing, and if the user didn't name the place, pick the earliest note whose ancestors cover every prerequisite.
- **Read the note's preamble** (`paper.tex`) for its environments, macros, `\DeclareMathOperator`s, and `\externaldocument[prefix-]{…}` lines (notation.md §10, items 12–13).
- **Calibrate to the user's level** in this subject (the "What I know" table in `~/dotfiles/claude/ME.md`): notes for subjects he's relearning at level 3 are dense and rigorous; don't pad them with basics.
- **Check for uncommitted changes** in the files you'll touch (`git -C ~/mbahng-com status --short <file>`). If there are any, tell the user before writing, since the edits would mix.

## 2. Link instead of redefining

- **Find each definition's home before writing it,** by [knowledge-dag.md](~/.claude/skills/_shared/knowledge-dag.md) §"Placing a new box". If that's this note, write it here. If it's an ancestor that already has it, cite it. If it's an ancestor that lacks it, propose adding it there instead of writing it here, and wait for the user. A special form useful here (ε-δ continuity on ℝ) becomes a theorem linked to the general definition, never a second definition. The same goes for results: prove each at the generality its hypotheses need, in the note where those hypotheses first make sense.
- **Search all notes before defining anything,** with the recipe in [notes.md](~/.claude/skills/_shared/notes.md) §"Finding a box".
- **Link only backward, per the DAG.** If the match is earlier in this note or in an ancestor note (§1), link it (notation.md §10, items 4, 13–14). If it's only in a later or non-ancestor note, linking it would be a forward reference, which the user strongly dislikes: state what you need here instead, or link it only in text that explicitly previews it ("we'll see in … that …"), and say which in the report. When the same result is in several citable notes, link the most general one, in the earliest note.
- **If a prerequisite isn't in any note,** either state it briefly as a definition or result here (when it belongs in this note), or leave plain words and list it in the report as a missing definition.

## 3. Write

- **Shape:** motivating prose (never open with a bare box) → named, labeled box → "Note that…" remark → examples/counterexamples → next box. End on an example or a forward pointer, not a summary. Each box gets a name (style.md §3–4) and a label (§10 items 1–3).
- **Proofs:** justified as in style.md §4. Never write "Trivial.", "it can be shown", or an empty proof. Check every step yourself before writing it down.
- **Counterexamples** for hypotheses that aren't obviously needed, verified to satisfy the other hypotheses.
- **Scale:** for a single box, proof, or example, just write it. For a whole subsection or more, first show the outline (the list of boxes with their titles and one line each) and wait for the user's go-ahead.

## 4. Verify

1. **Check the proofs with `proof-checker`.** For every new proof, and every derivation or counterexample of more than a few steps, spawn the `proof-checker` agent with the file, the box's label or line range, and the claim it establishes, and nothing about why it holds: you wrote it, so your own check is anchored on your reasoning, and its independence is the point. Several boxes in one section can go in one call as a line range. Verify each defect it reports yourself, fix the confirmed ones, rerun it if a fix was substantial, and list what it found and what you changed in the report.
2. **Lint:** `python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/clean_notes.py check <file>`; its `forward-link` findings are links against the DAG. Fix any finding in the text you added (a forward link you added is a bug unless it's an explicit preview); leave findings in the user's existing text alone (mention them, or suggest `/clean-notes`).
3. **Build**, last, after all edits. Build per `~/mbahng-com/CLAUDE.md` §Builds: `python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/build_notes.py NOTE…` (runs from any directory). If it prints `skipped … another latexmk is running there`, the user's `-pvc` build owns that note: wait for its `paper.log` to update and read that instead of building. Then search the log for undefined references and `multiply defined` (log lines wrap; join them before searching).
4. **Diff:** `git -C ~/mbahng-com diff <file>` should show only additions (plus any preamble lines you added on purpose).

## 5. Report

Briefly: where the material went (file and section), the labels you created, prerequisites you linked (especially cross-note ones, each from an ancestor note), any explicit previews of later notes, proposed dependencies with their reasons, missing definitions you couldn't link, and any step you're unsure of. Mention build artifacts that changed (e.g. `paper.pdf`). Don't commit unless asked.

## Gotchas

- **The user may be editing the same file.** Re-read the lines around the insertion point right before writing.
- **Don't fix the user's existing text** while you're there, beyond what the new material strictly needs (e.g. a forward link). Report problems instead; `clean-notes` handles cleanup.
- **Never copy wording or notation from textbooks** being transcribed in exercise sections; write in the user's voice and symbols.
- **Never write a long proof as a dense paragraph.** When it makes several points, use an enumerate with italic short-named items (`\item \textit{Integral over Subsets}.`). A short proof broken up by `equation`/`align` displays stays as prose; aim for a healthy balance of inline math and displays (style.md §4).
- **In a "Listed." proof of a theorem with several independent facts, the items are only those facts.** Helper facts become their own lemmas before the theorem (style.md §4). Only a big multi-step proof gets free-form step items.
- **A claim made by a definition is proved right there, in a `proof` directly under the box, never in a separate lemma or proposition** (unlike most textbooks; style.md §3). A standalone "extends the integral for simple functions" lemma was deleted and its proof moved under the definition.
- **Keep definition boxes to the definition itself; put every justification in the proof under it.** Why the object exists or is well-defined, why a representation is available, why a σ-algebra inclusion holds: all of that goes in the proof. A box that defined the simple-function integral over $E \in \Sigma$ also argued $\Sigma_E \subset \Sigma$ and derived a representation of $\phi|_E$, which the user rejected as far too verbose. The fix was the whole-space definition plus one sentence ("$\int_E \phi \,d\mu$ is the integral of the restriction $\phi|_E$ with the trace $\sigma$-algebra $\Sigma_E$"), with the justification moved to the end of the proof.
- **When generalizing or merging a result the user already proved, adapt his proof minimally instead of rewriting it.** Swap in the new objects and keep his structure and length. A rigorous four-item rewrite of DCT (with an a.e.-reduction step) was rejected as "too verbose for a simple idea"; he wanted his old Fatou proof with $g$ replaced by $g_n$.
