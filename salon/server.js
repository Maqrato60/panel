/* Aurelia: serwer systemu rezerwacji.
   Bez zewnętrznych zależności: node server.js  (Node 18+) */
"use strict";
const http = require("http");
const fs = require("fs");
const path = require("path");
const crypto = require("crypto");
const S = require("./public/shared.js");

const PORT = +process.env.PORT || 3000;
const DATA_DIR = process.env.DATA_DIR || path.join(__dirname, "data");
const DB_FILE = path.join(DATA_DIR, "db.json");
const PUBLIC = path.join(__dirname, "public");
const ADMIN_PASSWORD = process.env.ADMIN_PASSWORD || "aurelia";
const WEBHOOK_URL = process.env.WEBHOOK_URL || ""; // np. Make/Zapier/n8n → SMS i e-mail
const TZ = "Europe/Warsaw";
const APP_ORIGINS = new Set(["https://localhost", "capacitor://localhost", "http://localhost"]);

if (!process.env.ADMIN_PASSWORD) console.warn("⚠  Ustaw ADMIN_PASSWORD. Teraz używane jest hasło domyślne „aurelia”.");

/* ---------- baza danych w pliku JSON (zapis atomowy) ---------- */
fs.mkdirSync(DATA_DIR, { recursive: true });
let db = { bookings: [], blocks: [] };
try { db = JSON.parse(fs.readFileSync(DB_FILE, "utf8")); } catch { /* pierwsze uruchomienie */ }
function save() {
  const tmp = DB_FILE + ".tmp";
  fs.writeFileSync(tmp, JSON.stringify(db, null, 1));
  fs.renameSync(tmp, DB_FILE);
}

/* ---------- czas w Polsce, niezależnie od strefy serwera ---------- */
function now() {
  const p = Object.fromEntries(new Intl.DateTimeFormat("en-CA", {
    timeZone: TZ, year: "numeric", month: "2-digit", day: "2-digit", hour: "2-digit", minute: "2-digit", hourCycle: "h23",
  }).formatToParts(new Date()).map(x => [x.type, x.value]));
  return { date: `${p.year}-${p.month}-${p.day}`, min: +p.hour * 60 + +p.minute };
}

const busyList = (from, to) => [
  ...db.bookings.filter(b => b.status !== "cancelled").map(b => ({ staff: b.staff, date: b.date, start: b.start, end: b.end })),
  ...db.blocks.map(b => ({ staff: b.staff, date: b.date, start: b.start, end: b.end })),
].filter(b => (!from || b.date >= from) && (!to || b.date <= to));

const publicBooking = b => ({ code: b.code, service: b.service, staff: b.staff, date: b.date, start: b.start, end: b.end,
  name: b.name.split(" ")[0], price: b.price, status: b.status });

/* ---------- powiadomienia ---------- */
function notify(type, b) {
  const s = S.service(b.service), p = S.staffById(b.staff);
  const payload = { type, code: b.code, name: b.name, phone: b.phone, email: b.email, service: s && s.name,
    staff: p && p.name, date: b.date, start: b.start, end: b.end, price: b.price };
  console.log(`[${type}]`, b.code, b.date, b.start, s && s.name);
  if (!WEBHOOK_URL) return;
  fetch(WEBHOOK_URL, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify(payload) })
    .catch(e => console.error("webhook:", e.message));
}

/* ---------- tworzenie rezerwacji (wspólne dla klientek i panelu) ---------- */
function createBooking(input, source) {
  const err = S.validateBooking(input);
  if (err) return { status: 400, body: { error: err } };
  const svc = S.service(input.service);
  const busy = busyList(input.date, input.date);
  const slot = S.freeSlots({ date: input.date, serviceId: input.service, staffId: input.staff, busy, now: now() })
    .find(x => x.time === input.time);
  if (!slot) {
    const exists = S.freeSlots({ date: input.date, serviceId: input.service, staffId: input.staff, busy: [], now: now() }).some(x => x.time === input.time);
    return exists
      ? { status: 409, body: { error: "Ten termin został właśnie zajęty. Wybierz inną godzinę." } }
      : { status: 400, body: { error: "Salon nie przyjmuje wizyt w tym terminie." } };
  }
  // Node obsługuje żądania po kolei, więc sprawdzenie i zapis poniżej nie mogą się przeplatać z innym żądaniem.
  const staff = input.staff === "any" ? S.pickStaff(slot.staff, busy, input.date) : input.staff;
  let code;
  do code = S.newCode(); while (db.bookings.some(b => b.code === code));
  const b = {
    id: crypto.randomUUID(), code, service: svc.id, staff, date: input.date, start: input.time,
    end: S.toHM(S.toMin(input.time) + svc.dur), price: svc.price,
    name: String(input.name).trim(), phone: String(input.phone).trim(), email: String(input.email || "").trim(),
    note: String(input.note || "").trim(), status: "confirmed", source, createdAt: new Date().toISOString(),
  };
  db.bookings.push(b);
  save();
  notify("booking.created", b);
  return { status: 201, body: { booking: source === "admin" ? b : publicBooking(b) } };
}

