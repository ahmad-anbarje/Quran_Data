# Builds the Hindi (Devanagari) reading of every word, shown over the lit word for Hindi readers, from the pointed
# Uthmani text; lined up with words/lists/pronunciation-latin.txt's word count per ayah (run build_word_lists.py first).
# Usage: python tools/build_hindi_pronunciation.py
import json, os, re, sys, unicodedata

DATA = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'data')
OUT = os.path.join(DATA, 'words', 'lists', 'pronunciation-hindi.txt')

FATHA, DAMMA, KASRA = 'َ', 'ُ', 'ِ'
FATHATAN, DAMMATAN, KASRATAN = 'ً', 'ٌ', 'ٍ'
SHADDA = 'ّ'
SUKUN = {'ْ', 'ۡ'}
MADD = 'ٓ'
DAGGER = 'ٰ'                    # small alif: a long ā
SMALL_WAW, SMALL_YA = 'ۥ', 'ۦ'
SILENT = {'۟', '۠'}        # the letter under it is not read
WASL = 'ٱ'
# Pause and reading marks, the small meem of iqlab (a word alone keeps its n), and the small low seen
SKIP = set('ٕۖۗۘۙۚۛۜ۝۞۩۪۫۬ۧۨ'
           'ۭۣۢ')

CONS = {
    'ب': 'ब', 'ت': 'त', 'ث': 'स', 'ج': 'ज', 'ح': 'ह', 'خ': 'ख़', 'د': 'द', 'ذ': 'ज़',
    'ر': 'र', 'ز': 'ज़', 'س': 'स', 'ش': 'श', 'ص': 'स', 'ض': 'द', 'ط': 'त', 'ظ': 'ज़',
    'غ': 'ग़', 'ف': 'फ़', 'ق': 'क़', 'ك': 'क', 'ل': 'ल', 'م': 'म', 'ن': 'न', 'ه': 'ह',
    'و': 'व', 'ي': 'य', 'ى': 'य', 'ة': 'त',
}
GLOTTAL = {'ع', 'ء', 'أ', 'إ', 'ؤ', 'ئ'}
SUN = set('تثدذرزسشصضطظلن')
LONG_A = ('ا', 'ى', 'آ')
HALANT = '्'
SIGN = {'a': '', 'i': 'ि', 'u': 'ु', 'ā': 'ा', 'ī': 'ी', 'ū': 'ू', 'ay': 'ै', 'aw': 'ौ'}
ALONE = {'a': 'अ', 'i': 'इ', 'u': 'उ', 'ā': 'आ', 'ī': 'ई', 'ū': 'ऊ', 'ay': 'ऐ', 'aw': 'औ'}
# A hamza or ain right after these shows no mark
PREFIXES = ('व', 'फ़', 'बि', 'लि', 'क', 'ल', 'अ', 'वल', 'फ़ल', 'वबि', 'फ़बि', 'वलि', 'फ़लि', 'लल')
LETTER_NAMES = {
    'ا': 'अलिफ़', 'ل': 'लाम', 'م': 'मीम', 'ص': 'साद', 'ر': 'रा', 'ك': 'काफ़', 'ه': 'हा', 'ي': 'या',
    'ع': 'ऐन', 'ط': 'ता', 'س': 'सीन', 'ح': 'हा', 'ق': 'क़ाफ़', 'ن': 'नून',
}
VOWELLING = {FATHA, DAMMA, KASRA, FATHATAN, DAMMATAN, KASRATAN, SHADDA, DAGGER} | SUKUN
# Helping-vowel words whose third letter's damma comes from the ending, not the root: read with i
PASSING_DAMMA = ['ٱتَّقُوا۟', 'ٱئْتُونِى', 'ٱبْنُوا۟', 'ٱئْتُوا۟', 'ٱمْرُؤٌا۟', 'ٱقْضُوٓا۟', 'ٱمْشُوا۟']
# Printed as two words, read as one slot in translit.txt: (surah, ayah) -> index of the first
JOINED = {(37, 130): 2}


def units(word):
    """Letters with their marks."""
    word = unicodedata.normalize('NFC', word)
    # A hamza on a tatweel is a letter of its own, its vowel sometimes written before it
    word = re.sub('ـ([ً-ْ]*)ٔ', lambda m: 'ء' + m.group(1), word)
    word = word.replace('ـ', '').replace('ٔ', '')
    out = []
    for ch in word:
        if ch in SKIP:
            continue
        # The small waw and ya are letters to Unicode but lengthen the vowel like marks
        if unicodedata.category(ch) == 'Mn' or ch in (SMALL_WAW, SMALL_YA):
            if out:
                out[-1][1].add(ch)
            continue
        out.append([ch, set()])
    return out


def shape(word):
    return tuple((c, frozenset(m)) for c, m in units(word))


PASSING_SHAPES = {shape(w) for w in PASSING_DAMMA}


def vowel_of(marks):
    if marks & {FATHA, FATHATAN}: return 'a'
    if marks & {KASRA, KASRATAN}: return 'i'
    if marks & {DAMMA, DAMMATAN}: return 'u'
    return None


def tanween(marks):
    return bool(marks & {FATHATAN, DAMMATAN, KASRATAN})


