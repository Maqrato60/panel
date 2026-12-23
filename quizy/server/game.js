// Zasady gry. Bez sieci: czas, losowość i timery są wstrzykiwane, więc całość da się testować.
import { randomBytes } from 'node:crypto';

export const MAX_PLAYERS = 100;
export const AVATARS = 12;
export const INTRO_MS = 3500;
export const WRONG_LOCK_MS = 3000;
export const RACE_GOAL = 30;
export const HEARTS = 3;
const SURVIVAL_ROUNDS = 15;
const LOBBY_GRACE_MS = 20_000;
export const BLINK_MS = 4000; // tyle czekamy na powrót gracza, zanim pytanie zamknie się bez niego

// Tryby. sync: wszyscy widzą to samo pytanie; pozostałe idą własnym tempem na czas.
// reward: krok, do którego prowadzi dobra odpowiedź.
export const MODES = {
  klasyk: { sync: true },
  przetrwanie: { sync: true },
  skarbiec: { reward: 'chest' },
  wyscig: { reward: 'move' },
  fabryka: { reward: 'offer' },
  stawka: { sync: true },
  lowisko: { reward: 'act' },
  wieza: { reward: 'act' },
  boss: { reward: 'act' },
  lina: { reward: 'act' },
};
export const BET_MS = 9000;
export const ROPE_GOAL = 12;
const BETS = [0.1, 0.5, 1];
const TEAMS = ['Czerwoni', 'Niebiescy'];

// Zawartość skrzyń: waga i skutek.
const LOOT = [
  { weight: 30, make: (r) => ({ kind: 'gold', amount: 20 + Math.floor(r() * 5) * 10 }) },
  { weight: 14, make: () => ({ kind: 'gold', amount: 100 }) },
  { weight: 12, make: () => ({ kind: 'multiply', factor: 2 }) },
  { weight: 4, make: () => ({ kind: 'multiply', factor: 3 }) },
  { weight: 9, make: () => ({ kind: 'lose', percent: 25 }) },
  { weight: 4, make: () => ({ kind: 'lose', percent: 50 }) },
  { weight: 8, make: () => ({ kind: 'nothing' }) },
  { weight: 9, make: () => ({ kind: 'steal', percent: 10 }) },
  { weight: 7, make: () => ({ kind: 'steal', percent: 25 }) },
  { weight: 3, make: () => ({ kind: 'swap' }) },
];
const LOOT_TOTAL = LOOT.reduce((sum, l) => sum + l.weight, 0);

export function rollLoot(random) {
  let x = random() * LOOT_TOTAL;
  for (const loot of LOOT) {
    x -= loot.weight;
    if (x < 0) return loot.make(random);
  }
  return LOOT[0].make(random);
}

export function classicPoints(elapsedMs, limitMs, streak) {
  const share = Math.min(1, Math.max(0, elapsedMs / limitMs));
  return Math.round(1000 * (1 - share / 2)) + Math.min(500, Math.max(0, streak - 1) * 100);
}

export function cleanName(raw) {
  if (typeof raw !== 'string') return '';
  const flat = raw.normalize('NFC').replace(/[\p{C}\p{Zl}\p{Zp}]/gu, '').replace(/\s+/g, ' ').trim();
  return [...flat].slice(0, 16).join('').trim();
}

export class GameError extends Error {}

const defaultSchedule = (fn, ms) => {
  const t = setTimeout(fn, ms);
  return () => clearTimeout(t);
};

export class Room {
  constructor({ code, hostToken, quiz, mode, minutes = 5, now = Date.now, random = Math.random, schedule = defaultSchedule, notify = () => {} }) {
    Object.assign(this, { code, hostToken, quiz, mode, minutes, now, random, schedule, notify });
    this.rules = MODES[mode];
    this.players = new Map();
    this.order = [];
    this.phase = 'lobby';
    this.index = -1;
    this.endsAt = 0;
    this.cancelTimer = null;
    this.feed = [];
    this.nextId = 1;
    this.createdAt = now();
  }

  // --- gracze ---

