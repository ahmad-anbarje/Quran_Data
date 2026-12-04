"""
Builds the website's QCF v4 edition (King Fahd Complex, Madinah Mushaf 1441) from data/mushaf/v4/app, into data/mushaf/v4/web:

  layout.json              the 604 pages line by line, each word as its v4 glyph (the site's mushaf-v4.json)
  fonts/p<page>.woff2      each page's glyphs cut from its v4 font (one font holds some 13 pages)
  fonts/pb.woff2           every surah's own Basmalah, from the font that holds them

Its lines are held to QUL's own v4 layout by tools/check_v4.py.

Usage: python tools/build_v4_web.py  (after build_v4.py; then build_tajweed_web.py, which adds to layout.json)
"""
import io
import json
import os
import sys

from fontTools import subset
from fontTools.ttLib import TTFont

MUSHAF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'mushaf')
SRC = os.path.join(MUSHAF, 'v4', 'app')
OUT_FONTS = os.path.join(MUSHAF, 'v4', 'web', 'fonts')
OUT_DATA = os.path.join(MUSHAF, 'v4', 'web', 'layout.json')

app = json.load(open(os.path.join(SRC, 'layout.json'), encoding='utf-8'))
fonts = {}


def font(n):
    if n not in fonts:
        fonts[n] = os.path.join(SRC, 'fonts', f'q{n}.ttf')
    return fonts[n]


def cut(n, codes, out):
    """The glyphs for these codes, and nothing else, from v4 font n, as WOFF2"""
    opts = subset.Options()
    opts.flavor = 'woff2'
    opts.layout_features = ['*']
    opts.notdef_outline = True
    opts.name_IDs = ['*']
    f = TTFont(font(n), recalcTimestamp=False)
    missing = [c for c in codes if c not in f.getBestCmap()]
    assert not missing, (out, n, missing[:5])
    s = subset.Subsetter(opts)
    s.populate(unicodes=codes)
    s.subset(f)
    b = io.BytesIO()
    f.flavor = 'woff2'
    f.save(b)
    open(os.path.join(OUT_FONTS, out), 'wb').write(b.getvalue())
    return len(b.getvalue())


os.makedirs(OUT_FONTS, exist_ok=True)
glyphs = lambda s: {ord(c) for c in s if c not in '| '}
total = 0
for p in range(1, 605):
    rows = app['pages'][str(p)]
    codes = set()
    for r in rows:
        if r['t'] == 'ayah':
            codes |= glyphs(r['v4'])
    total += cut(app['fonts'][p - 1], sorted(codes), f'p{p}.woff2')


def drawn(word):
    """A word's glyphs as a browser draws them, left to right: the app's data keeps reading order, right to
    left, and a pause mark (no advance) or a hizb or sajdah sign must start at the word's left edge"""
    return word[::-1]


# Every surah's Basmalah as the opening page prints it: the long forms the font holds for the rest
# (U+F8D6, and U+F8D7 with its shadda) draw as overlapping strokes in browsers at every size
COMPACT = next(r['v4'] for r in app['pages']['2'] if r['t'] == 'basmalah')

pages = {}
for p in range(1, 605):
    rows = []
    for r in app['pages'][str(p)]:
        if r['t'] == 'ayah':
            r = {**r, 'v4': '|'.join(drawn(w) for w in r['v4'].split('|'))}
        elif r['t'] == 'basmalah':
            r = {**r, 'v4': COMPACT}
        rows.append(r)
    pages[str(p)] = rows

total += cut(app['basmalah']['font'], sorted(glyphs(COMPACT)), 'pb.woff2')

# The reader's shape: the Basmalah drawn from its own face ("page" b), each Basmalah line with its glyph
data = {
    'fit': app['fit'],
    'juzPages': app['juzPages'],
    'basmalah': {'page': 'b'},
    'pages': pages,
    'marks': app['marks'],
}
json.dump(data, open(OUT_DATA, 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, separators=(',', ':'))
print(f'v4: 604 page fonts and the Basmalah, {total / 1e6:.1f} MB; {os.path.getsize(OUT_DATA) / 1e3:.0f} KB of data')