def convert(word):
    u = units(word)
    flat = ''.join(c for c, _ in u)
    if u and not any(m & VOWELLING for _, m in u) and all(c in LETTER_NAMES for c in flat):
        return '-'.join(LETTER_NAMES[c] for c in flat)      # the opening letters, by their names
    out = []
    n = len(u)
    i = 0
    sun_dash = False

    def article(at):
        nonlocal sun_dash
        nxt = u[at + 2] if at + 2 < n else None
        if SHADDA in u[at + 1][1]:
            return at + 1                                   # one lam carries the doubling: alladhī
        if nxt and SHADDA in nxt[1] and nxt[0] in SUN:
            sun_dash = nxt[0] != 'ل'
            return at + 2                                   # the lam takes the sun letter's sound
        out.append('ल्-')
        return at + 2

    if n and u[0][0] == WASL:
        if n > 1 and u[1][0] == 'ل':
            out.append('अ')
            i = article(0)
        else:
            third = u[2] if n > 2 else None
            lasting = third and DAMMA in third[1] and shape(word) not in PASSING_SHAPES
            out.append('उ' if lasting else 'इ')
            i = 1

    while i < n:
        c, m = u[i]
        nxt = u[i + 1] if i + 1 < n else None
        if m & SILENT:
            i += 1; continue
        if c == WASL:
            if nxt and nxt[0] == 'ل':
                i = article(i); continue
            i += 1; continue
        if c == 'ا' and m <= {DAGGER}:
            i += 1; continue
        if c in ('و', 'ي', 'ى') and m <= {SHADDA, MADD} and out:
            i += 1; continue                                # lengthens the vowel before it
        if c in ('ى', 'و', 'ي') and DAGGER in m and m <= {DAGGER, MADD} and out:
            i += 1; continue                                # only carries the small alif
        v = 'ā' if DAGGER in m else vowel_of(m)
        if c == 'آ':
            if out and not out[-1].endswith(('-', HALANT)):
                i += 1; continue
            c, v = 'ء', 'ā'
        glottal = c in GLOTTAL
        dev = None if glottal else CONS.get(c)
        if c == 'ة' and v is None:
            dev = 'ह'
        if dev is None and not glottal:
            i += 1; continue
        if v and nxt:
            nc, nm = nxt
            if v == 'a' and nc in LONG_A and (nc == 'آ' or nm <= {DAGGER, MADD}) and not tanween(m):
                v = 'ā'
            elif v == 'a' and nc in ('و', 'ي') and DAGGER in nm and nm <= {DAGGER, MADD}:
                v = 'ā'                                     # ṣalāh, zakāh
            elif v == 'a' and nc in ('و', 'ي') and not nm:
                v = 'aw' if nc == 'و' else 'ay'; i += 1
            elif v == 'i' and nc in ('ي', 'ى') and nm <= {SHADDA, MADD}:
                v = 'ī'
            elif v == 'u' and nc == 'و' and nm <= {SHADDA, MADD}:
                v = 'ū'
            elif v == 'a' and nc in ('ي', 'ى') and nm & SUKUN:
                v = 'ay'; i += 1
            elif v == 'a' and nc == 'و' and nm & SUKUN:
                v = 'aw'; i += 1
        if SMALL_WAW in m and v == 'u':
            v = 'ū'
        if SMALL_YA in m and KASRA in m:
            v = 'ī'
            if FATHA in m and dev:                          # ātāniya: the small ya has a vowel of its own
                out.append(dev + SIGN['ī'] + 'य'); i += 1; continue
        if SHADDA in m and dev and out:
            out.append(dev + HALANT + ('-' if sun_dash else ''))
            sun_dash = False
        if glottal:
            text = ''.join(out)
            quiet = not text or text.endswith('-') or text in PREFIXES
            out.append("'" if v is None else ('' if quiet else "'") + ALONE[v])
        elif v is None:
            out.append(dev + HALANT)
        else:
            out.append(dev + SIGN[v])
        if tanween(m):
            out.append('न्')
        i += 1
    text = ''.join(out)
    return text.replace('ल्लह', 'ल्लाह') if 'لله' in flat else text


def words_of(line):
    return [w for w in line.split() if re.search('[ء-يٱ]', w)]


def main():
    lines = [l.strip() for l in open(os.path.join(DATA, 'quran', 'text-uthmani.txt'), encoding='utf-8')
             if l.strip() and not l.startswith('#')]
    surahs = json.load(open(os.path.join(DATA, 'quran', 'surahs.json'), encoding='utf-8'))
    counts = {}
    for l in open(os.path.join(DATA, 'words', 'lists', 'pronunciation-latin.txt'), encoding='utf-8'):
        key, _, t = l.rstrip('\n').partition('\t')
        if key: counts[key] = len(t.split('|'))
    rows, at = [], 0
    for s in surahs:
        for a in range(1, s['v'] + 1):
            words = words_of(lines[at]); at += 1
            if a == 1 and s['id'] not in (1, 9):
                words = words[4:]                            # the basmala the file sets before the first ayah
            said = [convert(w) for w in words]
            if (s['id'], a) in JOINED:
                j = JOINED[(s['id'], a)]
                said[j:j + 2] = [' '.join(said[j:j + 2])]
            key = f"{s['id']}:{a}"
            if len(said) != counts[key]:
                sys.exit(f'{key}: {len(said)} words, translit.txt has {counts[key]}')
            rows.append(key + '\t' + '|'.join(said))
    open(OUT, 'w', encoding='utf-8', newline='\n').write('\n'.join(rows) + '\n')
    print(len(rows), 'ayahs')


if __name__ == '__main__':
    main()
