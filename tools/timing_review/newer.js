const byId = id => document.getElementById(id);
const says = byId('says'), picker = byId('recitation'), sound = new Audio();
const get = (what, asked = {}) => fetch(`api/newer/${what}?${new URLSearchParams(asked)}`).then(answer => (answer.ok ? answer.json() : Promise.reject(new Error(answer.status))));
const post = (what, asked) => fetch(`api/newer/${what}`, { method: 'POST', body: JSON.stringify(asked) }).then(answer => { if (!answer.ok) throw new Error(answer.status); });
const END_MS = 5000;

const KINDS = {
  last: ['آخر كلمة', 'في الحالي ترجع الإضاءة في آخر الآية إلى كلمة سابقة.'],
  doubt: ['اسمعها', 'بداية الآية في الجديد ليست داخل سكتة، والحالي بدايته في سكتة. اسمعها وقرّر.'],
  order: ['ترتيب الكلمات', 'الكلمات تُضاء بترتيب مختلف، وغالبًا لأن القارئ أعاد كلمات.'],
  start: ['بداية الآية', 'الآية تبدأ في وقت مختلف.'],
  short: ['ناقصة في الجديد', 'الجديد تنقصه كلمات هنا، فيبقى الحالي وحده.'],
};

// `places` is the differing ayahs of each kind, `kept` those that stay as they are, `now` the one shown
let start, places = {}, kept = new Set(), kind = 'last', at = 0, now = null, until = 0, turn = 0;
const refOf = (surah, ayah) => `${surah}:${ayah}`;
const nameOf = () => picker.selectedOptions[0].textContent;

// --- the sound, and the word lit both ways ---

function hear(from) {
  until = now.to;
  if (sound.src !== now.sound) sound.src = now.sound;
  sound.currentTime = Math.max(0, from) / 1000;
  sound.play().catch(error => { if (error.name !== 'AbortError') says.textContent = 'تعذّر تشغيل الصوت. تأكد من الاتصال.'; });
  follow();
}

function follow() {
  if (sound.currentTime * 1000 >= until && !sound.seeking) sound.pause();
  light();
  byId('play').textContent = sound.paused ? 'تشغيل الآية' : 'إيقاف';
  if (!sound.paused) requestAnimationFrame(follow);
}

function light() {
  if (!now) return;
  const ms = sound.currentTime * 1000, words = {};
  for (const way of document.querySelectorAll('.way')) {
    const { start, steps } = now[way.dataset.way];
    // As the site does: a word stays lit until the next one, and nothing is lit before the ayah starts
    const word = sound.paused || ms < start ? -1 : (steps.findLast(([from]) => from <= ms) || steps[0])[1];
    words[way.dataset.way] = word;
    way.querySelectorAll('.words span').forEach((span, i) => span.classList.toggle('lit', i === word));
  }
  document.querySelector('[data-way=now]').classList.toggle('differs', words.now !== words.new);
}

// --- one ayah after another ---

function showKinds() {
  byId('kinds').replaceChildren(...Object.keys(KINDS).filter(one => places[one].length).map(one => {
    const button = document.createElement('button'), count = document.createElement('b');
    button.type = 'button';
    button.ariaPressed = one === kind;
    count.textContent = places[one].length;
    button.append(`${KINDS[one][0]} `, count);
    button.onclick = () => { kind = one; at = 0; showKinds(); run(show); };
    return button;
  }));
  const all = Object.values(places).flat().length;
  byId('sum').textContent = `يتغيّر بوضوح ${(all - kept.size).toLocaleString('en')} آية، ويبقى الحالي في ${kept.size}. الباقي فرقه أقل من ثلث ثانية. اسمع بعض الآيات من كل نوع قبل أن تعتمد.`;
  byId('take').textContent = `اعتماد الجديد: ${nameOf()}`;
}

async function show() {
  const [surah, ayah] = places[kind][at], mine = ++turn;
  sound.pause();
  const looked = await get('look', { recitation: picker.value, surah, ayah });
  if (mine !== turn) return;
  now = { ...looked, surah, ayah };
  byId('about').textContent = `سورة ${start.surahs[surah - 1]}، الآية ${ayah} (${at + 1} من ${places[kind].length})`;
  byId('why').textContent = KINDS[kind][1];
  document.querySelectorAll('.words').forEach(line => line.replaceChildren(...now.words.flatMap(word => {
    const span = document.createElement('span');
    span.textContent = word;
    return [span, ' '];
  })));
  byId('keep').checked = kept.has(refOf(surah, ayah));
  byId('keep').disabled = kind === 'short';
  byId('last').disabled = !at;
  byId('next').disabled = at === places[kind].length - 1;
  light();
}

/** Runs what a button does, and says so where it fails. */
async function run(act) {
  says.textContent = '';
  try { await act(); } catch { says.textContent = 'تعذّر ذلك. تأكد من أن الأداة تعمل، ثم حدّث الصفحة.'; }
}

byId('play').onclick = () => (sound.paused ? hear(now.from) : sound.pause());
byId('play-end').onclick = () => hear(Math.max(now.from, now.to - END_MS));
byId('last').onclick = () => run(() => { at--; return show(); });
byId('next').onclick = () => run(() => { at++; return show(); });
byId('keep').onchange = event => run(async () => {
  const { surah, ayah } = now, on = event.target.checked;
  try { await post('keep', { recitation: picker.value, surah, ayah, on }); } catch (error) { event.target.checked = !on; throw error; }
  kept[on ? 'add' : 'delete'](refOf(surah, ayah));
  showKinds();
});
byId('take').onclick = () => {
  if (!confirm(`يُحفظ التوقيت الجديد لتلاوة ${nameOf()} كلها. هل سمعت بعض الآيات وكانت صحيحة؟`)) return;
  run(async () => {
    byId('take').disabled = true;
    try { await post('take', { recitation: picker.value }); } finally { byId('take').disabled = false; }
    const name = nameOf();
    picker.selectedOptions[0].remove();
    await open();
    says.textContent = `✓ حُفظ التوقيت الجديد: ${name}. ${says.textContent}`;
  });
};

// --- a recitation ---

async function open() {
  const recitation = picker.value;
  now = null;
  turn++;
  sound.pause();
  byId('one').hidden = byId('kinds').hidden = byId('all').hidden = true;
  if (!recitation) { says.textContent = 'لا يوجد توقيت جديد ينتظر الاعتماد.'; return; }
  says.textContent = 'جارٍ المقارنة…';
  const found = await get('compare', { recitation });
  if (recitation !== picker.value) return;
  places = found.places;
  kept = new Set(found.kept.map(one => refOf(...one)));
  kind = Object.keys(KINDS).find(one => places[one].length) || 'last';
  at = 0;
  showKinds();
  if (places[kind].length) await show();
  says.textContent = places[kind].length ? '' : 'لا فرق يُسمع بين الحالي والجديد.';
  byId('one').hidden = !places[kind].length;
  byId('kinds').hidden = byId('all').hidden = false;
}

picker.addEventListener('change', () => run(open));
run(async () => {
  start = await get('start');
  picker.append(...start.recitations.map(one => new Option(one.nameAr + (one.noteAr ? ` (${one.noteAr})` : ''), one.id)));
  await open();
});