  join(rawName, avatar) {
    if (this.phase === 'podium') throw new GameError('Ta gra już się skończyła.');
    if (this.mode === 'przetrwanie' && this.phase !== 'lobby') throw new GameError('Przetrwanie już trwa. Dołącz do następnej gry.');
    if (this.players.size >= MAX_PLAYERS) throw new GameError('Pokój jest pełny.');
    const name = cleanName(rawName);
    if (!name) throw new GameError('Wpisz swój nick.');
    const key = name.toLocaleLowerCase('pl');
    for (const p of this.players.values()) {
      if (p.name.toLocaleLowerCase('pl') === key) throw new GameError('Ktoś już ma ten nick. Wybierz inny.');
    }
    const player = {
      id: String(this.nextId++),
      token: randomBytes(16).toString('hex'),
      name,
      avatar: Number.isInteger(avatar) && avatar >= 0 && avatar < AVATARS ? avatar : 0,
      score: this.mode === 'stawka' ? 100 : 0, streak: 0, correct: 0, answered: 0,
      connected: true, goneAt: 0, answer: null, last: null, notice: null, run: null, dropLater: null,
      hearts: HEARTS, outAt: null, income: 0, paidAt: 0,
      bet: null, wobble: 0, safe: 0, boost: false, team: this.smallerTeam(),
    };
    // Lina liczy średnią, więc spóźniony dostaje średnią swojej drużyny i niczego nie przesuwa.
    if (this.mode === 'lina' && this.phase === 'running') {
      const mates = [...this.players.values()].filter((p) => p.team === player.team);
      if (mates.length) player.score = mates.reduce((sum, p) => sum + p.score, 0) / mates.length;
    }
    this.players.set(player.id, player);
    if (this.phase === 'running') this.enter(player);
    this.notify('all');
    return player;
  }

  reconnect(id, token) {
    const p = this.players.get(id);
    if (!p || p.token !== token) return null;
    p.dropLater?.();
    p.dropLater = null;
    p.connected = true;
    this.notify('all');
    return p;
  }

  disconnect(id) {
    const p = this.players.get(id);
    if (!p) return;
    p.connected = false;
    p.goneAt = this.now();
    if (this.phase === 'lobby') {
      p.dropLater = this.schedule(() => {
        if (this.phase === 'lobby' && !p.connected) this.remove(id);
      }, LOBBY_GRACE_MS);
    }
    if (this.phase === 'question') this.schedule(() => this.closeIfAllAnswered(), BLINK_MS);
    this.notify('all');
  }

  remove(id) {
    const p = this.players.get(id);
    if (!p) return;
    p.dropLater?.();
    this.players.delete(id);
    // Ktoś mógł właśnie wybierać tę osobę jako cel.
    for (const other of this.players.values()) {
      if (other.run?.step === 'target' && !this.targetsFor(other).length) this.settle(other, { kind: 'gold', amount: 50 });
    }
    this.closeIfAllAnswered();
    this.notify('all');
  }

  ranking() {
    this.payIncome();
    const alive = (p) => (p.outAt === null ? Infinity : p.outAt);
    return [...this.players.values()].sort((a, b) => {
      if (this.mode === 'przetrwanie') {
        if (alive(a) !== alive(b)) return alive(b) - alive(a);
        if (a.hearts !== b.hearts) return b.hearts - a.hearts;
      }
      return b.score - a.score || b.correct - a.correct || a.id - b.id;
    });
  }

  enter(p) {
    p.paidAt = this.now();
    this.dealQuestion(p);
  }

  // --- prowadzący ---

  start() {
    if (this.phase !== 'lobby') return;
    if (!this.players.size) throw new GameError('Poczekaj, aż ktoś dołączy.');
    if (this.mode === 'lina') {
      if (this.players.size < 2) throw new GameError('Do liny potrzeba przynajmniej dwóch graczy.');
      [...this.players.values()].forEach((p, i) => { p.team = i % 2; });
    }
    if (this.mode === 'boss') {
      const hp = this.players.size * this.minutes * 45;
      this.boss = { hp, max: hp };
    }
    if (!this.rules.sync) {
      this.phase = 'running';
      for (const p of this.players.values()) this.enter(p);
      this.setTimer(this.minutes * 60_000, () => this.finish());
      if (this.mode === 'fabryka') this.tick();
      this.notify('all');
    } else {
      const n = this.quiz.questions.length;
      if (this.mode === 'przetrwanie') while (this.order.length < Math.max(n, SURVIVAL_ROUNDS)) this.order.push(...this.shuffled(this.order.at(-1)));
      else this.order = Array.from({ length: n }, (_, i) => i);
      this.showIntro(0);
    }
  }

