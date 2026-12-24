// Logowanie, zakładanie konta i zakładka „Bezpieczeństwo”.

import { api, demo, onLocked } from "./api.js";
import { engine } from "./silnik.js";
import { astronaut, confirmDialog, copy, dialog, h, icon, qrPicture, saveFile, show, toast, when } from "./ui.js";

const isLocal = ["localhost", "127.0.0.1", "[::1]"].includes(location.hostname);
const field = (label, props, hint) => {
  const input = h("input", props);
  return Object.assign(h("label", {}, label, input, hint && h("span", { class: "help" }, hint)), { input });
};

// Formularz, który pokazuje błąd przy sobie i blokuje przycisk na czas pracy.
function form(send, action, ...content) {
  const wrong = h("p", { class: "refusal", role: "alert" });
  const button = h("button", { type: "submit" }, action);
  const el = h("form", { onsubmit: async (e) => {
    e.preventDefault();
    if (button.disabled) return;
    button.disabled = true;
    wrong.textContent = "";
    try { await send(); } catch (err) { wrong.textContent = err.message; }
    button.disabled = false;
  } }, content, wrong, h("div", { class: "row" }, button));
  return Object.assign(el, { wrong, row: el.lastChild });
}

// ---- Klucze dostępu (odcisk palca, twarz, PIN urządzenia) ----

const toText = (buffer) => btoa(String.fromCharCode(...new Uint8Array(buffer))).replaceAll("+", "-").replaceAll("/", "_").replaceAll("=", "");
const toBytes = (text) => Uint8Array.from(atob(text.replaceAll("-", "+").replaceAll("_", "/")), (c) => c.charCodeAt(0));
const canUsePasskeys = () => !!window.PublicKeyCredential;

async function browserAsk(run) {
  try {
    const result = await run();
    if (result) return result;
  } catch (err) {
    if (err.name === "InvalidStateError") throw new Error("To urządzenie ma już klucz dostępu do tej strony.");
  }
  throw new Error("Urządzenie nie potwierdziło tożsamości. Spróbuj jeszcze raz albo użyj hasła.");
}

async function passkeyAnswer() {
  const { challenge, host } = await api.challenge();
  const c = await browserAsk(() => navigator.credentials.get({ publicKey: { challenge: toBytes(challenge), rpId: host, userVerification: "required" } }));
  const r = c.response;
  return { id: toText(c.rawId), client: toText(r.clientDataJSON), authData: toText(r.authenticatorData), signature: toText(r.signature) };
}

async function addPasskey() {
  const start = await api.change("passkey-start");
  const c = await browserAsk(() => navigator.credentials.create({ publicKey: {
    challenge: toBytes(start.challenge), rp: { id: start.host, name: "Formularze" },
    user: { id: new TextEncoder().encode(start.user), name: start.name, displayName: start.name },
    pubKeyCredParams: [{ type: "public-key", alg: -7 }, { type: "public-key", alg: -257 }],
    authenticatorSelection: { residentKey: "required", requireResidentKey: true, userVerification: "required" },
    excludeCredentials: start.known.map((id) => ({ type: "public-key", id: toBytes(id) })), attestation: "none",
  } }));
  const r = c.response;
  const key = r.getPublicKey?.();
  if (!key) throw new Error("Ta przeglądarka nie obsługuje kluczy dostępu. Zaktualizuj ją albo użyj innej.");
  await api.change("passkey-add", { id: toText(c.rawId), client: toText(r.clientDataJSON), authData: toText(r.getAuthenticatorData()), key: toText(key), alg: r.getPublicKeyAlgorithm() });
}

// ---- Wejście do panelu ----