/* ---------- sesje administratora ---------- */
const sessions = new Map(); // token -> wygasa
const SESSION_MS = 12 * 3600e3;
function isAdmin(req) {
  const m = /(?:^|;\s*)sid=([a-f0-9]{64})/.exec(req.headers.cookie || "");
  const exp = m && sessions.get(m[1]);
  if (!exp || exp < Date.now()) return false;
  sessions.set(m[1], Date.now() + SESSION_MS);
  return true;
}
const safeEqual = (a, b) => {
  const x = crypto.createHash("sha256").update(String(a)).digest(), y = crypto.createHash("sha256").update(String(b)).digest();
  return crypto.timingSafeEqual(x, y);
};

/* ---------- prosty limit żądań ---------- */
const hits = new Map();
function limited(key, max, windowMs) {
  const t = Date.now(), list = (hits.get(key) || []).filter(x => x > t - windowMs);
  list.push(t); hits.set(key, list);
  return list.length > max;
}
setInterval(() => { const t = Date.now() - 3600e3; for (const [k, v] of hits) if (!v.some(x => x > t)) hits.delete(k); }, 600e3).unref();

/* ---------- HTTP ---------- */
const TYPES = { ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css", ".svg": "image/svg+xml",
  ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".ico": "image/x-icon", ".json": "application/json", ".webmanifest": "application/manifest+json" };

function send(res, status, body, headers = {}) {
  res.writeHead(status, { "content-type": "application/json; charset=utf-8", "cache-control": "no-store", ...headers });
  res.end(JSON.stringify(body));
}
function readBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0, chunks = [];
    req.on("data", c => { size += c.length; if (size > 16e3) { reject(new Error("too large")); req.destroy(); } else chunks.push(c); });
    req.on("end", () => { try { resolve(chunks.length ? JSON.parse(Buffer.concat(chunks)) : {}); } catch { reject(new Error("bad json")); } });
  });
}
function serveStatic(req, res, pathname) {
  const file = path.normalize(path.join(PUBLIC, pathname === "/" ? "index.html" : decodeURIComponent(pathname)));
  if (!file.startsWith(PUBLIC + path.sep)) return send(res, 403, { error: "forbidden" });
  fs.readFile(file, (err, data) => {
    if (err) return send(res, 404, { error: "Nie znaleziono" });
    res.writeHead(200, { "content-type": TYPES[path.extname(file)] || "application/octet-stream",
      "cache-control": /\.(html|webmanifest)$|sw\.js$/.test(file) ? "no-cache" : "public, max-age=3600" });
    res.end(data);
  });
}

