#!/usr/bin/env python3
# /// script
# requires-python = ">=3.9"
# dependencies = []
# ///
"""Lint and fix labels, references, quotes, proof arrows, operator macros and indentation in the LaTeX notes.

  clean_notes.py check PATH [--kind KIND] [--limit N] [--json]
  clean_notes.py names PATH --out FILE       propose labels for boxes that have no usable title
  clean_notes.py fix PATH [--names FILE] [--apply]     dry run unless --apply

PATH is a note directory, a subject directory, a single .tex file, or the repo root.
Labels are renamed only in the notes under PATH, but references to them are updated in every note of the repo.
"""
import argparse, bisect, collections, difflib, json, os, re, subprocess, sys, unicodedata

# environment -> label prefix. Lemmas, corollaries etc. share `thm`, as the notes already do.
PREFIX = {
  'definition': 'def', 'theorem': 'thm', 'lemma': 'thm', 'corollary': 'thm', 'proposition': 'thm', 'axiom': 'thm',
  'example': 'ex', 'exercise': 'ex', 'question': 'qst', 'code': 'code', 'algo': 'alg', 'algorithm': 'alg',
  'heuristic': 'heur', 'figure': 'fig', 'table': 'tab',
}
CANON = {'table': 'tab', 'algo': 'alg', 'lem': 'thm', 'cor': 'thm', 'prop': 'thm', 'lemma': 'thm', 'theorem': 'thm', 'definition': 'def', 'example': 'ex', 'figure': 'fig', 'section': 'sec', 'equation': 'eq'}
UNLABELED = {'proof', 'solution'}  # they belong to the box above them, which carries the label
FLOATS = {'figure', 'table', 'algorithm'}
MATH = {'equation', 'equation*', 'align', 'align*', 'gather', 'gather*', 'multline', 'multline*', 'eqnarray'}
VERBATIM = r'lstlisting|verbatim\*?|Verbatim|cverbatim|minted'
REF = re.compile(r'\\(hyperref\[|(?:ref|eqref|autoref|nameref|pageref|cref|Cref)\*?\{)([^\]\}]*)([\]\}])')
KEBAB = re.compile(r'[a-z]+:[a-z0-9]+(?:-[a-z0-9]+)*')
KINDS = r'(?:[Tt]heorem|[Tt]hm\.?|[Ll]emma|[Cc]orollary|[Pp]roposition|[Dd]efinition|[Dd]ef\.?|[Ee]xample|[Ee]xercise|[Ee]quation|[Ee]q\.?|[Ff]igure|[Ff]ig\.?|[Tt]able|[Aa]lgorithm|[Ss]ection|[Pp]roperty|[Cc]ondition|[Ii]tem)'
NOUN = r'(?:result|theorem|lemma|corollary|proposition|definition|equation|formula|inequality|identity|fact|statement|property|example|figure|exercise|bound|expression)'
POS = r'(?:previous|preceding|above|last|earlier|aforementioned)'
HARDCODED = [
  re.compile(r'(?<![A-Za-z\\])' + KINDS + r's?[~\s]*\(?\d+(?:\.\d+)*\)?(?![\w$^])'),
  re.compile(r'\b(?:by|from|in|using|with|see|combin\w+|apply\w*|recall|since|because of|implies)\s+\$?\(\d+(?:\.\d+)*\)'),
  re.compile(r'\\tag\*?\{\s*\(?\d+(?:\.\d+)*\)?\s*\}'),
]
VAGUE_LINK = re.compile(r'\s*(?:(?:this|that|the|our|these)\s+)?(?:(?:' + POS + r'|following)\s+)?(?:' + NOUN + r's?|here|this|that|it|above|below|link)(?:\s+(?:above|below))?\s*|[\s(]*\d[\d.]*[\s)]*', re.I)
VAGUE_PROSE = re.compile(r'\b(?:the|this|our)\s+' + POS + r'\s+' + NOUN + r's?\b|\b(?:the|this)\s+' + NOUN + r'\s+(?:above|below)\b|\b(?:this|these)\s+(?:result|theorem|lemma|corollary|proposition|equation|formula|inequality|identity|fact|bound)s?\b', re.I)
MONOTONE = re.compile(r'\b(?:non[-\s]?|weakly\s+)(?:in|de)creasing\b', re.I)

