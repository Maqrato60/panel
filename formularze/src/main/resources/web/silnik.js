// Most do silnika napisanego w C++ (src/main/cpp/silnik.cpp).

let loading;
export function engine() {
  loading ??= fetch(new URL("silnik.wasm", import.meta.url))
    .then((r) => { if (!r.ok) throw new Error("silnik.wasm: " + r.status); return r.arrayBuffer(); })
    .then((bytes) => WebAssembly.instantiate(bytes))
    .then(({ instance }) => wrap(instance.exports))
    .catch((err) => { loading = undefined; throw err; });
  return loading;
}

function wrap(cpp) {
  const room = (count) => {
    const at = cpp.rezerwuj(count * 4);
    if (!at && count) throw new Error("Silnikowi zabrakło pamięci");
    return at;
  };
  const ints = (at, count) => Array.from(new Int32Array(cpp.memory.buffer, at, count));
  const put = (values) => {
    const at = room(values.length);
    new Int32Array(cpp.memory.buffer, at, values.length).set(values);
    return at;
  };
  return {
    // picks: dla każdej osoby lista numerów wybranych opcji
    choices(picks, options) {
      cpp.wyczysc();
      const masks = put(picks.map((p) => p.reduce((mask, k) => mask | (1 << k), 0)));
      const votes = room(options), pair = room(2);
      const best = cpp.policz(masks, picks.length, options, votes);
      const covered = cpp.najlepsza_para(masks, picks.length, options, pair);
      return { votes: ints(votes, options), best, pair: ints(pair, 2), covered };
    },
    rooms(people, size) {
      cpp.wyczysc();
      const order = room(people), rooms = room(people);
      const [seed] = crypto.getRandomValues(new Uint32Array(1));
      const count = cpp.losuj_pokoje(order, rooms, people, size, seed);
      return { count, rooms: ints(rooms, people) };
    },
    scale(values, max) {
      cpp.wyczysc();
      const at = put(values);
      const masks = put(values.map((v) => 1 << v));
      const votes = room(max + 1);
      cpp.policz(masks, values.length, max + 1, votes);
      return { mean: cpp.srednia(at, values.length), median: cpp.mediana(at, values.length), votes: ints(votes, max + 1) };
    },
  };
}
