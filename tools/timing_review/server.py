"""A page for hearing where each ayah starts in a recitation, and putting right what tools/fix_timing.py is not sure of.

  python tools/timing_review/server.py     then open http://localhost:4880

What is saved goes straight into data/recitation/timing/; `python tools/sync.py web android` takes it to the apps.
Newer timings from their source are heard beside the present ones, and approved, at http://localhost:4880/newer.html
Ayahs a person has settled are kept in heard.json, and are not asked about again. Needs ffmpeg and numpy.
"""
import json, os, sys, threading
from concurrent.futures import ProcessPoolExecutor
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import fix_timing as fix
import newer

PORT = 4880
SETTLED = os.path.join(HERE, 'heard.json')
AROUND = 6000   # ms of the recording shown on each side of a start
writing = threading.Lock()


def read(path, otherwise=None):
    if otherwise is not None and not os.path.exists(path):
        return otherwise
    with open(path, encoding='utf-8') as file:
        return json.load(file)


def write(path, value, **how):
    with open(path + '.new', 'w', encoding='utf-8', newline='') as file:
        json.dump(value, file, ensure_ascii=False, **how)
    os.replace(path + '.new', path)


def timing_path(recitation, surah):
    return os.path.join(fix.TIMING, str(surah), f'{surah:03}.{recitation}.timing.json')


def write_timing(recitation, surah, timing):
    write(timing_path(recitation, surah), timing, separators=(',', ':'))


def looked(job):
    """What the check says of one surah: the timing it proposes, the ayahs it moved, and those to hear. Kept until the file changes."""
    recitation, surah = job
    path = os.path.join(fix.KEPT, f'{recitation}_{surah:03}.found.json')
    source = timing_path(recitation, surah)
    newest = max(os.path.getmtime(source), os.path.getmtime(fix.__file__))
    if not os.path.exists(path) or os.path.getmtime(path) < newest:
        timing, changed, doubtful = fix.fixed(read(source), fix.heard(recitation, surah))
        write(path, {'timing': timing, 'changed': changed, 'doubtful': doubtful})
    return surah, read(path)