# Operators whose ad hoc spellings become the macro, if the note defines the macro and it prints the same name.
OPERATORS = {'Var': 'Var', 'Cov': 'Cov', 'Corr': 'Corr', 'Tr': 'Tr', 'tr': 'Tr', 'argmin': 'argmin', 'argmax': 'argmax', 'rank': 'rank', 'span': 'Span', 'Span': 'Span', 'Im': 'im'}
BUILTIN = {'ker': 'ker', 'det': 'det', 'dim': 'dim'}
ADHOC = re.compile(r'\\(mathrm|operatorname|text)\{(%s)\}' % '|'.join([*OPERATORS, *BUILTIN]))
BOLD_E = re.compile(r'\\mathbf\{E\}(?=\s*(?:_(?:\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}|\w)\s*)?(?:\\[bB]igg?l?\s*)?\[)')
RIGHT = r'\\(?:[Rr]ightarrow|[Ll]ongrightarrow|implies|to)'
LEFT = r'\\(?:[Ll]eftarrow|[Ll]ongleftarrow|impliedby|gets)'
DIRECTION = re.compile(r'\$\(\s*(?:(%s)|(%s))\s*\)\$|\(\s*\$\s*(?:(%s)|(%s))\s*\$\s*\)' % (RIGHT, LEFT, RIGHT, LEFT))
ITEM = r'\((?:[ivx]+|[a-z]|\d+)\)'
ITEM_ARROW = re.compile(r'(%s\s*\$\s*)\\(right|left)arrow(\s*\$\s*%s)' % (ITEM, ITEM))
MATH_SPAN = re.compile(r'(?<!\\)\$(?:\\.|[^$\\])+\$|\\\[.*?\\\]|\\\(.*?\\\)|\\begin\{((?:equation|align|gather|multline)\*?|eqnarray)\}.*?\\end\{\1\}', re.S)
# straight quotes are syntax or literal code here
QUOTE_SKIP = re.compile(r'\\begin\{(tikzpicture|tikzcd|circuitikz|forest)\}.*?\\end\{\1\}|\\(?:texttt|url|href|includegraphics|input|include|path)\*?(?:\[[^\]]*\])?\{(?:[^{}]|\{[^{}]*\})*\}|\\begin\{lstlisting\}\[[^\]]*\]', re.S)
UNFINISHED = [
  (re.compile(r'\\begin\{proof\}\s*\\end\{proof\}'), 'empty proof'),
  (re.compile(r'\\begin\{proof\}\s*(?:TBD|TODO|[Tt]rivial|[Oo]bvious|[Cc]lear)\.?\s*\\end\{proof\}'), 'proof without an argument'),
  (re.compile(r'\\caption\{\s*\}'), 'empty caption'),
  (re.compile(r'\b(?:TBD|TODO)\b|\[REF\]|[Nn]eed to verify'), 'unfinished note'),
]


def blank(s):
  return re.sub(r'[^\n]', ' ', s)


def mask_verbatim(t):
  t = re.sub(r'(\\begin\{(%s)\})(.*?)(\\end\{\2\})' % VERBATIM, lambda m: m[1] + blank(m[3]) + m[4], t, flags=re.S)
  return re.sub(r'\\(?:verb|lstinline)(?:\[[^\]]*\])?([^\w\s{*\[])(.*?)\1', lambda m: blank(m[0]), t)


def mask_comments(t):
  return re.sub(r'(?<!\\)((?:\\\\)*)(%.*)', lambda m: m[1] + ' ' * len(m[2]), t)


def group(t, i, close):
  """End index (exclusive) of the balanced group opening at t[i], or None."""
  depth, brace, op = 0, 0, t[i]
  j = i
  while j < len(t):
    c = t[j]
    if c == '\\':
      j += 2
      continue
    if op != '{' and c == '{':
      brace += 1
    elif op != '{' and c == '}':
      brace -= 1
    elif brace == 0 and c == op:
      depth += 1
    elif brace == 0 and c == close:
      depth -= 1
      if depth == 0:
        return j + 1
    if t.startswith('\n\n', j):
      return None
    j += 1
  return None


def kebab(s):
  s = re.sub(r'\\(?:mathbb|mathbf|mathcal|mathscr|mathrm|mathbbm|text\w*|emph|operatorname|bm|left|right|big+|Big+|quad|ensuremath)\b\*?', ' ', s)
  s = re.sub(r'\\hyperref\[[^\]]*\]|\\(?:footnote|cite\w*|label)\{[^}]*\}', ' ', s)
  s = s.replace('\\&', ' and ').replace('\\', ' ')
  s = unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode()
  s = re.sub(r"['`\"]", '', s)
  s = re.sub(r'([a-z])([A-Z])', r'\1-\2', s)
  s = re.sub(r'([a-z])(\d+\.\d)', r'\1-\2', s)  # royden4.9 -> royden-4-9, like the title "Royden 4.9"
  return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


class File:
  def __init__(self, path, text):
    self.path, self.text = path, text
    self.code = mask_verbatim(text)
    self.body = mask_comments(self.code)
    self.starts = [0] + [m.end() for m in re.finditer('\n', text)]
    begin = self.body.find('\\begin{document}')
    self.is_main = bool(re.search(r'^\s*\\documentclass', self.body, re.M))
    self.begin = begin if self.is_main and begin >= 0 else 0
    self.envs, self.labels = [], []
    self.parse()

  def line(self, pos):
    return bisect.bisect_right(self.starts, pos)

  def parse(self):
    b, stack = self.body, []
    tok = re.compile(r'\\(begin|end)\{([A-Za-z*]+)\}|\\label\{([^}]*)\}|\\caption\*?(?=[\[{])')
    pos = self.begin
    while m := tok.search(b, pos):
      pos = m.end()
      if m[1] == 'begin':
        e = dict(env=m[2], start=m.start(), head=m.end(), end=None, title='', label=None, caption=None, caption_end=None, parent=stack[-1] if stack else None)
        opts = []
        while pos < len(b) and b[pos] == '[' and len(opts) < 2 and (stop := group(b, pos, ']')):
          opts.append((pos + 1, stop - 1))
          pos = stop
        if opts and m[2] not in FLOATS:
          e['title'] = b[slice(*opts[0])].strip()
        if len(opts) == 2:  # \begin{exercise}[Title][ex:label]
          e['label'] = b[slice(*opts[1])]
          self.labels.append(dict(name=e['label'], span=opts[1], env=e, optional=True))
        e['head'] = pos
        stack.append(e)
        self.envs.append(e)
      elif m[1] == 'end':
        if any(e['env'] == m[2] for e in stack):
          while True:
            e = stack.pop()
            if e['env'] == m[2]:
              e['end'] = m.start()
              break
      elif m[3] is not None:
        self.labels.append(dict(name=m[3], span=(m.start(3), m.end(3)), env=stack[-1] if stack else None, optional=False))
      else:
        i = m.end()
        if b[i] == '[':
          i = group(b, i, ']') or i
        stop = group(b, i, '}') if b[i:i + 1] == '{' else None
        if stop and stack:
          e = stack[-1]
          while e and e['env'] not in FLOATS | {'subfigure'}:
            e = e['parent']
          if e:
            e['caption'], e['caption_end'] = b[i + 1:stop - 1].strip(), stop
        pos = m.end()


