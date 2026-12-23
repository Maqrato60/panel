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

// Podsumowanie dowolnych liczb: out = średnia, mediana, najmniejsza, największa, suma. Sortuje values w miejscu.
// Ranking: pierwsze miejsce daje tyle punktów, ile jest opcji, każde następne o jeden mniej. Puste miejsca to -1.
EXPORT(punkty_rankingu) void rank_points(const i32* picks, i32 people, i32 options, i32* points) {
  for (i32 k = 0; k < options; k++) points[k] = 0;
  for (i32 p = 0; p < people; p++) {
    for (i32 place = 0; place < options; place++) {
      const i32 option = picks[p * options + place];
      if (option >= 0 && option < options) points[option] += options - place;
    }
  }
}

EXPORT(podsumuj_liczby) void summarize(double* values, i32 count, double* out) {
    for (i32 k = 0; k < 5; ++k) out[k] = 0;
    if (count <= 0) return;
    // Sortowanie Shella: krótkie, bez dodatkowej pamięci i szybkie dla kilku tysięcy liczb.
    for (i32 gap = count / 2; gap > 0; gap /= 2)
        for (i32 k = gap; k < count; ++k) {
            const double value = values[k];
            i32 at = k;
            for (; at >= gap && values[at - gap] > value; at -= gap) values[at] = values[at - gap];
            values[at] = value;
        }
    for (i32 k = 0; k < count; ++k) out[4] += values[k];
    out[0] = out[4] / count;
    out[1] = (values[(count - 1) / 2] + values[count / 2]) / 2;
    out[2] = values[0];
    out[3] = values[count - 1];
}

// ---------------------------------------------------------------- kod QR
// Tryb bajtowy, korekcja błędów M, wersje 1-10 (do 213 bajtów, z zapasem na każdy link do formularza).

using u8 = unsigned char;

static const i32 QR_CODEWORDS[11] = {0, 26, 44, 70, 100, 134, 172, 196, 242, 292, 346};
static const i32 QR_ECC[11] = {0, 10, 16, 26, 18, 24, 16, 18, 22, 22, 26};   // na blok
static const i32 QR_BLOCKS[11] = {0, 1, 1, 1, 2, 2, 4, 4, 4, 5, 5};
static const i32 QR_MAX = 57;

static u8 qr_data[346], qr_all[346], qr_fixed[QR_MAX * QR_MAX];

static u8 gf_multiply(u8 a, u8 b) {
    i32 r = 0;
    for (i32 k = 7; k >= 0; --k) {
        r = (r << 1) ^ ((r >> 7) * 0x11d);
        r ^= ((b >> k) & 1) * a;
    }
    return static_cast<u8>(r);
}

static void qr_set(u8* m, i32 size, i32 x, i32 y, bool dark) {
    if (x < 0 || y < 0 || x >= size || y >= size) return;
    m[y * size + x] = dark;
    qr_fixed[y * size + x] = 1;
}

static i32 distance(i32 a, i32 b) { return a > b ? a - b : b - a; }

static void qr_finder(u8* m, i32 size, i32 cx, i32 cy) {
    for (i32 dy = -4; dy <= 4; ++dy)
        for (i32 dx = -4; dx <= 4; ++dx) {
            const i32 ax = distance(dx, 0), ay = distance(dy, 0), ring = ax > ay ? ax : ay;
            qr_set(m, size, cx + dx, cy + dy, ring != 2 && ring != 4);
        }
}

static void qr_format(u8* m, i32 size, i32 mask) {
    const i32 data = mask;   // korekcja M ma bity 00
    i32 rem = data;
    for (i32 k = 0; k < 10; ++k) rem = (rem << 1) ^ ((rem >> 9) * 0x537);
    const i32 bits = ((data << 10) | rem) ^ 0x5412;
    auto bit = [bits](i32 k) { return ((bits >> k) & 1) != 0; };
    for (i32 k = 0; k <= 5; ++k) qr_set(m, size, 8, k, bit(k));
    qr_set(m, size, 8, 7, bit(6));
    qr_set(m, size, 8, 8, bit(7));
    qr_set(m, size, 7, 8, bit(8));
    for (i32 k = 9; k < 15; ++k) qr_set(m, size, 14 - k, 8, bit(k));
    for (i32 k = 0; k < 8; ++k) qr_set(m, size, size - 1 - k, 8, bit(k));
    for (i32 k = 8; k < 15; ++k) qr_set(m, size, 8, size - 15 + k, bit(k));
    qr_set(m, size, 8, size - 8, true);
}

