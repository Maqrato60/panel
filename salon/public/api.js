/* Aurelia: wspólna warstwa danych dla strony (panel salonu) i aplikacji.
   Wymaga wcześniej załadowanego shared.js. */
{
const S = window.Salon;
/* =====================================================================
   WARSTWA DANYCH: serwer salonu  |  baza linku claude.ai  |  ta przeglądarka
   ===================================================================== */
window.Api = (() => {
  let mode = "local", db = null;
  const LS = {
    get(k) { try { return JSON.parse(localStorage.getItem(k)) || []; } catch { return []; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch { /* brak pamięci */ } },
  };
  const K = { b: "aurelia.bookings", k: "aurelia.blocks" };
  async function j(url, opt = {}) {
    const r = await fetch((window.AURELIA_API || "") + url, { method: opt.method || "GET", credentials: "same-origin",
      headers: { "content-type": "application/json" }, body: opt.body ? JSON.stringify(opt.body) : undefined });
    const data = await r.json().catch(() => ({}));
    if (!r.ok) throw Object.assign(new Error(data.error || "Błąd połączenia. Spróbuj ponownie."), { status: r.status });
    return data;
  }
  const uid = () => (crypto.randomUUID ? crypto.randomUUID() : Date.now().toString(36) + Math.random().toString(36).slice(2));
  const asBusy = x => ({ staff: x.staff, date: x.date, start: x.start, end: x.end });
  const inRange = (from, to) => x => (!from || x.date >= from) && (!to || x.date <= to);

  async function dbAll(col) { return (await db.collection(col).get()).docs.map(d => d.data()); }

  async function localCreate(input, source) {
    const err = S.validateBooking(input);
    if (err) throw new Error(err);
    const svc = S.service(input.service);
    const busy = await api.busy(input.date, input.date);
    const slot = S.freeSlots({ date: input.date, serviceId: input.service, staffId: input.staff, busy, now: S.localNow() })
      .find(x => x.time === input.time);
    if (!slot) throw new Error("Ten termin został właśnie zajęty. Wybierz inną godzinę.");
    const all = mode === "local" ? LS.get(K.b) : [];
    const b = {
      id: uid(), code: S.newCode(), service: svc.id, staff: input.staff === "any" ? S.pickStaff(slot.staff, busy, input.date) : input.staff,
      date: input.date, start: input.time, end: S.toHM(S.toMin(input.time) + svc.dur), price: svc.price,
      name: input.name.trim(), phone: input.phone.trim(), email: (input.email || "").trim(), note: (input.note || "").trim(),
      status: "confirmed", source, createdAt: new Date().toISOString(),
    };
    if (mode === "db") {
      await db.doc("bookings/" + b.id).set(b);
      await db.doc("busy/" + b.id).set({ ...asBusy(b), kind: "booking" });
    } else { all.push(b); LS.set(K.b, all); }
    return b;
  }

  const api = {
    get mode() { return mode; },
    async init() {
      if (!window.claude && location.protocol.startsWith("http")) {
        try { if ((await j("api/health")).mode === "server") return (mode = "server"); } catch { /* brak serwera */ }
      }
      if (window.claude && typeof window.claude.use === "function") {
        db = await Promise.race([window.claude.use("db").catch(() => null), new Promise(r => setTimeout(() => r(null), 10000))]);
        if (db) return (mode = "db");
      }
      return (mode = "local");
    },
    async busy(from, to) {
      if (mode === "server") return (await j(`api/busy?from=${from}&to=${to}`)).busy;
      if (mode === "db") return (await dbAll("busy")).filter(inRange(from, to)).map(asBusy);
      return [...LS.get(K.b).filter(b => b.status !== "cancelled"), ...LS.get(K.k)].filter(inRange(from, to)).map(asBusy);
    },
    async book(input) {
      if (mode === "server") return (await j("api/bookings", { method: "POST", body: input })).booking;
      return localCreate(input, "online");
    },
    async find(code, phone, cancel) {
      if (mode === "server") return (await j(`api/bookings/${cancel ? "cancel" : "lookup"}`, { method: "POST", body: { code, phone } })).booking;
      const c = String(code || "").trim().toUpperCase(), ph = S.phoneDigits(phone);
      let b, all;
      if (mode === "db") {
        const snap = await db.collection("bookings").where("code", "==", c).get();
        b = snap.docs.map(d => d.data()).find(x => S.phoneDigits(x.phone) === ph);
      } else { all = LS.get(K.b); b = all.find(x => x.code === c && S.phoneDigits(x.phone) === ph); }
      if (!b) throw new Error("Nie znaleziono rezerwacji o tym kodzie i numerze telefonu.");
      if (cancel) {
        if (b.status !== "confirmed") throw new Error("Tej rezerwacji nie można już odwołać.");
        if (S.minutesUntil(b.date, b.start, S.localNow()) < S.SALON.cancelHours * 60)
          throw new Error(`Online można odwołać najpóźniej ${S.SALON.cancelHours} h przed wizytą. Zadzwoń do salonu.`);
        if (mode === "db") return api.update(b, { status: "cancelled", cancelledBy: "client" });
        b = { ...b, status: "cancelled", cancelledBy: "client" };
        LS.set(K.b, all.map(x => x.id === b.id ? b : x));
      }
      return b;
    },
    /* --- panel --- */
    async login(pw) {
      if (mode === "server") return j("api/admin/login", { method: "POST", body: { password: pw } });
      if (mode === "local") { if (pw !== "demo") throw new Error("Nieprawidłowe hasło. W trybie lokalnym hasło to: demo"); try { sessionStorage.setItem("aurelia.admin", "1"); } catch {} return; }
    },
    async logout() {
      if (mode === "server") await j("api/admin/logout", { method: "POST" });
      try { sessionStorage.removeItem("aurelia.admin"); } catch {}
    },
    async data(from, to) {
      if (mode === "server") return j(`api/admin/data?from=${from}&to=${to}`);
      if (mode === "db") {
        const u = await window.claude.use("user").catch(() => null);
        if (u && (await u.can("data.write").catch(() => null)) === false)
          throw Object.assign(new Error("Panel jest dostępny tylko dla właściciela tej strony i osób z prawem edycji."), { status: 403 });
        let bookings;
        try { bookings = await dbAll("bookings"); }
        catch { throw Object.assign(new Error("Panel jest dostępny tylko dla właściciela tej strony."), { status: 403 }); }
        const blocks = (await dbAll("busy")).filter(x => x.kind === "block");
        return { bookings: bookings.filter(inRange(from, to)), blocks: blocks.filter(inRange(from, to)) };
      }
      let ok = false; try { ok = sessionStorage.getItem("aurelia.admin") === "1"; } catch {}
      if (!ok) throw Object.assign(new Error("Zaloguj się."), { status: 401 });
      return { bookings: LS.get(K.b).filter(inRange(from, to)), blocks: LS.get(K.k).filter(inRange(from, to)) };
    },
    async adminBook(input) {
      if (mode === "server") return (await j("api/admin/bookings", { method: "POST", body: input })).booking;
      return localCreate(input, "admin");
    },
    async update(b, patch) {
      if (mode === "server") return (await j(`api/admin/bookings/${b.id}`, { method: "PATCH", body: patch })).booking;
      if (patch.status === "confirmed" && b.status === "cancelled") {
        const clash = (await api.busy(b.date, b.date)).some(x => (x.staff === b.staff || x.staff === "all")
          && S.toMin(b.start) < S.toMin(x.end) && S.toMin(x.start) < S.toMin(b.end));
        if (clash) throw new Error("Ten termin jest już zajęty.");
      }
      const next = { ...b, ...patch, updatedAt: new Date().toISOString() };
      if (mode === "db") {
        await db.doc("bookings/" + b.id).set(next);
        if (next.status === "cancelled") await db.doc("busy/" + b.id).delete();
        else await db.doc("busy/" + b.id).set({ ...asBusy(next), kind: "booking" });
      } else { LS.set(K.b, LS.get(K.b).map(x => x.id === b.id ? next : x)); }
      return next;
    },
    async addBlock(blk) {
      if (mode === "server") return (await j("api/admin/blocks", { method: "POST", body: blk })).block;
      if (!S.isDateKey(blk.date) || !S.isHM(blk.start) || !S.isHM(blk.end) || S.toMin(blk.end) <= S.toMin(blk.start))
        throw new Error("Sprawdź datę i godziny blokady.");
      const b = { ...blk, id: "blk_" + uid() };
      if (mode === "db") await db.doc("busy/" + b.id).set({ ...b, kind: "block" });
      else LS.set(K.k, [...LS.get(K.k), b]);
      return b;
    },
    async delBlock(id) {
      if (mode === "server") return j(`api/admin/blocks/${id}`, { method: "DELETE" });
      if (mode === "db") return db.doc("busy/" + id).delete();
      LS.set(K.k, LS.get(K.k).filter(x => x.id !== id));
    },
  };
  return api;
})();
}