function loginForm(me, done, name = "") {
  const login = field("Login", { name: "username", autocomplete: "username", autocapitalize: "none", spellcheck: "false", value: name });
  const password = field("Hasło", { name: "password", type: "password", autocomplete: "current-password" });
  const code = field("Kod z aplikacji", { name: "code", autocomplete: "one-time-code", autocapitalize: "characters", spellcheck: "false" }, "Sześć cyfr. Bez telefonu wpisz jeden z kodów zapasowych.");
  const remember = h("input", { type: "checkbox" });
  code.hidden = true;
  const el = form(async () => {
    const result = await api.login({ name: login.input.value, password: password.input.value, code: code.input.value, remember: remember.checked });
    if (result.owner) return done();
    code.hidden = false;
    code.input.focus();
  }, "Zaloguj się", login, password, code, h("label", { class: "check" }, remember, "Nie wylogowuj mnie na tym urządzeniu przez 30 dni"));
  if (me.passkey && canUsePasskeys()) {
    el.row.append(h("button", { type: "button", class: "quiet", onclick: async (e) => {
      const button = e.currentTarget;
      button.disabled = true;
      el.wrong.textContent = "";
      try { await api.passkey({ ...await passkeyAnswer(), remember: remember.checked }); await done(); } catch (err) { el.wrong.textContent = err.message; }
      button.disabled = false;
    } }, "Użyj odcisku palca lub twarzy"));
  }
  return Object.assign(el, { first: name ? password.input : login.input });
}

function accountForm(needsKey, done) {
  const key = needsKey && field("Klucz", { autocomplete: "off", spellcheck: "false" });
  const login = field("Login", { name: "username", autocomplete: "username", autocapitalize: "none", spellcheck: "false" }, "Od 3 znaków, bez spacji.");
  const password = field("Nowe hasło", { name: "password", type: "password", autocomplete: "new-password" }, "Co najmniej 12 znaków. Najłatwiej zapamiętać kilka przypadkowych słów.");
  const repeat = field("Powtórz hasło", { type: "password", autocomplete: "new-password" });
  return form(async () => {
    if (password.input.value !== repeat.input.value) throw new Error("Hasła się różnią. Wpisz je jeszcze raz.");
    await api.setup({ ...(key && { key: key.input.value.trim() }), name: login.input.value, password: password.input.value });
    await done();
  }, needsKey ? "Ustaw i zaloguj" : "Załóż konto", key, login, password, repeat);
}

export function entryPage(root, me, done) {
  document.title = "Logowanie, Formularze";
  // Śluza: otwiera się dopiero po dobrym haśle.
  const gate = h("div", { class: "gate", "aria-hidden": "true" }, h("div", { class: "hatch" }, astronaut("Żółty"), h("i"), h("i"), h("b")));
  const box = h("div", { class: "entry-box" });
  const enter = async (next) => {
    gate.classList.add("open");
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) await new Promise((r) => setTimeout(r, 650));
    if (next) location.hash = next;
    done();
  };
  const open = (title, about, ...content) => {
    show(box, h("h1", {}, title), about && h("p", {}, about),
      !demo && location.protocol === "http:" && !isLocal && h("p", { class: "note" }, "To połączenie nie jest szyfrowane. Wpisuj hasło tylko w sieci, której ufasz."), content);
    if (matchMedia("(hover: hover)").matches) box.querySelector("input")?.focus();
  };
  const login = () => open("Panel organizatora", demo ? "To pokaz ekranu logowania. Wpisz cokolwiek, żeby zobaczyć, jak otwiera się śluza." : "Jeśli chcesz tylko wypełnić formularz, otwórz link od organizatora. Konto nie jest do tego potrzebne.",
    loginForm(me, () => enter()), !demo && h("button", { class: "link", onclick: recover }, "Nie mogę się zalogować"));
  const recover = () => open("Odzyskaj dostęp", null,
    h("p", {}, "Potrzebny jest klucz, który może utworzyć tylko osoba z dostępem do komputera lub serwera z programem."),
    h("ul", { class: "steps-list" }, h("li", {}, h("strong", {}, "Na serwerze: "), "wykonaj polecenie ", h("code", {}, "sudo formularze-odzyskaj")),
      h("li", {}, h("strong", {}, "Na komputerze: "), "uruchom plik ", h("code", {}, "odzyskaj.bat"), " z folderu programu.")),
    h("p", {}, "Klucz działa raz, przez godzinę. Formularze i odpowiedzi zostaną, a kody z aplikacji i zapisane urządzenia trzeba będzie dodać od nowa."),
    accountForm(true, () => enter("bezpieczenstwo")), h("button", { class: "link", onclick: login }, "Wróć do logowania"));
  if (me.account) login();
  else {
    open("Załóż konto organizatora", me.setup ? "Tym loginem i hasłem będziesz otwierać panel. Twoje formularze i odpowiedzi czekają w środku."
      : "Panel nie ma jeszcze konta. Klucz do jego założenia jest w pliku klucz.txt w folderze z danymi programu. Jeśli chcesz tylko wypełnić formularz, otwórz link od organizatora.",
    accountForm(!me.setup, () => enter("bezpieczenstwo")));
  }
  show(root, h("main", { class: "entry" }, gate, box));
}