static bool qr_mask(i32 mask, i32 x, i32 y) {
    switch (mask) {
        case 0: return (x + y) % 2 == 0;
        case 1: return y % 2 == 0;
        case 2: return x % 3 == 0;
        case 3: return (x + y) % 3 == 0;
        case 4: return (x / 3 + y / 2) % 2 == 0;
        case 5: return x * y % 2 + x * y % 3 == 0;
        case 6: return (x * y % 2 + x * y % 3) % 2 == 0;
        default: return ((x + y) % 2 + x * y % 3) % 2 == 0;
    }
}

static void qr_apply(u8* m, i32 size, i32 mask) {
    for (i32 y = 0; y < size; ++y)
        for (i32 x = 0; x < size; ++x)
            if (!qr_fixed[y * size + x]) m[y * size + x] ^= qr_mask(mask, x, y);
}

// Im mniej długich pasów, bloków i wzorów podobnych do narożników, tym łatwiej zeskanować kod.
static i32 qr_penalty(const u8* m, i32 size) {
    i32 score = 0, dark = 0;
    for (i32 turn = 0; turn < 2; ++turn)
        for (i32 a = 0; a < size; ++a) {
            i32 run = 0, last = -1;
            u32 window = 0;
            for (i32 b = 0; b < size; ++b) {
                const i32 v = turn ? m[b * size + a] : m[a * size + b];
                run = v == last ? run + 1 : 1;
                last = v;
                if (run == 5) score += 3;
                else if (run > 5) ++score;
                window = ((window << 1) | static_cast<u32>(v)) & 0x7ff;
                if (b >= 10 && (window == 0x5d0 || window == 0x05d)) score += 40;
            }
        }
    for (i32 y = 0; y < size; ++y)
        for (i32 x = 0; x < size; ++x) {
            const u8 v = m[y * size + x];
            dark += v;
            if (x + 1 < size && y + 1 < size && v == m[y * size + x + 1] && v == m[(y + 1) * size + x] && v == m[(y + 1) * size + x + 1]) score += 3;
        }
    return score + distance(dark * 20, size * size * 10) / (size * size) * 10;
}

