import assert from 'node:assert/strict';
import { test } from 'node:test';
import { BET_MS, BLINK_MS, classicPoints, cleanName, INTRO_MS, rollLoot, Room, WRONG_LOCK_MS } from '../server/game.js';
import { SAMPLES } from '../server/samples.js';
import { cleanQuiz } from '../server/store.js';

function world(mode, opts = {}) {
  let t = 1000;
  const timers = new Set();
  const w = {
    rolls: [],
    tick(ms) {
      const end = t + ms;
      for (;;) {
        const due = [...timers].filter((x) => x.at <= end).sort((a, b) => a.at - b.at)[0];
        if (!due) break;
        timers.delete(due);
        t = due.at;
        due.fn();
      }
      t = end;
    },
  };
  w.room = new Room({
    code: '123456', hostToken: 'h', mode, minutes: 3,
    quiz: { title: 'T', questions: [1, 2, 3].map((n) => ({ text: `P${n}`, time: 20, answers: [{ text: 'dobra', correct: true }, { text: 'zła', correct: false }] })) },
    now: () => t, random: () => w.rolls.shift() ?? 0,
    schedule: (fn, ms) => { const x = { at: t + ms, fn }; timers.add(x); return () => timers.delete(x); },
    ...opts,
  });
  return w;
}
// Losowanie skrzyni: wartość dająca łup o podanym rodzaju.
function rollFor(match) {
  for (let i = 0; i < 1000; i++) if (match(rollLoot(() => i / 1000))) return i / 1000;
  throw new Error('brak takiego łupu');
}

test('punkty zależą od szybkości i serii', () => {
  assert.equal(classicPoints(0, 20000, 1), 1000);
  assert.equal(classicPoints(20000, 20000, 1), 500);
  assert.equal(classicPoints(0, 20000, 3), 1200);
  assert.equal(classicPoints(0, 20000, 50), 1500);
});

test('nicki są czyszczone i nie mogą się powtarzać', () => {
  assert.equal(cleanName('  Ala \u202e  kot\n'), 'Ala kot');
  assert.equal(cleanName({}), '');
  const { room } = world('klasyk');
  room.join('Żaba', 1);
  assert.throws(() => room.join('żABA', 1), /nick/);
  assert.throws(() => room.join('  ', 1), /nick/);
});

test('klasyk: pełna gra od pytania do podium', () => {
  const w = world('klasyk');
  const { room } = w;
  assert.throws(() => room.start());
  const a = room.join('A', 0), b = room.join('B', 1);
  room.start();
  assert.equal(room.phase, 'intro');
  room.answer(a.id, 0);
  assert.equal(a.answer, null, 'przed otwarciem pytania nie można odpowiadać');
  w.tick(INTRO_MS);
  w.tick(2000);
  room.answer(a.id, 0);
  room.answer(a.id, 1);
  assert.equal(a.answer.choice, 0, 'odpowiedzi nie można zmienić');
  assert.equal(room.phase, 'question');
  room.answer(b.id, 1);
  assert.equal(room.phase, 'reveal', 'zamyka się, gdy wszyscy odpowiedzą');
  assert.equal(a.score, 950);
  assert.equal(b.score, 0);
  assert.deepEqual(room.viewHost().votes, [1, 1]);
  room.next(); assert.equal(room.phase, 'ranking');
  room.next(); w.tick(INTRO_MS + 20000);
  assert.equal(room.phase, 'reveal', 'zamyka się po czasie');
  assert.equal(a.streak, 0);
  room.next(); room.next(); w.tick(INTRO_MS); room.next(); room.next();
  assert.equal(room.phase, 'podium');
  assert.throws(() => room.join('C', 0), /skończyła/);
});

test('klasyk: rozłączony gracz nie blokuje pytania', () => {
  const w = world('klasyk');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start(); w.tick(INTRO_MS);
  w.room.answer(a.id, 0);
  w.room.disconnect(b.id);
  assert.equal(w.room.phase, 'question', 'chwila na powrót');
  w.tick(BLINK_MS);
  assert.equal(w.room.phase, 'reveal');
  assert.equal(w.room.reconnect(b.id, 'zły'), null);
  assert.equal(w.room.reconnect(b.id, b.token), b);
});

