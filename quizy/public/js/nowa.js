import { api, h, modeArt, MODES, scene, show, toast } from './wspolne.js';

export default async function nowa(params) {
  const data = await api('GET', '/api/start');
  const quiz = [...data.quizzes, ...data.samples].find((q) => q.id === params.get('quiz'));
  if (!quiz) throw new Error('Nie ma takiego quizu albo wylogowało Cię z konta.');
  const time = h('fieldset', { class: 'chips' }, h('legend', null, 'Jak długo gracie?'),
    [3, 5, 7, 10].map((m) => h('label', null, h('input', { type: 'radio', name: 'minuty', value: String(m), checked: m === 5 }), h('span', null, `${m} min`))));
  const modes = h('fieldset', { class: 'modes' }, h('legend', { class: 'sr' }, 'Tryb gry'),
    Object.entries(MODES).map(([id, m], i) => h('label', { class: 'mode', 'data-mode': id },
      h('input', { type: 'radio', name: 'tryb', value: id, checked: i === 0 }),
      h('span', { class: 'mode-card' }, modeArt(id), h('strong', null, m.name), h('span', null, m.about)))));
  const form = h('form', { class: 'setup' }, modes, h('div', { class: 'setup-foot' }, time, h('button', { class: 'btn btn-big' }, 'Otwórz pokój')));
  const pick = () => { const m = form.elements.tryb.value; scene(m); time.classList.toggle('hidden', !!MODES[m].sync); };
  form.addEventListener('change', pick);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const btn = form.querySelector('button');
    btn.disabled = true;
    try {
      const room = await api('POST', '/api/pokoje', { quiz: quiz.id, mode: form.elements.tryb.value, minutes: Number(form.elements.minuty.value) });
      sessionStorage.setItem('bzik-host', JSON.stringify(room));
      location.href = '/host';
    } catch (err) { toast(err.message); btn.disabled = false; }
  });
  show(h('header', { class: 'top' }, h('a', { class: 'logo', href: '/' }, 'Bzik')),
    h('div', { class: 'page-head' }, h('h1', null, 'W co gracie?'), h('p', null, `Quiz: ${quiz.title}`)), form);
  pick();
}