class Review:
    """The recitations being gone through; each is checked once, in the background."""

    def __init__(self):
        self.found, self.asked, self.wrong = {}, set(), {}

    def check(self, recitation):
        try:
            with ProcessPoolExecutor(4) as pool:
                for surah, one in pool.map(looked, [(recitation, n) for n in range(1, 115)]):
                    self.found.setdefault(recitation, {})[surah] = one
        except Exception as error:
            self.wrong[recitation] = str(error)
            self.asked.discard(recitation)

    def state(self, recitation):
        if recitation not in self.asked:
            self.asked.add(recitation)
            self.wrong.pop(recitation, None)
            threading.Thread(target=self.check, args=(recitation,), daemon=True).start()
        found = dict(self.found.get(recitation, {}))
        settled = set(read(SETTLED, {}).get(recitation, []))
        left = {kind: [[surah, ayah] for surah, one in sorted(found.items()) for ayah in one[kind] if f'{surah}:{ayah}' not in settled]
                for kind in ('doubtful', 'changed')}
        return {'done': len(found), 'wrong': self.wrong.get(recitation), 'settled': len(settled), **left}

    def look(self, recitation, surah, ayah):
        """What the page shows of one ayah's start: the sound around it, the pauses in it, and where it was and may be."""
        timing, new = read(timing_path(recitation, surah)), self.found[recitation][surah]['timing']
        loud = fix.heard(recitation, surah)
        was, now = timing['ayah'][ayah - 1][0], new['ayah'][ayah - 1][0]
        start = max(0, min(was, now) - AROUND) // fix.STEP * fix.STEP
        end = min(len(loud) * fix.STEP, max(was, now) + AROUND)
        return {'was': was, 'now': now, 'from': start, 'to': end, 'step': fix.STEP, 'sound': f'{fix.AUDIO}/{recitation}/{surah:03}.mp3',
                'loud': loud[start // fix.STEP:end // fix.STEP].tolist(), 'lead': fix.LEAD,
                'pauses': [one for one in fix.pauses(loud) if one[1] > start and one[0] < end]}

    def settle(self, recitation, places):
        """Puts each ayah's start of `places`, [surah, ayah, ms], in the files."""
        with writing:
            settled = read(SETTLED, {})
            done = set(settled.get(recitation, []))
            for surah in sorted({surah for surah, _, _ in places}):
                timing, found = read(timing_path(recitation, surah)), self.found[recitation][surah]
                here = sorted((ayah, ms) for one, ayah, ms in places if one == surah)
                for ayah, ms in here:
                    start_at(timing, found['timing'], ayah, ms)
                for ayah, ms in here:
                    move_words(timing, found['timing'], ayah, f'{surah}:{ayah - 1}' in done)
                    done.add(f'{surah}:{ayah}')
                write_timing(recitation, surah, timing)
            settled[recitation] = sorted(done, key=lambda one: [int(n) for n in one.split(':')])
            write(SETTLED, settled, indent=1)


def said(timing, ayah):
    """An ayah's words as [ms in the recording, word]."""
    start, words = timing['ayah'][ayah - 1][0], timing['word'][ayah - 1]
    return [[start + ms, word] for ms, word in zip(words[::2], words[1::2])]


def start_at(timing, proposed, ayah, ms):
    """Starts an ayah at `ms`, the one before it ending there."""
    (before, one), (its_before, its_one) = (at['ayah'][ayah - 2:ayah] for at in (timing, proposed))
    if not its_before[0] < ms < its_one[1]:
        raise ValueError('outside')
    # In a run timed far off, a short neighbour not yet settled may still lie wholly on the wrong side
    if before[0] >= ms:
        before[0] = its_before[0]
    if one[1] <= ms:
        one[1] = its_one[1]
    one[0], before[1] = ms, max(before[0] + 1, ms - fix.LEAD)


def move_words(timing, proposed, ayah, before_is_settled):
    """The words of a settled ayah, and of the one before it, go where the check had them; and farther where a person moved the start far."""
    start, end = timing['ayah'][ayah - 1]
    words, moved = said(proposed, ayah), start - proposed['ayah'][ayah - 1][0]
    if abs(moved) > fix.NEAR:
        first = words[0][0]
        words = [[at + moved * max(0, end - at) / max(1, end - first), word] for at, word in words]
    put_words(timing, proposed, ayah, words)
    if not before_is_settled:
        put_words(timing, proposed, ayah - 1, said(proposed, ayah - 1))


def put_words(timing, proposed, ayah, words):
    start, were = timing['ayah'][ayah - 1][0], proposed['word'][ayah - 1][::2]
    # A few files time a word before its ayah's start, which is no fault of this change
    timing['word'][ayah - 1] = [part for (at, word), was in zip(words, were) for part in (max(min(0, was), round(at - start)), word)]


review = Review()


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=HERE, **kwargs)

    def send(self, value, status=200):
        body = json.dumps(value, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def end_headers(self):
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def do_GET(self):
        url = urlparse(self.path)
        asked = {key: value[0] for key, value in parse_qs(url.query).items()}
        if url.path == '/api/start':
            data = os.path.join(fix.HOME, 'data')
            ayahs = {}
            with open(os.path.join(data, 'quran', 'text-simple.txt'), encoding='utf-8') as file:
                for line in file:
                    parts = line.strip().split('|')
                    if len(parts) == 3:
                        ayahs[f'{parts[0]}:{parts[1]}'] = parts[2]
            return self.send({'recitations': read(os.path.join(data, 'recitation', 'recitations.json'))['recitations'], 'ayahs': ayahs,
                              'surahs': [one['name'] for one in read(os.path.join(data, 'quran', 'surahs.json'))]})
        if url.path.startswith('/api/newer/'):
            return self.send(self.newer(url.path.rsplit('/', 1)[1], asked))
        if url.path == '/api/state':
            return self.send(review.state(asked['recitation']))
        if url.path == '/api/look':
            return self.send(review.look(asked['recitation'], int(asked['surah']), int(asked['ayah'])))
        super().do_GET()

    def newer(self, what, asked):
        if what == 'start':
            data = os.path.join(fix.HOME, 'data')
            waiting = newer.waiting()
            return {'recitations': [one for one in read(os.path.join(data, 'recitation', 'recitations.json'))['recitations'] if one['id'] in waiting],
                    'surahs': [one['name'] for one in read(os.path.join(data, 'quran', 'surahs.json'))]}
        if what == 'compare':
            return {'places': newer.compared(asked['recitation']), 'kept': newer.kept(asked['recitation'])}
        return newer.look(asked['recitation'], int(asked['surah']), int(asked['ayah']))

    def do_POST(self):
        # Another site open in the browser must not write here
        if self.headers.get('Origin') not in (f'http://localhost:{PORT}', f'http://127.0.0.1:{PORT}') or self.path not in ('/api/settle', '/api/newer/keep', '/api/newer/take'):
            return self.send({}, 403)
        asked = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        if self.path != '/api/settle':
            if asked['recitation'] not in newer.waiting():
                return self.send({}, 400)
            with writing:
                if self.path.endswith('keep'):
                    newer.keep(asked['recitation'], asked['surah'], asked['ayah'], asked['on'])
                else:
                    newer.take(asked['recitation'])
            return self.send({})
        places = asked.get('places')
        if places is None:
            left = review.state(asked['recitation'])['changed']
            places = [[surah, ayah, review.found[asked['recitation']][surah]['timing']['ayah'][ayah - 1][0]] for surah, ayah in left]
        try:
            review.settle(asked['recitation'], places)
        except ValueError:
            return self.send({}, 400)
        self.send({'settled': len(places)})

    def log_message(self, *_):
        pass


if __name__ == '__main__':
    print(f'http://localhost:{PORT}')
    ThreadingHTTPServer(('127.0.0.1', PORT), Handler).serve_forever()
