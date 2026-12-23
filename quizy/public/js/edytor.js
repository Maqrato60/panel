import { api, h, scene, shape, shapeName, show, toast } from './wspolne.js';

export default async function edytor(params) {
  scene('');
  const start = await api('GET', '/api/start');
  if (!start.login) { location.replace('/quizy'); return; }
  let id = params.get('quiz');
  const quiz = id ? await api('GET', `/api/quizy/${id}`) : { title: '', questions: [] };
  let dirty = false;
  window.addEventListener('beforeunload', (e) => { if (dirty) e.preventDefault(); });

  const title = h('input', { class: 'title-input', maxlength: '80', placeholder: 'Tytuł quizu', 'aria-label': 'Tytuł quizu' });
  title.value = quiz.title;
  const list = h('ol', { class: 'questions' });
  const err = h('p', { class: 'error', role: 'alert' });

  const renumber = () => [...list.children].forEach((li, i) => { li.querySelector('h2').textContent = `Pytanie ${i + 1}`; });

  function card(q) {
    const text = h('textarea', { rows: '2', maxlength: '200', placeholder: 'Treść pytania', 'aria-label': 'Treść pytania', 'data-f': 'text' });
    text.value = q?.text ?? '';
    const time = h('select', { 'data-f': 'time' }, [10, 20, 30, 60].map((s) => h('option', { value: String(s), selected: s === (q?.time ?? 20) }, `${s} s`)));
    const move = (d) => {
      const other = d < 0 ? li.previousElementSibling : li.nextElementSibling;
      if (!other) return;
      if (d < 0) other.before(li); else other.after(li);
      dirty = true; renumber();
    };
    const li = h('li', { class: 'slab question' },
      h('div', { class: 'question-head' }, h('h2'), h('label', { class: 'inline' }, 'Czas', time),
        h('button', { type: 'button', class: 'btn btn-quiet', onclick: () => move(-1) }, 'Wyżej'),
        h('button', { type: 'button', class: 'btn btn-quiet', onclick: () => move(1) }, 'Niżej'),
        h('button', { type: 'button', class: 'btn btn-quiet', onclick: () => { li.remove(); if (!list.children.length) add(); dirty = true; renumber(); } }, 'Usuń')),
      text,
      h('div', { class: 'edit-answers' }, [0, 1, 2, 3].map((i) => {
        const a = q?.answers[i];
        const field = h('input', { maxlength: '80', placeholder: i < 2 ? `Odpowiedź ${i + 1}` : 'Odpowiedź (możesz pominąć)', 'aria-label': `Odpowiedź ${i + 1}, ${shapeName(i)}` });
        field.value = a?.text ?? '';
        return h('div', { class: `edit-answer a${i}` }, shape(i), field,
          h('label', { class: 'right-toggle' }, h('input', { type: 'checkbox', checked: a?.correct === true }), h('span', null, 'Dobra')));
      })));
    return li;
  }
  const add = (q) => { const c = card(q); list.append(c); renumber(); return c; };
  if (quiz.questions.length) quiz.questions.forEach(add); else add();

  const read = () => ({
    title: title.value,
    questions: [...list.children].map((li) => ({
      text: li.querySelector('[data-f=text]').value,
      time: Number(li.querySelector('[data-f=time]').value),
      answers: [...li.querySelectorAll('.edit-answer')].map((a) => ({ text: a.querySelector('input:not([type])').value, correct: a.querySelector('[type=checkbox]').checked })),
    })),
  });
  const save = h('button', { class: 'btn btn-big' }, 'Zapisz quiz');
  const form = h('form', { class: 'editor' }, title, list,
    h('button', { type: 'button', class: 'btn btn-wide', onclick: () => { if (list.children.length >= 50) return toast('Quiz może mieć najwyżej 50 pytań.'); dirty = true; add().querySelector('textarea').focus(); } }, 'Dodaj pytanie'),
    h('div', { class: 'save-bar' }, err, save));
  form.addEventListener('input', () => { dirty = true; err.textContent = ''; });
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    save.disabled = true;
    try {
      const r = id ? await api('PUT', `/api/quizy/${id}`, read()) : await api('POST', '/api/quizy', read());
      id = r.id;
      dirty = false;
      location.href = '/quizy';
    } catch (x) { err.textContent = x.message; save.disabled = false; }
  });
  show(h('header', { class: 'top' }, h('a', { class: 'logo', href: '/' }, 'Bzik'), h('nav', null, h('a', { class: 'btn btn-quiet', href: '/quizy' }, 'Moje quizy'))), form);
  if (!quiz.title) title.focus();
}
