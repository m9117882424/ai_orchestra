"""Check indexed Markdown and repository references offline. Python 3.10+."""
from pathlib import Path
import hashlib
import os
import re
import subprocess
import sys
from urllib.parse import unquote, urlsplit

ROOT = Path.cwd().resolve()
SECTIONS = '01-business 02-architecture 03-api 04-operations 05-development 06-user-guides 07-security 08-releases 09-roadmap 10-archive'.split()
if '--checkout' in sys.argv:
    # Only for a clean CI checkout, including slim containers without Git.
    files = set()
    for base, subdirs, names in os.walk('.'):
        subdirs[:] = [s for s in subdirs if s not in {'.git', '__pycache__', '.venv', 'node_modules'}]
        for name in names:
            files.add((Path(base) / name).as_posix())
else:
    files = set(subprocess.check_output(['git', 'ls-files', '-z']).decode().split('\0')) - {''}
dirs = {str(p) for f in files for p in Path(f).parents}
docs = {n for n in files if n.lower().endswith('.md')}
errors = []
edges = {n: set() for n in docs}
headings = {}
duplicates = {}
links = 0
for n in sorted(docs):
    path = ROOT / n
    if path.is_symlink() or not path.is_file():
        errors.append(n + ': missing file or symbolic link')
        continue
    text = path.read_text(encoding='utf8')
    if not text.strip():
        errors.append(n + ': empty')
    duplicates.setdefault(hashlib.sha256(text.strip().encode()).hexdigest(), []).append(n)
    clean = re.sub(r'(?ms)^[ \t]*(' + chr(96)*3 + r'|~~~).*?^\s*\1[ \t]*$', '', text)
    anchors = set(re.findall(r'<(?:a|span) (?:id|name)=["\']([^"\']+)', clean))
    for title in re.findall(r'^#{1,6}\s+(.+)$', clean, re.M):
        slug = re.sub(r'[^\w -]', '', title.lower().strip()).replace(' ', '-')
        candidate = slug
        i = 0
        while candidate in anchors:
            i += 1
            candidate = f'{slug}-{i}'
        anchors.add(candidate)
    headings[n] = anchors, clean
for n, (_, text) in headings.items():
    for match in re.finditer(r'\[[^\]\n]*\]\(\s*<?([^\s)>]+)>?(?:\s+["\'][^)]*["\'])?\)|^ {0,3}\[[^\]]+\]:\s*<?([^\s>]+)', text, re.M):
        href = match[1] or match[2]
        u = urlsplit(href)
        if u.scheme in ('http', 'https', 'mailto', 'tel'):
            continue
        links += 1
        p = (ROOT / n).parent / unquote(u.path) if u.path else ROOT / n
        target = os.path.relpath(p.resolve(), ROOT)
        if u.scheme or u.netloc or target not in files | dirs:
            errors.append(f'{n}: missing local target {href}')
        elif target in docs:
            edges[n].add(target)
            if u.fragment and unquote(u.fragment) not in headings.get(target, (set(),))[0]:
                errors.append(f'{n}: missing anchor {href}')
if '--baseline' not in sys.argv:
    root = 'docs/README.md'
    required = {f'docs/{s}/README.md' for s in SECTIONS}
    for n in required - edges.get(root, set()):
        errors.append('Missing section link ' + n)
    if root not in edges.get('README.md', set()):
        errors.append('Missing documentation entry from README')
    for n in required:
        if root not in edges.get(n, set()):
            errors.append(n + ': missing back link')
    linked = {root}
    while True:
        new = linked.union(*(edges.get(n, set()) for n in linked))
        if new == linked:
            break
        linked = new
    for n in sorted(docs - linked):
        errors.append('Not indexed: ' + n)
print('Markdown', len(docs), 'local links', links, 'identical groups',
      sum(len(g)>1 for g in duplicates.values()), 'errors', len(errors))
for error in sorted(errors):
    print(error)
sys.exit(int(bool(errors)))
