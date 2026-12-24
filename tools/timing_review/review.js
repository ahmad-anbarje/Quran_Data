const byId = id => document.getElementById(id);
const says = byId('says'), wave = byId('wave'), picker = byId('recitation'), sound = new Audio();
const get = (what, asked = {}) => fetch(`api/${what}?${new URLSearchParams(asked)}`).then(answer => (answer.ok ? answer.json() : Promise.reject(new Error(answer.status))));
const HEARD_MS = 3500, NUDGE_MS = 20, WORDS = 7;

// `left` is the ayahs of each kind still to hear, `at` the place among them of the one shown, `now` that one
let quran, left = { doubtful: [], changed: [] }, kind = 'doubtful', at = 0, now = null, mark = 0, until = 0, turn = 0;

// --- the sound ---

function hear(from, to = from + HEARD_MS) {
  until = to;
  if (sound.src !== now.sound) sound.src = now.sound;
  sound.currentTime = Math.max(0, from) / 1000;
  sound.play().catch(error => { if (error.name !== 'AbortError') says.textContent = 'تعذّر تشغيل الصوت. تأكد من الاتصال.'; });
  follow();
}

// The browser's own time events come too rarely to stop between two words
function follow() {
  if (sound.currentTime * 1000 >= until && !sound.seeking) sound.pause();
  draw();
  if (!sound.paused) requestAnimationFrame(follow);
}

// --- the wave: time goes left to right, as in every sound editor ---

const placeOf = ms => (ms - now.from) / (now.to - now.from) * wave.width;

function draw() {
  if (!now) return;
  const scale = devicePixelRatio || 1, ctx = wave.getContext('2d');
  wave.width = wave.clientWidth * scale;
  wave.height = wave.clientHeight * scale;
  const { width, height } = wave, line = (ms, color, thick) => { ctx.fillStyle = color; ctx.fillRect(placeOf(ms) - thick * scale / 2, 0, thick * scale, height); };
  ctx.fillStyle = '#dcefe9';
  for (const [from, to] of now.pauses) ctx.fillRect(placeOf(from), 0, placeOf(to) - placeOf(from), height);
  ctx.fillStyle = '#5d6b67';
  // Measured from this stretch's own quiet, or a mosque's echo would fill the whole height
  const quiet = Math.min(...now.loud), room = Math.max(1, Math.max(...now.loud) - quiet);
  now.loud.forEach((db, i) => {
    const tall = Math.max(0.02, (db - quiet) / room) * height * 0.9;
    ctx.fillRect(i * width / now.loud.length, (height - tall) / 2, Math.max(1, width / now.loud.length - 0.5), tall);
  });
  line(now.was, '#9aa5a1', 2);
  line(mark, '#0f9b7f', 4);
  if (!sound.paused) line(sound.currentTime * 1000, '#c4571b', 2);
  wave.ariaValueNow = mark;
  wave.ariaValueText = `${(mark / 1000).toFixed(2)} ثانية`;
}

function moveTo(ms) {
  mark = Math.round(Math.min(now.to, Math.max(now.from, ms)));
  draw();
}

const msAt = event => {
  const { left: edge, width } = wave.getBoundingClientRect();
  return now.from + (event.clientX - edge) / width * (now.to - now.from);
};

let pressed = null;
wave.addEventListener('pointerdown', event => { pressed = event.clientX; wave.setPointerCapture(event.pointerId); });
wave.addEventListener('pointermove', event => { if (pressed !== null && Math.abs(event.clientX - pressed) > 4) { pressed = -99; moveTo(msAt(event)); } });
wave.addEventListener('pointerup', event => {
  if (pressed !== -99) {
    const ms = msAt(event), pause = now.pauses.find(([from, to]) => ms >= from && ms <= to);
    moveTo(pause ? Math.max(pause[0], pause[1] - now.lead) : ms);
  }
  pressed = null;
  hear(mark);
});
wave.addEventListener('keydown', event => {
  const step = { ArrowLeft: -NUDGE_MS, ArrowRight: NUDGE_MS }[event.key];
  if (!step) return;
  event.preventDefault();
  moveTo(mark + step * (event.shiftKey ? 10 : 1));
});
addEventListener('resize', draw);

// --- one ayah after another ---