  // `seen`: ekran, na którym prowadzący kliknął. Spóźnione lub podwójne kliknięcie nic nie robi.
  next(seen) {
    if (!this.rules.sync) return;
    if (seen && (seen.phase !== this.phase || seen.index !== this.index)) return;
    if (this.phase === 'question') this.closeQuestion();
    else if (this.phase === 'reveal') {
      if (this.index === this.order.length - 1 || this.decided()) this.finish();
      else { this.phase = 'ranking'; this.notify('all'); }
    } else if (this.phase === 'ranking') this.showIntro(this.index + 1);
  }

  finish() {
    if (this.phase === 'lobby' || this.phase === 'podium') return;
    this.payIncome();
    this.clearTimer();
    this.cancelTick?.();
    this.phase = 'podium';
    this.notify('all');
  }

  dispose() {
    this.clearTimer();
    this.cancelTick?.();
    for (const p of this.players.values()) p.dropLater?.();
  }

  // Przetrwanie rozstrzygnięte: został jeden żywy (a w grze solo nikt).
  decided() {
    if (this.mode !== 'przetrwanie') return false;
    const alive = [...this.players.values()].filter((p) => p.hearts > 0).length;
    return alive === 0 || (alive === 1 && this.players.size > 1);
  }

  get limitMs() {
    const full = this.question.time * 1000;
    return this.mode === 'przetrwanie' ? Math.max(5000, Math.round(full * 0.92 ** this.index)) : full;
  }

  // --- klasyk i przetrwanie: wspólne pytanie ---

  showIntro(index) {
    this.index = index;
    this.phase = 'intro';
    for (const p of this.players.values()) { p.answer = null; p.last = null; p.bet = null; }
    this.setTimer(this.introMs, () => this.openQuestion());
    this.notify('all');
  }

  get introMs() { return this.mode === 'stawka' ? BET_MS : INTRO_MS; }

  // Stawka: obstawianie, gdy widać już pytanie, ale nie odpowiedzi.
  placeBet(id, i) {
    const p = this.players.get(id);
    if (this.phase !== 'intro' || !p || p.bet !== null || ![0, 1, 2].includes(i)) return;
    p.bet = i;
    if ([...this.players.values()].every((o) => o.bet !== null || !o.connected)) {
      this.clearTimer();
      this.openQuestion();
    } else this.notify([id]);
  }

  stake(p) { return Math.max(10, Math.round(p.score * BETS[p.bet ?? 0])); }

  openQuestion() {
    this.phase = 'question';
    this.startedAt = this.now();
    this.setTimer(this.limitMs, () => this.closeQuestion());
    this.notify('all');
  }

  closeQuestion() {
    this.clearTimer();
    this.phase = 'reveal';
    const limit = this.limitMs;
    for (const p of this.players.values()) {
      if (!p.hearts) { p.last = null; continue; }
      const right = p.answer !== null && this.question.answers[p.answer.choice].correct;
      p.streak = right ? p.streak + 1 : 0;
      let points = right ? classicPoints(p.answer.ms, limit, p.streak) : 0;
      // Poniżej 10 punktów nikt nie spada, żeby zawsze było co postawić.
      if (this.mode === 'stawka') points = right ? this.stake(p) : Math.max(10, p.score - this.stake(p)) - p.score;
      p.score += points;
      if (right) p.correct++;
      if (p.answer) p.answered++;
      if (this.mode === 'przetrwanie' && !right) {
        p.hearts--;
        if (!p.hearts) p.outAt = this.index;
      }
      p.last = { right, points, answered: p.answer !== null, streak: p.streak };
    }
    this.notify('all');
  }

  closeIfAllAnswered() {
    if (this.phase !== 'question') return;
    const active = [...this.players.values()].filter((p) => p.hearts && (p.connected || this.now() - p.goneAt < BLINK_MS));
    if (active.length && active.every((p) => p.answer)) this.closeQuestion();
  }

