#!/usr/bin/env python3
"""Build notes in place so that the user's own continuous build (VimTeX, <space>s) has nothing left to do.

  build_notes.py NOTE [NOTE ...]   build these notes and every note they link to that is out of date
  build_notes.py --all             bring every note up to date; those already current take a moment each

Uses the same latexmk flags as VimTeX and repeats until latexmk finds nothing to run, because each note reads the .aux files of the notes it links to.
"""
import argparse, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

FLAGS = ['-verbose', '-file-line-error', '-synctex=1', '-interaction=nonstopmode', '-lualatex']
EXT = re.compile(r'^(?!\s*%).*?\\externaldocument(?:\[[^\]]*\])?\{([^}]+)\}', re.M)


def stale(note):
  """The test latexmkrc.common uses to decide whether to rebuild a linked note."""
  aux = note / 'paper.aux'
  return not aux.exists() or aux.stat().st_mtime < max(t.stat().st_mtime for t in note.rglob('*.tex'))


def links(note):
  found = ((note / t).parent.resolve() for t in EXT.findall((note / 'paper.tex').read_text(errors='replace')))
  return {d for d in found if (d / 'paper.tex').exists() and d != note}


def being_built():
  """Folders where a latexmk is already running, such as the user's editor."""
  out = set()
  for pid in subprocess.run(['pgrep', '-f', 'latexmk'], capture_output=True, text=True).stdout.split():
    r = subprocess.run(['lsof', '-a', '-p', pid, '-d', 'cwd', '-Fn'], capture_output=True, text=True).stdout
    out |= {Path(l[1:]) for l in r.splitlines() if l.startswith('n')}
  return out


def build(note, force=False):
  """Returns whether latexmk ran LaTeX, and its exit code."""
  r = subprocess.run(['latexmk', *FLAGS, *(['-g'] if force else []), 'paper.tex'], cwd=note, capture_output=True, text=True, errors='replace', env={**os.environ, 'LATEXMK_NO_DEPS': '1'})
  return "applying rule 'lualatex'" in r.stdout + r.stderr, r.returncode


def main():
  p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  p.add_argument('notes', nargs='*')
  p.add_argument('--all', action='store_true')
  p.add_argument('--jobs', type=int, default=5)
  a = p.parse_args()
  root = Path(subprocess.check_output(['git', 'rev-parse', '--show-toplevel'], text=True).strip())
  todo = {Path(n).resolve() for n in a.notes}
  for n in todo:
    if not (n / 'paper.tex').exists():
      sys.exit(f'{n} has no paper.tex')
  todo |= {d for n in todo for d in links(n) if stale(d)}
  if a.all:
    todo |= {t.parent for t in root.glob('*/*/paper.tex') if not t.parent.name.startswith('.')}
  busy = todo & being_built()
  todo = sorted(todo - busy)
  for n in sorted(busy):
    print(f'skipped {n.relative_to(root)}: another latexmk is running there')
  code = {}
  retried = set()
  for i in range(1, 9):
    # A note that read another note's half-written .aux fails, and latexmk won't rerun it by itself.
    failed = {n for n in todo if code.get(n) and n not in retried}
    retried |= failed
    with ThreadPoolExecutor(a.jobs) as pool:
      got = dict(zip(todo, pool.map(lambda n: build(n, n in failed or i > 1 and stale(n)), todo)))
    code.update({n: c for n, (_, c) in got.items()})
    ran = [n for n, (r, _) in got.items() if r]
    print(f'pass {i}: {len(ran)} of {len(todo)} notes ran LaTeX', flush=True)
    if not ran and not any(code[n] and n not in retried for n in todo):
      break
  else:
    print('did not settle: ' + ', '.join(str(n.relative_to(root)) for n in ran))
  for n in todo:
    log = (n / 'paper.log').read_text(errors='replace').replace('\n', '')
    undef = sorted(set(re.findall(r"(?:[Rr]eference|Citation) [`']([^']+)' on page \d+ undefined", log)))
    pages = re.search(r'\((\d+) pages', log)
    if code[n] or undef or n in {Path(x).resolve() for x in a.notes}:
      print(f"{n.relative_to(root)}: exit {code[n]}, {pages[1] if pages else '?'} pages" + (', undefined: ' + ', '.join(undef) if undef else ''))
  sys.exit(any(code.values()))


if __name__ == '__main__':
  main()