class Note:
  def __init__(self, main, files, prefix):
    self.main, self.files, self.prefix = main, files, prefix
    self.dir = os.path.dirname(main)
    self.included, self.missing_includes = {main}, []
    self.walk(main)
    self.ext, self.missing_ext = {}, []
    for f in files.values():
      if f.is_main:
        for p, target in re.findall(r'\\externaldocument(?:\[([^\]]*)\])?\{([^}]*)\}', f.body):
          self.ext[p] = os.path.normpath(os.path.join(self.dir, re.sub(r'\.(tex|aux)$', '', target) + '.tex'))
    # number each labelable environment, and attach every label to the innermost one containing it
    for f in files.values():
      for l in f.labels:
        e = l['env']
        while e and not self.kind(e['env']) and e['env'] != 'subfigure' and e['env'] not in MATH:
          e = e['parent']
        l['owner'] = e
        if e and e['label'] is None:
          e['label'] = l['name']

  def walk(self, path):
    for t in re.findall(r'\\(?:input|include|subfile)\{([^}]*)\}', self.files[path].body):
      q = os.path.normpath(os.path.join(self.dir, t if t.endswith('.tex') else t + '.tex'))
      if q in self.files:
        if q not in self.included:
          self.included.add(q)
          self.walk(q)
      else:
        self.missing_includes.append(t)

  def kind(self, env):
    return self.prefix.get(env)

  def required(self, f):
    for e in f.envs:
      if not self.kind(e['env']) or e['end'] is None:
        continue
      p = e['parent']
      if e['env'] == 'algorithm' and p and p['env'] == 'algo':
        continue  # the surrounding box carries the label
      yield e

  def label_names(self):
    return [l['name'] for p in self.included for l in self.files[p].labels]


class Repo:
  def __init__(self, root, texts=None):
    self.root = root
    if texts is None:
      names = subprocess.check_output(['git', '-C', root, 'ls-files', '-co', '--exclude-standard', '-z', '--', '*.tex'], text=True).split('\0')
      texts = {}
      for n in names:
        if n and os.path.isfile(os.path.join(root, n)):
          with open(os.path.join(root, n), encoding='utf-8', newline='') as h:
            texts[n] = h.read()
    self.files = {n: File(n, t) for n, t in texts.items()}
    mains = {os.path.dirname(n): n for n, f in self.files.items() if f.is_main}
    groups = collections.defaultdict(dict)
    self.homeless = []
    for n, f in self.files.items():
      d = os.path.dirname(n)
      while d and d not in mains:
        d = os.path.dirname(d)
      if d in mains:
        groups[mains[d]][n] = f
      else:
        self.homeless.append(n)
    self.notes = {}
    for main, files in groups.items():
      defined = set(re.findall(r'\\(?:NewDocumentEnvironment|newtcolorbox|newtheorem)(?:\[[^\]]*\])?\{(\w+)\}', self.files[main].body))
      prefix = dict(PREFIX, **{e: e for e in defined - set(PREFIX) - UNLABELED})
      self.notes[main] = Note(main, files, prefix)
    self.labels = {m: set(n.label_names()) for m, n in self.notes.items()}

  def resolve(self, note, ref):
    """(target main file, external prefix, label) or None."""
    if ref in self.labels[note.main]:
      return note.main, '', ref
    for p in sorted(note.ext, key=len, reverse=True):
      if ref.startswith(p) and ref[len(p):] in self.labels.get(note.ext[p], ()):
        return note.ext[p], p, ref[len(p):]
    return None

  def refs(self, note, masked=True):
    for n, f in note.files.items():
      for m in REF.finditer(f.body if masked else f.code, f.begin):
        if m[2] != 'LastPage' and '#' not in m[2]:
          yield n, f, m

  def broken(self, scope):
    return [(note, n, f, m) for note in scope for n, f, m in self.refs(note) if n in note.included and not self.resolve(note, m[2])]


def canonical(name):
  head, _, tail = name.rpartition(':')
  return CANON.get(head, head) + ':' + kebab(tail)


def new_name(note, l):
  """The name this label should have, before resolving collisions."""
  head, _, tail = l['name'].rpartition(':')
  e = l['owner']
  if e and e['env'] in MATH:
    head = 'eq'
  elif e and e['env'] == 'subfigure':
    head = 'fig'
  elif e:
    head = note.kind(e['env'])
  else:
    head = CANON.get(head, head) or 'sec'
  return head + ':' + (kebab(tail) or 'unnamed')


