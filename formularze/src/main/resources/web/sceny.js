// Rysunki do wyglądów formularza. Wszystkie są narysowane tutaj od zera. Górę zostawiają pustą, bo tam jest kolor tła i tytuł.
import { astronaut, drawing } from "./ui.js";

const INK = "#17202b";
const line = (d, more = "") => `<path d="${d}" fill="none" ${more}/>`;
const shape = (d, fill, more = "") => `<path d="${d}" fill="${fill}" ${more}/>`;
const box = (x, y, w, h, fill, more = "") => `<rect x="${x}" y="${y}" width="${w}" height="${h}" fill="${fill}" ${more}/>`;
const dot = (x, y, r, fill, more = "") => `<circle cx="${x}" cy="${y}" r="${r}" fill="${fill}" ${more}/>`;
const plain = 'stroke="none"';
const times = (n, make) => Array.from({ length: n }, (_, k) => make(k)).join("");

// Obrazek z kwadratów: każda litera to kolor z palety, kropka to puste pole.
const pixels = (rows, palette, size, x, y) => rows.map((row, r) => [...row].map((c, k) =>
  palette[c] ? `<rect x="${x + k * size}" y="${y + r * size}" width="${size + 0.4}" height="${size + 0.4}" fill="${palette[c]}"/>` : "").join("")).join("");

function blocks() {
  const palette = { g: "#6dbb45", G: "#569a35", d: "#96653d", D: "#7d5230", s: "#8b949c", S: "#747d85", o: "#4fd0c9", t: "#6b4526", l: "#3f8f3a", L: "#347a31", w: "#f4f6f7", W: "#dbe1e5", f: "#e9b99a", e: INK, c: "#fff" };
  const ground = ["gGggGgggGggGgggGgGgg", "dgddGddgdddgGddgdddd", "dDddDdddDdddddDddDdd", "ddDsddDdddSsddddDddd", "sddsSsdddsSosSddssSd", "SsSsosSssSsssSsSoSss"];
  const tree = ["..lLll..", ".lllLll.", "lLllllLl", "llLllLll", "...tt...", "...tt...", "...tt..."];
  const sheep = ["wWwwwW...", "wwwWwwwff", "WwwwwwWef", "wwWwwwwff", "wwwwWww..", ".f....f..", ".f....f.."];
  return `<g ${plain} shape-rendering="crispEdges">${pixels(["ccccc..", ".ccccccc"], palette, 14, 40, 14)}${pixels(["..cccc", "ccccc."], palette, 14, 270, 40)}`
    + `${pixels(tree, palette, 16, 34, 48)}${pixels(sheep, palette, 10, 236, 90)}${pixels(ground, palette, 20, 0, 160)}</g>`;
}

const platform = (x, y, w, fill) => box(x, y, w, 24, fill, 'rx="4"') + box(x + 4, y + 15, w - 8, 7, INK, `${plain} opacity=".22"`);
function course() {
  return platform(-10, 214, 120, "#3d7edb") + platform(136, 176, 74, "#e4483f") + platform(238, 136, 70, "#45b05a") + platform(330, 96, 84, "#8a55d1")
    + line("M372 96V34") + shape("M372 36l32 11-32 12z", "#ffe14d")
    + box(156, 104, 34, 34, "#7fdccf", 'rx="6"') + dot(167, 119, 2.5, INK, plain) + dot(180, 119, 2.5, INK, plain) + line("M166 127q8 6 15 0", 'stroke-width="3"')
    + shape("M150 138h46v26h-46z", "#fff") + shape("M134 116l16 20v16l-20-24z", "#7fdccf") + shape("M212 116l-16 20v16l20-24z", "#7fdccf")
    + shape("M150 164h21v12h-21zM175 164h21v12h-21z", "#26437d") + box(-10, 238, 420, 30, "#e0672e", plain)
    + times(11, (k) => shape(`M${k * 40 - 10} 262l20-26 20 26z`, "#b9401f", 'stroke-width="3"'));
}