test('prawidłowa odpowiedź nie wycieka przed czasem', () => {
  for (const mode of ['klasyk', 'skarbiec']) {
    const w = world(mode);
    const a = w.room.join('A', 0);
    w.room.join('B', 0);
    w.room.start(); w.tick(INTRO_MS);
    assert.doesNotMatch(JSON.stringify([w.room.viewPlayer(a.id).question, w.room.viewHost().question ?? null]), /correct/);
    assert.ok(w.room.viewPlayer(a.id).question.answers.length);
    assert.doesNotMatch(JSON.stringify(w.room.viewHost()), new RegExp(a.token));
  }
});

test('lobby: kto wyszedł, znika po chwili; kto wrócił, zostaje', () => {
  const w = world('klasyk');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.disconnect(a.id); w.room.disconnect(b.id);
  w.tick(5000);
  w.room.reconnect(b.id, b.token);
  w.tick(60000);
  assert.deepEqual([...w.room.players.keys()], [b.id]);
});

test('skarbiec: zła odpowiedź blokuje na 3 sekundy', () => {
  const w = world('skarbiec');
  const a = w.room.join('A', 0);
  w.room.start();
  w.room.answer(a.id, 1);
  assert.equal(a.run.step, 'wrong');
  w.room.nextQuestion(a.id);
  assert.equal(a.run.step, 'wrong');
  w.tick(WRONG_LOCK_MS);
  w.room.nextQuestion(a.id);
  assert.equal(a.run.step, 'question');
  w.room.openChest(a.id, 0);
  assert.equal(a.run.step, 'question', 'bez dobrej odpowiedzi nie ma skrzyni');
});

test('skarbiec: kradzież, zamiana, mnożenie i strata', () => {
  const w = world('skarbiec');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start();
  const open = (match, target) => {
    a.run.step = 'question';
    w.room.answer(a.id, 0);
    w.rolls = [rollFor(match)];
    w.room.openChest(a.id, 1);
    if (target) w.room.pickTarget(a.id, target);
    assert.equal(a.run.step, 'result');
  };
  a.score = 100; b.score = 200;
  open((l) => l.kind === 'steal' && l.percent === 25, b.id);
  assert.deepEqual([a.score, b.score], [150, 150]);
  assert.match(b.notice.text, /kradnie/);
  open((l) => l.kind === 'multiply' && l.factor === 2);
  assert.equal(a.score, 300);
  open((l) => l.kind === 'lose' && l.percent === 50);
  assert.equal(a.score, 150);
  b.score = 999;
  open((l) => l.kind === 'swap', b.id);
  assert.deepEqual([a.score, b.score], [999, 150]);
  b.score = 0;
  open((l) => l.kind === 'steal');
  assert.equal(a.score, 1049, 'gdy nie ma kogo okraść, wpada 50 złota');
});

test('skarbiec: usunięcie jedynego celu nie zawiesza gracza', () => {
  const w = world('skarbiec');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start();
  b.score = 100;
  w.room.answer(a.id, 0);
  w.rolls = [rollFor((l) => l.kind === 'steal')];
  w.room.openChest(a.id, 0);
  assert.equal(a.run.step, 'target');
  w.room.pickTarget(a.id, a.id);
  assert.equal(a.run.step, 'target', 'nie można okraść siebie');
  w.room.remove(b.id);
  assert.equal(a.run.step, 'result');
});

test('skarbiec: kończy się po czasie, a można dołączyć w trakcie', () => {
  const w = world('skarbiec');
  w.room.join('A', 0);
  w.room.start();
  const late = w.room.join('Spóźniony', 0);
  assert.equal(w.room.viewPlayer(late.id).step, 'question');
  w.tick(3 * 60_000);
  assert.equal(w.room.phase, 'podium');
  w.room.answer(late.id, 0);
  assert.equal(late.answered, 0);
});

test('walidacja quizów i gotowe przykłady', () => {
  for (const s of SAMPLES) assert.equal(cleanQuiz(s).questions.length, 8);
  const quiz = (answers) => ({ title: 'x', questions: [{ text: 'p', time: 7, answers }] });
  assert.equal(cleanQuiz(quiz([{ text: 'a', correct: true }, { text: 'b' }, { text: ' ' }])).questions[0].answers.length, 2);
  assert.equal(cleanQuiz(quiz([{ text: 'a', correct: true }, { text: 'b' }])).questions[0].time, 20);
  assert.throws(() => cleanQuiz(quiz([{ text: 'a' }, { text: 'b' }])), /prawidłową/);
  assert.throws(() => cleanQuiz(quiz([{ text: 'a', correct: true }])), /od 2 do 4/);
  assert.throws(() => cleanQuiz(null));
});

