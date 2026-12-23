import { bzik, clock, countTo, modeArt, reorder, coin, connect, h, hearts, MODES, num, plural, scene, shape, show, sound, toast } from './wspolne.js';

export default async function host() {
  const room = JSON.parse(sessionStorage.getItem('bzik-host') ?? 'null');
  if (!room) { location.replace('/'); return; }
  let screen = null, players = 0, lastRank = new Map();

  const net = connect(() => ({ t: 'host', code: room.code, token: room.token }), {
    state: (m) => draw(m.s),
    error: (m) => toast(m.text),
    closed(m) {
      sessionStorage.removeItem('bzik-host');
      scene('');
      show(h('section', { class: 'slab center' }, bzik(11), h('h1', null, 'Gra zamknięta'), h('p', null, m.reason), h('a', { class: 'btn btn-big', href: '/' }, 'Wróć na start')));
    },
  });

  const nice = `${room.code.slice(0, 3)} ${room.code.slice(3)}`;
  const next = (s, text, cls = '') => h('button', { class: `btn ${cls}`, onclick: () => net.send('next', { phase: s.phase, index: s.index }) }, text);
  const kick = (p) => { if (confirm(`Usunąć gracza „${p.name}”?`)) net.send('kick', { id: p.id }); };
  const nameTag = (p) => h('button', { class: 'name-tag', title: 'Kliknij, żeby usunąć', 'aria-label': `Usuń gracza ${p.name}`, onclick: () => kick(p) }, p.name);
  const muteBtn = () => {
    const b = h('button', { class: 'btn btn-quiet', onclick: () => { sound.toggle(); label(); } });
    const label = () => { b.textContent = sound.on ? 'Wycisz' : 'Włącz dźwięk'; };
    label();
    return b;
  };
  const bar = (s, ...actions) => h('header', { class: 'top host-top' }, h('span', { class: 'logo' }, 'Bzik'),
    h('span', { class: 'host-code' }, 'Kod ', h('strong', null, nice)), h('nav', null, muteBtn(), ...actions));
  const quit = () => h('button', { class: 'btn btn-quiet', onclick: () => { if (confirm('Zakończyć grę i pokazać podium?')) net.send('finish'); } }, 'Zakończ');

  function draw(s) {
    scene(s.mode);
    if (s.phase === 'lobby') {
      if (s.count > players && screen) sound.join();
      players = s.count;
    }
    const key = `${s.phase}/${s.index}`;
    const fresh = key !== screen;
    screen = key;
    if (s.phase === 'lobby') fresh ? lobby(s) : people(s);
    else if (s.phase === 'question' && !fresh) document.querySelector('.answered').textContent = `Odpowiedzi: ${s.answeredCount} z ${s.activeCount}`;
    else if (s.phase === 'running') running(s, fresh);
    else if (fresh || s.phase === 'ranking') ({ intro, question, reveal, ranking, podium })[s.phase](s);
  }

  // --- poczekalnia ---

  function lobby(s) {
    const qr = h('img', { class: 'qr', src: `/api/qr/${room.code}`, alt: 'Kod QR do dołączenia', width: '200', height: '200' });
    show(bar(s),
      h('section', { class: 'lobby-code' }, h('div', null, h('p', null, 'Wejdź na ', h('strong', null, location.host), ' i wpisz kod'), h('p', { class: 'code' }, nice)), qr),
      h('section', { class: 'lobby-foot' }, h('div', null, h('h1', null, MODES[s.mode].name), h('p', null, MODES[s.mode].about)), h('p', { class: 'count' }), h('button', { class: 'btn btn-big', id: 'start', onclick: () => net.send('start') }, 'Zaczynamy')),
      h('ul', { class: 'people', 'aria-live': 'polite' }));
    people(s);
  }
  function people(s) {
    document.getElementById('start').disabled = !s.count;
    document.querySelector('.count').textContent = s.count ? plural(s.count, 'gracz', 'graczy', 'graczy') : 'Czekamy na graczy';
    const list = document.querySelector('.people');
    const have = new Map([...list.children].map((li) => [li.dataset.id, li]));
    for (const p of s.players) {
      const li = have.get(p.id) ?? list.appendChild(h('li', { 'data-id': p.id }, h('button', { title: 'Kliknij, żeby usunąć', 'aria-label': `Usuń gracza ${p.name}`, onclick: () => kick(p) }, bzik(p.avatar), h('span', null, p.name))));
      li.classList.toggle('away', !p.connected);
      have.delete(p.id);
    }
    for (const li of have.values()) li.remove();
  }

  // --- wspólne pytanie ---

  const count = (s) => h('span', { class: 'q-count' }, `Pytanie ${s.index + 1} z ${s.total}`);
  function intro(s) {
    show(bar(s, quit()), h('section', { class: 'intro' }, count(s), h('h1', null, s.question.text)), h('div', { class: 'intro-bar' }, s.mode === 'stawka' && h('p', { class: 'answered' }, 'Obstawiajcie na telefonach'), clock(s.endsIn, s.introMs)));
  }
  const tiles = (s) => h('div', { class: 'answers host-answers' }, s.question.answers.map((a, i) => h('div', { class: `answer a${i}${'correct' in a ? (a.correct ? ' right' : ' wrong') : ''}`, vars: { n: i } }, shape(i), h('span', null, a.text), s.votes && h('b', { class: 'votes' }, s.votes[i]))));
  function question(s) {
    show(bar(s, next(s, 'Pomiń czas'), quit()),
      h('section', { class: 'ask-host' }, count(s), h('h1', null, s.question.text)),
      clock(s.endsIn, s.question.time * 1000, { onSecond: (n) => { if (n && n <= 5) sound.tick(); } }),
      h('p', { class: 'answered' }, `Odpowiedzi: ${s.answeredCount} z ${s.activeCount}`), tiles(s));
  }
  function reveal(s) {
    sound.reveal();
    const max = Math.max(1, ...s.votes);
    show(bar(s, next(s, 'Dalej', 'btn-main'), quit()),
      h('section', { class: 'ask-host' }, count(s), h('h1', null, s.question.text)),
      h('div', { class: 'chart', 'aria-hidden': 'true' }, s.votes.map((n, i) => h('div', { class: 'chart-col' }, h('b', null, n), h('span', { class: `a${i}${s.question.answers[i].correct ? '' : ' dim'}`, vars: { v: n / max } })))), tiles(s));
  }
  function ranking(s) {
    const top = s.players.slice(0, 7);
    show(bar(s, next(s, 'Następne pytanie', 'btn-main'), quit()), h('h1', { class: 'page-title' }, s.mode === 'przetrwanie' ? 'Kto jeszcze żyje?' : 'Ranking'),
      h('ol', { class: 'rank' }, top.map((p, i) => h('li', { vars: { from: Math.max(-7, Math.min(7, (lastRank.get(p.id) ?? i) - i)) }, class: s.mode === 'przetrwanie' && !p.hearts ? 'out' : '' }, h('b', null, i + 1), bzik(p.avatar), h('strong', null, nameTag(p)), s.mode === 'przetrwanie' ? hearts(p.hearts) : [p.points !== 0 && h('span', { class: `gain${p.points < 0 ? ' loss' : ''}` }, `${p.points > 0 ? '+' : '−'}${num(Math.abs(p.points))}`), h('span', { class: 'stat' }, num(p.score))]))));
    lastRank = new Map(s.players.map((p, i) => [p.id, i]));
  }

  // --- gra na czas ---

  // Scena nad rankingiem: życie bossa albo lina z drużynami.
  function stage(s, node) {
    if (s.boss) {
      if (!node.firstChild) node.append(h('div', { class: 'boss-art' }, modeArt('boss')), h('div', { class: 'hp' }, h('span', { class: 'hp-bar' }), h('b')));
      node.querySelector('.hp').style.setProperty('--hp', s.boss.hp / s.boss.max);
      node.querySelector('.hp b').textContent = `${num(s.boss.hp)} / ${num(s.boss.max)}`;
    }
    if (s.teams) {
      if (!node.firstChild) node.append(h('span', { class: 'team team0' }, s.teams[0]), h('div', { class: 'rope' }, h('span', { class: 'knot' })), h('span', { class: 'team team1' }, s.teams[1]));
      node.querySelector('.rope').style.setProperty('--rope', -s.rope);
    }
  }

  function running(s, fresh) {
    if (fresh) {
      const gameClock = clock(s.endsIn, s.length, { big: true, onSecond: (n) => { if (n && n <= 5) sound.tick(); } });
      show(bar(s, quit()), gameClock, h('div', { class: `stage stage-${s.mode}` }), h('div', { class: 'board' }, h('ol', { class: { wyscig: 'race', wieza: 'towers' }[s.mode] ?? 'rank' }), h('aside', { class: 'feed' }, h('h2', null, 'Co się dzieje'), h('ul', { 'aria-live': 'polite' }))));
    }
    stage(s, document.querySelector('.stage'));
    const top = Math.max(10, ...s.players.map((p) => p.score));
    const list = document.querySelector('.board ol');
    const have = new Map([...list.children].map((li) => [li.dataset.id, li]));
    reorder(list, () => s.players.slice(0, 10).forEach((p, i) => {
      let li = have.get(p.id);
      if (!li) {
        li = h('li', { 'data-id': p.id }, s.mode === 'wyscig'
          ? [h('strong', null, nameTag(p)), h('span', { class: 'lane' }, h('span', { class: 'runner' }, bzik(p.avatar)))]
          : s.mode === 'wieza' ? [bzik(p.avatar), h('span', { class: 'tower' }, h('b', { class: 'sum' })), h('strong', null, nameTag(p))]
          : [h('b'), bzik(p.avatar), h('strong', { class: s.teams && `team team${p.team}` }, nameTag(p)), h('span', { class: 'gain' }), h('span', { class: 'stat' }, !MODES[s.mode].unit && coin(), h('span', { class: 'sum' }), MODES[s.mode].unit)]);
      }
      have.delete(p.id);
      if (list.children[i] !== li) list.insertBefore(li, list.children[i] ?? null);
      if (s.mode === 'wyscig') li.style.setProperty('--at', p.score / s.goal);
      else if (s.mode === 'wieza') {
        li.style.setProperty('--floors', p.score / top);
        countTo(li.querySelector('.sum'), p.score);
      } else {
        li.querySelector('b').textContent = i + 1;
        countTo(li.querySelector('.sum'), p.score);
        li.querySelector('.gain').textContent = s.mode === 'fabryka' && p.income ? `+${num(p.income)} / s` : '';
      }
    }));
    for (const li of have.values()) li.remove();
    const feed = document.querySelector('.feed ul');
    feed.replaceChildren(...(s.feed.length ? s.feed.map((f) => h('li', null, f.text)) : [h('li', null, s.mode === 'fabryka' ? 'Maszyny pracują. Patrzcie na ranking.' : 'Jeszcze spokój.')]));
  }

  // --- podium ---

  function podium(s) {
    sound.fanfare();
    // W Linie na podium stają zwycięzcy, przy remisie wszyscy.
    const [a, b, c] = s.teams && s.rope ? s.players.filter((p) => p.team === (s.rope > 0 ? 0 : 1)) : s.players;
    const title = s.boss ? (s.boss.hp ? 'Boss ucieka!' : 'Boss pokonany!') : s.teams ? (s.rope ? `Wygrywają ${s.teams[s.rope > 0 ? 0 : 1]}!` : 'Remis!') : a ? `Wygrywa ${a.name}!` : 'Koniec gry';
    const value = (p) => (s.mode === 'przetrwanie' ? hearts(p.hearts) : h('span', { class: 'stat' }, s.mode === 'wyscig' ? `${p.score} / ${s.goal}` : `${num(p.score)} ${MODES[s.mode].unit ?? ''}`));
    show(bar(s), h('h1', { class: 'page-title' }, title),
      h('section', { class: 'podium' }, [[b, 2], [a, 1], [c, 3]].map(([p, n]) => p && h('div', { class: `step step${n}` }, bzik(p.avatar), h('strong', null, p.name), h('div', { class: 'block' }, h('b', null, n), value(p))))),
      h('footer', { class: 'podium-foot' }, h('p', null, `${s.title}. ${plural(s.count, 'gracz', 'graczy', 'graczy')}, dobrych odpowiedzi: ${s.players.reduce((x, p) => x + p.correct, 0)}.`),
        h('button', { class: 'btn btn-big', onclick: () => net.send('close') }, 'Zamknij pokój')));
  }
}