// ---- Ponowne logowanie w trakcie pracy ----

let asking = null;
onLocked((status) => (asking ??= ask(status).finally(() => { asking = null; })));

async function ask(status) {
  const me = await api.me();
  return new Promise((resolve) => {
    let ok = false;
    const done = () => { ok = true; box.close(); };
    let content;
    if (status === 401) content = loginForm(me, done);
    else {
      const password = field("Hasło", { type: "password", autocomplete: "current-password" });
      content = form(async () => { await api.change("confirm", { password: password.input.value }); done(); }, "Potwierdź", password);
      if (canUsePasskeys()) {
        content.row.append(h("button", { type: "button", class: "quiet", onclick: async () => {
          content.wrong.textContent = "";
          try { await api.change("confirm", await passkeyAnswer()); done(); } catch (err) { content.wrong.textContent = err.message; }
        } }, "Użyj odcisku palca lub twarzy"));
      }
    }
    const box = dialog(status === 401 ? "Zaloguj się ponownie" : "Potwierdź, że to Ty",
      h("p", {}, status === 401 ? "Sesja wygasła. Po zalogowaniu wrócisz do tego samego miejsca, a zmiany się zapiszą." : "Zmiana zabezpieczeń wymaga hasła."), content);
    box.classList.add("ask");
    box.querySelector("input").focus();
    box.addEventListener("close", () => resolve(ok));
  });
}

// ---- Zakładka „Bezpieczeństwo” ----

const EVENTS = {
  konto: "Założono konto", odzyskanie: "Odzyskano dostęp kluczem z programu", logowanie: "Zalogowano hasłem", "logowanie-kluczem": "Zalogowano kluczem dostępu",
  wylogowanie: "Wylogowano", "wylogowanie-innych": "Wylogowano inne urządzenia", "zle-haslo": "Złe hasło lub login", "zly-kod": "Złe kody z aplikacji", "zly-klucz": "Zły klucz do odzyskania dostępu",
  "zly-klucz-dostepu": "Nieznany klucz dostępu", "kod-zapasowy": "Użyto kodu zapasowego", "nowe-haslo": "Zmieniono hasło", "kody-wlaczone": "Włączono kody z aplikacji", "kody-wylaczone": "Wyłączono kody z aplikacji",
  "nowe-kody-zapasowe": "Utworzono nowe kody zapasowe", "klucz-dodany": "Dodano klucz dostępu", "klucz-usuniety": "Usunięto klucz dostępu", "klucz-danych": "Wyświetlono klucz szyfrujący",
  "uszkodzone-dane": "Wykryto uszkodzone lub podmienione pliki z danymi",
};

