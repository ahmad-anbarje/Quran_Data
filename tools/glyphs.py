"""A font's glyph table: its units per em, then each code with its glyph number and advance, a line each.

Android draws the mushaf by glyph number and lays each line out by these advances, without the system's text
shaping; it reads them from these tables, which it has no API to read out of a font.

  build_v4.py and build_tajweed.py write the tables with table() beside their fonts.
  python tools/glyphs.py                checks every table in data/ against its font, read afresh
  python tools/glyphs.py --write <path> writes the tables of the fonts under data/mushaf/<path>, as surah-names
"""
import os, sys

MUSHAF = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'mushaf')


def table(font):
    """The table's text for a fontTools TTFont."""
    cm, mt = font.getBestCmap(), font['hmtx'].metrics
    rows = [str(font['head'].unitsPerEm)] + [f'{c} {font.getGlyphID(cm[c])} {mt[cm[c]][0]}' for c in sorted(cm)]
    return '\n'.join(rows) + '\n'


def write(font, path):
    open(path, 'w', newline='\n').write(table(font))


def pairs():
    """Every (table, font) in data/: in each app/ form, glyphs/g<name>.txt for fonts/<name>.ttf, and the Tajweed
    edition's glyphs/gt<page>.txt for fonts/tj<page>.otf."""
    for edition in ('v4', 'surah-names'):
        app = os.path.join(MUSHAF, edition, 'app')
        for f in sorted(os.listdir(os.path.join(app, 'fonts'))):
            yield os.path.join(app, 'glyphs', 'g' + f[:-4] + '.txt'), os.path.join(app, 'fonts', f)
    app = os.path.join(MUSHAF, 'tajweed', 'app')
    for p in range(1, 605):
        yield os.path.join(app, 'glyphs', f'gt{p}.txt'), os.path.join(app, 'fonts', f'tj{p}.otf')


def check():
    from fontTools.ttLib import TTFont
    checked, wrong = 0, []
    for txt, font in pairs():
        checked += 1
        if not os.path.exists(txt) or open(txt, newline='').read() != table(TTFont(font)):
            wrong.append(os.path.relpath(txt, MUSHAF))
    print(f'{checked} glyph tables checked against their fonts: {checked - len(wrong)} match')
    for w in wrong:
        print('  differs:', w)
    return not wrong


def write_under(where):
    from fontTools.ttLib import TTFont
    found = [(txt, font) for txt, font in pairs() if os.path.relpath(font, MUSHAF).startswith(where)]
    for txt, font in found:
        write(TTFont(font), txt)
    print(f'{len(found)} glyph tables written')


if __name__ == '__main__':
    if '--write' in sys.argv:
        write_under(sys.argv[sys.argv.index('--write') + 1])
    else:
        sys.exit(0 if check() else 1)