function arena() {
  return shape("M70 0l70 210H20zM330 0l50 210H260z", "#fff", `${plain} opacity=".08"`) + shape("M200 0l90 220H110z", "#fff", `${plain} opacity=".1"`)
    + box(110, 206, 180, 60, "#e4483f") + box(20, 228, 100, 40, "#3d7edb") + box(280, 236, 100, 30, "#45b05a")
    + line("M160 74c-46-4-44 54 8 56M240 74c46-4 44 54-8 56", 'stroke-width="16"') + line("M160 74c-46-4-44 54 8 56M240 74c46-4 44 54-8 56", 'stroke="#ffc933" stroke-width="7"')
    + shape("M154 56h92v44c0 34-20 54-46 54s-46-20-46-54z", "#ffc933") + shape("M190 154h20v24h-20z", "#ffc933") + shape("M166 178h68v28h-68z", "#c98f12")
    + shape("M200 78l8 17 18 2-13 13 3 18-16-9-16 9 3-18-13-13 18-2z", "#fff", 'stroke-width="3"')
    + [[40, 40, "#f06cc0"], [90, 110, "#ffc933"], [330, 60, "#4fe0dc"], [364, 130, "#f06cc0"], [300, 20, "#ffc933"], [120, 24, "#4fe0dc"]].map(([x, y, c]) => box(x, y, 10, 16, c, `${plain} transform="rotate(${x % 70} ${x} ${y})"`)).join("");
}

const pawn = (x, y, fill) => shape(`M${x - 24} ${y}c0-26 14-26 14-50h20c0 24 14 24 14 50z`, fill) + dot(x, y - 62, 18, fill);
function table() {
  const tiles = ["#ffc933", "#f2685a", "#fff", "#4fb7e0", "#ffc933", "#fff", "#f2685a", "#4fb7e0"];
  return shape("M-10 200h420v70H-10z", "#8a5230") + shape("M20 236L60 176h280l40 60z", "#fff")
    + times(8, (k) => shape(`M${60 + k * 35} 178h35l${(k - 3) * 1.4} 22h-35z`, tiles[k], 'stroke-width="3"'))
    + pawn(96, 196, "#e4483f") + pawn(160, 216, "#3d7edb")
    + `<g transform="rotate(-12 270 160)">` + box(236, 126, 66, 66, "#fff", 'rx="12"') + [[253, 143], [285, 143], [269, 159], [253, 175], [285, 175]].map(([x, y]) => dot(x, y, 6, INK, plain)).join("") + "</g>"
    + box(326, 168, 40, 56, "#ffc933", 'rx="6" transform="rotate(14 346 196)"') + shape("M346 182l7 14-7 14-7-14z", "#e4483f", 'stroke-width="3"');
}

const balloon = (x, y, fill) => line(`M${x} ${y + 40}q-10 30 4 62t-4 60`, 'stroke-width="3"') + shape(`M${x - 6} ${y + 46}l6-9 6 9z`, fill, 'stroke-width="3"') + `<ellipse cx="${x}" cy="${y}" rx="31" ry="39" fill="${fill}"/>` + line(`M${x - 15} ${y - 10}q3-14 14-17`, 'stroke="#fff" stroke-width="5"');
function party() {
  return balloon(58, 74, "#3d7edb") + balloon(112, 46, "#ffc933") + balloon(344, 62, "#45b05a")
    + shape("M-10 236h420v34H-10z", "#7a4bb8") + times(9, (k) => dot(k * 50, 238, 25, "#7a4bb8", 'stroke-width="4"')) + box(-10, 240, 420, 30, "#7a4bb8", plain)
    + box(160, 168, 150, 66, "#8a5230", 'rx="8"') + box(182, 122, 106, 50, "#fff1d6", 'rx="8"')
    + shape("M160 184v-8q0-10 10-10h130q10 0 10 10v8q-10 18-19 0-9 18-19 0-9 18-19 0-9 18-19 0-9 18-19 0-9 18-18 0-9 18-18 0-9 18-19 0z", "#f06cc0")
    + [[206, "#4fb7e0"], [235, "#ffc933"], [264, "#45b05a"]].map(([x, c]) => box(x - 5, 88, 10, 34, c, 'stroke-width="3"') + shape(`M${x} 64c12 14 6 20 0 20s-12-6 0-20z`, "#ffb31f", 'stroke-width="3"')).join("");
}

function cinema() {
  return shape("M110 62h180l60 210H50z", "#fff", `${plain} opacity=".12"`) + box(92, 20, 216, 122, "#f3f6fa", 'rx="6"') + shape("M182 56l50 26-50 26z", "#c8202f")
    + shape("M-10-10h84c6 90-20 150-30 280h-54zM410-10h-84c-6 90 20 150 30 280h54z", "#c8202f") + line("M22-10c2 90-8 170-12 280M50-10c0 80-14 130-20 190M378-10c-2 90 8 170 12 280M350-10c0 80 14 130 20 190", 'stroke-width="3"')
    + [[176, 176], [196, 166], [216, 174], [206, 158], [186, 160], [228, 178]].map(([x, y]) => dot(x, y, 14, "#fff1b8", 'stroke-width="3"')).join("")
    + shape("M158 178h86l-12 90h-62z", "#fff") + shape("M172 178h15l4 90h-13zM202 178h14l-2 90h-9z", "#e4483f", plain) + line("M158 178h86l-12 90h-62z");
}