// Zapisuje kod w out (bajt na pole, miejsce na 57*57) i zwraca długość boku, a 0, gdy tekst jest za długi.
EXPORT(kod_qr) i32 qr_code(const u8* text, i32 length, u8* out) {
    i32 version = 1, capacity = 0;
    for (; version <= 10; ++version) {
        capacity = QR_CODEWORDS[version] - QR_ECC[version] * QR_BLOCKS[version];
        if (4 + (version < 10 ? 8 : 16) + length * 8 <= capacity * 8) break;
    }
    if (version > 10 || length < 0) return 0;

    // Dane: tryb, długość, tekst, zakończenie i wypełnienie.
    for (u8& b : qr_data) b = 0;
    i32 at = 0;
    auto put = [&at](i32 value, i32 bits) {
        for (i32 k = bits - 1; k >= 0; --k, ++at) qr_data[at >> 3] |= static_cast<u8>(((value >> k) & 1) << (7 - (at & 7)));
    };
    put(4, 4);
    put(length, version < 10 ? 8 : 16);
    for (i32 k = 0; k < length; ++k) put(text[k], 8);
    const i32 room = capacity * 8 - at;
    put(0, room < 4 ? room : 4);
    at = (at + 7) & ~7;
    i32 pad = 0xec;
    while (at < capacity * 8) {
        put(pad, 8);
        pad ^= 0xec ^ 0x11;
    }

    // Korekcja błędów Reeda-Solomona, osobno dla każdego bloku, potem przeplot.
    const i32 blocks = QR_BLOCKS[version], ecc = QR_ECC[version];
    const i32 small = capacity / blocks, longer = capacity % blocks;   // ostatnie bloki mają o bajt więcej
    u8 divisor[30];
    for (u8& b : divisor) b = 0;
    divisor[ecc - 1] = 1;
    u8 root = 1;
    for (i32 k = 0; k < ecc; ++k) {
        for (i32 j = 0; j < ecc; ++j) {
            divisor[j] = gf_multiply(divisor[j], root);
            if (j + 1 < ecc) divisor[j] ^= divisor[j + 1];
        }
        root = gf_multiply(root, 2);
    }
    i32 start = 0;
    for (i32 b = 0; b < blocks; ++b) {
        const i32 size = small + (b >= blocks - longer ? 1 : 0);
        u8 rem[30];
        for (u8& r : rem) r = 0;
        for (i32 k = 0; k < size; ++k) {
            const u8 factor = qr_data[start + k] ^ rem[0];
            for (i32 j = 0; j + 1 < ecc; ++j) rem[j] = rem[j + 1];
            rem[ecc - 1] = 0;
            for (i32 j = 0; j < ecc; ++j) rem[j] ^= gf_multiply(divisor[j], factor);
            qr_all[k < small ? k * blocks + b : small * blocks + b - (blocks - longer)] = qr_data[start + k];
        }
        for (i32 j = 0; j < ecc; ++j) qr_all[capacity + j * blocks + b] = rem[j];
        start += size;
    }

    // Stałe elementy: linie synchronizacji, narożniki, znaczniki, informacje o wersji i masce.
    const i32 size = version * 4 + 17;
    for (i32 k = 0; k < size * size; ++k) out[k] = qr_fixed[k] = 0;
    for (i32 k = 0; k < size; ++k) {
        qr_set(out, size, 6, k, k % 2 == 0);
        qr_set(out, size, k, 6, k % 2 == 0);
    }
    qr_finder(out, size, 3, 3);
    qr_finder(out, size, size - 4, 3);
    qr_finder(out, size, 3, size - 4);
    if (version > 1) {
        i32 spots[3] = {6, size - 7, 0};
        i32 count = 2;
        if (version >= 7) {
            spots[1] = 6 + (size - 13) / 2;
            spots[2] = size - 7;
            count = 3;
        }
        for (i32 a = 0; a < count; ++a)
            for (i32 b = 0; b < count; ++b) {
                if ((a == 0 && b == 0) || (a == 0 && b == count - 1) || (a == count - 1 && b == 0)) continue;
                for (i32 dy = -2; dy <= 2; ++dy)
                    for (i32 dx = -2; dx <= 2; ++dx) {
                        const i32 ax = distance(dx, 0), ay = distance(dy, 0);
                        qr_set(out, size, spots[a] + dx, spots[b] + dy, (ax > ay ? ax : ay) != 1);
                    }
            }
    }
    if (version >= 7) {
        i32 rem = version;
        for (i32 k = 0; k < 12; ++k) rem = (rem << 1) ^ ((rem >> 11) * 0x1f25);
        const i32 bits = (version << 12) | rem;
        for (i32 k = 0; k < 18; ++k) {
            const bool dark = ((bits >> k) & 1) != 0;
            qr_set(out, size, size - 11 + k % 3, k / 3, dark);
            qr_set(out, size, k / 3, size - 11 + k % 3, dark);
        }
    }
    qr_format(out, size, 0);   // rezerwuje miejsce, właściwa maska niżej

    // Dane biegną zygzakiem od prawego dolnego rogu.
    i32 bit = 0;
    for (i32 right = size - 1; right >= 1; right -= 2) {
        if (right == 6) right = 5;
        for (i32 step = 0; step < size; ++step)
            for (i32 j = 0; j < 2; ++j) {
                const i32 x = right - j, y = ((right + 1) & 2) == 0 ? size - 1 - step : step;
                if (qr_fixed[y * size + x] || bit >= QR_CODEWORDS[version] * 8) continue;
                out[y * size + x] = (qr_all[bit >> 3] >> (7 - (bit & 7))) & 1;
                ++bit;
            }
    }

    i32 best = 0, best_score = 0x7fffffff;
    for (i32 mask = 0; mask < 8; ++mask) {
        qr_format(out, size, mask);
        qr_apply(out, size, mask);
        const i32 score = qr_penalty(out, size);
        if (score < best_score) {
            best = mask;
            best_score = score;
        }
        qr_apply(out, size, mask);   // drugie nałożenie cofa pierwsze
    }
    qr_format(out, size, best);
    qr_apply(out, size, best);
    return size;
}
