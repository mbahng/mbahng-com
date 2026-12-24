---
name: audit-notes
description: >-
  Rigorously check the math in a section of the user's LaTeX notes: verify every step of every proof, find hypotheses that are used but not stated, definitions used before they're introduced, results that don't follow, wrong or missing counterexamples, and unfinished proofs. Reports findings with proposed fixes; doesn't edit. Use when the user asks to audit, check, verify, proofread the math of, or review the rigor of a note, section, proof, or theorem, or says he's finished a pass on a section. Not for formatting, labels or links (use clean-notes) or for writing new material (use write-notes).
---

# Audit notes

The notes are the user's permanent reference: he learns each subject at the highest rigor once and comes back to the notes to recall derivations. A wrong step or a missing hypothesis in them will be trusted later. This skill reads a section as a careful referee would and reports what doesn't hold up. It never edits the notes.

## References

- **Notation:** [notation.md](~/.claude/skills/_shared/notes-style/notation.md) §0–1 plus the topic's section, so proposed fixes use the user's symbols.
- **Style:** [style-guide.md](~/.claude/skills/_shared/notes-style/style-guide.md) §3–5, for what a complete definition, result, and proof look like in these notes.
- **LaTeX in proposed fixes:** [notation.md §10](~/.claude/skills/_shared/notes-style/notation.md) (links, delimiters, operator macros), so a pasted fix is already clean.

## 1. Scope

- Audit what the user names: a box, a proof, a section file, or a whole note. If unspecified, use the section the user is in or just edited (a `sec/*.tex` with uncommitted changes in `git -C ~/mbahng-com status`), or ask. For a whole note, go section by section and report per section.
- Read the note's preamble and every earlier section that the audited part depends on, so you know what's already been defined and proved, and in which setting (spaces, σ-finiteness, completeness, dimension, field).
- For a large scope (a whole note, or a section with many long proofs), split the checking across subagents, one per section or group of proofs, each given the relevant definitions and the checklist below, and verify their findings yourself before reporting. Small scopes: do it directly.

## 2. What to check

For every definition:
- **Well-defined:** the object exists and doesn't depend on choices (representatives, bases, sequences) unless that's proved. A "definition" that hides a claim needs a proof.
- **Used consistently:** later text uses it as defined (not a stronger or weaker version).

For every result (theorem, lemma, corollary, proposition):
- **True as stated.** Look for a counterexample when anything feels off, especially at the edges: empty set, zero, infinite measure, non-σ-finite, non-separable, infinite-dimensional, non-commutative, p = ∞, n = 1.
- **Hypotheses:** every hypothesis the proof uses is stated; flag stated hypotheses that are never used (often a sign the statement or proof is off, or that a weaker hypothesis suffices; say which).
- **Name matches content:** the title claims what the statement says.

For every proof:
- **Every step follows.** Check each equality and inequality yourself. Watch for interchanged limits/sums/integrals without justification (name the theorem that would justify it: dominated or monotone convergence, Fubini/Tonelli, uniform convergence), division by something that could be zero, "WLOG" that loses generality, induction without a base case, ε-arguments with the quantifiers in the wrong order, and "clearly" or "trivially" covering a real gap.
- **Cited results apply:** each `\hyperref`ed or named result's hypotheses actually hold at the point it's used. Open the target to check.
- **Circularity:** the proof doesn't use the result itself or something proved later from it.
- **Completeness:** every case and direction is covered (both ⇒ and ⇐, all parts of a "Listed." statement).
- **Unfinished:** empty proofs, "Trivial." for non-trivial steps, TBD, proofs that stop early.

For examples and counterexamples:
- The example satisfies the hypotheses it's claimed to satisfy, and the counterexample actually violates the conclusion.

## 3. Classify each finding

| Severity | Meaning |
|---|---|
| **Wrong** | A false statement, or a proof step that doesn't hold and can't be repaired locally. |
| **Gap** | The claim is true but the proof skips a non-trivial step, or omits a needed hypothesis that is true in context. |
| **Imprecise** | Correct in spirit but stated loosely enough to mislead (quantifier order, an unstated convention, a hypothesis stronger than needed). |
| **Typo** | A trivial slip with an obvious fix (as defined in clean-notes' "Math mistakes"). |
| **Unfinished** | Empty or placeholder proofs and examples. |

Only report what you verified. If you suspect a problem but can't confirm it, list it under "Unsure" with what you'd need to check.

## 4. Report

Write the report to `~/explanations/audit-<note>-<section>.md` (create the directory if needed) when it's longer than a screen, and reply in the terminal with the path, the counts by severity, and the most serious finding in one sentence.

For each finding:
- `file:line` and the box's name and label;
- the severity;
- what's wrong, in one or two sentences, with the specific step;
- for Wrong and Gap: a counterexample or the missing argument, and a proposed fix in the user's notation (the corrected statement, the added hypothesis, or the missing step as LaTeX he could paste in).

Order findings by severity, then by position in the file. End with the list of boxes you checked and found sound, so the user knows what was covered.

## Gotchas

- **Never edit the notes.** Not even typos: report them, and point to `clean-notes` (which fixes trivial typos) or let the user fix them.
- **Exercise sections transcribed from textbooks** use the book's notation and numbering; audit the math, not the notation.
- **Don't flag style** (voice, structure, notation choices) as math findings. At most, one line at the end.
- **Match the note's setting.** A result that's false in general may be correct under a standing assumption stated earlier in the note; check for one before flagging.
- **Older notes are rough** (Set_Theory, Number_Theory, Differential_Geometry, the ODE and DSA notes; see `~/mbahng-com/CLAUDE.md`). Report their empty or placeholder proofs as one summary line per section, not one finding each.
