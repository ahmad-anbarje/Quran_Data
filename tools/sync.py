"""Copies the data each project ships from data/ into it, as platforms.json says; checks copies; prints who ships what.

  python tools/sync.py android ios web     copy into those projects (or: all)
  python tools/sync.py --check all         report copies that differ from data/ and files with no origin, change nothing
  python tools/sync.py --table             the table of which project ships which data, as Markdown
  add --verbose to list each file, not only how many in each kind of data
"""
import filecmp, fnmatch, json, os, shutil, sys

import origins

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(HOME, 'data')
PLAN = json.load(open(os.path.join(HOME, 'platforms.json'), encoding='utf-8'))
PROJECTS = PLAN['projects']


class Copy:
    """One project's copy of an item: where it goes, what in data/ it is made from, its note in the table,
    and which of a folder's own entries it takes (None: all)."""

    def __init__(self, item, t):
        t = {'path': t} if isinstance(t, str) else t
        self.path = t.get('path')
        # Paths are in data/, or, for the tools a project runs too, in this repo's own root
        self.src = os.path.join(HOME if item.get('root') == 'repo' else DATA, t.get('from', item['from']))
        self.note = t.get('note')
        names, ext, skip = t.get('only'), t.get('ext'), t.get('skip', [])
        if 'languages' in t:
            # A folder of translations, taken for these languages only, as the list of translations names them
            listed = json.load(open(os.path.join(DATA, 'translations', 'index.json'), encoding='utf-8'))
            names = [x['id'] for x in listed if x['lang'] in t['languages']]
        self.takes = None if names is None and ext is None and not skip else lambda name: (
            (names is None or name in names or os.path.splitext(name)[0] in names)
            and (ext is None or os.path.splitext(name)[1] in ext)
            and name not in skip)
        # A folder the project shares with files of its own: only names matching this are the copy's, at any depth
        self.files = t.get('files')

    def owns(self, path):
        return self.files is None or fnmatch.fnmatch(os.path.basename(path), self.files)


def copy_of(item, project):
    t = item['to'].get(project)
    return Copy(item, t) if t is not None else None


def pairs(src, dst, takes):
    """Every (source file, copy) under an item; a folder's copy holds exactly what it takes."""
    if os.path.isfile(src):
        return [(src, dst)]
    out = []
    for name in sorted(os.listdir(src)):
        if takes is None or takes(name):
            out += pairs(os.path.join(src, name), os.path.join(dst, name), None)
    return out


def same(src, dst, check):
    """Whether a copy matches its source. A copy keeps its source's date, so the same size and date mean the same
    file and only the rest are read through; a matching copy with another date takes the source's, unless checking."""
    if not os.path.exists(dst):
        return False
    a, b = os.stat(src), os.stat(dst)
    if a.st_size != b.st_size:
        return False
    if int(a.st_mtime) == int(b.st_mtime):
        return True
    if not filecmp.cmp(src, dst, shallow=False):
        return False
    if not check:
        os.utime(dst, (b.st_atime, a.st_mtime))
    return True


def extras(src, dst, wanted):
    """Files in a folder's copy that are not among those it takes: left over from an earlier sync."""
    if not os.path.isdir(dst) or os.path.isfile(src):
        return []
    return [os.path.join(r, f) for r, _, fs in os.walk(dst) for f in fs if os.path.join(r, f) not in wanted]


def copies(project):
    """Each item the project takes a copy of: (item, its copy, every (source file, copy) pair)."""
    root = os.path.normpath(os.path.join(HOME, PROJECTS[project]))
    for item in PLAN['data']:
        c = copy_of(item, project)
        if c and c.path:
            dst = os.path.join(root, c.path)
            yield item, c, dst, [(s, d) for s, d in pairs(c.src, dst, c.takes) if c.owns(s)]


def shipped(project):
    """The files in this repo the project ships, as paths from its root."""
    return {os.path.relpath(s, HOME).replace(os.sep, '/') for _, _, _, w in copies(project) for s, _ in w}


def sync(project, check, verbose):
    root = os.path.normpath(os.path.join(HOME, PROJECTS[project]))
    changed = 0
    for item, c, dst, wanted in copies(project):
        src = c.src
        stale_pairs = [(s, d) for s, d in wanted if not same(s, d, check)]
        stale = [d for _, d in stale_pairs]
        gone = [e for e in extras(src, dst, {d for _, d in wanted}) if c.owns(e)]
        if not check:
            for s, d in stale_pairs:
                os.makedirs(os.path.dirname(d), exist_ok=True)
                shutil.copy2(s, d)
            for e in gone:
                os.remove(e)
        for files, did, will in ((stale, 'copied', 'differ'), (gone, 'removed', 'are extra')):
            if not files:
                continue
            print(f"  {project} · {item['name']}: {len(files)} file(s) {will if check else did}")
            for f in files if verbose else []:
                print(f'      {os.path.relpath(f, root)}')
        changed += len(stale) + len(gone)
    return changed


MARK_START, MARK_END = '<!-- table: tools/sync.py --table -->', '<!-- /table -->'


def table():
    """Prints the table and writes it into the README between its marks, so the README never drifts from platforms.json."""
    names = list(PROJECTS)
    rows = ['| Data | ' + ' | '.join(names) + ' |', '|---|' + '---|' * len(names)]
    for item in PLAN['data']:
        cells = []
        for p in names:
            c = copy_of(item, p)
            cells.append(c.note or '✓' if c else '—')
        rows.append(f"| {item['name']} | " + ' | '.join(cells) + ' |')
    text = '\n'.join(rows)
    print(text)
    readme = os.path.join(HOME, 'README.md')
    doc = open(readme, encoding='utf-8').read()
    start, end = doc.find(MARK_START), doc.find(MARK_END)
    if start >= 0 and end > start:
        doc = doc[:start + len(MARK_START)] + '\n' + text + '\n' + doc[end:]
        open(readme, 'w', encoding='utf-8', newline='\n').write(doc)


def main(args):
    sys.stdout.reconfigure(encoding='utf-8')
    if '--table' in args:
        return table()
    check = '--check' in args
    chosen = [a for a in args if not a.startswith('--')]
    if chosen == ['all'] or not chosen:
        chosen = list(PROJECTS)
    unknown = [p for p in chosen if p not in PROJECTS]
    if unknown:
        sys.exit(f'unknown project: {", ".join(unknown)}; known: {", ".join(PROJECTS)}')
    changed = sum(sync(p, check, '--verbose' in args) for p in chosen)
    print(f'{changed} file(s) {"differ" if check else "updated"}' if changed else 'all copies match data/')
    if check and not (origins.report() and not changed):
        sys.exit(1)


if __name__ == '__main__':
    main(sys.argv[1:])