function pitch() {
  const white = 'stroke="#fff" stroke-width="5"';
  return times(6, (k) => (k % 2 ? "" : shape(`M${-60 + k * 90} 270L${50 + k * 52} 120h52L${30 + k * 90} 270z`, "#fff", `${plain} opacity=".09"`))) + line("M-10 120h420M60 270q140-110 280 0", white)
    + shape("M112 26h176v94H112z", "#fff", `${plain} opacity=".12"`) + times(8, (k) => line(`M${132 + k * 20} 30v90`, 'stroke="#fff" stroke-width="1.500"')) + times(4, (k) => line(`M114 ${46 + k * 19}h172`, 'stroke="#fff" stroke-width="1.500"'))
    + line("M110 122V26h180v96", 'stroke-width="13"') + line("M110 122V26h180v96", 'stroke="#fff" stroke-width="6"')
    + dot(206, 202, 40, "#fff") + shape("M206 184l17 12-6 20h-22l-6-20z", INK) + line("M206 184v-20M223 196l20-8M217 216l12 18M195 216l-12 18M189 196l-20-8")
    + `<ellipse cx="206" cy="249" rx="34" ry="5" fill="${INK}" ${plain} opacity=".35"/>`;
}

const pine = (x, y, s) => `<g transform="translate(${x} ${y}) scale(${s})">` + box(-5, -14, 10, 18, "#6b4526") + shape("M0-96l26 40H14l20 42h-68l20-42h-12z", "#2f7d4b") + "</g>";
function camp() {
  return dot(334, 42, 25, "#ffe9a8") + dot(345, 34, 22, "#1f3f5f", plain) + [[60, 30], [130, 16], [210, 38], [270, 14], [380, 90], [24, 84]].map(([x, y]) => dot(x, y, 2.5, "#fff", plain)).join("")
    + shape("M-20 220L90 74l70 90 60-68 190 124v60H-20z", "#5b7fa3") + shape("M90 74l28 36-14 8-14-10-16 12-10-10zM220 96l34 22-16 10-14-8-14 10-12-10z", "#fff") + shape("M-10 214q200-34 420 0v60H-10z", "#3c9159")
    + pine(36, 222, 0.95) + pine(372, 226, 1.1) + shape("M106 236l64-96 74 96z", "#ff9d3b") + shape("M170 140l-20 96h42z", "#17202b") + shape("M170 140l-28 96h-36zM170 140l30 96h44z", "#ff9d3b") + line("M170 140l-7-13M170 140l8-13")
    + shape("M296 238c-24-10-14-34-2-46 2 12 8 10 8 0 0-14 6-20 8-22 4 22 24 30 18 52-3 10-12 16-32 16z", "#ffb31f") + shape("M306 238c-10-4-6-18 2-26 8 10 14 22 4 26z", "#e4483f", plain) + line("M282 246l52-10M282 236l52 10", 'stroke-width="7"');
}

const tower = (x, y, w, h, fill) => box(x, y, w, h, fill) + shape(`M${x - 6} ${y + 4}v-24h${w / 4}v10h${w / 8 + 3}v-10h${w / 4}v10h${w / 8 + 3}v-10h${w / 4 + 6}v24z`, fill);
function castle() {
  return dot(86, 58, 30, "#ffe9a8", plain) + tower(150, 96, 66, 150, "#9aa3b5") + tower(262, 122, 56, 130, "#9aa3b5") + box(206, 164, 66, 90, "#848da0")
    + line("M183 76V34") + shape("M183 34l38 11-38 12z", "#e4483f") + shape("M174 146v-14q9-12 18 0v14zM282 170v-14q8-11 16 0v14z", "#ffc933") + shape("M224 250v-34q15-22 30 0v34z", "#6b4526")
    + times(5, (k) => line(`M${[158, 192, 270, 160, 296][k]} ${[170, 196, 200, 220, 222][k]}h14`, 'stroke-width="3"')) + shape("M-10 240q200-22 420 0v30H-10z", "#4d8a57")
    + shape("M82 122l50 28v58l-50 30-50-30v-58z", "#e4483f") + shape("M82 146l28 46H54z", "#ff8478") + line("M82 122v24M132 150l-22 42 22 16M32 150l22 42-22 16M82 238l28-46M82 238l-28-46")
    + `<text x="82" y="188" text-anchor="middle" font-family="Grandstander,cursive" font-weight="800" font-size="24" fill="${INK}" ${plain}>20</text>`;
}