  get question() { return this.quiz.questions[this.order[this.index]]; }

  // --- ruchy gracza ---

  answer(id, choice) {
    const p = this.players.get(id);
    if (!p || !Number.isInteger(choice)) return;
    if (this.rules.sync) {
      if (this.phase !== 'question' || p.answer || !p.hearts || !this.question.answers[choice]) return;
      p.answer = { choice, ms: this.now() - this.startedAt };
      this.closeIfAllAnswered();
      if (this.phase === 'question') this.notify([id]);
      return;
    }
    if (this.phase !== 'running' || p.run.step !== 'question') return;
    const q = this.quiz.questions[p.run.order[p.run.pos]];
    if (!q.answers[choice]) return;
    p.answered++;
    p.run.choice = choice;
    if (q.answers[choice].correct) {
      p.correct++;
      p.run.step = this.rules.reward;
      if (p.run.step === 'offer') p.run.offers = this.makeOffers(p);
    } else {
      p.run.step = 'wrong';
      p.run.unlockAt = this.now() + WRONG_LOCK_MS;
    }
    this.notify([id]);
  }

  choose(id, i) {
    if (this.mode === 'skarbiec') this.openChest(id, i);
    else if (this.mode === 'wyscig') this.move(id, i);
    else if (this.mode === 'fabryka') this.takeOffer(id, i);
    else if (this.mode === 'stawka') this.placeBet(id, i);
    else if (this.rules.reward === 'act') this.act(id, i);
  }

  // Tryby z trzema ruchami do wyboru. Każdy ruch zwraca { title, delta, touched }.
  act(id, i) {
    const p = this.players.get(id);
    if (this.phase !== 'running' || p?.run?.step !== 'act' || ![0, 1, 2].includes(i)) return;
    const { title, delta, touched = [] } = this[`act_${this.mode}`](p, i);
    Object.assign(p.run, { step: 'result', title, delta });
    if (this.boss?.hp === 0 || (this.mode === 'lina' && Math.abs(this.rope()) >= ROPE_GOAL)) this.finish();
    else this.notify([id, ...touched]);
  }

  between(a, b) { return a + Math.floor(this.random() * (b - a + 1)); }

  act_lowisko(p, i) {
    const luck = this.random();
    let kg;
    if (i === 0) kg = this.between(3, 6);
    else if (i === 1) kg = luck < 0.8 ? this.between(4, 9) : 0;
    else kg = luck < 0.12 ? 30 : luck < 0.4 ? this.between(8, 14) : 0;
    p.score += kg;
    if (kg === 30) this.report(`${p.name} wyciąga potwora z otchłani!`);
    const title = kg === 30 ? 'Potwór z otchłani!' : kg >= 10 ? 'Wielki sum!' : kg >= 7 ? 'Tłusty karp!' : kg >= 5 ? 'Ładny leszcz' : kg ? 'Płotka' : i === 1 ? 'Żyłka pękła' : 'Stary but';
    return { title, delta: kg };
  }

  act_wieza(p, i) {
    const before = p.score;
    if (i === 2) {
      p.score += 1;
      p.wobble = 0;
      p.safe = p.score;
      return { title: 'Wieża stoi pewnie', delta: 1 };
    }
    p.wobble += i ? 20 : 8;
    if (this.random() * 100 < p.wobble) {
      p.score = p.safe;
      p.wobble = 0;
      if (before > p.score) this.report(`Wieża gracza ${p.name} runęła z ${before} na ${p.score}`);
      return { title: 'Wieża się zawala!', delta: p.score - before };
    }
    p.score += i ? 5 : 2;
    return { title: 'Coraz wyżej!', delta: p.score - before };
  }

