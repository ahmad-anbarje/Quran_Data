"""Builds the word lists read a line an ayah (surah:ayah, a tab, words between bars) from the per-surah files.

  words/pronunciation/latin/<n>.json  ->  words/lists/pronunciation-latin.txt  how each word sounds, in Latin letters
  words/meaning/en/<n>.json           ->  words/lists/meaning-en.txt           what each word means, in English

Usage: python tools/build_word_lists.py
"""
import json, os

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'words')
OUT = os.path.join(DATA, 'lists')

# The mushaf prints بَعْدَ مَا as one slot; it is recited as two words, so the lists count it as two
PAIRS = {(2, 181): 2, (8, 6): 3, (13, 37): 7}
SAID_APART = ('baʿda', 'mā')


def surahs(folder):
    for s in range(1, 115):
        yield s, json.load(open(os.path.join(DATA, folder, f'{s}.json'), encoding='utf-8'))


def write(name, rows):
    open(os.path.join(OUT, name), 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
    print(f'{name}: {len(rows)} ayahs')


def main():
    os.makedirs(OUT, exist_ok=True)
    latin, english = [], []
    for s, ayahs in surahs(os.path.join('pronunciation', 'latin')):
        for a, words in enumerate(ayahs, 1):
            if (s, a) in PAIRS:
                w = PAIRS[(s, a)]
                words = words[:w] + list(SAID_APART) + words[w + 1:]
            latin.append(f'{s}:{a}\t' + '|'.join(words))
    for s, ayahs in surahs(os.path.join('meaning', 'en')):
        for a, words in enumerate(ayahs, 1):
            if (s, a) in PAIRS:
                w = PAIRS[(s, a)]
                words = words[:w + 1] + words[w:]           # both halves carry the slot's meaning
            english.append(f'{s}:{a}\t' + '|'.join(x.replace('|', '/').strip() for x in words))
    write('pronunciation-latin.txt', latin)
    write('meaning-en.txt', english)


if __name__ == '__main__':
    main()
