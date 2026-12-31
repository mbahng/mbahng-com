# mbahng-com: Claude Code skills

Project skills for working on these notes. A **skill** is a procedure that triggers on my intent and runs in the main session, where it sees the conversation and can stop to ask me. An **agent** runs in a fresh context and reports back once, justified by independence, isolation, or restriction. The global skills and agents, and the shared references they read, are documented in `~/dotfiles/claude/README.md`.

In the diagrams, blue boxes run in the main session, orange are subagents, green is another skill, purple a script, yellow a decision left to me; solid arrows route or spawn, dashed arrows read, dotted arrows hand off to me. Diagrams are drawn by `~/dotfiles/claude/diagrams/make_diagrams.py` (`uv run … write-notes audit-notes clean-notes fresh-build` writes them here).

## Skills

These load only in sessions started inside `~/mbahng-com`. It has no project agents; its skills use the global `proof-checker`.

### `write-notes`

1. *Procedure.* Drafts new material into a note: finds the source (often an earlier `explain` file) and the target section, places it in the knowledge DAG, links to existing boxes instead of redefining them, writes motivation and labeled boxes with justified proofs, then sends every new proof to `proof-checker`, lints, and builds.
2. *Repository details.* New text may cite only the target note's ancestors in `knowledge-dag.md` and earlier boxes in the same note; a missing definition that belongs in an ancestor is proposed there, not written here. A whole subsection gets an outline first. Linting and building go through `clean-notes/scripts/clean_notes.py` and `build_notes.py`, and a note I'm compiling with `-pvc` is never built.
3. *Why a skill.* Writing needs the prerequisite boxes' content and the conversation in context, and it hits decisions that are mine: editing an ancestor note, approving an outline, uncommitted changes in the target file.
4. *Why not an agent.* An agent can't stop to ask about those decisions, and implementing is the main session's job. Independence matters only for checking, which is why the proofs (and only the proofs) go to the `proof-checker` agent: the session wrote them, so its own check is anchored on its reasoning.

<p align="center"><img src="diagrams/write-notes.png" width="546" alt="write-notes delegation diagram"></p>

### `audit-notes`

1. *Procedure.* Referees a note without editing or building it. A whole note gets a survey (inventory, maturity map of each section, misplaced or duplicated material, forward links) and then a math check; a named section, proof, or box gets the step-by-step math check only. Findings are classified by severity and reported with proposed fixes.
2. *Repository details.* Forward links are found with `clean_notes.py check --kind forward-link` against `knowledge-dag.md`. Older notes (Set_Theory, the ODE and DSA notes, …) are known to be rough and are judged by their own conventions, and transcribed textbook exercises keep the book's notation.
3. *Why a skill.* The survey needs the whole note in view, and the next steps it proposes are my decisions.
4. *Why not an agent.* An agent buys no independence here: I wrote the notes, not the session, so the main session is already an unanchored referee. Only a large scope's math check is split across `proof-checker` agents, for parallelism and to keep per-section detail out of the main context; their findings are verified before reporting.

<p align="center"><img src="diagrams/audit-notes.png" width="546" alt="audit-notes delegation diagram"></p>

### `clean-notes`

1. *Procedure.* Runs a lint script over a note, names unlabeled boxes and figures, applies the mechanical fixes after a dry run (labels, broken `\hyperref` targets, `\ref`/`\eqref`, quotes, proof arrows, operator macros, indentation), edits the rest by hand, and reports unfinished proofs and math mistakes it sees on the way. Also diagnoses links showing as ?? in a PDF.
2. *Repository details.* The standards are `notation.md` §10 and `knowledge-dag.md`: every repaired or relinked link must point backward, so a script relink into a later note is reverted and reported. The script refuses to write anything beyond labels, targets, whitespace and standard spellings; that refusal is a bug to fix, with a test in `test_clean_notes.py`, never something to bypass. My prose and math stay as they are.
3. *Why a skill.* It edits my files, and its judgment calls (whether a relink is the same concept, a missing definition, a forward link) are mine.
4. *Why not an agent.* An agent can neither ask me those questions nor be trusted to edit unsupervised, and the script already keeps its output compact, so there is no context to protect.

<p align="center"><img src="diagrams/clean-notes.png" width="546" alt="clean-notes delegation diagram"></p>

### `fresh-build`

1. *Procedure.* Diagnoses a corrupt build (errors pointing into `paper.out` or an `.aux`, or every reference undefined), stops my `latexmk -pvc` in that note's folder, deletes the build state, rebuilds with `build_notes.py`, verifies `paper.log` has no errors or undefined references, and tells me to restart `:VimtexCompile`.
2. *Repository details.* Only the latexmk whose working directory is this note is killed, matched with `lsof`. `latexmk -c` keeps the tracked `paper.pdf`, which the website serves; never `-C`, `-outdir`, or a copied PDF. Every rebuilt PDF, including linked notes, is reported for me to decide on.
3. *Why a skill.* It stops my running `latexmk` and deletes build state, which should happen where I can see it, and its two failure modes (a source error, or undefined references into a linked note for `clean-notes`) lead straight into the next task.
4. *Why not an agent.* There is no context to protect: `build_notes.py` captures latexmk's output and prints one line per note, and verification is `grep -c`. An agent would cost more context loading its brief than the build produces, and would act on my process out of sight.

<p align="center"><img src="diagrams/fresh-build.png" width="546" alt="fresh-build delegation diagram"></p>

## Agents

None yet.

## Docs

None yet. Detailed write-ups live in `docs/`; list each file here with a one-line summary.