  act_boss(p, i) {
    let hit = i === 0 ? 12 : i === 1 ? (this.random() < 0.5 ? 28 : 0) : 4;
    const doubled = p.boost;
    if (doubled) { hit *= 2; p.boost = false; }
    hit = Math.min(hit, this.boss.hp);
    this.boss.hp -= hit;
    p.score += hit;
    if (hit >= 40) this.report(`${p.name} trafia za ${hit}!`);
    const touched = [];
    if (i === 2) {
      const others = [...this.players.values()].filter((o) => o !== p && o.connected && !o.boost);
      const friend = others.length ? others[this.between(0, others.length - 1)] : p;
      friend.boost = true;
      this.report(`${p.name} zagrzewa do walki: ${friend.name}`);
      if (friend !== p) { this.tell(friend, `${p.name} podwaja Twój następny cios!`); touched.push(friend.id); }
    }
    return { title: !hit ? 'Czar chybił' : doubled ? 'Podwójny cios!' : i === 2 ? 'Do boju!' : 'Trafienie!', delta: hit, touched };
  }

  act_lina(p, i) {
    const losing = p.team === 0 ? this.rope() < 0 : this.rope() > 0;
    const pull = i === 0 ? 2 : i === 1 ? (this.random() < 0.5 ? 5 : 0) : losing ? 4 : 1;
    p.score += pull;
    if (pull >= 4) this.report(`${p.name} ciągnie za ${pull}!`);
    return { title: pull ? 'Ciągniesz!' : 'Lina wyślizguje się', delta: pull };
  }

  smallerTeam() {
    const n = [0, 0];
    for (const p of this.players.values()) n[p.team]++;
    return n[1] < n[0] ? 1 : 0;
  }

  // Przewaga na osobę, żeby nierówne drużyny miały równe szanse. Plus: Czerwoni, minus: Niebiescy.
  rope() {
    const sum = [0, 0], n = [0, 0];
    for (const p of this.players.values()) { sum[p.team] += p.score; n[p.team]++; }
    return sum[0] / Math.max(1, n[0]) - sum[1] / Math.max(1, n[1]);
  }

  openChest(id, chest) {
    const p = this.players.get(id);
    if (this.phase !== 'running' || p?.run?.step !== 'chest' || ![0, 1, 2].includes(chest)) return;
    let loot = rollLoot(this.random);
    p.run.chest = chest;
    p.run.others = [rollLoot(this.random), rollLoot(this.random)];
    if (loot.kind === 'steal' || loot.kind === 'swap') {
      if (this.targetsFor(p).length) {
        p.run.step = 'target';
        p.run.loot = loot;
        this.notify([id]);
        return;
      }
      loot = { kind: 'gold', amount: 50 };
    }
    // Mnożenie i strata przy pustej sakiewce byłyby niczym, więc zamieniamy je na złoto.
    if (!p.score && (loot.kind === 'multiply' || loot.kind === 'lose')) loot = { kind: 'gold', amount: 50 };
    this.settle(p, loot);
    this.notify([id]);
  }

  pickTarget(id, targetId) {
    const p = this.players.get(id);
    const victim = this.players.get(targetId);
    if (this.phase !== 'running' || p?.run?.step !== 'target' || !victim || victim === p) return;
    this.settle(p, p.run.loot, victim);
    this.notify([id, targetId]);
  }

  nextQuestion(id) {
    const p = this.players.get(id);
    if (this.phase !== 'running' || !p?.run) return;
    if (p.run.step === 'wrong' ? this.now() < p.run.unlockAt : p.run.step !== 'result') return;
    this.dealQuestion(p);
    this.notify([id]);
  }

  // --- wyścig: 0 pewny krok, 1 ryzykowny skok, 2 psota liderowi ---

  move(id, choice) {
    const p = this.players.get(id);
    if (this.phase !== 'running' || p?.run?.step !== 'move' || ![0, 1, 2].includes(choice)) return;
    const before = p.score;
    const touched = [id];
    const steps = choice === 0 ? 2 : choice === 1 ? (this.random() < 0.5 ? 5 : -1) : 1;
    let victim;
    if (choice === 2) {
      victim = this.ranking().find((o) => o !== p && o.score > 0);
      if (victim) {
        victim.score = Math.max(0, victim.score - 2);
        this.tell(victim, `${p.name} podkłada Ci nogę: 2 pola w tył!`);
        this.report(`${p.name} podkłada nogę graczowi ${victim.name}`);
        touched.push(victim.id);
      }
    } else if (choice === 1) this.report(steps > 0 ? `${p.name} skacze o 5 pól!` : `${p.name} potyka się przy skoku`);
    p.score = Math.min(RACE_GOAL, Math.max(0, p.score + steps));
    Object.assign(p.run, { step: 'result', move: choice, delta: p.score - before, victim: victim?.name });
    if (p.score >= RACE_GOAL) this.finish();
    else this.notify(touched);
  }

