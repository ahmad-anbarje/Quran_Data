# Builds the Tajweed edition's data and each page font's glyph table. The fonts are drawn for the 1441 lines, numbered as
# the 1421 edition's glyphs: their words are taken in the 1421 data's order and set in the 1441 edition's rows.
# The fonts ship beside their tables as tj{page}.otf, so the build keeps them compressed (only .ttf is left stored).
# Usage: python tools/build_tajweed.py <Tajweed font dir: p1.ttf .. p604.ttf>  (after build_v4.py)
#   reads sources/mushaf/v2-layout.json and data/mushaf/v4/app/layout.json
#   writes data/mushaf/tajweed/app: layout.json, fonts/tj<page>.otf, glyphs/gt<page>.txt
#   fonts: https://static-cdn.tarteel.ai/qul/fonts/quran_fonts/v4-tajweed/ttf/p{page}.ttf
import json, os, shutil, sys
from fontTools.ttLib import TTFont
import glyphs

FONTS = sys.argv[1]
MUSHAF = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data', 'mushaf')
SOURCES = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sources')
OLD = os.path.join(SOURCES, 'mushaf', 'v2-layout.json')
FONTS_OUT = os.path.join(MUSHAF, 'tajweed', 'app', 'fonts')
TABLES = os.path.join(MUSHAF, 'tajweed', 'app', 'glyphs')
DATA = os.path.join(MUSHAF, 'tajweed', 'app', 'layout.json')
ROWS = os.path.join(MUSHAF, 'v4', 'app', 'layout.json')

# Printed as one slot, recited as two words: split here so each word is counted as the recitation counts it
PAIRS = {(2, 181): 2, (8, 6): 3, (13, 37): 7}

old = json.load(open(OLD, encoding='utf-8'))
layout = json.load(open(ROWS, encoding='utf-8'))
basmalah = old['basmalah']['v2']
os.makedirs(TABLES, exist_ok=True)
os.makedirs(FONTS_OUT, exist_ok=True)

pages, widths = {}, []
s = a = w = 0
for p in range(1, 605):
    f = TTFont(os.path.join(FONTS, f'p{p}.ttf'))
    cm, mt, up = f.getBestCmap(), f['hmtx'].metrics, f['head'].unitsPerEm
    glyphs.write(f, os.path.join(TABLES, f'gt{p}.txt'))
    shutil.copyfile(os.path.join(FONTS, f'p{p}.ttf'), os.path.join(FONTS_OUT, f'tj{p}.otf'))

    marks = old['marks'][str(p)]
    # The page's words in reading order, the recited pairs split as the recitation counts them
    words = []
    for line in old['pages'][str(p)]:
        if line['t'] == 'surah':
            s, a, w = line['s'], 1, 0
        if line['t'] != 'ayah':
            continue
        for word in (x for x in line['v2'].split('|') if x):
            if word in marks:
                a, w = a + 1, 0
                words.append(word)
                continue
            if PAIRS.get((s, a)) == w:
                gap = word.find(' ')
                cut = gap + 1 if gap >= 0 else 1
                words += [word[:cut].strip(), word[cut:].strip()]
                w += 2
            else:
                words.append(word)
                w += 1
    # Set in the 1441 rows: its titles and Basmalahs where they stand, each row as many words as it holds there
    out, at = [], 0
    for line in layout['pages'][str(p)]:
        if line['t'] == 'surah':
            out.append({'t': 'surah', 's': line['s']})
        elif line['t'] == 'basmalah':
            # Drawn from the first page's font, where its four words are
            out.append({'t': 'basmalah', 'v2': basmalah})
        else:
            n = sum(1 for x in line['v4'].split('|') if x)
            row = words[at:at + n]
            at += n
            out.append({'t': 'ayah', 'v2': '|'.join(row)})
            if p > 2:
                widths.append(sum(mt[cm[ord(c)]][0] for c in ''.join(row) if c != ' ') / up)
    assert at == len(words), (p, at, len(words))
    pages[str(p)] = out

widths.sort()
# Wide enough for all but the widest few lines, which the page shrinks on their own, as the plain edition
body = round(widths[int(len(widths) * 0.99)] * 1.0095, 2)
data = {
    'fit': {'body': {'v2': body}, 'centreBelow': {'v2': old['fit']['centreBelow']['v2']}},
    'fonts': list(range(1, 605)),
    'basmalah': {'font': 1},
    'pages': pages,
    'marks': old['marks'],
}
json.dump(data, open(DATA, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('body em', body)
