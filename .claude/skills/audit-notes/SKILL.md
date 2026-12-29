---
name: audit-notes
description: >-
  Review the user's LaTeX notes at ~/mbahng-com: survey a whole note (how finished each section is, misplaced or duplicated material, results used before or without being stated) and rigorously check the math (every proof step, missing hypotheses, false statements, bad counterexamples, unfinished proofs). Reports findings with proposed fixes and what to do next; doesn't edit. Use when the user asks to go over, look through, review, assess, audit, check, verify, or proofread a note, section, proof, or theorem; asks what state a note is in, how his notes on a subject look, or what needs work or fixing; or says he's finished a pass on a section. Not for finding where a result is (use search-notes), explaining a concept or proof (use explain), fixing labels, links or formatting (use clean-notes), or writing new material (use write-notes).
---

# Audit notes

The notes are the user's permanent reference: he learns each subject at the highest rigor once and comes back to the notes to recall derivations. A wrong step or a missing hypothesis in them will be trusted later. This skill reads notes the way a careful referee would and reports what doesn't hold up and what to work on next. It never edits the notes.

## References

- **Notation:** [notation.md](~/.claude/skills/_shared/notation.md) §0–1 plus the topic's section, so proposed fixes use the user's symbols.
- **Style:** [style.md](~/.claude/skills/_shared/style.md) §3–5, for what a complete definition, result, and proof look like in these notes.
- **LaTeX in proposed fixes:** [notation.md §10](~/.claude/skills/_shared/notation.md) (links, delimiters, operator macros), so a pasted fix is already clean.
- **Finding and citing boxes:** [notes.md](~/.claude/skills/_shared/notes.md) (layout, grep recipe, citation format, reading traps), for every cited result you open.
- **Note dependencies:** [knowledge-dag.md](~/.claude/skills/_shared/knowledge-dag.md), read for every audit. The audited note's ancestors there are the only notes it may rely on; every cross-note link and every proposed fix is judged against them.

## 1. Scope and mode

Pick the mode from the request:

| Request | Mode |
|---|---|
| A whole note, or open-ended ("go over these notes", "how are my stochastic processes notes", "what needs work") | **Survey** (§2), then the math check (§3) on every section, at the depth §2.4 describes |
| A named section, proof, or box ("check this proof", "audit sec/martingales.tex") | **Audit**: the math check (§3) on that part only, every step |

- If nothing is named, use the note in the working directory, or the section the user just edited (a `sec/*.tex` with uncommitted changes in `git -C ~/mbahng-com status`). Ask only if neither works.
- Read the note's preamble and every earlier section the checked part depends on, so you know what's already defined and proved, and in which setting (spaces, σ-finiteness, completeness, dimension, field).
- For a large scope, the main session does the survey itself (§2 needs the whole note in view), and splits the step-by-step math check across `proof-checker` agents, one per section or group of long proofs, each given the file and line range and nothing else: the agent already reads this skill's §3 checklist and severity table, the setting, and every cited box. Verify their findings yourself before reporting. Small scopes: do everything directly; you didn't write the notes, so the main session is already an independent referee and the agent would only add overhead.

## 2. Survey (whole note)

### 2.1 Inventory

```bash
cd ~/mbahng-com/<Subject>/<Note>
grep -nE '\\(include|input|section|subsection)\{' paper.tex sec/*.tex   # order and outline
wc -l sec/*.tex                                                          # sizes; a 1-line file is a stub
sed -n '/\\include{/,$p' paper.tex | grep -v '\\include' | head          # content after the includes lands in the last section
git log --format='%h %ad %s' --date=short -- . | head -20                # which parts were reworked recently
grep -c 'undefined' paper.log                                            # the user's own build; never rebuild to check
python3 ~/mbahng-com/.claude/skills/clean-notes/scripts/clean_notes.py check . --kind forward-link --limit 0   # links against knowledge-dag.md
```

Look the note up in knowledge-dag.md and list its ancestors before reading further.

### 2.2 Maturity map

