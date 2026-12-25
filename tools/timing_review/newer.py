"""Newer timings from their source, waiting in .new/<recitation>/, beside the ones shipped: what differs, and taking them.

The website's scripts/fetch-qul-timing.js puts them there. Nothing is written before a person approves a whole recitation,
less the ayahs they chose to keep as they are.
"""
import json, os, re, shutil
from functools import lru_cache

import fix_timing as fix

NEW = os.path.join(fix.HOME, '.new')
MOVED = 300     # ms an ayah's start or a word may differ before it is worth hearing
AFTER = 700     # ms heard past an ayah's end


def read(path):
    with open(path, encoding='utf-8') as file:
        return json.load(file)


def write(path, value):
    with open(path + '.part', 'w', encoding='utf-8', newline='') as file:
        json.dump(value, file, ensure_ascii=False, separators=(',', ':'))
    os.replace(path + '.part', path)


def ours(recitation, surah):
    return os.path.join(fix.TIMING, str(surah), f'{surah:03}.{recitation}.timing.json')


def theirs(recitation, surah):
    return os.path.join(NEW, recitation, f'{surah:03}.json')


def kept_path(recitation):
    return os.path.join(NEW, recitation, 'kept.json')


def waiting():
    """The recitations with newer timings to look at."""
    return sorted(name for name in os.listdir(NEW) if os.path.exists(theirs(name, 114))) if os.path.isdir(NEW) else []


@lru_cache(1)
def ayahs():
    """Every ayah's words by surah, the signs that stand between words left out."""
    data = os.path.join(fix.HOME, 'data', 'quran')
    with open(os.path.join(data, 'text-uthmani.txt'), encoding='utf-8') as file:
        lines = iter(file.read().splitlines())
    return [[[word for word in next(lines).split(' ') if re.search('[ء-يٱ]', word)] for _ in range(one['v'])]
            for one in read(os.path.join(data, 'surahs.json'))]


def lit(steps):
    """The words in the order they light, one said twice in a row lighting once."""
    words = steps[1::2]
    return [word for i, word in enumerate(words) if not i or word != words[i - 1]]


def kind_of(now, new, i, dips):
    """How an ayah differs, the plainest difference first; None where it hardly does."""
    a, b = now['word'][i], new['word'][i]
    if set(a[1::2]) - set(b[1::2]):
        return 'short'
    if a[-1] != max(a[1::2]):
        return 'last'
    begins = [one['ayah'][i][0] for one in (now, new)]
    in_pause = [any(start - fix.STEP <= at <= end + fix.STEP for start, end in dips) for at in begins]
    if i and in_pause[0] and not in_pause[1]:
        return 'doubt'
    if lit(a) != lit(b):
        return 'order'
    if abs(begins[0] - begins[1]) > MOVED:
        return 'start'
    return None


@lru_cache(8)
def compared(recitation):
    """The ayahs that differ, by kind, as [surah, ayah]."""
    out = {kind: [] for kind in ('last', 'doubt', 'order', 'start', 'short')}
    for surah in range(1, 115):
        now, new = read(ours(recitation, surah)), read(theirs(recitation, surah))
        dips = fix.pauses(fix.heard(recitation, surah), fix.SHALLOW)
        for i in range(len(now['ayah'])):
            kind = kind_of(now, new, i, dips)
            if kind:
                out[kind].append([surah, i + 1])
    # Heard in a mixed order, a few of a kind tell of the whole
    for places in out.values():
        places.sort(key=lambda one: (one[0] * 7919 + one[1] * 104729) % 1009)
    return out


def kept(recitation):
    """The ayahs to stay as they are: those a person chose, and those the newer timing has too few words for."""
    chosen = read(kept_path(recitation)) if os.path.exists(kept_path(recitation)) else []
    return chosen + [one for one in compared(recitation)['short'] if one not in chosen]


def keep(recitation, surah, ayah, on):
    chosen = [one for one in kept(recitation) if one != [surah, ayah]]
    write(kept_path(recitation), chosen + ([[surah, ayah]] if on else []))


def look(recitation, surah, ayah):
    """One ayah both ways: when each of its words lights, in the recording's own time."""
    def way(path):
        timing = read(path)
        start, end = timing['ayah'][ayah - 1]
        steps = timing['word'][ayah - 1]
        return {'start': start, 'end': end, 'steps': [[start + ms, word] for ms, word in zip(steps[::2], steps[1::2])]}
    now, new = way(ours(recitation, surah)), way(theirs(recitation, surah))
    return {'now': now, 'new': new, 'words': words_of(surah, ayah), 'sound': f'{fix.AUDIO}/{recitation}/{surah:03}.mp3',
            'from': min(now['start'], new['start']), 'to': max(now['end'], new['end']) + AFTER}


def words_of(surah, ayah):
    words = ayahs()[surah - 1][ayah - 1]
    # The text writes the basmala before a surah's first ayah, and it is not timed
    if ayah == 1 and surah not in (1, 9):
        words = words[4:]
    # إل ياسين is two words timed as one
    return words[:2] + [' '.join(words[2:])] if (surah, ayah) == (37, 130) else words


def merged(now, new, stay):
    """The newer timing with the ayahs of `stay` as they were, and no ayah running into the next."""
    ayah = [list(now['ayah'][i] if i + 1 in stay else one) for i, one in enumerate(new['ayah'])]
    word = [now['word'][i] if i + 1 in stay else one for i, one in enumerate(new['word'])]
    for before, one in zip(ayah, ayah[1:]):
        before[1] = min(before[1], one[0])
    if any(end <= start for start, end in ayah):
        raise ValueError('an ayah kept does not fit between the newer ones')
    return {**new, 'opening': ayah[0][0], 'ayah': ayah, 'word': word}


def take(recitation):
    """Puts a recitation's newer timings in the data; all of them, or none where one is wrong."""
    stay = kept(recitation)
    made = {surah: merged(read(ours(recitation, surah)), read(theirs(recitation, surah)), {ayah for one, ayah in stay if one == surah})
            for surah in range(1, 115)}
    for surah, timing in made.items():
        write(ours(recitation, surah), timing)
    done = os.path.join(NEW, 'taken', recitation)
    shutil.rmtree(done, ignore_errors=True)
    shutil.move(os.path.join(NEW, recitation), done)
    compared.cache_clear()