test('wyścig: ruchy, psota i meta', () => {
  const w = world('wyscig');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start();
  const go = (i, roll) => { a.run.step = 'question'; w.room.answer(a.id, 0); w.rolls = [roll]; w.room.choose(a.id, i); };
  go(0); assert.equal(a.score, 2);
  go(1, 0.1); assert.equal(a.score, 7);
  go(1, 0.9); assert.equal(a.score, 6);
  b.score = 10;
  go(2); assert.deepEqual([a.score, b.score], [7, 8]);
  assert.match(b.notice.text, /nogę/);
  a.score = 28;
  go(1, 0.1);
  assert.equal(a.score, 30);
  assert.equal(w.room.phase, 'podium');
});

test('fabryka: maszyny zarabiają z czasem i stają na koniec gry', () => {
  const w = world('fabryka');
  const a = w.room.join('A', 0);
  w.room.start();
  w.room.answer(a.id, 0);
  const [machine] = w.room.viewPlayer(a.id).offers;
  w.room.choose(a.id, 9);
  assert.equal(a.run.step, 'offer');
  w.room.choose(a.id, 0);
  assert.equal(a.income, machine.income);
  w.tick(10_000);
  assert.equal(w.room.viewPlayer(a.id).me.score, machine.income * 10);
  w.tick(170_000);
  assert.equal(w.room.phase, 'podium');
  w.tick(50_000);
  assert.equal(w.room.viewPlayer(a.id).me.score, machine.income * 180);
});

test('przetrwanie: serca, odpadanie, krótszy czas i ostatni żywy', () => {
  const w = world('przetrwanie');
  const a = w.room.join('A', 0), b = w.room.join('B', 0), c = w.room.join('C', 0);
  w.room.start();
  assert.throws(() => w.room.join('D', 0), /trwa/);
  const limits = [];
  for (let i = 0; i < 3; i++) {
    w.tick(INTRO_MS);
    limits.push(w.room.limitMs);
    w.room.answer(a.id, 0);
    w.room.answer(b.id, i < 1 ? 0 : 1);
    w.room.answer(c.id, 1);
    assert.equal(w.room.phase, 'reveal');
    if (i < 2) { w.room.next(); w.room.next(); }
  }
  assert.ok(limits[0] > limits[1] && limits[1] > limits[2]);
  assert.equal(c.hearts, 0);
  w.room.next(); w.room.next(); w.tick(INTRO_MS);
  w.room.answer(c.id, 0);
  assert.equal(c.answer, null, 'kto odpadł, nie odpowiada');
  w.room.answer(a.id, 0); w.room.answer(b.id, 1);
  w.room.next();
  assert.equal(w.room.phase, 'podium');
  assert.deepEqual(w.room.ranking().map((p) => p.name), ['A', 'B', 'C']);
});

test('skarbiec: przy zerze złota mnożenie i strata dają 50', () => {
  for (const kind of ['multiply', 'lose']) {
    const w = world('skarbiec');
    const a = w.room.join('A', 0);
    w.room.start();
    w.room.answer(a.id, 0);
    w.rolls = [rollFor((l) => l.kind === kind)];
    w.room.choose(a.id, 0);
    assert.equal(a.score, 50);
  }
});

test('gracz, który wrócił od razu, może jeszcze odpowiedzieć', () => {
  const w = world('przetrwanie');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start(); w.tick(INTRO_MS);
  w.room.disconnect(b.id);
  w.room.answer(a.id, 0);
  w.tick(1000);
  w.room.reconnect(b.id, b.token);
  w.tick(BLINK_MS);
  assert.equal(w.room.phase, 'question');
  w.room.answer(b.id, 0);
  assert.equal(b.hearts, 3);
});

test('podwójne kliknięcie „dalej” nie pomija ekranu', () => {
  const w = world('klasyk');
  w.room.join('A', 0);
  w.room.start(); w.tick(INTRO_MS);
  const seen = { phase: 'question', index: 0 };
  w.room.next(seen); w.room.next(seen);
  assert.equal(w.room.phase, 'reveal');
});

// Gracz `p` odpowiada dobrze i wybiera ruch `i`; `rolls` to kolejne losowania.
function act(w, p, i, ...rolls) {
  p.run.step = 'question';
  w.room.answer(p.id, 0);
  w.rolls = rolls;
  w.room.choose(p.id, i);
}