function pizza() {
  const salami = [[120, 178], [190, 128], [268, 160], [212, 206], [310, 226], [84, 240], [150, 244]];
  return dot(200, 262, 184, "#d98a3a") + dot(200, 262, 160, "#ffd76a") + line("M200 262V102M200 262L87 149M200 262L313 149M200 262H40M200 262H360", 'stroke-width="3" opacity=".55"')
    + salami.map(([x, y]) => dot(x, y, 21, "#d8432f") + dot(x - 6, y - 5, 3, "#ff9b87", plain) + dot(x + 7, y + 6, 3, "#ff9b87", plain)).join("")
    + [[156, 152], [236, 128], [250, 200], [166, 206], [338, 190], [66, 200]].map(([x, y]) => dot(x, y, 9, "#3b4a2b") + dot(x, y, 3, "#ffd76a", plain)).join("")
    + [[226, 166, 20], [110, 214, -40], [290, 196, 60], [160, 118, -20]].map(([x, y, a]) => shape(`M${x} ${y}q14-16 28 0-14 16-28 0z`, "#4fa64a", `stroke-width="3" transform="rotate(${a} ${x} ${y})"`)).join("");
}

const bubble = (x, y, w, h, fill, tail) => shape(`M${x + 14} ${y}h${w - 28}q14 0 14 14v${h - 28}q0 14-14 14${tail > 0 ? `l6 20-30-20H${x + 14}` : `H${x + 44}l-30 20 6-20h-6`}q-14 0-14-14v-${h - 28}q0-14 14-14z`, fill);
function chat() {
  return bubble(22, 34, 150, 64, "#fff", 0) + line("M44 58h104M44 76h66", 'stroke="#aab2c0" stroke-width="8"') + bubble(236, 16, 142, 60, "#ffc933", 1) + [[276, 46], [307, 46], [338, 46]].map(([x, y]) => dot(x, y, 8, INK, plain)).join("")
    + line("M200 124V98") + dot(200, 92, 9, "#f2685a") + box(140, 124, 120, 88, "#cfd6ee", 'rx="24"') + box(156, 142, 88, 44, "#1e2150", 'rx="16"') + dot(180, 162, 8, "#6ff0e6", plain) + dot(220, 162, 8, "#6ff0e6", plain) + line("M188 176q12 8 24 0", 'stroke="#6ff0e6" stroke-width="4"')
    + box(122, 148, 18, 36, "#f2685a", 'rx="7"') + box(260, 148, 18, 36, "#f2685a", 'rx="7"') + shape("M128 270v-22q0-26 26-26h92q26 0 26 26v22z", "#cfd6ee") + shape("M200 238c-9-12-24 0-12 10l12 10 12-10c12-10-3-22-12-10z", "#f2685a", 'stroke-width="3"');
}

function books() {
  const book = (x, y, w, fill) => box(x, y, w, 26, fill, 'rx="5"') + box(x + 16, y + 1, 9, 24, "#fff", `${plain} opacity=".7"`);
  return box(-10, 236, 420, 34, "#8a5230") + book(70, 210, 170, "#e4483f") + book(86, 184, 140, "#ffc933") + book(62, 158, 160, "#3d7edb")
    + shape("M142 146c-24-16-52-16-72-8V82c20-8 48-8 72 8zM142 146c24-16 52-16 72-8V82c-20-8-48-8-72 8z", "#fff") + line("M84 96q24-5 44 5M84 112q24-5 44 5M200 96q-24-5-44 5M200 112q-24-5-44 5", 'stroke="#aab2c0"')
    + shape("M270 236h64M302 236l20-90-46-50", "none", 'stroke-width="7"') + shape("M252 118l22-44 34 24-14 32z", "#ffc933") + shape("M256 118l36 12-10 106h-60z", "#fff", `${plain} opacity=".16"`)
    + shape("M346 192h42v44h-42z", "#f2685a") + line("M346 202q-18 0-18 13t18 13M358 182q-6-10 0-18M374 182q-6-10 0-18");
}

const DRAW = { klocki: blocks, tor: course, arena, plansza: table, impreza: party, kino: cinema, boisko: pitch, biwak: camp, zamek: castle, pizza, czat: chat, ksiazki: books };

// Rysunek wyglądu albo null, gdy wygląd to sam kolor.
export function scenery(theme) {
  if (!Object.hasOwn(DRAW, theme)) return null;
  return drawing(`<svg class="scenery" viewBox="0 0 400 260" preserveAspectRatio="xMidYMax slice" aria-hidden="true" stroke="${INK}" stroke-width="4" stroke-linejoin="round" stroke-linecap="round">${DRAW[theme]()}</svg>`);
}

// Miniatura na liście formularzy, przy wyborze wyglądu i przy szablonach.
export const thumbnail = (theme) => (theme === "statek" ? astronaut("Czerwony") : scenery(theme));