async function show() {
  const list = left[kind], mine = ++turn;
  sound.pause();
  document.querySelectorAll('#kinds button').forEach(button => {
    button.ariaPressed = button.dataset.kind === kind;
    button.lastElementChild.textContent = left[button.dataset.kind].length;
  });
  byId('all').hidden = kind !== 'changed' || !list.length;
  byId('settle-all').textContent = `حفظ التصحيحات كلها (${list.length})`;
  at = Math.min(at, Math.max(0, list.length - 1));
  byId('one').hidden = !list.length;
  if (!list.length) { now = null; says.textContent = '✓ لا يوجد شيء هنا يحتاج إلى مراجعة.'; return; }
  // Signs for the reciter stand between the words, with no letter of their own
  const [surah, ayah] = list[at], words = n => quran.ayahs[`${surah}:${n}`].split(' ').filter(word => /[ء-ي]/.test(word));
  const looked = await get('look', { recitation: picker.value, surah, ayah });
  if (mine !== turn) return;
  now = { ...looked, surah, ayah };
  byId('about').textContent = `سورة ${quran.surahs[surah - 1]}، بداية الآية ${ayah} (${at + 1} من ${list.length})`;
  const [end, start] = [words(ayah - 1), words(ayah)];
  byId('before').textContent = (end.length > WORDS ? '… ' : '') + end.slice(-WORDS).join(' ');
  byId('after').textContent = start.slice(0, WORDS).join(' ') + (start.length > WORDS ? ' …' : '');
  byId('last').disabled = !at;
  moveTo(now.now);
}

async function settle(places) {
  const answer = await fetch('api/settle', { method: 'POST', body: JSON.stringify({ recitation: picker.value, places }) });
  if (!answer.ok) throw new Error(answer.status);
}

/** Runs what a button does with the buttons off, so that a second press does not save the next ayah unheard. */
async function run(act) {
  const buttons = document.querySelectorAll('main button, #settle-all');
  buttons.forEach(button => { button.disabled = true; });
  says.textContent = '';
  let wrong = '';
  try { await act(); } catch (error) { wrong = error.message === '400' ? 'المكان خارج الآيتين، ولم يُحفظ.' : 'تعذّر الحفظ. تأكد من أن الأداة تعمل.'; }
  buttons.forEach(button => { button.disabled = false; });
  byId('last').disabled = !at;
  if (wrong) says.textContent = wrong;
}

byId('hear-end').onclick = () => hear(mark - HEARD_MS, mark);
byId('hear-start').onclick = () => hear(mark);
byId('hear-was').onclick = () => hear(now.was);
byId('skip').onclick = () => run(() => { at = (at + 1) % left[kind].length; return show(); });
byId('last').onclick = () => run(() => { at--; return show(); });
byId('right').onclick = () => run(async () => {
  await settle([[now.surah, now.ayah, mark]]);
  left[kind].splice(at, 1);
  await show();
});
byId('settle-all').onclick = () => {
  if (!confirm(`تُحفظ ${left.changed.length} بداية كما صحّحها الفحص. هل سمعت بعضها وكانت صحيحة؟`)) return;
  run(async () => { await settle(); left.changed = []; await show(); });
};
byId('kinds').onclick = event => {
  const button = event.target.closest('button');
  if (button) { kind = button.dataset.kind; at = 0; says.textContent = ''; run(show); }
};

// --- a recitation ---

async function open() {
  const recitation = picker.value;
  localStorage.recitation = recitation;
  now = null;
  turn++;
  sound.pause();
  byId('one').hidden = byId('kinds').hidden = byId('all').hidden = true;
  for (;;) {
    const state = await get('state', { recitation });
    if (recitation !== picker.value) return;
    if (state.wrong) { says.textContent = `تعذّر الفحص: ${state.wrong}`; return; }
    if (state.done === 114) { left = state; break; }
    says.textContent = `جارٍ فحص التلاوة: ${state.done} من 114 سورة. أول مرة تأخذ دقائق.`;
    await new Promise(done => setTimeout(done, 1500));
  }
  // Heard in a mixed order, a few of them tell of the whole
  left.changed.sort((a, b) => (a[0] * 7919 + a[1] * 104729) % 1009 - (b[0] * 7919 + b[1] * 104729) % 1009);
  says.textContent = '';
  byId('kinds').hidden = false;
  kind = left.doubtful.length ? 'doubtful' : 'changed';
  at = 0;
  await show();
}

const opening = () => open().catch(() => { says.textContent = 'تعذّر الاتصال بالأداة. تأكد من أنها تعمل ثم حدّث الصفحة.'; });
picker.addEventListener('change', opening);
get('start').then(start => {
  quran = start;
  picker.append(...quran.recitations.map(one => new Option(one.nameAr + (one.noteAr ? ` (${one.noteAr})` : ''), one.id)));
  if (quran.recitations.some(one => one.id === localStorage.recitation)) picker.value = localStorage.recitation;
  return opening();
}).catch(() => { says.textContent = 'تعذّر الاتصال بالأداة.'; });
