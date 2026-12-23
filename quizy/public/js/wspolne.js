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
const art = (body) => `<svg viewBox="0 0 100 100" stroke="#1e1547" stroke-width="5" stroke-linejoin="round" stroke-linecap="round">${body}</svg>`;
const MODE_ART = {
  klasyk: '<circle cx="50" cy="54" r="34" fill="#fff"/><path d="M42 10h16M50 10v10M76 24l6-6" fill="none"/><path d="M50 54V20a34 34 0 0 1 32 24Z" fill="#d42453"/><circle cx="50" cy="54" r="4" fill="#1e1547"/>',
  skarbiec: '<path d="M14 44c0-16 10-24 22-24h28c12 0 22 8 22 24Z" fill="#c9772b"/><path d="M14 44h72v36H14Z" fill="#a85a1c"/><path d="M26 44c4-10 12-8 16-4s12-8 18 0 12-2 14 4Z" fill="#ffd95a"/><path d="M42 44h16v16H42Z" fill="#ffd95a"/>',
  wyscig: '<path d="M24 12v78" fill="none"/><path d="M24 14h56l-10 18 10 18H24Z" fill="#fff"/><path d="M24 14h18v18H24ZM42 32h18v18H42ZM60 14h20L70 32H60Z" fill="#1e1547"/>',
  fabryka: '<path d="M12 84V44l22 14V44l22 14V44l14 9V16h16v68Z" fill="#7434d9"/><path d="M26 68h10v16H26ZM48 68h10v16H48Z" fill="#ffd95a"/>',
  przetrwanie: '<path d="M50 86C10 58 10 40 14 30 22 12 44 16 50 32 56 16 78 12 86 30c4 10 4 28-36 56Z" fill="#d42453"/><path d="m52 30-10 16 14 8-10 16" fill="none"/>',
  stawka: '<ellipse cx="50" cy="74" rx="34" ry="13" fill="#2458d3"/><ellipse cx="50" cy="58" rx="34" ry="13" fill="#fff"/><ellipse cx="50" cy="42" rx="34" ry="13" fill="#d42453"/><ellipse cx="50" cy="26" rx="34" ry="13" fill="#ffd95a"/><path d="M38 26h24" fill="none"/>',
  lowisko: '<path d="M70 50 92 30v40Z" fill="#ff8a3c"/><path d="M8 50c14-32 50-32 66 0-16 32-52 32-66 0Z" fill="#ff8a3c"/><path d="M44 40q10 10 0 20" fill="none"/><circle cx="27" cy="45" r="5" fill="#1e1547"/>',
  wieza: '<path d="M30 66h42v24H30Z" fill="#7434d9"/><path d="M34 42h40v24H34Z" fill="#26c3c9"/><path d="M28 18h40v24H28Z" fill="#ffd95a"/><path d="M42 26h10v8H42ZM48 50h10v8H48ZM44 74h12v16H44Z" fill="#fff"/>',
  boss: '<path d="M22 34 8 10l28 10ZM78 34 92 10 64 20Z" fill="#fff"/><path d="M50 16c28 0 38 20 38 42S74 92 50 92 12 80 12 58s10-42 38-42Z" fill="#a3174a"/><path d="m24 40 20 10M76 40 56 50" fill="none"/><circle cx="35" cy="54" r="5" fill="#ffd95a"/><circle cx="65" cy="54" r="5" fill="#ffd95a"/><path d="M26 70h48l-6 10-6-8-6 8-6-8-6 8-6-8-6 8Z" fill="#fff"/>',
  lina: '<path d="M4 56c16-10 30 8 46 0s30-10 46 0" fill="none" stroke-width="13"/><path d="M4 56c16-10 30 8 46 0s30-10 46 0" fill="none" stroke="#e0a95e" stroke-width="6"/><path d="M50 58 38 24h24Z" fill="#d42453"/>',
};
export const modeArt = (m) => svg(art(MODE_ART[m]));
export const heart = (on) => svg(`<svg class="heart" viewBox="0 0 100 92" stroke="#1e1547" stroke-width="7" stroke-linejoin="round"><path d="M50 86C10 58 10 40 14 30 22 12 44 16 50 32 56 16 78 12 86 30c4 10 4 28-36 56Z" fill="${on ? '#d42453' : 'none'}" ${on ? '' : 'opacity=".35"'}/></svg>`);
export const hearts = (n) => h('span', { class: 'hearts', role: 'img', 'aria-label': `Serca: ${n} z 3` }, [0, 1, 2].map((i) => heart(i < n)));
export const coin = () => svg('<svg class="coin" viewBox="0 0 40 40"><circle cx="20" cy="20" r="16" fill="#ffd23e" stroke="#1e1547" stroke-width="4"/><path d="M20 11v18M15 15l10 10M25 15 15 25" stroke="#1e1547" stroke-width="3" stroke-linecap="round"/></svg>');
export const chestArt = () => modeArt('skarbiec');

