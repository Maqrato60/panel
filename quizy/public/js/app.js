import { h, show, toast } from './wspolne.js';

const pages = { '/': './start.js', '/gra': './gracz.js', '/host': './host.js', '/nowa': './nowa.js', '/quizy': './quizy.js', '/edytor': './edytor.js' };
try {
  const page = await import(pages[location.pathname] ?? pages['/']);
  await page.default(new URLSearchParams(location.search));
} catch (e) {
  console.error(e);
  show(h('section', { class: 'slab center' }, h('h1', null, 'Nie udało się wczytać strony'), h('p', null, e.message), h('a', { class: 'btn', href: '/' }, 'Wróć na start')));
}