test('stawka: obstawianie, wygrana, strata i minimum', () => {
  const w = world('stawka');
  const a = w.room.join('A', 0), b = w.room.join('B', 0), c = w.room.join('C', 0);
  w.room.start();
  assert.equal(w.room.viewPlayer(a.id).question.answers, undefined);
  w.room.choose(a.id, 7);
  assert.equal(a.bet, null);
  w.room.choose(a.id, 1);
  w.room.choose(a.id, 2);
  assert.equal(a.bet, 1, 'stawki nie można zmienić');
  w.room.choose(b.id, 2);
  assert.equal(w.room.phase, 'intro');
  w.tick(BET_MS);
  assert.equal(w.room.phase, 'question');
  w.room.answer(a.id, 0); w.room.answer(b.id, 1); w.room.answer(c.id, 0);
  assert.deepEqual([a.score, b.score, c.score], [150, 10, 110]);
  w.room.next(); w.room.next();
  for (const p of [a, b, c]) w.room.choose(p.id, 0);
  assert.equal(w.room.phase, 'question', 'wszyscy obstawili, więc nie czekamy');
});

test('łowisko: płytko zawsze coś jest, w otchłani różnie', () => {
  const w = world('lowisko');
  const a = w.room.join('A', 0);
  w.room.start();
  act(w, a, 0, 0.5, 0); assert.equal(a.score, 3);
  act(w, a, 2, 0.9); assert.equal(a.score, 3);
  act(w, a, 2, 0.05); assert.equal(a.score, 33);
  act(w, a, 1, 0.95); assert.equal(a.run.title, 'Żyłka pękła');
  w.room.choose(a.id, 0);
  assert.equal(a.score, 33, 'jeden ruch na odpowiedź');
});

test('wieża: zawalenie spada do podpory', () => {
  const w = world('wieza');
  const a = w.room.join('A', 0);
  w.room.start();
  act(w, a, 1, 0.99); assert.deepEqual([a.score, a.wobble], [5, 20]);
  act(w, a, 2); assert.deepEqual([a.score, a.wobble, a.safe], [6, 0, 6]);
  act(w, a, 0, 0.99); assert.equal(a.score, 8);
  act(w, a, 0, 0.1); assert.deepEqual([a.score, a.wobble], [6, 0]);
});

test('boss: okrzyk podwaja cios kolegi, a zero życia kończy grę', () => {
  const w = world('boss');
  const a = w.room.join('A', 0), b = w.room.join('B', 0);
  w.room.start();
  assert.equal(w.room.boss.hp, 270);
  act(w, a, 2);
  assert.ok(b.boost);
  act(w, b, 0);
  assert.equal(b.score, 24);
  assert.equal(b.boost, false);
  assert.equal(w.room.boss.hp, 242);
  w.room.boss.hp = 5;
  act(w, a, 0);
  assert.equal(a.score, 9, 'liczą się tylko zadane obrażenia');
  assert.equal(w.room.phase, 'podium');
  assert.equal(w.room.viewPlayer(b.id).boss.hp, 0);
});

test('lina: równe drużyny, przewaga na osobę i koniec', () => {
  const w = world('lina');
  const a = w.room.join('A', 0);
  assert.throws(() => w.room.start(), /dwóch/);
  const b = w.room.join('B', 0), c = w.room.join('C', 0);
  w.room.start();
  assert.deepEqual([a.team, b.team, c.team], [0, 1, 0]);
  act(w, b, 0);
  assert.equal(w.room.rope(), -2);
  act(w, a, 2);
  assert.equal(a.score, 4, 'przegrywający ciągną mocniej');
  assert.equal(w.room.rope(), 0);
  assert.equal(w.room.join('D', 0).team, 1, 'spóźniony trafia do mniejszej drużyny');
  c.score = 40;
  act(w, a, 0);
  assert.equal(w.room.phase, 'podium');
});

test('stawka: zakład musi być jednym z trzech', () => {
  const w = world('stawka');
  const a = w.room.join('A', 0);
  w.room.start();
  for (const bad of ['length', 'map', '1', 3, null]) w.room.choose(a.id, bad);
  assert.equal(a.bet, null);
});

test('lina: spóźniony gracz nie przesuwa liny', () => {
  const w = world('lina');
  const [a, b, c, d] = ['A', 'B', 'C', 'D'].map((n) => w.room.join(n, 0));
  w.room.start();
  [a.score, b.score, c.score, d.score] = [16, 5, 15, 5];
  const before = w.room.rope();
  w.room.join('E', 0);
  assert.equal(w.room.rope(), before);
});
