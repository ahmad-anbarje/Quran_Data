"""Where every file in data/ and sources/ comes from, as origins.json records it: downloaded from a source in
sources.json, made by a tool from other files, or written by hand.

  python tools/origins.py    checks every file has an origin and every origin is real; writes which app ships each
                             (the "used" of each entry) and the README table
"""
import fnmatch, json, os, re, sys

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MARK_START, MARK_END = '<!-- origins: tools/origins.py -->', '<!-- /origins -->'


def load(name):
    return json.load(open(os.path.join(HOME, name), encoding='utf-8'))


def pattern(path):
    """A glob for the entry: <name> stands for any one folder, and a folder takes everything under it."""
    p = re.sub(r'<[^>]+>', '*', path)
    return p + '*' if p.endswith('/') else p


def owner(rel, origins):
    """The first entry that covers a file, so the specific ones listed first win."""
    return next((o for o in origins if fnmatch.fnmatch(rel, pattern(o['path']))), None)


def files():
    for top in ('data', 'sources'):
        for root, _, names in os.walk(os.path.join(HOME, top)):
            for n in names:
                yield os.path.relpath(os.path.join(root, n), HOME).replace(os.sep, '/')


def check(origins, sources):
    ids = {s['id'] for s in sources}
    problems, used, every = [], set(), list(files())
    for f in every:
        o = owner(f, origins)
        if o is None:
            problems.append(f'no origin: {f}')
        else:
            used.add(o['path'])
    for o in origins:
        if o['path'] not in used:
            problems.append(f'no files: {o["path"]}')
        if 'source' in o and o['source'] not in ids:
            problems.append(f'{o["path"]}: no source "{o["source"]}" in sources.json')
        if 'made' in o:
            tool = o['made'].split()[0]
            if not os.path.exists(os.path.join(HOME, tool)):
                problems.append(f'{o["path"]}: no tool {tool}')
            for x in o.get('from', []):
                if x not in ids and not x.startswith('https://') and not any(fnmatch.fnmatch(f, pattern(x)) for f in every):
                    problems.append(f'{o["path"]}: made from {x}, which is neither a source nor a file')
        if not o.get('use'):
            problems.append(f'{o["path"]}: says nothing of what it is used for')
        if not ({'source', 'made', 'hand'} & set(o)):
            problems.append(f'{o["path"]}: says neither source, made nor hand')
    named = {o.get('source') for o in origins} | {x for o in origins for x in o.get('from', [])}
    problems += [f'source "{i}" in sources.json gives no file' for i in sorted(ids - named)]
    return problems


def usage(origins):
    """Each entry's apps: "all" when an app ships every file of it, "part" when only some."""
    import sync  # sync imports this module, so it is read only when needed
    shipped = {p: sync.shipped(p) for p in sync.PROJECTS}
    mine = {}
    for f in files():
        o = owner(f, origins)
        if o:
            mine.setdefault(o['path'], []).append(f)
    out = {}
    for o in origins:
        own = mine.get(o['path'], [])
        counts = {p: sum(f in shipped[p] for f in own) for p in shipped}
        out[o['path']] = {p: 'all' if n == len(own) else 'part' for p, n in counts.items() if n}
    return out


def group(path):
    """The heading an entry sits under in origins.json: its folder, an edition's for the mushaf."""
    parts = path.split('/')
    return '/'.join(parts[:3] if parts[:2] == ['data', 'mushaf'] and len(parts) > 3 else parts[:2])


def save(origins):
    """origins.json, an entry a line, a blank line between folders."""
    lines, last = [], None
    for o in origins:
        if last is not None and group(o['path']) != last:
            lines.append('')
        last = group(o['path'])
        lines.append('    ' + json.dumps(o, ensure_ascii=False, separators=(', ', ': ')) + ',')
    lines[-1] = lines[-1].rstrip(',')
    text = '{\n  "origins": [\n' + '\n'.join(lines) + '\n  ]\n}\n'
    path = os.path.join(HOME, 'origins.json')
    if open(path, encoding='utf-8').read() != text:
        open(path, 'w', encoding='utf-8', newline='\n').write(text)


def with_usage(origins):
    used = usage(origins)
    return [{**{k: v for k, v in o.items() if k != 'used'}, **({'used': used[o['path']]} if used[o['path']] else {})}
            for o in origins]


def how(o):
    if 'source' in o:
        return 'Downloaded'
    if 'made' in o:
        return 'Made by `' + o['made'].replace('tools/', '') + '`'
    return 'By hand'


def where(o, by_id, g):
    """Where it comes from: the source linked to its address, the files it is made from (named within the folder
    when they share it), or the hand note."""
    def named(x):
        if x in by_id:
            return f'[{by_id[x]["name"]}]({by_id[x]["have"]["from"][0]})'
        if x.startswith('https://'):
            return f'[{x[8:]}]({x})'
        return f'`{x[len(g) + 1:] if x.startswith(g + "/") else x}`'
    if 'source' in o:
        return named(o['source']) + (f' ({o["note"]})' if 'note' in o else '')
    if 'made' in o:
        return ', '.join(named(x) for x in o.get('from', []))
    return o['hand']


def table(origins, sources):
    """A table a folder, each file by its name within it."""
    by_id = {s['id']: s for s in sources}
    out, last = [], None
    for o in origins:
        g = group(o['path'])
        if g != last:
            out += ['', f'### {g}/', '', '| File | Used for | How | From |', '|---|---|---|---|']
            last = g
        name = o['path'][len(g) + 1:]
        out.append(f'| `{name}` | {o["use"]} | {how(o)} | {where(o, by_id, g)} |')
    return '\n'.join(out).strip()


def write_readme(text):
    path = os.path.join(HOME, 'README.md')
    readme = open(path, encoding='utf-8').read()
    start, end = readme.index(MARK_START) + len(MARK_START), readme.index(MARK_END)
    new = readme[:start] + '\n' + text + '\n' + readme[end:]
    if new != readme:
        open(path, 'w', encoding='utf-8', newline='\n').write(new)


def report():
    """Prints what is wrong, if anything; true when every file has a real origin."""
    origins, sources = load('origins.json')['origins'], load('sources.json')['sources']
    problems = check(origins, sources)
    if origins != with_usage(origins):
        problems.append('which app ships each file has changed: run python tools/origins.py')
    for p in problems:
        print('  ' + p)
    print('origins: ' + (f'{len(problems)} problem(s)' if problems else 'every file in data/ and sources/ has one'))
    return not problems


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    origins = with_usage(load('origins.json')['origins'])
    save(origins)
    write_readme(table(origins, load('sources.json')['sources']))
    return report()


if __name__ == '__main__':
    sys.exit(0 if main() else 1)
