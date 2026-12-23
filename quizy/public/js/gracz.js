import { AVATARS, bzik, clock, coin, connect, h, hearts, modeArt, MODES, num, scene, shape, shapeName, show, toast } from './wspolne.js';

const OTHER = { gold: (l) => `+${l.amount}`, multiply: (l) => `×${l.factor}`, lose: (l) => `−${l.percent}%`, nothing: () => 'pusto', steal: () => 'kradzież', swap: () => 'zamiana' };

export default async function gracz(params) {
  const code = (params.get('kod') ?? '').replace(/\D/g, '').slice(0, 6);
  if (code.length !== 6) { location.replace('/'); return; }
  const KEY = `bzik-gracz-${code}`;
  const LAST = 'bzik-ostatnia'; // miejsce w ostatniej grze: przetrwa zamknięcie karty
  let seat = JSON.parse(sessionStorage.getItem(KEY) ?? 'null');
  let net, screen = null, noticeSeen = null, avatar = Math.floor(Math.random() * AVATARS);

  function closed(m) {
    sessionStorage.removeItem(KEY);
    scene('');
    show(h('section', { class: 'slab center' }, bzik(11), h('h1', null, 'Koniec połączenia'), h('p', null, m.reason), h('a', { class: 'btn btn-big', href: '/' }, 'Wpisz inny kod')));
  }

  function joinForm() {
    scene('');
    let mine;
    const name = h('input', { class: 'name-input', maxlength: '16', autocomplete: 'off', placeholder: 'Twój nick', 'aria-label': 'Twój nick', required: true });
    const old = JSON.parse(localStorage.getItem(LAST) ?? 'null');
    const back = old?.code === code && h('button', { type: 'button', class: 'btn btn-big', onclick: () => {
      seat = { id: old.id, token: old.token };
      sessionStorage.setItem(KEY, JSON.stringify(seat));
      mine?.stop();
      net = connect(() => ({ t: 'back', code, ...seat }), handlers);
    } }, `Wróć jako ${old.name}`);
    const err = h('p', { class: 'error', role: 'alert' });
    const btn = h('button', { class: 'btn btn-big' }, 'Wchodzę');
    const form = h('form', { class: 'slab join' }, back, h('h1', null, 'Wybierz emblemat'),
      h('fieldset', { class: 'avatars' }, h('legend', { class: 'sr' }, 'Postać'),
        Array.from({ length: AVATARS }, (_, i) => h('label', null, h('input', { type: 'radio', name: 'bzik', checked: i === avatar, onchange: () => { avatar = i; } }), bzik(i, true)))),
      name, err, btn);
    form.addEventListener('submit', (e) => {
      e.preventDefault();
      btn.disabled = true;
      err.textContent = '';
      mine?.stop();
      mine = net = connect(() => (seat ? { t: 'back', code, ...seat } : { t: 'join', code, name: name.value, avatar }), {
        ...handlers,
        error(m) { if (seat) return toast(m.text); err.textContent = m.text; btn.disabled = false; },
      });
    });
    show(form);
    name.focus();
  }

  const handlers = {
    joined(m) {
      seat = { id: m.id, token: m.token };
      sessionStorage.setItem(KEY, JSON.stringify(seat));
      localStorage.setItem(LAST, JSON.stringify({ code, ...seat, name: m.name }));
    },
    gone() { seat = null; sessionStorage.removeItem(KEY); localStorage.removeItem(LAST); screen = null; joinForm(); },
    closed, error: (m) => toast(m.text), state: (m) => draw(m.s),
  };

  function answers(s, onPick) {
    const reveal = s.question.answers.some((a) => 'correct' in a);
    return h('div', { class: 'answers' }, s.question.answers.map((a, i) => h('button', {
      class: `answer a${i}${s.choice === i ? ' mine' : ''}${reveal ? (a.correct ? ' right' : ' wrong') : ''}`,
      disabled: !onPick || s.choice != null, 'aria-label': `${shapeName(i)}: ${a.text}`, onclick: () => onPick(i),
    vars: { n: i } }, shape(i), h('span', null, a.text))));
  }
  const msg = (kind, big, ...rest) => h('section', { class: `say ${kind}`, 'aria-live': 'polite' }, h('h1', null, big), ...rest);

  function status(s) {
    const { me } = s;
    const stat = s.mode === 'przetrwanie' ? hearts(me.hearts)
      : s.mode === 'wyscig' ? h('span', { class: 'stat' }, `${me.score} / ${s.goal}`)
      : s.mode === 'lina' ? h('span', { class: `team team${me.team}` }, s.teams[me.team])
      : MODES[s.mode].unit ? h('span', { class: 'stat' }, `${num(me.score)} ${MODES[s.mode].unit}`)
      : h('span', { class: 'stat' }, ['skarbiec', 'fabryka'].includes(s.mode) && coin(), h('span', { class: 'live' }, num(me.score)));
    return h('header', { class: 'me' }, bzik(me.avatar), h('strong', null, me.name), stat);
  }

  // Złoto w Fabryce rośnie też między wiadomościami z serwera.
  let ticker;
  function liveScore(s) {
    clearInterval(ticker);
    if (s.mode !== 'fabryka' || s.phase !== 'running' || !s.me.income) return;
    const from = performance.now();
    ticker = setInterval(() => {
      const t = Math.min(s.endsIn, performance.now() - from);
      const node = document.querySelector('.live');
      if (node) node.textContent = num(Math.floor(s.me.score + (s.me.income * t) / 1000));
    }, 200);
  }

  function draw(s) {
    scene(s.mode);
    if (s.notice && noticeSeen !== null && s.notice.id !== noticeSeen) { toast(s.notice.text); navigator.vibrate?.(150); }
    noticeSeen = s.notice?.id ?? 0;
    const key = JSON.stringify([s.phase, s.index, s.step, s.choice, s.question?.text, s.loot, s.targets, s.offers, s.delta, s.bet, s.title, s.phase === 'lobby' && s.me.team]);
    liveScore(s);
    if (key === screen) { document.querySelector('.me')?.replaceWith(status(s)); return; }
    screen = key;
    show(status(s), body(s));
    if (s.phase === 'running') showClock(s);
  }
  // Trzy przyciski z ruchem do wyboru: [nazwa, opis].
  const choices = (list) => h('div', { class: 'options' }, list.map(([name, about], i) => h('button', { class: `option a${i}`, onclick: () => net.send('choose', { i }) }, h('strong', null, name), h('span', null, about))));
  const showClock = (s) => document.querySelector('.me').after(clock(s.endsIn, s.length, { big: true }));

  function body(s) {
    const { me } = s;
    if (s.phase === 'lobby') return msg('', 'Jesteś w grze!', h('div', { class: 'lobby-me' }, bzik(me.avatar)), h('p', null, `Gracie w tryb ${MODES[s.mode].name}. ${MODES[s.mode].about}`), h('p', null, 'Czekaj na start.'));
    if (s.phase === 'podium') {
      let good = me.place <= 3, title = me.place === 1 ? 'Wygrywasz!' : `${me.place}. miejsce`;
      if (s.boss) { good = !s.boss.hp; title = good ? 'Boss pokonany!' : 'Boss ucieka'; }
      if (s.teams) { good = s.rope !== 0 && (s.rope > 0) === (me.team === 0); title = !s.rope ? 'Remis' : good ? 'Wygrywacie!' : 'Rywale przeciągnęli linę'; }
      return msg(good ? 'good' : '', title, h('div', { class: 'lobby-me' }, bzik(me.avatar)),
        h('p', null, `Dobre odpowiedzi: ${me.correct}${me.answered ? ` z ${me.answered}` : ''}.`), h('a', { class: 'btn btn-big', href: '/' }, 'Zagraj w inną grę'));
    }
    if (MODES[s.mode].sync) return together(s);
    return solo(s);
  }

  function together(s) {
    const { me, last } = s;
    if (s.phase === 'intro' && s.mode === 'stawka') {
      if (s.bet != null) return msg('', `Stawiasz ${num(s.stake)}`, h('p', null, 'Czekamy na resztę.'));
      return [h('h1', { class: 'ask' }, s.question.text), clock(s.endsIn, s.introMs), msg('', 'Ile stawiasz?', choices(['Ostrożnie', 'Połowa', 'Wszystko'].map((n, i) => [n, `${num(s.stakes[i])} pkt`])), h('p', null, 'Bez wyboru stawiasz ostrożnie.'))];
    }
    if (s.phase === 'intro') return msg('', s.question.text, h('p', null, 'Zaraz pojawią się odpowiedzi.'));
    if (s.phase === 'question') {
      if (s.mode === 'przetrwanie' && !me.hearts) return msg('', 'Odpadasz', h('p', null, 'Patrz na duży ekran i kibicuj pozostałym.'));
      if (s.choice != null) return msg('', 'Zapisane', h('p', null, 'Czekamy na resztę.'));
      return [h('h1', { class: 'ask' }, s.question.text), clock(s.endsIn, s.question.time * 1000), answers(s, (i) => net.send('answer', { i }))];
    }
    const place = h('p', null, `Jesteś na ${me.place}. miejscu.`);
    if (!last) return msg('', 'Kibicujesz', place);
    const right = s.question.answers.filter((a) => a.correct).map((a) => a.text).join(' / ');
    if (last.right) return msg('good', 'Dobrze!', s.mode !== 'przetrwanie' && h('p', { class: 'huge' }, `+${num(last.points)}`), last.streak > 1 && h('p', null, `Seria: ${last.streak} z rzędu`), place);
    return msg('bad', last.answered ? 'Pudło' : 'Czas minął', h('p', null, `Dobra odpowiedź: ${right}`),
      last.points < 0 && h('p', { class: 'huge' }, `−${num(-last.points)}`),
      s.mode === 'przetrwanie' && h('p', null, me.hearts ? 'Tracisz serce.' : 'To było Twoje ostatnie serce.'), place);
  }

  function solo(s) {
    const go = h('button', { class: 'btn btn-big', onclick: () => net.send('next') }, 'Następne pytanie');
    if (s.step === 'question') return [h('h1', { class: 'ask' }, s.question.text), answers(s, (i) => net.send('answer', { i }))];
    if (s.step === 'wrong') {
      go.disabled = true;
      setTimeout(() => { go.disabled = false; }, s.lockedFor + 60);
      return [h('h1', { class: 'ask' }, s.question.text), answers(s), h('div', { class: 'wrong-foot' }, h('p', null, 'Pudło. Zapamiętaj dobrą odpowiedź.'), go)];
    }
    if (s.step === 'chest') return msg('', 'Wybierz skrzynię', h('div', { class: 'chests' }, [0, 1, 2].map((i) => h('button', { 'aria-label': `Skrzynia ${i + 1}`, onclick: () => net.send('choose', { i }) }, modeArt('skarbiec')))));
    if (s.step === 'act') {
      const { ask, options } = MODES[s.mode];
      return msg('', ask, choices(options),
        s.mode === 'wieza' && h('p', null, `Chwiejność ${s.me.wobble}%. Gdy runie, spadasz na piętro ${s.me.safe}.`),
        s.me.boost && h('p', null, 'Twój następny cios jest podwójny!'));
    }
    if (s.step === 'target') {
      return msg('', s.loot.kind === 'swap' ? 'Z kim zamieniasz złoto?' : `Komu kradniesz ${s.loot.percent}%?`,
        h('div', { class: 'targets' }, s.targets.map((t) => h('button', { onclick: () => net.send('target', { id: t.id }) }, bzik(t.avatar), h('strong', null, t.name), h('span', { class: 'stat' }, coin(), num(t.score))))));
    }
    if (s.step === 'move') {
      return msg('', 'Co robisz?', choices([['Krok', '2 pola, zawsze'], ['Skok', 'Pół na pół: 5 pól do przodu albo 1 w tył'], ['Psota', '1 pole dla Ciebie, najlepszy rywal cofa się o 2']]));
    }
    if (s.step === 'offer') {
      const text = { machine: ['Nowa maszyna', (o) => `+${num(o.income)} złota na sekundę`], boost: ['Ulepszenie', (o) => `Maszyny dają +${num(o.income)} na sekundę`], cash: ['Gotówka', (o) => `${num(o.amount)} złota od razu`] };
      return msg('', 'Co kupujesz?', choices(s.offers.map((o) => [text[o.kind][0], text[o.kind][1](o)])), h('p', null, `Teraz zarabiasz ${num(s.me.income)} na sekundę.`));
    }
    return result(s, go);
  }

  function result(s, go) {
    const d = s.delta;
    if (s.title) return msg(d > 0 ? 'good' : 'bad', s.title, h('p', { class: 'huge' }, `${d > 0 ? '+' : d < 0 ? '−' : ''}${num(Math.abs(d))} ${MODES[s.mode].unit}`), go);
    if (s.mode === 'fabryka') return msg('good', s.offer.kind === 'cash' ? `+${num(s.offer.amount)} złota` : 'Maszyny ruszyły', h('div', { class: 'big-art' }, modeArt('fabryka')), h('p', null, `Zarabiasz ${num(s.me.income)} na sekundę.`), go);
    if (s.mode === 'wyscig') {
      const text = s.move === 1 ? (d > 0 ? 'Skok się udał!' : 'Potykasz się') : s.move === 2 && s.victim ? `${s.victim} leci w tył` : 'Idziesz dalej';
      return msg(d >= 0 ? 'good' : 'bad', text, h('p', { class: 'huge' }, `${d > 0 ? '+' : d < 0 ? '−' : ''}${Math.abs(d)}`), go);
    }
    const l = s.loot;
    const text = { gold: 'Złoto!', multiply: `Mnożysz złoto ×${l.factor}`, lose: 'Dziurawa sakiewka', nothing: 'Pusta skrzynia', steal: `Okradasz: ${s.victim}`, swap: `Zamiana z: ${s.victim}` }[l.kind];
    return msg(d > 0 ? 'good' : d < 0 ? 'bad' : '', text, h('p', { class: 'huge' }, coin(), `${d > 0 ? '+' : d < 0 ? '−' : ''}${num(Math.abs(d))}`),
      s.others && h('p', null, `W pozostałych: ${s.others.map((o) => OTHER[o.kind](o)).join(' i ')}.`), go);
  }

  if (seat) net = connect(() => ({ t: 'back', code, ...seat }), handlers);
  else joinForm();
}