def unique(name, taken):
  if name not in taken:
    return name
  i = 2
  while f'{name}-{i}' in taken:
    i += 1
  return f'{name}-{i}'


def leading_kinds(f):
  """Whether unmasked lines are indented by tabs / by spaces. Verbatim bodies are left out."""
  verb = verbatim_lines(f)
  tabs = spaces = False
  for i, line in enumerate(f.text.split('\n')):
    ws = line[:len(line) - len(line.lstrip(' \t'))]
    if i in verb or not line.strip():
      continue
    tabs |= '\t' in ws
    spaces |= ' ' in ws
  return tabs, spaces


def verbatim_lines(f):
  out = set()
  for m in re.finditer(r'\\begin\{(%s)\}(.*?)\\end\{\1\}' % VERBATIM, f.text, re.S):
    a, b = f.text.count('\n', 0, m.start()), f.text.count('\n', 0, m.end())
    out.update(range(a + 1, b))
  return out


def in_scope(repo, path):
  path = os.path.relpath(os.path.realpath(path), os.path.realpath(repo.root))
  picked = {}
  for main, note in repo.notes.items():
    files = [n for n in note.files if path == '.' or n == path or n.startswith(path.rstrip('/') + '/')]
    if not files and (path + '/').startswith(note.dir + '/'):
      files = [n for n in note.files if n.startswith(path)]
    if files:
      picked[main] = set(files)
  if not picked:
    sys.exit(f'No notes found under {path}')
  return picked


def math_spans(body):
  return [m.span() for m in MATH_SPAN.finditer(body)]


def inside(spans, pos):
  i = bisect.bisect_right(spans, (pos, float('inf'))) - 1
  return i >= 0 and spans[i][0] <= pos < spans[i][1]


def quote_edits(f):
  """(edits, positions to review). A paragraph is converted only if every quote in it pairs up and faces the right way."""
  solid = lambda m: re.sub(r'[^\n]', 'x', m[0])  # keeps offsets, and counts as text next to a quote
  b = MATH_SPAN.sub(solid, QUOTE_SKIP.sub(solid, f.body))
  edits, review = [], []
  for para in re.finditer(r'(?:(?!\n[ \t]*\n).)+', b[f.begin:], re.S):
    base, s = f.begin + para.start(), para[0]
    if not re.search(r'(?<!\\)"', s):
      continue
    is_open, good, mine = False, True, []
    for m in re.finditer(r"``|''|(?<!\\)\"", s):
      before, after = s[m.start() - 1:m.start()] if m.start() else ' ', s[m.end():m.end() + 1] or ' '
      if m[0] == '"':
        opens = not is_open
        good &= bool(re.match(r'[\s(\[{~/>-]', before) and not after.isspace()) if opens else not before.isspace()
        mine.append((base + m.start(), base + m.end(), '``' if opens else "''"))
      else:
        opens = m[0] == '``'
        good &= opens != is_open
      is_open = opens
    if good and not is_open:
      edits += mine
    else:
      review += [a for a, _, _ in mine]
  # quotes inside math, e.g. \text{"heads"}
  skip = [m.span() for m in QUOTE_SKIP.finditer(f.body)]
  for a, z in math_spans(f.body):
    if a >= f.begin:
      review += [a + m.start() for m in re.finditer(r'(?<!\\)"', f.body[a:z]) if not inside(skip, a + m.start())]
  return edits, sorted(review)


def arrow_edits(f):
  proofs = [(e['start'], e['end']) for e in f.envs if e['env'] in UNLABELED and e['end']]
  edits, review = [], []
  for m in DIRECTION.finditer(f.body, f.begin):
    new = r'$(\Rightarrow)$' if m[1] or m[3] else r'$(\Leftarrow)$'
    if m[0] == new:
      continue
    if any(a <= m.start() < z for a, z in proofs) or f.body[:m.start()].rstrip().endswith('\\item'):
      edits.append((*m.span(), new))
    else:
      review.append(m.start())
  for m in ITEM_ARROW.finditer(f.body, f.begin):
    if any(a <= m.start() < z for a, z in proofs):
      edits.append((*m.span(), m[1] + '\\' + m[2].capitalize() + 'arrow' + m[3]))
  return edits, review


def macros(note):
  """Operator macros this note defines that print their own name."""
  out, b = set(), note.files[note.main].body
  for m in re.finditer(r'\\(?:DeclareMathOperator\*?|(?:re)?newcommand\*?)\s*\{?\\(\w+)\}?\s*(?=\{)', b):
    stop = group(b, m.end(), '}')
    if stop and re.sub(r'\\(?:mathrm|mathbf|text|operatorname|ensuremath)|[^A-Za-z]', '', b[m.end():stop]).lower() == m[1].lower():
      out.add(m[1])
  return out


