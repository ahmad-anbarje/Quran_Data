"""Moves the places where one ayah gives way to the next into the reciter's own pauses, where a timing file has them inside the voice.

  python tools/fix_timing.py <recitation> [surah ...]           say what would change
  python tools/fix_timing.py --write <recitation> [surah ...]   change data/recitation/timing/
  --heard <folder>   where each recording's loudness is kept once measured (default: .heard/, not in git)

A pause is taken for a boundary only where the next ayah's first word is timed close to its end. Where a whole run of
ayahs is timed early or late together, their words move with them. What is left in doubt is listed, for a person to hear.
Needs ffmpeg and numpy.
"""
import argparse, json, os, subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

HOME = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TIMING = os.path.join(HOME, 'data', 'recitation', 'timing')
AUDIO = 'https://audio.readqurantoday.com'
STEP = 20            # ms a loudness reading covers
LEAST_PAUSE = 80     # ms
WIDE = 6000          # ms a first word may lie from its pause
LATE = 140           # ms after the voice starts that a first word is usually timed
NEAR = 450           # ms from that within which the words need no moving
LEAD = 200           # ms of the pause an ayah starts with, and the gap the files keep before it


def heard(recitation, surah, kept):
    """The recording's loudness in dB, one reading each STEP."""
    path = os.path.join(kept, f'{recitation}_{surah:03}.npy')
    if not os.path.exists(path):
        done = subprocess.run(['ffmpeg', '-v', 'error', '-i', f'{AUDIO}/{recitation}/{surah:03}.mp3', '-f', 's16le', '-ac', '1', '-ar', '8000', '-'],
                              capture_output=True, check=True)
        wave = np.frombuffer(done.stdout, '<i2').astype(np.float32)
        n = 8 * STEP
        wave = wave[:len(wave) // n * n].reshape(-1, n)
        os.makedirs(kept, exist_ok=True)
        np.save(path, (10 * np.log10(np.maximum(1, (wave ** 2).mean(1)) / 32768 ** 2)).astype(np.int8))
    return np.load(path).astype(float)


def pauses(loud):
    """Stretches well under the voice around them, as (start, end) in ms."""
    block = 5000 // STEP
    voice = [np.percentile(loud[max(0, i - block):i + 2 * block], 80) for i in range(0, len(loud), block)]
    quiet = loud < np.repeat(voice, block)[:len(loud)] - 10
    edges = np.flatnonzero(np.diff(np.r_[0, quiet.astype(int), 0]))
    return [(int(a) * STEP, int(b) * STEP) for a, b in zip(edges[::2], edges[1::2]) if (b - a) * STEP >= LEAST_PAUSE]


def matched(timing, found):
    """For each ayah after the first, how far its first word is timed from the voice's start after a pause, and that pause:
    the cheapest path along the surah, on which long pauses and an even distance cost least. None where no pause fits."""
    ends = np.array([end for _, end in found])
    trail, dists, costs = [], [0.], [0.]
    for (start, _), words in list(zip(timing['ayah'], timing['word']))[1:]:
        word = start + words[0]
        near = [(int(ends[j]) - word, found[j]) for j in np.flatnonzero(np.abs(ends - word) < WIDE)]
        options, into, cost = [], [], []
        for far, pause in near:
            ways = [c + min(2.5, abs(far - d) / 300) for c, d in zip(costs, dists)]
            best = int(np.argmin(ways))
            into.append(best)
            cost.append(ways[best] + 1.2 * np.exp((pause[0] - pause[1]) / 250) + min(.6, abs(far) / 10000))
            options.append((far, pause))
        best = int(np.argmin(costs))
        options.append((None, None))
        into.append(best)
        cost.append(costs[best] + 2.8)
        trail.append((options, into))
        dists, costs = [far if far is not None else dists[best] for far, _ in options], cost
    at, path = int(np.argmin(costs)), []
    for options, into in reversed(trail):
        path.append(options[at])
        at = into[at]
    return path[::-1]


def moved_together(path):
    """Which boundaries lie in a run of three or more timed equally far off, so that it is the words that are wrong."""
    off = [None if far is None else far + LATE for far, _ in path]
    run, out = [], set()
    for i, far in enumerate(off + [0]):
        if far is None:
            continue
        if abs(far) > NEAR and (not run or abs(far - off[run[-1]]) < 1200 and far * off[run[-1]] > 0):
            run.append(i)
            continue
        if len(run) >= 3:
            out |= set(range(run[0], run[-1] + 1))
        run = [i] if abs(far) > NEAR else []
    return out


def between(path, i, word, found):
    """The pause for an ayah with none of its own, in a run timed far off: where its neighbours' distance puts it."""
    before = next(far for far, _ in reversed(path[:i]) if far is not None)
    after = next(far for far, _ in path[i + 1:] if far is not None)
    due = word + (before + after) / 2
    pause = min(found, key=lambda one: abs(one[1] - due))
    return (pause[1] - word, pause) if abs(pause[1] - due) < 2 * NEAR else (None, None)


def fixed(timing, loud):
    """The timing with its boundaries in the pauses, what was changed, and the ayahs whose start a person should hear."""
    found = pauses(loud)
    path, ayahs = matched(timing, found), [list(one) for one in timing['ayah']]
    together, changed, doubtful = moved_together(path), [], []
    for i in sorted(together):
        if path[i][0] is None:
            path[i] = between(path, i, ayahs[i + 1][0] + timing['word'][i + 1][0], found)
    together = {i for i in together if path[i][0] is not None}
    off = [0] * (len(ayahs) + 1)
    for i, (far, pause) in enumerate(path):
        ayah, start = i + 2, ayahs[i + 1][0]
        inside = any(a - STEP <= start <= b + STEP for a, b in found)
        sure = far is not None and (abs(far + LATE) <= NEAR and pause[1] - pause[0] >= 2 * LEAST_PAUSE or i in together)
        if i in together:
            off[i + 1] = far + LATE
        if inside and i not in together:
            continue
        if not sure:
            doubtful.append(ayah)
            continue
        begin = max(pause[0], pause[1] - LEAD)
        ayahs[i + 1][0], ayahs[i][1] = begin, max(pause[0], begin - LEAD)
        changed.append(ayah)
    # The last run reaches the surah's end
    off[-1] = off[-2]
    words = []
    for i, steps in enumerate(timing['word']):
        old, new = timing['ayah'][i], ayahs[i]
        span, out = max(1, old[1] - old[0]), []
        ends = off[i + 1] if off[i] else 0
        for ms, word in zip(steps[::2], steps[1::2]):
            shift = off[i] + (ends - off[i]) * min(1, max(0, ms / span))
            out += [max(0, round(old[0] + ms + shift - new[0])), word]
        words.append(out)
    return {**timing, 'ayah': ayahs, 'word': words}, changed, doubtful


def main():
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument('recitation')
    ask.add_argument('surahs', nargs='*', type=int)
    ask.add_argument('--write', action='store_true')
    ask.add_argument('--heard', default=os.path.join(HOME, '.heard'))
    args = ask.parse_args()

    def one(surah):
        path = os.path.join(TIMING, str(surah), f'{surah:03}.{args.recitation}.timing.json')
        with open(path, encoding='utf-8') as file:
            timing = json.load(file)
        new, changed, doubtful = fixed(timing, heard(args.recitation, surah, args.heard))
        if args.write and changed:
            with open(path, 'w', encoding='utf-8', newline='') as file:
                json.dump(new, file, ensure_ascii=False, separators=(',', ':'))
        return surah, changed, doubtful

    with ThreadPoolExecutor(4) as pool:
        done = list(pool.map(one, args.surahs or range(1, 115)))
    for surah, changed, doubtful in done:
        if changed or doubtful:
            print(f'{surah}: moved {len(changed)}' + (f', to hear: {", ".join(map(str, doubtful))}' if doubtful else ''))
    print(f'{args.recitation}: moved {sum(len(c) for _, c, _ in done)}, to hear {sum(len(d) for _, _, d in done)}')


if __name__ == '__main__':
    main()
