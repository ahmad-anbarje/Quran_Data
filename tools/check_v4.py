# Holds the v4 layout (data/mushaf/v4/app/layout.json) to an independent one: QUL's KFGQPC V4 15-line layout
# (sources/mushaf/qul-v4-layout), line for line: its kind, its surah, and how many words it holds.
# Also to its fonts: a page's words are one run of codes, so a code it skips must be no word.
#   python tools/check_v4.py
import collections, json, os, sqlite3, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LAYOUT = os.path.join(ROOT, 'data', 'mushaf', 'v4', 'app', 'layout.json')
GLYPHS = os.path.join(ROOT, 'data', 'mushaf', 'v4', 'app', 'glyphs')
QUL = os.path.join(ROOT, 'sources', 'mushaf', 'qul-v4-layout', 'qpc-v4-tajweed-15-lines.db')
KIND = {'surah': 'surah_name', 'basmalah': 'basmallah', 'ayah': 'ayah'}

# QUL breaks these two pairs one word apart from the print; ours fill each line to the measure, QUL's leave one short
# and overflow the next (the fonts' own widths, 38,268 then 41,971 units on page 92, against about 40,000 a line)
KNOWN = {(92, 12): (9, 8), (92, 13): (9, 10), (254, 6): (8, 9), (254, 7): (14, 13)}


def qul_pages():
    con = sqlite3.connect('file:%s?mode=ro' % QUL.replace('\\', '/'), uri=True)
    pages = collections.defaultdict(list)
    rows = con.execute('select page_number, line_type, first_word_id, last_word_id, surah_number from pages '
                       'order by page_number, line_number')
    for p, kind, first, last, s in rows:
        pages[p].append({'kind': kind, 'words': last - first + 1 if kind == 'ayah' else 0, 'first': first,
                         'last': last, 's': s})
    return pages


def differences(ours, qul):
    out, seen = [], {}
    expect = 1
    for p in range(1, 605):
        a, b = ours['pages'][str(p)], qul[p]
        if len(a) != len(b):
            out.append('page %d: %d lines, QUL %d' % (p, len(a), len(b)))
            continue
        for i, (l, r) in enumerate(zip(a, b), 1):
            if KIND[l['t']] != r['kind']:
                out.append('page %d line %d: %s, QUL %s' % (p, i, l['t'], r['kind']))
            elif l['t'] == 'surah' and l['s'] != r['s']:
                out.append('page %d line %d: surah %d, QUL %s' % (p, i, l['s'], r['s']))
            elif l['t'] == 'ayah':
                if r['first'] != expect:
                    out.append('page %d line %d: QUL numbering jumps to %d' % (p, i, r['first']))
                expect = r['last'] + 1
                n = len(l['v4'].split('|'))
                if (p, i) in KNOWN:
                    seen[(p, i)] = (n, r['words'])
                elif n != r['words']:
                    out.append('page %d line %d: %d words, QUL %d' % (p, i, n, r['words']))
    out += ['page %d line %d: known difference changed to %s, was %s' % (*k, seen.get(k), v)
            for k, v in KNOWN.items() if seen.get(k) != v]
    return out, expect - 1


def advances(font):
    lines = open(os.path.join(GLYPHS, 'gq%d.txt' % font)).read().splitlines()[1:]
    return {int(c): int(a) for c, g, a in (x.split() for x in lines if x.strip())}


def skipped(ours):
    """Codes a page's run passes over that have width: a printed word the layout left out.
    The zero-width ones are each pause mark again on its own, already drawn in the word before it."""
    out, marks, fonts = [], 0, {}
    for p in range(1, 605):
        f = ours['fonts'][p - 1]
        adv = fonts.setdefault(f, advances(f))
        used = {ord(c) for l in ours['pages'][str(p)] if l['t'] == 'ayah' for c in l['v4'] if c not in '| '}
        for c in range(min(used), max(used) + 1):
            if c in used:
                continue
            if adv.get(c, 0):
                out.append('page %d: code %d is skipped but has width %d' % (p, c, adv[c]))
            else:
                marks += 1
    return out, marks


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    ours = json.load(open(LAYOUT, encoding='utf-8'))
    out, words = differences(ours, qul_pages())
    gaps, marks = skipped(ours)
    out += gaps
    for d in out:
        print('  ' + d)
    lines = sum(len(v) for v in ours['pages'].values())
    print('%s: %d lines on 604 pages, %d words, against QUL (%d known line breaks apart); '
          'no word skipped in the fonts (%d lone pause marks passed over)'
          % ('DIFFERS' if out else 'v4 matches', lines, words, len(KNOWN), marks))
    sys.exit(1 if out else 0)


if __name__ == '__main__':
    main()
