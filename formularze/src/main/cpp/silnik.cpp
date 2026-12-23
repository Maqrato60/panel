// Silnik wyników: liczy podsumowania odpowiedzi.
// Kompilowany do WebAssembly (patrz zbuduj.sh), działa w przeglądarce organizatora.
// Bez biblioteki standardowej, więc plik .wasm ma około kilobajta.

using i32 = int;
using u32 = unsigned int;

#define EXPORT(name) extern "C" __attribute__((export_name(#name)))

extern unsigned char __heap_base;
static u32 heap_top = 0;

static u32 heap_start() {
    return (reinterpret_cast<u32>(&__heap_base) + 7u) & ~7u;
}

// Zwalnia całą pamięć roboczą przed kolejnym pytaniem.
EXPORT(wyczysc) void clear_memory() { heap_top = heap_start(); }

// Rezerwuje pamięć na dane z JavaScriptu; 0 oznacza brak miejsca.
EXPORT(rezerwuj) u32 reserve(u32 bytes) {
    if (!heap_top) heap_top = heap_start();
    const u32 start = heap_top;
    const u32 end = (start + bytes + 7u) & ~7u;
    if (end < start) return 0;
    const u32 have = __builtin_wasm_memory_size(0) * 65536u;
    if (end > have) {
        const u32 pages = (end - have + 65535u) / 65536u;
        if (__builtin_wasm_memory_grow(0, pages) == static_cast<u32>(-1)) return 0;
    }
    heap_top = end;
    return start;
}

// Każda odpowiedź to maska bitowa: bit k = wybrano opcję k.
// Zapisuje liczbę głosów na każdą opcję i zwraca najczęściej wybieraną (-1, gdy brak głosów).
EXPORT(policz) i32 tally(const u32* masks, i32 people, i32 options, i32* votes) {
    for (i32 k = 0; k < options; ++k) votes[k] = 0;
    for (i32 p = 0; p < people; ++p)
        for (i32 k = 0; k < options; ++k) votes[k] += (masks[p] >> k) & 1u;
    i32 best = -1;
    for (i32 k = 0; k < options; ++k)
        if (votes[k] > 0 && (best < 0 || votes[k] > votes[best])) best = k;
    return best;
}

// Szuka dwóch opcji, które razem pasują największej liczbie osób
// (np. dwóch terminów gry). Zapisuje je w pair i zwraca liczbę osób.
EXPORT(najlepsza_para) i32 best_pair(const u32* masks, i32 people, i32 options, i32* pair) {
    i32 best = 0;
    pair[0] = pair[1] = -1;
    for (i32 a = 0; a < options; ++a)
        for (i32 b = a + 1; b < options; ++b) {
            const u32 both = (1u << a) | (1u << b);
            i32 covered = 0;
            for (i32 p = 0; p < people; ++p) covered += (masks[p] & both) != 0;
            if (covered > best) {
                best = covered;
                pair[0] = a;
                pair[1] = b;
            }
        }
    return best;
}

// Średnia ocen ze skali.
EXPORT(srednia) double mean(const i32* values, i32 count) {
    if (count <= 0) return 0;
    double sum = 0;
    for (i32 k = 0; k < count; ++k) sum += values[k];
    return sum / count;
}

// Mediana przez zliczanie wartości, bo skala to 0-10.
EXPORT(mediana) double median(const i32* values, i32 count) {
    if (count <= 0) return 0;
    i32 seen[11];
    for (i32& s : seen) s = 0;
    for (i32 k = 0; k < count; ++k)
        if (values[k] >= 0 && values[k] <= 10) ++seen[values[k]];
    const i32 low = (count - 1) / 2, high = count / 2;
    i32 passed = 0, a = -1, b = -1;
    for (i32 v = 0; v <= 10; ++v) {
        passed += seen[v];
        if (a < 0 && passed > low) a = v;
        if (b < 0 && passed > high) b = v;
    }
    return (a + b) / 2.0;
}

// Tasuje osoby i rozdziela je równo do pokoi po najwyżej size osób.
// rooms[k] to numer pokoju osoby k; zwraca liczbę pokoi.
EXPORT(losuj_pokoje) i32 draw_rooms(i32* order, i32* rooms, i32 people, i32 size, u32 seed) {
    if (people <= 0 || size <= 0) return 0;
    u32 state = seed ? seed : 1u;
    for (i32 k = 0; k < people; ++k) order[k] = k;
    for (i32 k = people - 1; k > 0; --k) {
        state ^= state << 13;   // xorshift32
        state ^= state >> 17;
        state ^= state << 5;
        const i32 other = static_cast<i32>(state % static_cast<u32>(k + 1));
        const i32 kept = order[k];
        order[k] = order[other];
        order[other] = kept;
    }
    const i32 count = (people + size - 1) / size;
    for (i32 k = 0; k < people; ++k) rooms[order[k]] = k % count;
    return count;
}