def operator_edits(note, f):
  have, spans = macros(note), math_spans(f.body)
  edits, review = [], []
  for m in ADHOC.finditer(f.body, f.begin):
    if m[1] == 'text' and not inside(spans, m.start()):
      continue
    macro = BUILTIN.get(m[2]) or OPERATORS[m[2]]
    if m[2] not in BUILTIN and macro not in have:
      review.append((m.start(), f'{m[0]}: this note has no \\{macro}'))
      continue
    new = '\\' + macro
    if f.body[:m.start()].rstrip()[-1:] in ('_', '^'):
      new = '{' + new + '}'
    elif f.text[m.end():m.end() + 1].isalpha():
      new += ' '
    edits.append((*m.span(), new))
  edits += [(*m.span(), r'\mathbb{E}') for m in BOLD_E.finditer(f.body, f.begin)]
  return edits, review


def apply_edits(t, edits):
  for a, b, s in sorted(edits, key=lambda x: (x[0], x[1]), reverse=True):
    t = t[:a] + s + t[b:]
  return t


def needs_label(repo, picked):
  for main, files in picked.items():
    note = repo.notes[main]
    for n in sorted(files):
      f = note.files[n]
      for e in note.required(f):
        if e['label'] is None:
          yield note, n, f, e


def suggest_title(e):
  if e['title'] and kebab(e['title']):
    return kebab(e['title']), 'title'
  if e['caption'] and kebab(e['caption']):
    return '-'.join(kebab(re.split(r'[.:;] ', e['caption'])[0]).split('-')[:7]), 'caption'
  return '', 'none'