  // --- fabryka: maszyny zarabiają same ---

  makeOffers(p) {
    const level = 1 + Math.floor(p.correct / 4);
    const machine = (2 + Math.floor(this.random() * 4)) * level;
    return [
      { kind: 'machine', income: machine },
      { kind: 'boost', income: Math.max(2, Math.ceil(p.income * 0.3)) },
      { kind: 'cash', amount: Math.max(40, p.income * 15) },
    ];
  }

  takeOffer(id, i) {
    const p = this.players.get(id);
    const offer = Number.isInteger(i) && p?.run?.step === 'offer' ? p.run.offers[i] : null;
    if (this.phase !== 'running' || !offer) return;
    this.payIncome();
    if (offer.amount) p.score += offer.amount;
    else p.income += offer.income;
    p.run.step = 'result';
    p.run.offer = offer;
    this.notify([id]);
  }

  payIncome() {
    if (this.mode !== 'fabryka' || this.phase !== 'running') return;
    const now = Math.min(this.now(), this.endsAt);
    for (const p of this.players.values()) {
      p.score += (p.income * Math.max(0, now - p.paidAt)) / 1000;
      p.paidAt = now;
    }
  }

  tick() {
    this.cancelTick = this.schedule(() => {
      if (this.phase !== 'running') return;
      this.notify([]);
      this.tick();
    }, 1000);
  }

  tell(p, text) { p.notice = { id: (p.notice?.id ?? 0) + 1, text }; }

  report(text) { this.feed = [{ id: (this.feed[0]?.id ?? 0) + 1, text }, ...this.feed].slice(0, 6); }

  // --- własne tempo: kolejka pytań każdego gracza ---

  shuffled(lastSeen) {
    const n = this.quiz.questions.length;
    const order = Array.from({ length: n }, (_, i) => i);
    for (let i = n - 1; i > 0; i--) {
      const j = Math.floor(this.random() * (i + 1));
      [order[i], order[j]] = [order[j], order[i]];
    }
    if (n > 1 && order[0] === lastSeen) [order[0], order[n - 1]] = [order[n - 1], order[0]];
    return order;
  }

  dealQuestion(p) {
    const n = this.quiz.questions.length;
    let order = p.run?.order;
    let pos = p.run ? p.run.pos + 1 : 0;
    if (!order || pos >= n) {
      order = this.shuffled(order?.[n - 1]);
      pos = 0;
    }
    p.run = { order, pos, step: 'question' };
  }

  targetsFor(p) {
    return this.ranking().filter((o) => o !== p && o.score > 0).slice(0, 12);
  }

  settle(p, loot, victim) {
    const before = p.score;
    let text;
    switch (loot.kind) {
      case 'gold': p.score += loot.amount; break;
      case 'multiply':
        p.score *= loot.factor;
        if (p.score) text = `${p.name} mnoży złoto ×${loot.factor}`;
        break;
      case 'lose':
        p.score -= Math.round((p.score * loot.percent) / 100);
        if (before) text = `${p.name} traci ${before - p.score} złota`;
        break;
      case 'steal': {
        const amount = Math.ceil((victim.score * loot.percent) / 100);
        victim.score -= amount;
        p.score += amount;
        this.tell(victim, `${p.name} kradnie Ci ${amount} złota!`);
        text = `${p.name} okrada gracza ${victim.name} (${amount})`;
        break;
      }
      case 'swap':
        [p.score, victim.score] = [victim.score, p.score];
        this.tell(victim, `${p.name} zamienia się z Tobą złotem!`);
        text = `${p.name} zamienia się złotem z graczem ${victim.name}`;
        break;
    }
    p.run.step = 'result';
    p.run.loot = loot;
    p.run.delta = p.score - before;
    p.run.victim = victim?.name;
    if (text) this.report(text);
  }

  // --- widoki: prawidłowa odpowiedź wychodzi dopiero po odpowiedzi/odsłonięciu ---

