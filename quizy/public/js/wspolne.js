import { AVATARS, avatarName, coinMarkup, emblemMarkup, heartMarkup, modeMarkup } from './grafika.js';
export { AVATARS };

// Wspólne klocki interfejsu. Tekst od ludzi zawsze trafia do DOM jako tekst, nigdy jako HTML.
export function h(tag, props, ...kids) {
  const node = document.createElement(tag);
  for (const [k, v] of Object.entries(props ?? {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) node.addEventListener(k.slice(2), v);
    else if (k === 'class') node.className = v;
    else if (k === 'vars') for (const [n, x] of Object.entries(v)) node.style.setProperty(`--${n}`, x);
    else if (k in node && typeof v !== 'string') node[k] = v;
    else node.setAttribute(k, v === true ? '' : v);
  }
  node.append(...kids.flat(3).filter((x) => x != null && x !== false));
  return node;
}

export function svg(markup, label) {
  const t = document.createElement('template');
  t.innerHTML = markup;
  const node = t.content.firstElementChild;
  if (label) { node.setAttribute('role', 'img'); node.setAttribute('aria-label', label); } else node.setAttribute('aria-hidden', 'true');
  return node;
}

export const app = document.getElementById('app');
export const show = (...nodes) => app.replaceChildren(...nodes.flat(3).filter(Boolean));
export const scene = (mode) => { document.body.dataset.mode = mode ?? ''; };

export function toast(text) {
  const node = h('div', { class: 'toast' }, text);
  document.getElementById('toasts').append(node);
  setTimeout(() => node.remove(), 4000);
}

export async function api(method, path, body) {
  let res;
  try {
    res = await fetch(path, { method, headers: body ? { 'content-type': 'application/json' } : {}, body: body && JSON.stringify(body) });
  } catch { throw new Error('Brak połączenia z serwerem. Sprawdź internet.'); }
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw Object.assign(new Error(data.error ?? 'Coś się zepsuło.'), { status: res.status });
  return data;
}

// Połączenie, które samo wraca po zerwaniu. `hello` zwraca pierwszą wiadomość.
export function connect(hello, on) {
  let ws, done = false, tries = 0;
  const open = () => {
    ws = new WebSocket(`${location.protocol === 'https:' ? 'wss' : 'ws'}://${location.host}/ws`);
    ws.onopen = () => ws.send(JSON.stringify(hello()));
    ws.onmessage = (e) => {
      const m = JSON.parse(e.data);
      tries = 0;
      document.body.classList.remove('offline');
      if (m.t === 'closed' || m.t === 'gone') done = true;
      on[m.t]?.(m);
      if (done) ws.close();
    };
    ws.onclose = () => {
      if (done) return;
      document.body.classList.add('offline');
      setTimeout(open, Math.min(5000, 400 * 2 ** tries++));
    };
  };
  open();
  return {
    send: (t, extra) => { if (ws.readyState === WebSocket.OPEN) ws.send(JSON.stringify({ t, ...extra })); },
    stop: () => { done = true; ws.close(); },
  };
}

const compact = new Intl.NumberFormat('pl', { notation: 'compact', maximumFractionDigits: 1 });
const full = new Intl.NumberFormat('pl');
export const num = (n) => (n >= 100_000 ? compact : full).format(n);
export function plural(n, one, few, many) {
  const d = n % 10, t = n % 100;
  return `${num(n)} ${n === 1 ? one : d >= 2 && d <= 4 && (t < 12 || t > 14) ? few : many}`;
}

export const MODES = {
  klasyk: { name: 'Klasyk', about: 'Wszyscy odpowiadają naraz. Im szybciej, tym więcej punktów.', sync: true },
  skarbiec: { name: 'Skarbiec', about: 'Za dobrą odpowiedź otwierasz skrzynię. Zgarnij złoto albo okradnij rywala.' },
  wyscig: { name: 'Wyścig', about: 'Pewny krok, ryzykowny skok czy podłożona noga? Kto pierwszy na mecie, wygrywa.' },
  fabryka: { name: 'Fabryka', about: 'Kupuj maszyny za dobre odpowiedzi i patrz, jak same zarabiają.' },
  przetrwanie: { name: 'Przetrwanie', about: 'Trzy serca i coraz mniej czasu. Wygrywa ostatni żywy.', sync: true },
  stawka: { name: 'Stawka', about: 'Widzisz pytanie i obstawiasz swoje punkty. Potem dopiero odpowiedzi.', sync: true },
  lowisko: { name: 'Łowisko', about: 'Pewna płotka czy potwór z otchłani? Wygrywa najcięższy połów.', unit: 'kg', ask: 'Gdzie zarzucasz?',
    options: [['Płytko', 'Zawsze 3–6 kg'], ['Głęboko', 'Zwykle 4–9 kg, czasem pęka żyłka'], ['Otchłań', 'Najczęściej but, ale bywa potwór 30 kg']] },
  wieza: { name: 'Wieża', about: 'Buduj coraz wyżej, zanim wszystko runie. Podpora ratuje piętra.', unit: 'p.', ask: 'Co budujesz?',
    options: [['Cegły', '2 piętra, chwiejność +8%'], ['Wieżowiec', '5 pięter, chwiejność +20%'], ['Podpora', '1 piętro, chwiejność 0%, niżej już nie spadniesz']] },
  boss: { name: 'Boss', about: 'Wszyscy razem kontra potwór. Pokonajcie go, zanim skończy się czas.', unit: 'obr.', ask: 'Jak atakujesz?',
    options: [['Cios', '12 obrażeń, zawsze'], ['Czar', 'Pół na pół: 28 obrażeń albo nic'], ['Okrzyk', '4 obrażenia, a kolega uderzy podwójnie']] },
  lina: { name: 'Lina', about: 'Dwie drużyny przeciągają linę. Ciągnie każda dobra odpowiedź.', unit: 'siły', ask: 'Jak ciągniesz?',
    options: [['Szarpnij', 'Siła 2, zawsze'], ['Zryw', 'Pół na pół: siła 5 albo nic'], ['Zaprzyj się', 'Siła 4, gdy przegrywacie, inaczej 1']] },
};
export const modeArt = (m) => svg(modeMarkup(m));
export const heart = (on) => svg(heartMarkup(on));
export const hearts = (n) => h('span', { class: 'hearts', role: 'img', 'aria-label': `Serca: ${n} z 3` }, [0, 1, 2].map((i) => heart(i < n)));
export const coin = () => svg(coinMarkup);

// Znaki odpowiedzi: romb, szewron, heks, piorun.
const SHAPES = [
  ['Romb', 'M50 4 90 50 50 96 10 50Z'],
  ['Szewron', 'M50 8 94 52v36L50 46 6 88V52Z'],
  ['Heks', 'M50 4 90 27v46L50 96 10 73V27Zm0 26L32 40v20l18 10 18-10V40Z'],
  ['Piorun', 'M62 2 14 56h28l-8 42 52-58H56Z'],
];
export const shape = (i) => svg(`<svg class="shape" viewBox="0 0 100 100"><path d="${SHAPES[i][1]}" fill="currentColor" fill-rule="evenodd"/></svg>`);
export const shapeName = (i) => SHAPES[i][0];

export const bzik = (i, label = false) => svg(emblemMarkup(i), label && avatarName(i));

// Liczba dobiegająca do nowej wartości.
export function countTo(node, to) {
  const from = node.dataset.n === undefined ? to : Number(node.dataset.n);
  node.dataset.n = to;
  if (from === to || matchMedia('(prefers-reduced-motion: reduce)').matches) { node.textContent = num(to); return; }
  const start = performance.now();
  const step = () => {
    if (Number(node.dataset.n) !== to) return;
    const k = Math.min(1, (performance.now() - start) / 500);
    node.textContent = num(Math.round(from + (to - from) * (1 - (1 - k) ** 3)));
    if (k < 1) requestAnimationFrame(step);
  };
  step();
}

// Płynna zmiana kolejności: `change` przestawia dzieci listy, a one dojeżdżają na nowe miejsca.
export function reorder(list, change) {
  const before = new Map([...list.children].map((c) => [c, c.getBoundingClientRect().top]));
  change();
  if (matchMedia('(prefers-reduced-motion: reduce)').matches) return;
  for (const c of list.children) {
    const d = before.has(c) ? before.get(c) - c.getBoundingClientRect().top : 0;
    if (d) c.animate([{ transform: `translateY(${d}px)` }, { transform: 'none' }], { duration: 450, easing: 'cubic-bezier(.2,.8,.2,1)' });
  }
}

// Pasek i licznik czasu. Zwraca węzeł; sprząta się sam, gdy zniknie z ekranu.
export function clock(endsIn, total, { onSecond, big } = {}) {
  const end = performance.now() + endsIn;
  const label = h('span', { class: 'clock-num' });
  const bar = h('span', { class: 'clock-bar' });
  const node = h('div', { class: `clock${big ? ' clock-big' : ''}`, role: 'timer' }, h('span', { class: 'clock-track' }, bar), label);
  let last = null, seen = false;
  const step = () => {
    const left = Math.max(0, end - performance.now());
    const s = Math.ceil(left / 1000);
    bar.style.transform = `scaleX(${Math.min(1, left / total)})`;
    if (s !== last) {
      if (last !== null) onSecond?.(s);
      last = s;
      label.textContent = big ? `${Math.floor(s / 60)}:${String(s % 60).padStart(2, '0')}` : s;
      node.classList.toggle('clock-end', s <= 5);
    }
    if (seen && !node.isConnected) return;
    seen = node.isConnected;
    if (left) requestAnimationFrame(step);
  };
  step();
  return node;
}

// Dźwięki prowadzącego: proste tony, bez plików.
let audio;
export const sound = {
  on: localStorage.getItem('bzik-dzwiek') !== 'nie',
  toggle() { this.on = !this.on; localStorage.setItem('bzik-dzwiek', this.on ? 'tak' : 'nie'); return this.on; },
  play(notes, type = 'triangle') {
    if (!this.on) return;
    try {
      audio ??= new AudioContext();
      audio.resume();
      notes.forEach(([freq, at, len]) => {
        const o = audio.createOscillator(), g = audio.createGain(), t = audio.currentTime + at;
        o.type = type; o.frequency.value = freq;
        g.gain.setValueAtTime(0.12, t);
        g.gain.exponentialRampToValueAtTime(0.001, t + len);
        o.connect(g).connect(audio.destination);
        o.start(t); o.stop(t + len);
      });
    } catch { /* bez dźwięku też się da grać */ }
  },
  join() { this.play([[520, 0, 0.12], [780, 0.08, 0.16]]); },
  tick() { this.play([[880, 0, 0.08]], 'square'); },
  reveal() { this.play([[392, 0, 0.2], [523, 0.12, 0.2], [659, 0.24, 0.4]]); },
  fanfare() { this.play([[392, 0, 0.3], [392, 0.9, 0.3], [523, 1.8, 0.25], [659, 2.0, 0.25], [784, 2.2, 0.8]]); },
};
