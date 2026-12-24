#!/usr/bin/env python3
"""Run with: python3 test_clean_notes.py"""
import sys
sys.dont_write_bytecode = True
import clean_notes as c

PREAMBLE = '\\documentclass{article}\n\\DeclareMathOperator{\\Var}{Var}\n%s\\begin{document}\n%s\\end{document}\n'


def fix(body, preamble='', others=None):
  texts = {'A/paper.tex': PREAMBLE % (preamble, body), **(others or {})}
  repo = c.Repo('.', texts)
  new, _, _ = c.plan(repo, {'A/paper.tex': {'A/paper.tex'}}, {})
  assert c.verify(repo, c.Repo('.', new)) == [], c.verify(repo, c.Repo('.', new))
  again = c.Repo('.', new)
  assert c.plan(again, {'A/paper.tex': {'A/paper.tex'}}, {})[0] == new, 'not idempotent'
  return new['A/paper.tex'].split('\\begin{document}\n')[1].split('\\end{document}')[0], new


def same(body):
  assert fix(body)[0] == body, fix(body)[0]


def becomes(body, want):
  got = fix(body)[0]
  assert got == want, f'\nwant {want!r}\ngot  {got!r}'


# quotes
becomes('the "middle" of ("x"), "$f$"\n', "the ``middle'' of (``x''), ``$f$''\n")
becomes('half ``ice" and ``steam."\n', "half ``ice'' and ``steam.''\n")
same('a 5" pipe\n')  # unpaired
same('\\begin{tikzcd} A \\arrow[r, "f"] & B \\end{tikzcd}\n')
same('\\begin{equation}\\begin{tikzcd} A \\arrow[r, "f"\'] & B \\end{tikzcd}\\end{equation}\n')
same('\\begin{lstlisting}\nprint("hi")\n\\end{lstlisting}\n')
same('\\texttt{print("hi")} and G\\"odel\n')

# arrows
becomes('\\begin{proof}\n  $(\\rightarrow)$ a ($\\impliedby$) b (i) $\\rightarrow$ (ii)\n\\end{proof}\n', '\\begin{proof}\n  $(\\Rightarrow)$ a $(\\Leftarrow)$ b (i) $\\Rightarrow$ (ii)\n\\end{proof}\n')
becomes('\\item $(\\leftarrow)$. x\n', '\\item $(\\Leftarrow)$. x\n')
same('\\begin{proof}\n  $f: X \\rightarrow Y$\n\\end{proof}\n')

# operators
becomes('$\\mathrm{Var}X + \\operatorname{Var}(X) + \\text{Var}[X] + c_\\mathrm{Var}$\n', '$\\Var X + \\Var(X) + \\Var[X] + c_{\\Var}$\n')
same('\\text{Var} $\\mathrm{Cov}(X)$\n')  # outside math; macro not defined
becomes('$\\mathbf{E}[X] + \\mathbf{E}_{X \\sim p}[X] + \\mathbf{E} \\cdot n$\n', '$\\mathbb{E}[X] + \\mathbb{E}_{X \\sim p}[X] + \\mathbf{E} \\cdot n$\n')

# several fixes in one file must not disturb each other's offsets
becomes('"a" \\begin{proof}\n  $(\\rightarrow)$ "b" $\\mathrm{Var}(X)$\n\\end{proof}\n', "``a'' \\begin{proof}\n  $(\\Rightarrow)$ ``b'' $\\Var(X)$\n\\end{proof}\n")

# labels, references, indentation
becomes('  \\begin{lemma}[Markov\'s Bound]\n    x\n  \\end{lemma}\n', '  \\begin{lemma}[Markov\'s Bound]\n    \\label{thm:markovs-bound}\n    x\n  \\end{lemma}\n')
becomes('\\begin{theorem}[A]\n  \\label{lem:A_b}\n\\end{theorem}\n\\hyperref[lem:A_b]{x} % \\ref{lem:A_b}\n', '\\begin{theorem}[A]\n  \\label{thm:a-b}\n\\end{theorem}\n\\hyperref[thm:a-b]{x} % \\ref{thm:a-b}\n')
becomes('\\begin{exercise}[Royden 4.9][ex:royden4.9]\n\\end{exercise}\n', '\\begin{exercise}[Royden 4.9][ex:royden-4-9]\n\\end{exercise}\n')
becomes('  a\n\t\tb\n', '  a\n    b\n')
same('\ta\n\t\tb\n')
other = {'B/paper.tex': PREAMBLE % ('\\externaldocument[a-]{../A/paper}\n', '\\hyperref[a-def:x_y]{x}\n')}
assert 'hyperref[a-def:x-y]' in fix('\\begin{definition}[X]\n  \\label{def:x_y}\n\\end{definition}\n', others=other)[1]['B/paper.tex']

# monotone words
assert [bool(c.MONOTONE.search(s)) for s in ('nondecreasing', 'Non-increasing', 'weakly increasing', 'increasing', 'strictly decreasing')] == [True, True, True, False, False]

# the safety check
repo = c.Repo('.', {'A/paper.tex': PREAMBLE % ('', '$a \\leq b$ $(\\Rightarrow)$\n')})
for a, b in (('leq', 'geq'), ('Rightarrow', 'Leftarrow')):
  assert c.verify(repo, c.Repo('.', {'A/paper.tex': repo.files['A/paper.tex'].text.replace(a, b)}))
print('all tests pass')
