/* Aurelia: konfiguracja salonu i logika terminów.
   Ten sam plik działa w przeglądarce (window.Salon) i na serwerze (require). */
(function (root, factory) {
  const m = factory();
  if (typeof module === "object" && module.exports) module.exports = m;
  else root.Salon = m;
})(typeof self !== "undefined" ? self : this, function () {
  const CATS = [
    { id: "twarz", name: "Twarz" },
    { id: "dlonie", name: "Dłonie i stopy" },
    { id: "oprawa", name: "Brwi i rzęsy" },
    { id: "cialo", name: "Masaże" },
  ];

  const SERVICES = [
    { id: "oxy", cat: "twarz", name: "Oxybrazja z infuzją tlenową", desc: "Głębokie oczyszczenie i natychmiastowe rozświetlenie. Idealne przed ważnym wyjściem.", dur: 60, price: 220 },
    { id: "kwasy", cat: "twarz", name: "Peeling kwasowy PRX", desc: "Odnowa skóry bez złuszczania. Redukuje przebarwienia i drobne zmarszczki.", dur: 45, price: 340 },
    { id: "hydra", cat: "twarz", name: "Rytuał Hydra Glow", desc: "Wielowarstwowe nawilżenie z masażem twarzy i maską algową.", dur: 75, price: 280 },
    { id: "mezo", cat: "twarz", name: "Mezoterapia mikroigłowa", desc: "Stymulacja kolagenu, poprawa jędrności i struktury skóry.", dur: 60, price: 390 },
    { id: "hybryda", cat: "dlonie", name: "Manicure hybrydowy", desc: "Precyzyjne opracowanie skórek i trwały kolor do 3 tygodni.", dur: 75, price: 150 },
    { id: "japonski", cat: "dlonie", name: "Manicure japoński", desc: "Naturalna regeneracja płytki pastą z keratyną i woskiem pszczelim.", dur: 45, price: 110 },
    { id: "pedi", cat: "dlonie", name: "Pedicure SPA", desc: "Kąpiel z solą z Morza Martwego, peeling, maska i masaż stóp.", dur: 90, price: 190 },
    { id: "zel", cat: "dlonie", name: "Przedłużanie żelem", desc: "Modelowanie kształtu i długości, wykończenie w wybranym kolorze.", dur: 120, price: 240 },
    { id: "lamb", cat: "oprawa", name: "Laminacja brwi z koloryzacją", desc: "Uporządkowane, pełniejsze brwi na 6–8 tygodni.", dur: 60, price: 160 },
    { id: "lift", cat: "oprawa", name: "Lifting i laminacja rzęs", desc: "Podkręcone, odżywione rzęsy bez codziennego tuszu.", dur: 60, price: 170 },
    { id: "henna", cat: "oprawa", name: "Henna pudrowa", desc: "Delikatny efekt cienia z idealnie dobranym kształtem.", dur: 45, price: 120 },
    { id: "rzesy", cat: "oprawa", name: "Przedłużanie rzęs 2D–3D", desc: "Lekkie, puszyste objętości dopasowane do kształtu oka.", dur: 150, price: 290 },
    { id: "kobido", cat: "cialo", name: "Japoński masaż twarzy Kobido", desc: "Naturalny lifting i głęboki relaks. Nazywany „liftingiem bez skalpela”.", dur: 60, price: 250 },
    { id: "relaks", cat: "cialo", name: "Masaż relaksacyjny olejami", desc: "Rozluźnienie całego ciała z ciepłymi olejami aromaterapeutycznymi.", dur: 60, price: 210 },
    { id: "kamienie", cat: "cialo", name: "Masaż gorącymi kamieniami", desc: "Głęboko rozgrzewający rytuał na bazie bazaltowych kamieni.", dur: 90, price: 290 },
    { id: "aurelia", cat: "cialo", name: "Rytuał Aurelia", desc: "Peeling ciała, masaż olejami i maska na twarz. Dwie godziny tylko dla Ciebie.", dur: 120, price: 420 },
  ];

  const H = (h, m = 0) => h * 60 + m;
  // godziny pracy: dzień tygodnia (1 = poniedziałek … 6 = sobota) -> [od, do] w minutach
  const STAFF = [
    { id: "natalia", name: "Natalia Wrona", role: "Założycielka · kosmetolożka", skills: ["twarz", "cialo"], color: ["#e8cfc4", "#c98f86"], hair: "#3d1f2b",
      hours: { 1: [H(9), H(17)], 2: [H(9), H(17)], 3: [H(9), H(17)], 4: [H(9), H(17)], 5: [H(9), H(17)] } },
    { id: "julia", name: "Julia Mazur", role: "Stylistka paznokci", skills: ["dlonie"], color: ["#efe4d8", "#b8925a"], hair: "#6b4423",
      hours: { 1: [H(11), H(20)], 2: [H(11), H(20)], 3: [H(11), H(20)], 4: [H(11), H(20)], 5: [H(11), H(20)], 6: [H(9), H(16)] } },
    { id: "oliwia", name: "Oliwia Kos", role: "Lash & brow artist", skills: ["oprawa", "dlonie"], color: ["#d9b8b0", "#5a2f3f"], hair: "#2a1a20",
      hours: { 2: [H(9), H(18)], 3: [H(9), H(18)], 4: [H(9), H(18)], 5: [H(9), H(18)], 6: [H(9), H(16)] } },
    { id: "marta", name: "Marta Zielińska", role: "Masażystka · terapeutka", skills: ["cialo", "twarz"], color: ["#e6d3c3", "#8a5a5f"], hair: "#9a6b3f",
      hours: { 1: [H(12), H(20)], 2: [H(12), H(20)], 3: [H(12), H(20)], 4: [H(12), H(20)], 5: [H(12), H(20)], 6: [H(9), H(14)] } },
  ];

  const SALON = {
    name: "Aurelia Atelier Urody",
    open: { 1: [H(9), H(20)], 2: [H(9), H(20)], 3: [H(9), H(20)], 4: [H(9), H(20)], 5: [H(9), H(20)], 6: [H(9), H(16)] },
    step: 30,        // co ile minut zaczynają się wizyty
    leadMin: 60,     // najkrótszy czas od teraz do wizyty
    maxDays: 30,     // jak daleko w przód można rezerwować
    cancelHours: 24, // bezpłatne odwołanie
  };

  const STATUSES = {
    confirmed: "Potwierdzona",
    done: "Zakończona",
    noshow: "Nieobecność",
    cancelled: "Odwołana",
  };

  const pad = n => String(n).padStart(2, "0");
  const toMin = hm => { const [h, m] = String(hm).split(":").map(Number); return h * 60 + m; };
  const toHM = min => `${pad(Math.floor(min / 60))}:${pad(min % 60)}`;
  const dateKey = d => `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}`;
  const parseKey = k => { const [y, m, d] = k.split("-").map(Number); return new Date(y, m - 1, d); };
  const addDays = (k, n) => { const d = parseKey(k); d.setDate(d.getDate() + n); return dateKey(d); };
  const weekday = k => parseKey(k).getDay();
  const daysBetween = (a, b) => {
    const [y1, m1, d1] = a.split("-").map(Number), [y2, m2, d2] = b.split("-").map(Number);
    return Math.round((Date.UTC(y2, m2 - 1, d2) - Date.UTC(y1, m1 - 1, d1)) / 864e5);
  };
  const isDateKey = s => /^\d{4}-\d{2}-\d{2}$/.test(s) && dateKey(parseKey(s)) === s;
  const isHM = s => /^([01]\d|2[0-3]):[0-5]\d$/.test(s);
  const localNow = () => { const d = new Date(); return { date: dateKey(d), min: d.getHours() * 60 + d.getMinutes() }; };
  const minutesUntil = (date, start, now) => daysBetween(now.date, date) * 1440 + toMin(start) - now.min;

  const service = id => SERVICES.find(s => s.id === id) || null;
  const staffById = id => STAFF.find(s => s.id === id) || null;
  const staffFor = svcId => { const s = service(svcId); return s ? STAFF.filter(p => p.skills.includes(s.cat)) : []; };

  /* busy: [{staff, date, start, end}] — wizyty (bez odwołanych) i blokady; staff "all" = cały salon */
  function freeSlots({ date, serviceId, staffId = "any", busy = [], now = null }) {
    const svc = service(serviceId);
    if (!svc || !isDateKey(date)) return [];
    const wd = weekday(date), open = SALON.open[wd];
    if (!open) return [];
    if (now) {
      const ahead = daysBetween(now.date, date);
      if (ahead < 0 || ahead > SALON.maxDays) return [];
    }
    const team = staffFor(serviceId).filter(p => staffId === "any" || p.id === staffId);
    const dayBusy = busy.filter(b => b.date === date);
    const out = [];
    for (let t = open[0]; t + svc.dur <= open[1]; t += SALON.step) {
      if (now && date === now.date && t < now.min + SALON.leadMin) continue;
      const free = team.filter(p => {
        const h = p.hours[wd];
        if (!h || t < h[0] || t + svc.dur > h[1]) return false;
        return !dayBusy.some(b => (b.staff === p.id || b.staff === "all") && t < toMin(b.end) && toMin(b.start) < t + svc.dur);
      });
      if (free.length) out.push({ time: toHM(t), staff: free.map(p => p.id) });
    }
    return out;
  }

  // „dowolna specjalistka”: wybierz tę, która ma najmniej wizyt danego dnia
  function pickStaff(ids, busy, date) {
    const load = id => busy.filter(b => b.date === date && b.staff === id).length;
    return [...ids].sort((a, b) => load(a) - load(b))[0];
  }

  function validateBooking(b) {
    if (!service(b.service)) return "Wybierz zabieg.";
    if (b.staff !== "any" && !staffFor(b.service).some(p => p.id === b.staff)) return "Wybierz specjalistkę.";
    if (!isDateKey(b.date || "")) return "Wybierz dzień.";
    if (!isHM(b.time || "")) return "Wybierz godzinę.";
    const name = String(b.name || "").trim();
    if (name.length < 3 || name.length > 80) return "Podaj imię i nazwisko.";
    if (!/^\+?[0-9 ]{9,16}$/.test(String(b.phone || "").trim())) return "Podaj poprawny numer telefonu.";
    if (b.email && !/^[^\s@]{1,64}@[^\s@]{1,190}\.[a-z]{2,}$/i.test(String(b.email).trim())) return "Podaj poprawny e-mail lub zostaw puste pole.";
    if (String(b.note || "").length > 300) return "Uwagi mogą mieć najwyżej 300 znaków.";
    return null;
  }

  const phoneDigits = p => String(p || "").replace(/\D/g, "").slice(-9);
  function newCode() {
    const abc = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789";
    let s = "";
    for (let i = 0; i < 6; i++) s += abc[Math.floor(Math.random() * abc.length)];
    return s;
  }

  return { CATS, SERVICES, STAFF, SALON, STATUSES, pad, toMin, toHM, dateKey, parseKey, addDays, weekday, daysBetween,
    isDateKey, isHM, localNow, minutesUntil, service, staffById, staffFor, freeSlots, pickStaff, validateBooking, phoneDigits, newCode };
});