def excerpt(f, pos, width=150):
  a = f.starts[f.line(pos) - 1]
  z = f.text.find('\n', a)
  s = f.text[a:z if z >= 0 else None]
  k = max(0, pos - a - width // 2)
  return ('…' if k else '') + s[k:k + width].strip() + ('…' if k + width < len(s) else '')


def suggestions(repo, note, ref):
  """Candidate targets for a broken reference: (exact matches, near misses), as reference strings usable from `note`."""
  kind_slug = [canonical(ref)] + [canonical(ref[len(p):]) for p in note.ext if p and ref.startswith(p)]
  # an undeclared prefix such as `xx-def:foo`
  if (m := re.fullmatch(r'[a-z0-9]+-((?:%s):.*)' % '|'.join(set(PREFIX.values()) | set(CANON)), ref)):
    kind_slug.append(canonical(m[1]))
  by_target = {t: p for p, t in note.ext.items()}
  exact, near = [], []
  for main, labels in repo.labels.items():
    canon = {canonical(l): l for l in labels}
    p = '' if main == note.main else by_target.get(main)
    for ks in dict.fromkeys(kind_slug):
      if ks in canon:
        exact.append((main, p, canon[ks]))
      elif p is not None:
        near += [(difflib.SequenceMatcher(None, ks, c).ratio(), main, p, canon[c]) for c in difflib.get_close_matches(ks, canon, 2, 0.75)]
  return list(dict.fromkeys(exact)), [x[1:] for x in sorted(near, reverse=True)[:3]]


DAG_FILE = os.path.expanduser('~/.claude/skills/_shared/knowledge-dag.md')


def load_dag(path=DAG_FILE):
  """{'Subject/Note': set of ancestors} from the `- Subject/Note: parents` lines of knowledge-dag.md. A parent `*` means every note may be cited from it and may cite it; `Subject/*` means every listed note of that subject. {} if the file is missing."""
  try:
    text = open(path).read()
  except OSError:
    print(f'warning: {path} not found; skipping forward-link checks', file=sys.stderr)
    return {}
  block = text.split('<!-- dag:start -->')[-1].split('<!-- dag:end -->')[0]
  raw = {m[1]: [x.strip() for x in m[2].split(',') if x.strip()] for m in re.finditer(r'^- ([A-Za-z_]+/[A-Za-z_]+):(.*)$', block, re.M)}
  def expand(x):
    if x.endswith('/*'):
      return {n for n in raw if n.startswith(x[:-1])}
    return {x}
  parents = {n: set().union(*map(expand, ps)) if ps else set() for n, ps in raw.items()}
  anc = {}
  for n in parents:
    seen, todo = set(), [x for x in parents[n] if x != '*']
    while todo:
      x = todo.pop()
      if x not in seen and x in parents:
        seen.add(x)
        todo.extend(y for y in parents[x] if y != '*')
    anc[n] = seen | parents[n]
  return anc


def forward(dag, src, dst):
  """True if note `src` citing note `dst` goes against knowledge-dag.md. Notes the file doesn't list are unconstrained."""
  def name(main):
    parts = main.replace(os.sep, '/').split('/')
    return '/'.join(parts[:2]) if len(parts) > 2 else None
  a, b = name(src), name(dst)
  if a is None or b is None or a == b or a not in dag or b not in dag:
    return False
  if '*' in dag[a] or '*' in dag[b]:
    return False
  return b not in dag[a]


def lint(repo, picked):
  out, no_macro = [], collections.defaultdict(list)
  def add(kind, n, f, pos, msg):
    out.append(dict(kind=kind, file=n, line=f.line(pos) if pos is not None else 0, message=msg))
  dag = load_dag()
  titles = {}
  for main, note in repo.notes.items():
    for n in note.included:
      for e in note.files[n].envs:
        if e['label'] and note.kind(e['env']):
          titles[main, e['label']] = e['title'] or e['caption'] or ''
  for note, n, f, e in needs_label(repo, picked):
    slug, source = suggest_title(e)
    kind = 'missing-label' if source == 'title' else 'missing-label-needs-name'
    add(kind, n, f, e['start'], f"{e['env']} has no label; suggest {note.kind(e['env'])}:{slug or '???'} (from {source})")
  for main, files in picked.items():
    note = repo.notes[main]
    counts = collections.Counter(note.label_names())
    for t in note.missing_includes:
      add('missing-include', main, note.files[main], None, f'\\include{{{t}}} has no file')
    for p, t in note.ext.items():
      if t not in repo.notes:
        add('missing-external', main, note.files[main], None, f'\\externaldocument[{p}] points to {t}, which is not a note')
    for n in sorted(files):
      f = note.files[n]
      if n not in note.included:
        add('not-included', n, f, None, 'file is not included by its paper.tex, so its labels do not exist in the PDF')
      for l in f.labels:
        want = new_name(note, l)
        if counts[l['name']] > 1:
          add('duplicate-label', n, f, l['span'][0], l['name'])
        if l['name'] != want and not re.fullmatch(re.escape(want) + r'-\d+', l['name']):
          add('bad-label', n, f, l['span'][0], f"{l['name']} -> {want}")
      edits, review = quote_edits(f)
      for a, _, _ in edits:
        add('straight-quote', n, f, a, excerpt(f, a))
      for a in review:
        add('straight-quote-review', n, f, a, excerpt(f, a))
      edits, review = arrow_edits(f)
      for a, z, new in edits:
        add('proof-arrow', n, f, a, f'{f.text[a:z]} -> {new}')
      for a in review:
        add('proof-arrow-review', n, f, a, 'direction label outside a proof | ' + excerpt(f, a))
      edits, review = operator_edits(note, f)
      for a, z, new in edits:
        add('operator', n, f, a, f'{f.text[a:z]} -> {new.strip()}')
      for a, msg in review:
        no_macro[main, msg].append(f'{n}:{f.line(a)}')
      for rx, what in UNFINISHED:
        for m in rx.finditer(f.body, f.begin):
          add('unfinished', n, f, m.start(), what + ' | ' + excerpt(f, m.start()))
      tabs, spaces = leading_kinds(f)
      if tabs and spaces:
        add('mixed-indent', n, f, None, 'mixes tabs and spaces')
      for m in REF.finditer(f.body, f.begin):
        ref = m[2]
        if ref == 'LastPage' or '#' in ref:
          continue
        hit = repo.resolve(note, ref)
        if hit and n in note.included and forward(dag, main, hit[0]):
          add('forward-link', n, f, m.start(), f'{ref} points into {hit[0]}, which is not an ancestor of this note in knowledge-dag.md | ' + excerpt(f, m.start()))
        if not hit and n in note.included:
          exact, near = suggestions(repo, note, ref)
          def show(c):
            return (c[1] or '') + c[2] + (f' in {c[0]} (no \\externaldocument for it yet)' if c[1] is None else '')
          add('broken-ref', n, f, m.start(), ref + (' | same name: ' + ', '.join(map(show, exact)) if exact else ' | near: ' + ', '.join(map(show, near)) if near else ' | no similar label'))
        if not m[1].startswith('hyperref'):
          title = titles.get((hit[0], hit[2]), '') if hit else ''
          add('bare-ref', n, f, m.start(), f'{m[0]} prints a number' + (f'; target is "{title}"' if title else '') + ' | ' + excerpt(f, m.start()))
        else:
          i = m.end()
          stop = group(f.body, i, '}') if f.body[i:i + 1] == '{' else None
          if stop and VAGUE_LINK.fullmatch(f.body[i + 1:stop - 1]):
            add('vague-link', n, f, m.start(), f'link text "{f.body[i + 1:stop - 1]}" does not name {ref} | ' + excerpt(f, m.start()))
      for rx in HARDCODED:
        for m in rx.finditer(f.body, f.begin):
          add('hardcoded-number', n, f, m.start(), f'"{" ".join(m[0].split())}" | ' + excerpt(f, m.start()))
      for m in VAGUE_PROSE.finditer(f.body, f.begin):
        if not re.search(r'\\hyperref\[[^\]]*\]\{[^{}]*$', f.body[max(0, m.start() - 200):m.start()]):
          add('vague-prose', n, f, m.start(), f'"{" ".join(m[0].split())}" | ' + excerpt(f, m.start()))
      for m in MONOTONE.finditer(f.body, f.begin):
        add('monotone-word', n, f, m.start(), f'"{" ".join(m[0].split())}" | ' + excerpt(f, m.start()))
  for (main, msg), where in no_macro.items():
    add('operator-review', main, repo.files[main], None, f'{msg} ({len(where)} uses, first at {where[0]})')
  return out


def skeleton(text):
  """Everything the automatic fixes must not change: the text with labels, reference targets, whitespace and the allowed spellings normalized away."""
  t = re.sub(r'\\label\{[^}]*\}', '', text)
  t = re.sub(r'(\\begin\{\w+\}\[[^\n]*\])\[[\w:.\- ]+\]', r'\1', t)
  t = REF.sub(lambda m: '\\' + m[1] + m[3], t)
  t = t.replace('``', '"').replace("''", '"')
  t = DIRECTION.sub(lambda m: '<right>' if m[1] or m[3] else '<left>', t)
  t = ITEM_ARROW.sub(lambda m: m[1] + '\\' + m[2].capitalize() + 'arrow' + m[3], t)
  t = BOLD_E.sub(lambda m: r'\mathbb{E}', t)
  t = ADHOC.sub(lambda m: '\\' + (BUILTIN.get(m[2]) or OPERATORS[m[2]]) + ' ', t)
  t = re.sub(r'([_^]\s*)\{(\\(?:%s))\s*\}' % '|'.join({*OPERATORS.values(), *BUILTIN.values()}), r'\1\2', t)
  return re.sub(r'\s+', '', t)


def plan(repo, picked, names):
  """Returns (new texts, log, items that need a decision)."""
  edits, log, todo = collections.defaultdict(list), [], []
  renamed = {}  # main -> {old: new}
  inserts = []
  for main, files in picked.items():
    note = repo.notes[main]
    all_labels = [(n, l) for n, f in note.files.items() for l in f.labels]
    counts = collections.Counter(l['name'] for n, l in all_labels if n in note.included)
    keep, change = set(), []
    for n, l in all_labels:
      want = new_name(note, l)
      ok = l['name'] == want or re.fullmatch(re.escape(want) + r'-\d+', l['name'])
      if n in files and not ok and counts[l['name']] < 2:
        change.append((n, l, want))
      else:
        keep.add(l['name'])
        if n in files and counts[l['name']] > 1 and n in note.included:
          todo.append(f"{n}:{note.files[n].line(l['span'][0])}: duplicate label {l['name']}")
    renamed[main] = {}
    for n, l, want in change:
      new = unique(want, keep)
      keep.add(new)
      if n in note.included or l['name'] not in renamed[main]:
        renamed[main][l['name']] = new
      edits[n].append((*l['span'], new))
      log.append(f"rename  {n}:{note.files[n].line(l['span'][0])}: {l['name']} -> {new}")
    for nt, n, f, e in needs_label(repo, {main: files}):
      key = f"{n}:{f.line(e['start'])}"
      slug, source = suggest_title(e)
      if key in names:
        slug = kebab(names[key].split(':')[-1])
      elif source != 'title':
        todo.append(f"{key}: {e['env']} needs a name" + (f' (suggested from caption: {slug})' if slug else ''))
        continue
      if not slug:
        todo.append(f"{key}: {e['env']} needs a name")
        continue
      new = unique(note.kind(e['env']) + ':' + slug, keep)
      keep.add(new)
      inserts.append((n, f, e, new))
      log.append(f'label   {key}: {new}')

  for n, f, e, new in inserts:
    a = f.starts[f.line(e['start']) - 1]
    indent = re.match(r'[ \t]*', f.text[a:])[0]
    step = '\t' if indent.endswith('\t') else '  '
    if e['env'] in FLOATS:  # after the caption, which is what sets the number
      if e['caption_end']:
        a = f.starts[f.line(e['caption_end']) - 1]
        indent = re.match(r'[ \t]*', f.text[a:])[0]
        edits[n].append((e['caption_end'], e['caption_end'], f'\n{indent}\\label{{{new}}}'))
      else:
        z = f.starts[f.line(e['end']) - 1]
        if f.text[z:e['end']].strip():
          edits[n].append((e['end'], e['end'], f'\\label{{{new}}}\n{indent}'))
        else:
          edits[n].append((z, z, f'{indent}{step}\\label{{{new}}}\n'))
      continue
    rest = re.match(r'[ \t]*', f.text[e['head']:]).end() + e['head']
    text = f'\n{indent}{step}\\label{{{new}}}'
    if f.text[rest:rest + 1] not in ('\n', '\r', ''):
      edits[n].append((e['head'], rest, text + f'\n{indent}{step}'))
    else:
      edits[n].append((e['head'], e['head'], text))

  final = {m: {renamed.get(m, {}).get(l, l) for l in ls} for m, ls in repo.labels.items()}
  for main, note in repo.notes.items():
    for n, f, m in repo.refs(note, masked=False):  # references inside comments follow renames too
      hit = repo.resolve(note, m[2])
      if hit:
        new = hit[1] + renamed.get(hit[0], {}).get(hit[2], hit[2])
      elif m[2] in renamed.get(main, {}):  # label that lives in a file that is not included
        new = renamed[main][m[2]]
      elif main in picked and n in picked[main] and n in note.included and f.body[m.start()] == '\\':
        exact, near = suggestions(repo, note, m[2])
        where = f'{n}:{f.line(m.start())}'
        if len(exact) == 1 and exact[0][1] is not None:
          t, p, l = exact[0]
          new = p + renamed.get(t, {}).get(l, l)
          log.append(f'relink  {where}: {m[2]} -> {new}')
        else:
          todo.append(f'{where}: broken reference {m[2]}')
          continue
      else:
        continue
      if new != m[2]:
        edits[n].append((m.start(2), m.end(2), new))

  texts = {n: f.text for n, f in repo.files.items()}
  for n, es in edits.items():
    texts[n] = apply_edits(texts[n], es)
  for main, files in picked.items():
    for n in sorted(files):
      f = File(n, texts[n])
      # one pass at a time, since each pass shifts the offsets of the next
      for what, find in (('quotes', quote_edits), ('arrows', arrow_edits), ('macros', lambda f: operator_edits(repo.notes[main], f))):
        edits = find(f)[0]
        if edits:
          log.append(f'{what}  {n}: {len(edits)} replaced')
          texts[n] = apply_edits(texts[n], edits)
          f = File(n, texts[n])
      if leading_kinds(f) == (True, True):
        verb = verbatim_lines(f)
        lines = f.text.split('\n')
        for i, line in enumerate(lines):
          body = line.lstrip(' \t')
          if i not in verb:
            # one tab is one 2-space level in these notes
            lines[i] = line[:len(line) - len(body)].replace('\t', '  ') + body
        texts[n] = '\n'.join(lines)
        log.append(f'indent  {n}: tabs -> 2 spaces')
  return texts, log, todo


def verify(old, new):
  """Stop unless the fix only made the allowed changes and broke no link."""
  problems = []
  for n in old.files:
    if skeleton(old.files[n].text) != skeleton(new.files[n].text):
      problems.append(f'{n}: content outside the allowed fixes changed')
  for main in old.notes:
    a, b = len(old.broken([old.notes[main]])), len(new.broken([new.notes[main]]))
    if b > a:
      problems.append(f'{main}: broken references went from {a} to {b}')
    dup = lambda r: sum(c > 1 for c in collections.Counter(r.notes[main].label_names()).values())
    if dup(new) > dup(old):
      problems.append(f'{main}: new duplicate labels')
  return problems


def main():
  ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
  sub = ap.add_subparsers(dest='cmd', required=True)
  for c in ('check', 'names', 'fix'):
    p = sub.add_parser(c)
    p.add_argument('path')
    if c == 'check':
      p.add_argument('--kind', action='append', help='only show this kind (repeatable)')
      p.add_argument('--limit', type=int, default=15, help='findings shown per kind, 0 for all')
      p.add_argument('--json', action='store_true')
    elif c == 'names':
      p.add_argument('--out', required=True)
    else:
      p.add_argument('--names', help='JSON from the names command, with the titles you chose for untitled boxes and figures')
      p.add_argument('--apply', action='store_true', help='write the changes (default: dry run that only logs them)')
  a = ap.parse_args()
  start = a.path if os.path.isdir(a.path) else os.path.dirname(os.path.abspath(a.path))
  try:
    root = subprocess.check_output(['git', '-C', start, 'rev-parse', '--show-toplevel'], text=True, stderr=subprocess.DEVNULL).strip()
  except subprocess.CalledProcessError:
    sys.exit(f'Error: {a.path} is not inside a git repository. Pass a note, subject folder or .tex file under ~/mbahng-com.')
  repo = Repo(root)
  picked = in_scope(repo, a.path)

  if a.cmd == 'check':
    found = lint(repo, picked)
    if a.kind:
      found = [x for x in found if x['kind'] in a.kind]
    if a.json:
      print(json.dumps(found, indent=2, ensure_ascii=False))
      return
    groups = collections.defaultdict(list)
    for x in found:
      groups[x['kind']].append(x)
    print(f'{len(picked)} note(s), {sum(map(len, picked.values()))} file(s)')
    for k, xs in groups.items():
      print(f'{len(xs):6}  {k}')
    for k, xs in groups.items():
      print(f'\n## {k} ({len(xs)})')
      shown = xs if a.limit == 0 else xs[:a.limit]
      for x in shown:
        print(f"{x['file']}:{x['line']}: {x['message']}" if x['line'] else f"{x['file']}: {x['message']}")
      if len(shown) < len(xs):
        print(f'... {len(xs) - len(shown)} more (--kind {k} --limit 0)')
    if not found:
      print('clean')
  elif a.cmd == 'names':
    out = {}
    for note, n, f, e in needs_label(repo, picked):
      slug, source = suggest_title(e)
      if source != 'title':
        key = f"{n}:{f.line(e['start'])}"
        out[key] = slug
        print(f"{key}  {e['env']}  suggested={slug or '???'}\n    " + ' '.join(f.text[e['head']:e['end']].split())[-220:])
    with open(a.out, 'w') as h:
      json.dump(out, h, indent=2)
    print(f'{len(out)} name(s) to review in {a.out}')
  else:
    names = {}
    if a.names:
      with open(a.names) as h:
        names = {k: v for k, v in json.load(h).items() if v}
      known = {f"{n}:{f.line(e['start'])}" for _, n, f, e in needs_label(repo, picked)}
      if stale := sorted(set(names) - known):
        sys.exit(f'{len(stale)} name(s) do not match an unlabeled box, regenerate the names file: {stale[:5]}')
    texts, log, todo = plan(repo, picked, names)
    problems = verify(repo, Repo(root, texts))
    changed = [n for n in texts if texts[n] != repo.files[n].text]
    print('\n'.join(log))
    if todo:
      print(f'\nNeeds a decision ({len(todo)}):\n' + '\n'.join(todo))
    print(f'\n{len(log)} fix(es) in {len(changed)} file(s)')
    if problems:
      sys.exit('NOT WRITTEN, safety check failed:\n' + '\n'.join(problems))
    if a.apply:
      for n in changed:
        with open(os.path.join(root, n), 'w', encoding='utf-8', newline='') as h:
          h.write(texts[n])
      print('written')
    else:
      print('dry run, pass --apply to write')


if __name__ == '__main__':
  main()