For each section (and each subsection where they differ), say which state it's in, with a one-line reason:
- **Polished:** stated precisely, proved fully, in the conventions of notation.md.
- **Statements only:** results listed with no or placeholder proofs.
- **Old class notes:** course-style material (often a textbook's notation, "it can be shown", examples without proofs) that hasn't been reworked.
- **Stub or empty:** a heading, or empty boxes.

Count empty proof environments and results stated with no proof per section; the counts go in the report.

### 2.3 Structure

These are in scope even though they aren't single-box math errors, because they decide whether the note works as a reference:
- **Misplaced material:** text after the `\include`s in `paper.tex`, a subsection that renders under the wrong section, a topic filed in a section about something else, or material that depends on notes outside this note's ancestors and so belongs in a later note per knowledge-dag.md.
- **Duplicates:** the same definition or theorem stated twice, or two treatments of one topic (often an old version and a rewrite). Say which version to keep and whether the two contradict each other. Across notes, apply the define-once rule in [knowledge-dag.md](~/.claude/skills/_shared/knowledge-dag.md): a definition or result restated here that an ancestor note already has, or that belongs at a more general structure in an ancestor, is a finding; propose citing the ancestor (stating the special form as a theorem if it's useful here), or moving it to its home note.
- **Forward references against the DAG:** every link into a note that isn't an ancestor in knowledge-dag.md (the `forward-link` list from §2.1), and every result, definition, or object used before it's introduced in this note, including a proof that cites a theorem from later in the note. A link that only previews a later result is fine; one a step depends on is a finding, with a fix: state the needed result here, move the material to a note whose ancestors cover it, move the prerequisite earlier, or, when the dependency is genuine, propose adding it to knowledge-dag.md with the reason (the user decides; never assume it).
- **Missing results:** theorems or objects the note relies on but never states. Before flagging, check its ancestor notes in knowledge-dag.md (via `search-notes` or grep); if the result is there, the fix is a `\hyperref`. If it's only in a later or non-ancestor note, it's missing for this note: propose stating it here or moving it to a common ancestor.
- **Notation drift inside the note:** the same object under two names, or one symbol for several objects. Report it in one line per clash; it confuses the math but it isn't a math error.

### 2.4 Depth of the math check

In a survey, check every short proof step by step. For long proofs (roughly more than a page) in polished sections, check them fully when the scope is small enough; otherwise read them for plausibility and list them as "read, not checked step by step" in the coverage list. Never report a long proof as sound unless you checked it.

## 3. Math check

For every definition:
- **Well-defined:** the object exists and doesn't depend on choices (representatives, bases, sequences) unless that's proved. A "definition" that hides a claim needs a proof.
- **Used consistently:** later text uses it as defined (not a stronger or weaker version).

For every result (theorem, lemma, corollary, proposition):
- **True as stated.** Look for a counterexample when anything feels off, especially at the edges: empty set, zero, infinite measure, non-σ-finite, non-separable, infinite-dimensional, non-commutative, p = ∞, n = 1, periodic chains, degenerate distributions.
- **Hypotheses:** every hypothesis the proof uses is stated; flag stated hypotheses that are never used (often a sign the statement or proof is off, or that a weaker hypothesis suffices; say which).
- **Name matches content:** the title claims what the statement says.

For every proof:
- **Every step follows.** Check each equality and inequality yourself. Watch for interchanged limits/sums/integrals without justification (name the theorem that would justify it: dominated or monotone convergence, Fubini/Tonelli, uniform convergence), division by something that could be zero, "WLOG" that loses generality, induction without a base case, ε-arguments with the quantifiers in the wrong order, formal manipulations valid only in finite dimensions (e.g. a matrix exponential applied to an unbounded operator), and "clearly" or "trivially" covering a real gap.
- **Cited results apply:** each `\hyperref`ed or named result's hypotheses actually hold at the point it's used, and it lives in an ancestor note or earlier in this note (knowledge-dag.md). Open the target to check. **This applies to results you cite in proposed fixes too.** A fix for Generalized Vitali (any $(X, \Sigma, \mu)$) used the $\delta$-piece decomposition lemma, which is proved only for Lebesgue measure on $\mathbb{R}$, and had to be withdrawn.
- **Circularity:** the proof doesn't use the result itself or something proved later from it. **Exception: alternative proofs.** When a result has several proofs and the first one is self-contained, the extra proofs only show other arguments. Don't report circularity or forward references in them as findings; at most mention them in one line. Example: the second MCT proof cites Fatou, whose first proof uses MCT. The user said he doesn't care, since MCT is already proved without that dependency.
- **Completeness:** every case and direction is covered (both ⇒ and ⇐, all parts of a "Listed." statement, every item of a list of equivalent conditions).
- **Unfinished:** empty proofs, "Trivial." for non-trivial steps, TBD, proofs that stop early.

For examples and counterexamples:
- The example satisfies the hypotheses it's claimed to satisfy, the counterexample actually violates the conclusion, and any numbers in it are right (recompute matrix powers, probabilities, closed forms).

### Classify each finding

| Severity | Meaning |
|---|---|
| **Wrong** | A false statement, or a proof step that doesn't hold and can't be repaired locally. |
| **Gap** | The claim is true but the proof skips a non-trivial step, or omits a needed hypothesis that is true in context. |
| **Imprecise** | Correct in spirit but stated loosely enough to mislead (quantifier order, an unstated convention, a hypothesis stronger than needed). |
| **Typo** | A trivial slip with an obvious fix (as defined in clean-notes' "Math mistakes"). |
| **Unfinished** | Empty or placeholder proofs and examples. |

Only report what you verified. If you suspect a problem but can't confirm it, list it under **Unsure** with what you'd need to check. Never mix unverified suspicions into the severity lists.

## 4. Report

Write the report to `audit-<note>[-<section>].explanation.md` in the session's primary working directory (the directory Claude Code was started in; the suffix is globally gitignored, so it can't be committed to this public repo) when it's longer than a screen. In the terminal, give the path, the counts by severity, the maturity map in a few lines (survey mode), and the most serious finding in one sentence.

Survey reports, in this order:
1. **Overall:** size, build state, and the maturity map.
2. **Structure:** the §2.3 findings, forward references against the DAG first, each with `file:line` and a proposed fix (move, merge, delete, reorder, link to an ancestor).
3. **Math findings:** by severity, as below, then Unsure.
4. **Unfinished:** one summary line per section (counts and where), not one finding per empty proof.
5. **Conventions:** at most a few lines (tabs, `\ref` instead of `\hyperref`, mismatched labels), routed to `clean-notes`.
6. **Next steps:** an ordered list naming the skill for each item: `clean-notes` for conventions, `write-notes` for missing proofs, sections and results, a focused audit (§1, Audit mode) for sections whose long proofs weren't checked step by step, and decisions only the user can make (which duplicate to keep, whether to delete an old section).
7. **Coverage:** boxes checked and sound, long proofs read but not checked step by step, parts not read.

Audit reports are items 3, 4, and 7 only.

For each math finding:
- `file:line` and the box's name and label;
- the severity;
- what's wrong, in one or two sentences, with the specific step;
- for Wrong and Gap: a counterexample or the missing argument, and a proposed fix in the user's notation (the corrected statement, the added hypothesis, or the missing step as LaTeX he could paste in).

Order findings by severity, then by position in the file.

## Gotchas

- **Never edit the notes.** Not even typos: report them, and point to `clean-notes` (which fixes trivial typos) or let the user fix them.
- **Never build a note to check it.** The user compiles continuously; read `paper.log` for undefined references and errors. A rebuild during his `latexmk -pvc` corrupts the `.aux` files (see `~/mbahng-com/CLAUDE.md`).
- **Say how deeply each part was checked.** A one-pass read that catches the obvious errors is not an audit; the coverage list must separate "checked step by step" from "read". The user decides from it which sections to audit next.
- **Structure isn't style.** Misplaced, duplicated, or out-of-order material and unstated prerequisites are findings (§2.3). Voice, wording, and notation preferences are not; at most one line at the end.
- **Exercise sections transcribed from textbooks** use the book's notation and numbering; audit the math, not the notation.
- **Match the note's setting.** A result that's false in general may be correct under a standing assumption stated earlier in the note; check for one before flagging.
- **Older notes are rough** (Set_Theory, Number_Theory, Differential_Geometry, the ODE and DSA notes, older ML notes; see `~/mbahng-com/CLAUDE.md`), and so are old class-note sections inside newer notes. Report their empty or placeholder proofs as one summary line per section, not one finding each.