export async function securityPage(root, current) {
  const s = await api.security();
  if (!current()) return;
  document.title = "Bezpieczeństwo, Formularze";
  const again = () => current() && securityPage(root, current);
  // Każdy przycisk: wykonaj, powiedz co się stało, odśwież stronę.
  const run = (work, message) => async () => {
    try { await work(); if (message) toast(message); await again(); } catch (err) { toast(err.message); }
  };
  const encrypted = s.https || isLocal;
  const layers = [
    [true, "Hasło", `Login: ${s.name}. Zapisany jest tylko skrót, którego nie da się odwrócić.`, h("button", { class: "quiet small", onclick: () => passwordDialog(s.name, again) }, "Zmień hasło")],
    [s.totp, "Kody z aplikacji", s.totp ? `Samo hasło nie wystarczy. Kody zapasowe: zostało ${s.codes}.` : "Teraz do panelu wystarcza samo hasło. Kod z telefonu zatrzyma kogoś, kto je pozna.",
      s.totp ? [h("button", { class: "quiet small", onclick: async () => { try { codesDialog((await api.change("codes")).codes, again); } catch (err) { toast(err.message); } } }, "Nowe kody zapasowe"),
        h("button", { class: "quiet small", onclick: () => confirmDialog("Wyłączyć kody z aplikacji?", "Do zalogowania znów wystarczy samo hasło, a kody zapasowe przestaną działać.", "Wyłącz kody", run(() => api.change("totp-off"), "Kody wyłączone")) }, "Wyłącz")]
        : h("button", { class: "small", onclick: () => totpDialog(again) }, "Włącz")],
    [s.passkeys.length > 0, "Odcisk palca, twarz lub PIN", s.passkeysPossible ? (s.passkeys.length ? "Logujesz się bez hasła, a fałszywa strona nie może tego przechwycić." : "Najwygodniejsze i najtrudniejsze do podrobienia logowanie. Klucz zostaje w telefonie lub komputerze.")
      : "Działa tylko pod adresem https albo na komputerze z programem, pod adresem localhost.",
      s.passkeysPossible && canUsePasskeys() && h("button", { class: s.passkeys.length ? "quiet small" : "small", onclick: run(addPasskey, "Klucz dostępu dodany") }, "Dodaj to urządzenie")],
    [s.encrypted, "Szyfrowanie danych", !s.encrypted ? "Część starszych plików nie jest jeszcze zaszyfrowana. Sprawdź, czy na dysku jest wolne miejsce, i uruchom program ponownie." : s.separateKey ? "Pliki z odpowiedziami są zaszyfrowane, a klucz leży poza folderem z danymi. Sama kopia folderu nic nikomu nie da." : "Pliki z odpowiedziami są zaszyfrowane. Klucz (sejf.klucz) leży w tym samym folderze, więc nikomu nie wysyłaj całego folderu dane.",
      h("button", { class: "quiet small", onclick: dataKeyDialog }, "Zapisz klucz")],
    [encrypted, "Połączenie", s.https ? "Szyfrowane (HTTPS). Nikt po drodze nie podejrzy hasła ani odpowiedzi." : isLocal ? "Panel jest otwarty na tym samym komputerze, więc hasło nie wychodzi do sieci."
      : "Nieszyfrowane. Ktoś w tej samej sieci może podejrzeć hasło. Otwieraj panel na komputerze z programem albo postaw go na serwerze z https."],
  ];
  const on = layers.filter(([ok]) => ok).length;
  show(root, h("header", { class: "guard-head" }, h("div", {}, h("a", { class: "square", href: "#start", "aria-label": "Wszystkie formularze" }, icon("back")),
    h("div", {}, h("h1", {}, "Bezpieczeństwo"), h("p", {}, `Włączone zabezpieczenia: ${on} z ${layers.length}`), h("div", { class: "cells", "aria-hidden": "true" }, layers.map(([ok]) => h("i", { class: ok ? "on" : null })))))),
    demo && h("p", { class: "preview-bar" }, "Wersja pokazowa z przykładowym kontem. ", h("a", { href: "#logowanie" }, "Zobacz ekran logowania")),
    h("main", { class: "guard" },
      h("ul", { class: "layers" }, layers.map(([ok, title, text, action]) => h("li", { class: ok ? "on" : null }, icon(ok ? "shield" : "warn"),
        h("div", {}, h("h2", {}, title), h("p", {}, text)), action && h("div", { class: "row" }, action)))),
      s.passkeys.length > 0 && h("section", {}, h("h2", {}, "Klucze dostępu"), h("ul", { class: "rows" }, s.passkeys.map((k) => h("li", {},
        h("div", {}, h("strong", {}, k.agent), h("span", {}, `Dodany ${when(k.added)}${k.used ? `, ostatnio użyty ${when(k.used)}` : ""}`)),
        h("button", { class: "quiet small", onclick: () => confirmDialog("Usunąć ten klucz dostępu?", "To urządzenie nie zaloguje się już bez hasła.", "Usuń klucz", run(() => api.change("passkey-remove", { id: k.id }), "Klucz usunięty")) }, "Usuń"))))),
      h("section", {}, h("div", { class: "row between" }, h("h2", {}, "Zalogowane urządzenia"),
        s.sessions.length > 1 && h("button", { class: "quiet small", onclick: run(() => api.change("end"), "Inne urządzenia wylogowane") }, "Wyloguj wszystkie inne")),
        h("ul", { class: "rows" }, s.sessions.map((d) => h("li", {}, h("div", {}, h("strong", {}, d.agent), h("span", {}, d.current ? `To urządzenie, adres ${d.ip}` : `Ostatnio ${when(d.seen)}, adres ${d.ip}`)),
          !d.current && h("button", { class: "quiet small", onclick: run(() => api.change("end", { id: d.id }), "Urządzenie wylogowane") }, "Wyloguj"))))),
      h("section", {}, h("h2", {}, "Dziennik"), h("p", { class: "help" }, "Jeśli widzisz logowanie, którego nie pamiętasz, wyloguj inne urządzenia i zmień hasło."),
        h("ul", { class: "log" }, s.events.map((e) => h("li", { class: /^(zl|uszk)/.test(e.type) ? "bad" : null }, h("time", { datetime: e.at }, when(e.at)),
          h("span", {}, h("strong", {}, EVENTS[e.type] || e.type, e.count > 1 && ` (${e.count} razy)`), e.ip && h("span", {}, ` ${e.agent}, ${e.ip}`))))))));
}