const server = http.createServer(async (req, res) => {
  res.setHeader("x-content-type-options", "nosniff");
  res.setHeader("referrer-policy", "same-origin");
  res.setHeader("x-frame-options", "SAMEORIGIN");
  const url = new URL(req.url, "http://x");
  const p = url.pathname, m = req.method;
  const ip = (req.headers["x-forwarded-for"] || req.socket.remoteAddress || "").split(",")[0].trim();
  if (!p.startsWith("/api/")) return m === "GET" ? serveStatic(req, res, p) : send(res, 405, { error: "method" });
  // aplikacja na telefon (Android/iPhone) łączy się z innego adresu: zezwalamy jej na publiczne API, panel zostaje tylko dla strony
  const origin = req.headers.origin;
  if (APP_ORIGINS.has(origin) && !p.startsWith("/api/admin/")) {
    res.setHeader("access-control-allow-origin", origin);
    res.setHeader("vary", "Origin");
    if (m === "OPTIONS") {
      res.writeHead(204, { "access-control-allow-methods": "GET, POST", "access-control-allow-headers": "content-type", "access-control-max-age": "86400" });
      return res.end();
    }
  }

  let body = {};
  if (m === "POST" || m === "PATCH") {
    try { body = await readBody(req); } catch { return send(res, 400, { error: "Nieprawidłowe dane." }); }
  }
  const range = () => {
    const from = url.searchParams.get("from"), to = url.searchParams.get("to");
    return [S.isDateKey(from || "") ? from : null, S.isDateKey(to || "") ? to : null];
  };

  try {
    /* --- publiczne --- */
    if (p === "/api/health") return send(res, 200, { ok: true, mode: "server" });
    if (p === "/api/busy" && m === "GET") return send(res, 200, { busy: busyList(...range()), now: now() });

    if (p === "/api/bookings" && m === "POST") {
      if (body.website) return send(res, 201, { booking: null }); // pułapka na boty
      if (limited("book:" + ip, 8, 3600e3)) return send(res, 429, { error: "Zbyt wiele rezerwacji z tego adresu. Zadzwoń do salonu." });
      const r = createBooking(body, "online");
      return send(res, r.status, r.body);
    }

    if ((p === "/api/bookings/lookup" || p === "/api/bookings/cancel") && m === "POST") {
      if (limited("look:" + ip, 20, 900e3)) return send(res, 429, { error: "Zbyt wiele prób. Spróbuj za kilka minut." });
      const b = db.bookings.find(x => x.code === String(body.code || "").trim().toUpperCase()
        && S.phoneDigits(x.phone) === S.phoneDigits(body.phone));
      if (!b) return send(res, 404, { error: "Nie znaleziono rezerwacji o tym kodzie i numerze telefonu." });
      if (p.endsWith("/cancel")) {
        if (b.status !== "confirmed") return send(res, 400, { error: "Tej rezerwacji nie można już odwołać." });
        if (S.minutesUntil(b.date, b.start, now()) < S.SALON.cancelHours * 60)
          return send(res, 400, { error: `Online można odwołać najpóźniej ${S.SALON.cancelHours} h przed wizytą. Zadzwoń do salonu.` });
        b.status = "cancelled"; b.cancelledAt = new Date().toISOString(); b.cancelledBy = "client";
        save(); notify("booking.cancelled", b);
      }
      return send(res, 200, { booking: publicBooking(b) });
    }

    /* --- administrator --- */
    if (p === "/api/admin/login" && m === "POST") {
      if (limited("login:" + ip, 10, 900e3)) return send(res, 429, { error: "Zbyt wiele prób logowania. Spróbuj za 15 minut." });
      if (!safeEqual(body.password || "", ADMIN_PASSWORD)) return send(res, 401, { error: "Nieprawidłowe hasło." });
      const token = crypto.randomBytes(32).toString("hex");
      sessions.set(token, Date.now() + SESSION_MS);
      const secure = req.headers["x-forwarded-proto"] === "https" ? "; Secure" : "";
      return send(res, 200, { ok: true }, { "set-cookie": `sid=${token}; HttpOnly; SameSite=Strict; Path=/; Max-Age=${SESSION_MS / 1000}${secure}` });
    }
    if (p === "/api/admin/logout" && m === "POST") {
      const t = /(?:^|;\s*)sid=([a-f0-9]{64})/.exec(req.headers.cookie || "");
      if (t) sessions.delete(t[1]);
      return send(res, 200, { ok: true }, { "set-cookie": "sid=; Path=/; Max-Age=0" });
    }
    if (p.startsWith("/api/admin/")) {
      if (!isAdmin(req)) return send(res, 401, { error: "Zaloguj się." });

      if (p === "/api/admin/data" && m === "GET") {
        const [from, to] = range();
        const inRange = x => (!from || x.date >= from) && (!to || x.date <= to);
        return send(res, 200, { bookings: db.bookings.filter(inRange), blocks: db.blocks.filter(inRange), now: now() });
      }
      if (p === "/api/admin/bookings" && m === "POST") {
        const r = createBooking(body, "admin");
        return send(res, r.status, r.body);
      }
      let mm = /^\/api\/admin\/bookings\/([\w-]+)$/.exec(p);
      if (mm && m === "PATCH") {
        const b = db.bookings.find(x => x.id === mm[1]);
        if (!b) return send(res, 404, { error: "Nie znaleziono." });
        if (body.status && !S.STATUSES[body.status]) return send(res, 400, { error: "Zły status." });
        if (body.status === "confirmed" && b.status === "cancelled") {
          const clash = busyList(b.date, b.date).some(x => (x.staff === b.staff || x.staff === "all")
            && S.toMin(b.start) < S.toMin(x.end) && S.toMin(x.start) < S.toMin(b.end));
          if (clash) return send(res, 409, { error: "Ten termin jest już zajęty." });
        }
        if (body.status) b.status = body.status;
        if (typeof body.note === "string") b.note = body.note.slice(0, 300);
        b.updatedAt = new Date().toISOString();
        save();
        if (body.status === "cancelled") notify("booking.cancelled", b);
        return send(res, 200, { booking: b });
      }
      if (p === "/api/admin/blocks" && m === "POST") {
        const { staff, date, start, end, reason } = body;
        if (!(staff === "all" || S.staffById(staff)) || !S.isDateKey(date || "") || !S.isHM(start || "") || !S.isHM(end || "")
          || S.toMin(end) <= S.toMin(start)) return send(res, 400, { error: "Sprawdź datę i godziny blokady." });
        const blk = { id: crypto.randomUUID(), staff, date, start, end, reason: String(reason || "").slice(0, 80) };
        db.blocks.push(blk); save();
        return send(res, 201, { block: blk });
      }
      mm = /^\/api\/admin\/blocks\/([\w-]+)$/.exec(p);
      if (mm && m === "DELETE") {
        db.blocks = db.blocks.filter(x => x.id !== mm[1]); save();
        return send(res, 200, { ok: true });
      }
    }
    send(res, 404, { error: "Nie znaleziono" });
  } catch (e) {
    console.error(e);
    send(res, 500, { error: "Błąd serwera. Spróbuj ponownie." });
  }
});

server.listen(PORT, () => console.log(`Aurelia działa: http://localhost:${PORT}  (aplikacja: /app.html, panel: /#panel)`));
