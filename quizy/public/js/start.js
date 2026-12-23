import { api, bzik, h, plural, scene, show } from './wspolne.js';

export default async function start() {
  scene('');
  const data = await api('GET', '/api/start');
  const input = h('input', { id: 'kod', name: 'kod', class: 'code-input', inputmode: 'numeric', autocomplete: 'off', placeholder: '000000', maxlength: '7', required: true, 'aria-label': 'Kod gry' });
  input.addEventListener('input', () => { input.value = input.value.replace(/\D/g, '').slice(0, 6); });
  show(
    h('header', { class: 'top' },
      h('a', { class: 'logo', href: '/' }, 'Bzik'),
      h('nav', null, h('a', { class: 'btn btn-quiet', href: '/quizy' }, data.login ? 'Moje quizy' : 'Zaloguj się'))),
    h('section', { class: 'hero' },
      h('div', { class: 'hero-main' },
        h('h1', null, 'Wpisz kod i\u00a0graj'),
        h('form', { action: '/gra', class: 'code-form' }, input, h('button', { class: 'btn btn-big' }, 'Dołącz')),
        h('p', null, 'Kod widać na ekranie osoby, która prowadzi grę.')),
      h('div', { class: 'comb', 'aria-hidden': 'true' }, [1, 6, 7, 0, 5, 9, 2].map((i) => bzik(i)))),
    h('section', { class: 'slab' },
      h('h2', null, 'Poprowadź grę'),
      h('p', null, 'Wybierz quiz, a potem jeden z dziesięciu trybów. W gotowe zagrasz bez konta.'),
      h('ul', { class: 'quiz-list' }, [...data.quizzes, ...data.samples].map((q) => h('li', null,
        h('div', null, h('strong', null, q.title), h('span', null, plural(q.count, 'pytanie', 'pytania', 'pytań'))),
        h('a', { class: 'btn', href: `/nowa?quiz=${q.id}`, 'aria-label': `Zagraj: ${q.title}` }, 'Zagraj')))),
      h('p', null, h('a', { href: data.login ? '/edytor' : '/quizy' }, 'Ułóż własny quiz'))),
  );
}