  base() {
    return {
      code: this.code, mode: this.mode, phase: this.phase, title: this.quiz.title,
      index: this.index, total: this.order.length, goal: RACE_GOAL, introMs: this.introMs, count: this.players.size,
      length: this.minutes * 60_000, endsIn: Math.max(0, this.endsAt - this.now()),
      ...(this.boss && { boss: this.boss }),
      ...(this.mode === 'lina' && { teams: TEAMS, rope: Math.max(-1, Math.min(1, this.rope() / ROPE_GOAL)) }),
    };
  }

  publicQuestion(q, reveal) {
    return {
      text: q.text, time: this.rules.sync ? this.limitMs / 1000 : q.time,
      answers: q.answers.map((a) => (reveal ? { text: a.text, correct: a.correct } : { text: a.text })),
    };
  }

  viewHost() {
    const card = (p) => ({ id: p.id, name: p.name, avatar: p.avatar, score: Math.floor(p.score), hearts: p.hearts, income: p.income, team: p.team, correct: p.correct, answered: p.answered, connected: p.connected, points: p.last?.points ?? 0 });
    const v = { ...this.base(), role: 'host', players: this.ranking().map(card), feed: this.feed };
    if (this.phase === 'lobby') v.players.sort((a, b) => a.id - b.id);
    if (this.rules.sync && this.question && this.phase !== 'podium') {
      const reveal = this.phase === 'reveal' || this.phase === 'ranking';
      v.question = this.publicQuestion(this.question, reveal);
      if (this.phase === 'intro') delete v.question.answers;
      v.activeCount = [...this.players.values()].filter((p) => p.connected && p.hearts).length;
      v.answeredCount = [...this.players.values()].filter((p) => p.answer).length;
      if (reveal) v.votes = this.question.answers.map((_, i) => [...this.players.values()].filter((p) => p.answer?.choice === i).length);
    }
    return v;
  }

  viewPlayer(id) {
    const p = this.players.get(id);
    if (!p) return null;
    const place = this.ranking().indexOf(p) + 1;
    const v = {
      ...this.base(), role: 'player', notice: p.notice,
      me: { id: p.id, name: p.name, avatar: p.avatar, score: Math.floor(p.score), hearts: p.hearts, income: p.income, wobble: p.wobble, safe: p.safe, boost: p.boost, team: p.team, correct: p.correct, answered: p.answered, place },
    };
    if (this.phase === 'podium') return v;
    if (this.rules.sync && this.question) {
      const reveal = this.phase === 'reveal' || this.phase === 'ranking';
      v.question = this.publicQuestion(this.question, reveal);
      if (this.phase === 'intro') delete v.question.answers;
      if (this.mode === 'stawka') { v.bet = p.bet; v.stake = this.stake(p); v.stakes = BETS.map((b) => Math.max(10, Math.round(p.score * b))); }
      v.choice = p.answer?.choice ?? null;
      if (reveal) v.last = p.last;
    }
    if (p.run) {
      const r = p.run;
      v.step = r.step;
      if (r.step === 'question' || r.step === 'wrong') {
        v.question = this.publicQuestion(this.quiz.questions[r.order[r.pos]], r.step === 'wrong');
        v.choice = r.choice ?? null;
        if (r.step === 'wrong') v.lockedFor = Math.max(0, r.unlockAt - this.now());
      }
      if (r.step === 'target') {
        v.loot = r.loot;
        v.targets = this.targetsFor(p).map((t) => ({ id: t.id, name: t.name, avatar: t.avatar, score: t.score }));
      }
      if (r.step === 'result') Object.assign(v, { loot: r.loot, delta: r.delta, victim: r.victim, chest: r.chest, others: r.others, move: r.move, offer: r.offer, title: r.title });
      if (r.step === 'offer') v.offers = r.offers;
    }
    return v;
  }

  // --- timer ---

  setTimer(ms, fn) {
    this.clearTimer();
    this.endsAt = this.now() + ms;
    this.cancelTimer = this.schedule(() => { this.cancelTimer = null; fn(); }, ms);
  }

  clearTimer() {
    this.cancelTimer?.();
    this.cancelTimer = null;
    this.endsAt = 0;
  }
}
