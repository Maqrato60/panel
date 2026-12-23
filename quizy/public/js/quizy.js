import { api, bzik, h, plural, scene, show, toast } from './wspolne.js';

function account() {
  let fresh = false;
  const login = h('input', { name: 'login', autocomplete: 'username', required: true, maxlength: '20' });
  const pass = h('input', { name: 'haslo', type: 'password', required: true, autocomplete: 'current-password' });
  const err = h('p', { class: 'error', role: 'alert' });
  const title = h('h1'), send = h('button', { class: 'btn btn-big' }), swap = h('button', { type: 'button', class: 'link' });
  const draw = () => {
    title.textContent = fresh ? 'Załóż konto' : 'Zaloguj się';
    send.textContent = title.textContent;
    swap.textContent = fresh ? 'Mam już konto' : 'Nie mam konta';
    pass.autocomplete = fresh ? 'new-password' : 'current-password';
    err.textContent = '';
  };
  swap.addEventListener('click', () => { fresh = !fresh; draw(); });
  const form = h('form', { class: 'slab account' }, bzik(3), title,
    h('p', null, 'Konto jest potrzebne tylko do układania quizów. Gracze dołączają bez niego.'),
    h('label', null, 'Login', login), h('label', null, 'Hasło (przynajmniej 8 znaków)', pass), err, send, swap);
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    send.disabled = true;
    try {
      await api('POST', fresh ? '/api/konto' : '/api/logowanie', { login: login.value.trim(), password: pass.value });
      await quizy();
    } catch (x) { err.textContent = x.message; }
    send.disabled = false;
  });
  draw();
  return form;
}

export default async function quizy() {
  scene('');
  const data = await api('GET', '/api/start');
  const top = (extra) => h('header', { class: 'top' }, h('a', { class: 'logo', href: '/' }, 'Bzik'), extra);
  if (!data.login) return show(top(), account());
  const out = h('button', { class: 'btn btn-quiet', onclick: async () => { await api('POST', '/api/wylogowanie', {}); quizy(); } }, 'Wyloguj się');
  show(top(h('nav', null, h('span', null, data.login), out)),
    h('div', { class: 'page-head row' }, h('h1', null, 'Moje quizy'), h('a', { class: 'btn btn-big', href: '/edytor' }, 'Nowy quiz')),
    h('section', { class: 'slab' }, data.quizzes.length
      ? h('ul', { class: 'quiz-list' }, data.quizzes.map((q) => h('li', null,
        h('div', null, h('strong', null, q.title), h('span', null, plural(q.count, 'pytanie', 'pytania', 'pytań'))),
        h('a', { class: 'btn', href: `/nowa?quiz=${q.id}` }, 'Zagraj'),
        h('a', { class: 'btn btn-quiet', href: `/edytor?quiz=${q.id}` }, 'Edytuj'),
        h('button', { class: 'btn btn-quiet', onclick: async () => {
          if (!confirm(`Usunąć quiz „${q.title}”? Tego nie da się cofnąć.`)) return;
          try { await api('DELETE', `/api/quizy/${q.id}`); await quizy(); } catch (e) { toast(e.message); }
        } }, 'Usuń'))))
      : h('div', { class: 'empty' }, bzik(6), h('p', null, 'Nie masz jeszcze żadnego quizu. Ułóż pierwszy, wystarczy jedno pytanie.'))));
}