// Znaki odpowiedzi: gwiazda, księżyc, kropla, piorun.
const SHAPES = [
  ['Gwiazda', 'M50 6l13 28 31 4-23 21 6 31-27-15-27 15 6-31L6 38l31-4Z'],
  ['Księżyc', 'M62 6a45 45 0 1 0 32 60A38 38 0 0 1 62 6Z'],
  ['Kropla', 'M50 4c16 24 32 38 32 58a32 32 0 0 1-64 0C18 42 34 28 50 4Z'],
  ['Piorun', 'M60 4 16 56h26l-8 40 48-56H54Z'],
];
export const shape = (i) => svg(`<svg class="shape" viewBox="0 0 100 100"><path d="${SHAPES[i][1]}" fill="currentColor"/></svg>`);
export const shapeName = (i) => SHAPES[i][0];

// Dwanaście bzików: ciało, kolor, dodatek, oczy, pysk.
const INK = '#1e1547';
const BODY = [
  'M50 14C78 14 88 36 88 60s-10 32-38 32S12 84 12 60 22 14 50 14Z',
  'M22 20h56c8 0 12 6 12 14v44c0 8-5 14-13 14H23c-8 0-13-6-13-14V34c0-8 4-14 12-14Z',
  'M50 12c14 0 22 16 28 34 7 20 12 46-6 46-8 0-8-6-14-6s-8 6-16 6c-6 0-8-6-14-6s-10 6-14-2c-6-12 2-28 8-40C30 26 36 12 50 12Z',
  'M50 16c10-8 26-4 28 8 12 4 16 20 8 29 6 12-2 26-15 27-8 14-32 14-42 0C16 79 8 65 14 53 6 44 10 28 22 24 24 12 40 8 50 16Z',
];
const EXTRA = [
  '<path d="M28 24 18 4l24 12ZM72 24 82 4 58 16Z"/>',
  '<path d="M50 18V4M50 4a5 5 0 1 0 .1 0Z"/>',
  '<path d="M20 34 4 18l26-2ZM80 34l16-16-26-2Z"/>',
  '<path d="M36 18 40 4l10 10L60 4l4 14Z"/>',
];
const EYES = [
  '<g fill="#fff"><circle cx="35" cy="46" r="11"/><circle cx="65" cy="46" r="11"/></g><g class="oczy" fill="#1e1547" stroke="none"><circle cx="38" cy="48" r="5"/><circle cx="68" cy="48" r="5"/></g>',
  '<circle cx="50" cy="46" r="17" fill="#fff"/><circle class="oczy" cx="53" cy="48" r="8" fill="#1e1547" stroke="none"/>',
  '<g fill="#fff"><circle cx="28" cy="48" r="8"/><circle cx="50" cy="42" r="10"/><circle cx="72" cy="48" r="8"/></g><g class="oczy" fill="#1e1547" stroke="none"><circle cx="30" cy="49" r="4"/><circle cx="52" cy="44" r="5"/><circle cx="74" cy="49" r="4"/></g>',
];
const MOUTH = [
  '<path d="M34 68q16 14 32 0" fill="none"/>',
  '<path d="M34 66h32c0 20-32 20-32 0Z" fill="#1e1547"/><path d="M42 67h7v7h-7Z" fill="#fff" stroke="none"/>',
  '<path d="M36 70l7-5 7 5 7-5 7 5" fill="none"/>',
  '<ellipse cx="50" cy="71" rx="7" ry="8" fill="#1e1547"/>',
];
const COLORS = ['#ff5d7d', '#4f86ff', '#35c27a', '#a46bff', '#ff8a3c', '#26c3c9', '#ff7ed0', '#b7d63a', '#f04f3e', '#7f8cff', '#e9b48a', '#d9d4ee'];
const NAMES = ['Różowy rogaś', 'Niebieski cyklop', 'Zielony uszak', 'Fioletowy król', 'Pomarańczowy cyklop', 'Morski trójoczek', 'Różowy obłok', 'Limonkowy rogaś', 'Czerwony klocek', 'Błękitny trójoczek', 'Beżowy uszak', 'Blady duszek'];
const SPEC = [[0, 0, 0, 1], [1, 1, 1, 0], [3, 2, 0, 0], [0, 3, 0, 2], [2, 0, 1, 1], [1, 2, 2, 2], [3, 1, 0, 3], [2, 0, 0, 0], [1, 3, 0, 1], [0, 1, 2, 0], [3, 2, 1, 2], [2, 3, 0, 3]];
export const AVATARS = SPEC.length;
export function bzik(i, label = false) {
  const [b, x, e, m] = SPEC[i] ?? SPEC[0];
  const c = COLORS[i] ?? COLORS[0];
  return svg(`<svg class="bzik" viewBox="0 0 100 98" stroke="${INK}" stroke-width="5" stroke-linejoin="round" stroke-linecap="round"><g fill="${c}">${EXTRA[x]}<path d="${BODY[b]}"/></g>${EYES[e]}${MOUTH[m]}</svg>`, label && NAMES[i]);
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