function passwordDialog(name, done) {
  const password = field("Nowe hasło", { type: "password", autocomplete: "new-password" }, "Co najmniej 12 znaków. Najłatwiej zapamiętać kilka przypadkowych słów.");
  const repeat = field("Powtórz hasło", { type: "password", autocomplete: "new-password" });
  const box = dialog("Zmień hasło", h("p", {}, "Inne urządzenia zostaną wylogowane."), form(async () => {
    if (password.input.value !== repeat.input.value) throw new Error("Hasła się różnią. Wpisz je jeszcze raz.");
    await api.change("password", { password: password.input.value });
    box.close();
    toast("Hasło zmienione");
    done();
  }, "Zmień hasło", h("input", { class: "offscreen", autocomplete: "username", value: name, tabindex: "-1", "aria-hidden": "true" }), password, repeat));
  password.input.focus();
}

async function totpDialog(done) {
  let start;
  try { start = await api.change("totp-start"); } catch (err) { return toast(err.message); }
  const picture = h("div", { class: "qr-box" });
  engine().then((cpp) => { const rows = cpp.qr(start.link); if (rows) picture.append(qrPicture(rows, "Kod QR dla aplikacji z kodami")); }).catch(() => { /* zostaje wpisanie ręczne */ });
  const code = field("Kod z aplikacji", { inputmode: "numeric", autocomplete: "one-time-code", maxlength: 7 });
  const box = dialog("Włącz kody z aplikacji", h("p", {}, "Zeskanuj ten obraz w aplikacji z kodami, na przykład Google Authenticator, Microsoft Authenticator albo Aegis. Potem wpisz kod, który pokaże."),
    picture, h("p", { class: "help" }, "Nie możesz zeskanować? Wpisz w aplikacji ten klucz: ", h("code", {}, start.secret.match(/.{4}/g).join(" "))),
    form(async () => {
      const { codes } = await api.change("totp-on", { code: code.input.value });
      box.close();
      codesDialog(codes, done);
    }, "Włącz kody", code));
}

function codesDialog(codes, done) {
  const text = codes.join("\n");
  const box = dialog("Kody zapasowe", h("p", {}, "Każdy działa raz i zastępuje kod z aplikacji, gdy nie masz telefonu. Zapisz je teraz, bo więcej się nie pokażą."),
    h("ul", { class: "codes" }, codes.map((c) => h("li", {}, h("code", {}, c)))),
    h("div", { class: "row" }, h("button", { onclick: () => saveFile("Kody zapasowe do Formularzy\n\n" + text + "\n", "text/plain;charset=utf-8", "formularze-kody-zapasowe.txt") }, "Zapisz do pliku"),
      h("button", { class: "quiet", onclick: () => copy(text, "Kody skopiowane") }, "Kopiuj")));
  box.addEventListener("close", done);
}

async function dataKeyDialog() {
  let key;
  try { ({ key } = await api.change("data-key")); } catch (err) { return toast(err.message); }
  dialog("Klucz szyfrujący", h("p", {}, "Bez niego nie da się odczytać formularzy ani odpowiedzi. Zapisz go poza tym komputerem lub serwerem, na przykład w menedżerze haseł, i nikomu nie pokazuj."),
    h("code", { class: "long-key" }, key),
    h("div", { class: "row" }, h("button", { onclick: () => saveFile(key, "text/plain", "sejf.klucz") }, "Zapisz do pliku"), h("button", { class: "quiet", onclick: () => copy(key, "Klucz skopiowany") }, "Kopiuj")));
}
