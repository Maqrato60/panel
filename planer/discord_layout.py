"""Discord: układ kanałów serwera, stałe wiadomości i ogłoszenia nowych filmów (REST API, bez bramki).
Używane przez discord_bot.py na serwerze, a ręcznie także z linii poleceń:
    python discord_layout.py setup GUILD_ID        (token w zmiennej DISCORD_TOKEN)
Wszystko jest idempotentne: istniejące kanały i wiadomości są wykorzystywane, a nie dublowane."""
import json, os, sys, time
import requests

API = "https://discord.com/api/v10"
DISCORD_INVITE = "https://discord.gg/eW5y6jeEr"
PANEL_URL = os.environ.get("PLANER_PUBLIC_URL", "https://plannerxd.duckdns.org").rstrip("/")

# uprawnienia (bity)
VIEW, SEND, HISTORY, REACT, THREADS = 1 << 10, 1 << 11, 1 << 16, 1 << 6, (1 << 35) | (1 << 36) | (1 << 38)
CONNECT, SPEAK = 1 << 20, 1 << 21
TEXT, VOICE, CATEGORY = 0, 2, 4
COBALT, RED = 0x2A43D4, 0xD9302A

# (kategoria, [(nazwa, typ, tryb, temat)])  tryb: ro = tylko do czytania, rw = rozmowa, klient = tylko rola Klient, priv = ukryta
LAYOUT = [
    ("📢 Informacje", [
        ("👋・witaj", TEXT, "ro", "Zacznij tutaj: czym jest Planer i jak kupić dostęp."),
        ("📜・regulamin", TEXT, "ro", "Zasady serwera."),
        ("📣・ogłoszenia", TEXT, "ro", "Nowości w Planerze."),
        ("🎬・nowe-filmy", TEXT, "ro", "Bot wrzuca tu każdy nowy film z kanału."),
    ]),
    ("🛒 Zakup", [
        ("💳・oferta", TEXT, "ro", "Co dostajesz w Planerze."),
        ("🛒・kup-dostęp", TEXT, "ro", "Wybierz opcję z menu, żeby otworzyć prywatne zgłoszenie."),
        ("💸・metody-płatności", TEXT, "ro", "Metody płatności i prowizje."),
    ]),
    ("💬 Społeczność", [
        ("💬・ogólny", TEXT, "rw", "Rozmowy o wszystkim."),
        ("❓・pomoc", TEXT, "rw", "Pytania o Planer, YouTube i TikToka."),
        ("💡・pomysły", TEXT, "rw", "Co dodać do Planera?"),
        ("📸・pokaż-kanał", TEXT, "rw", "Pochwal się swoim kanałem i shortami."),
        ("🔊 Pogaduchy", VOICE, "rw", None),
    ]),
    ("⭐ Klienci", [
        ("⭐・strefa-klienta", TEXT, "klient", "Wsparcie dla osób z kontem w Planerze."),
    ]),
    ("🎫 Zgłoszenia", []),   # tu bot tworzy prywatne kanały zakupu
]
CLIENT_ROLE = "Klient"
TICKETS_CATEGORY = "🎫 Zgłoszenia"


BANNER = PANEL_URL + "/static/discord/{}.png?v=2"

# metody płatności: (emoji, nazwa, prowizja)
PAYMENTS = [
    ("🔒", "MYPSC", "25%"),
    ("🎫", "PSC (KOD + PARAGON)", "20%"),
    ("📱", "BLIK (KOD)", "10%"),
    ("🏦", "PRZELEW / BLIK NA NR TEL", "0%"),
    ("🪙", "CRYPTO", "0%"),
]

# opcje zgłoszeń: (wartość, etykieta, emoji, opis, prefiks kanału)
TICKETS = [
    ("zakup", "Kup dostęp", "🛒", "Konto w Planerze dla Twoich kanałów", "zakup"),
    ("pytanie", "Pytanie przed zakupem", "❓", "Zapytaj, zanim kupisz", "pytanie"),
    ("pomoc", "Pomoc techniczna", "🛠️", "Masz konto i coś nie działa", "pomoc"),
    ("wspolpraca", "Współpraca", "🤝", "Reklama, partnerstwo, inne sprawy", "wspolpraca"),
]


def header(text):
    """Nagłówek w ramce (blok kodu), jak w kanałach z ticketami."""
    return f"```\n{text}\n```"


def quote(*lines):
    return "\n".join("> " + l for l in lines)


def card(head, body, banner=None, color=COBALT):
    e = {"description": header(head) + "\n" + body, "color": color}
    if banner:
        e["image"] = {"url": BANNER.format(banner)}
    return e


def _link_buttons(*pairs):
    return [{"type": 1, "components": [{"type": 2, "style": 5, "label": l, "url": u} for l, u in pairs]}]


def ticket_select():
    return [{"type": 1, "components": [{
        "type": 3, "custom_id": "planer_ticket_select", "placeholder": "🎟️ Kliknij, aby wybrać opcję",
        "min_values": 1, "max_values": 1,
        "options": [{"label": l, "value": v, "description": d, "emoji": {"name": e}} for v, l, e, d, _p in TICKETS]}]}]


def payments_lines():
    return [f"{e} × **{n}** » {fee}" for e, n, fee in PAYMENTS]


# stałe wiadomości: kanał -> treść; rozpoznawane po nagłówku (pierwsza linia ramki)
def static_messages():
    return {
        "👋・witaj": {
            "embeds": [card("👋 PLANER × WITAJ",
                            quote("Planer sam publikuje Twoje shorty na **YouTube** i **TikToku** o godzinie, którą wybierzesz.",
                                  "Działa na serwerze, więc komputer możesz wyłączyć.") + "\n\n" +
                            quote("📦 Oferta » <#oferta>", "💸 Metody płatności » <#metody-płatności>",
                                  "🎟️ Zakup i zgłoszenia » <#kup-dostęp>", "🎬 Nowe filmy » <#nowe-filmy>") + "\n\n" +
                            "**Pytania zadawaj na <#pomoc>.**", "witaj")],
            "components": _link_buttons(("Otwórz panel", PANEL_URL)),
        },
        "📜・regulamin": {
            "embeds": [card("📜 PLANER × REGULAMIN",
                            quote("**1.** Szanuj innych. Bez obrażania, spamu i reklam bez zgody.",
                                  "**2.** Pisz na temat kanału, na którym jesteś.",
                                  "**3.** Nie wrzucaj cudzych danych, haseł ani kluczy API – także swoich.",
                                  "**4.** Zakup i sprawy konta załatwiasz w zgłoszeniu z <#kup-dostęp>.",
                                  "**5.** Administracja może usunąć wiadomość lub osobę, która łamie zasady.") + "\n\n" +
                            "**Wchodząc na serwer, akceptujesz regulamin.**", "regulamin", RED)],
        },
        "💳・oferta": {
            "embeds": [card("📦 PLANER × OFERTA",
                            quote("Własne konto w panelu, z którego planujesz filmy na swoje kanały.") + "\n\n" +
                            quote("📅 × **Kalendarz** » film, tytuł, opis i godzina",
                                  "🎞️ × **Seria** » kilkadziesiąt filmów naraz, po jednym dziennie",
                                  "🗂️ × **Filmiki** » biblioteka filmów na serwerze",
                                  "🔴 × **Live** » transmisja, w której filmy lecą w kółko",
                                  "🤖 × **Łącznik z Claude** » Claude planuje za Ciebie",
                                  "👥 × **Konta dla ekipy** » logowanie hasłem albo przez Google") + "\n\n" +
                            quote("💰 Cena » ustalana w zgłoszeniu <#kup-dostęp>",
                                  "💸 Płatności » <#metody-płatności>"), "oferta")],
        },
        "🛒・kup-dostęp": {
            "embeds": [card("🎟️ PLANER × ZGŁOSZENIA",
                            quote("Jeśli chcesz **kupić dostęp** albo masz pytanie, wybierz **odpowiednią opcję z menu poniżej**.") + "\n\n" +
                            quote("📦 Oferta » <#oferta>", "💸 Metody płatności » <#metody-płatności>") + "\n\n" +
                            "**Nie oznaczaj nadmiernie administracji. Nie przyspieszy to odpowiedzi.**", "zgloszenia")],
            "components": ticket_select(),
        },
        "💸・metody-płatności": {
            "embeds": [card("💸 PLANER × PROWIZJE",
                            quote(*payments_lines()) + "\n\n" +
                            quote("Inne metody płatności » <#kup-dostęp>") + "\n\n" +
                            "**Prowizję doliczamy do ceny. Płatność potwierdzasz w swoim zgłoszeniu.**", "prowizje", RED)],
        },
        "⭐・strefa-klienta": {
            "embeds": [card("⭐ PLANER × STREFA KLIENTA",
                            quote("Masz konto w Planerze? Tu pytasz o wszystko i dostajesz **pierwszeństwo w pomocy**.") + "\n\n" +
                            quote("🔑 Logowanie » " + PANEL_URL + "/login",
                                  "🛠️ Coś nie działa » zgłoszenie „Pomoc techniczna” w <#kup-dostęp>"), "klienci", 0x1D7D47)],
        },
    }


class Rest:
    def __init__(self, token):
        self.s = requests.Session()
        self.s.headers.update({"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (planer, 1.0)"})

    def call(self, method, path, **kw):
        for _ in range(5):
            r = self.s.request(method, API + path, timeout=20, **kw)
            if r.status_code == 429:
                time.sleep(float(r.json().get("retry_after", 1)) + 0.2)
                continue
            if r.status_code >= 400:
                raise RuntimeError(f"Discord {method} {path}: {r.status_code} {r.text[:300]}")
            return r.json() if r.content else None
        raise RuntimeError(f"Discord {method} {path}: za dużo prób (limit)")

    def me(self):
        return self.call("GET", "/users/@me")


def _norm(name):
    """Discord zmienia nazwy kanałów tekstowych na małe litery – porównujemy bez wielkości liter."""
    return name.lower().replace(" ", "-")


def ensure_layout(rest, guild_id, log=print):
    """Zakłada brakujące role, kategorie i kanały. Zwraca {nazwa kanału: id}."""
    guild = rest.call("GET", f"/guilds/{guild_id}")
    everyone = guild["id"]
    roles = rest.call("GET", f"/guilds/{guild_id}/roles")
    client_role = next((r for r in roles if r["name"] == CLIENT_ROLE), None)
    if not client_role:
        client_role = rest.call("POST", f"/guilds/{guild_id}/roles", json={"name": CLIENT_ROLE, "color": COBALT, "hoist": True})
        log(f"+ rola {CLIENT_ROLE}")
    me = rest.me()
    chans = rest.call("GET", f"/guilds/{guild_id}/channels")

    def find(name, typ, parent=None):
        for c in chans:
            if c["type"] == typ and (c["name"] == name or _norm(c["name"]) == _norm(name)) and (parent is None or c.get("parent_id") == parent):
                return c
        return None

    def overwrites(mode):
        bot = {"id": me["id"], "type": 1, "allow": str(VIEW | SEND | HISTORY), "deny": "0"}
        if mode == "ro":
            return [{"id": everyone, "type": 0, "allow": str(VIEW | HISTORY | REACT), "deny": str(SEND | THREADS)}, bot]
        if mode in ("klient", "priv"):
            ow = [{"id": everyone, "type": 0, "allow": "0", "deny": str(VIEW)}, bot]
            if mode == "klient":
                ow.append({"id": client_role["id"], "type": 0, "allow": str(VIEW | SEND | HISTORY), "deny": "0"})
            return ow
        return None

    ids = {}
    for pos, (cat_name, items) in enumerate(LAYOUT):
        cat = find(cat_name, CATEGORY)
        cat_mode = "priv" if cat_name == TICKETS_CATEGORY else ("klient" if all(m == "klient" for *_, m, _t in items) and items else None)
        if not cat:
            body = {"name": cat_name, "type": CATEGORY, "position": pos}
            if cat_mode:
                body["permission_overwrites"] = overwrites(cat_mode)
            cat = rest.call("POST", f"/guilds/{guild_id}/channels", json=body)
            chans.append(cat)
            log(f"+ kategoria {cat_name}")
        ids[cat_name] = cat["id"]
        for name, typ, mode, topic in items:
            ch = find(name, typ, cat["id"]) or find(name, typ)
            if not ch:
                body = {"name": name, "type": typ, "parent_id": cat["id"]}
                if topic and typ == TEXT:
                    body["topic"] = topic
                ow = overwrites(mode)
                if ow:
                    body["permission_overwrites"] = ow
                ch = rest.call("POST", f"/guilds/{guild_id}/channels", json=body)
                chans.append(ch)
                log(f"+ kanał {name}")
            ids[name] = ch["id"]
    return ids


def _resolve_mentions(obj, ids):
    """<#oferta> -> <#123> (po końcówce nazwy kanału)."""
    s = json.dumps(obj, ensure_ascii=False)
    for name, cid in ids.items():
        short = name.split("・")[-1]
        s = s.replace(f"<#{short}>", f"<#{cid}>")
    return json.loads(s)


OLD_TAGS = {"👋・witaj": "planer:witaj", "📜・regulamin": "planer:regulamin", "💳・oferta": "planer:oferta",
            "🛒・kup-dostęp": "planer:kup", "⭐・strefa-klienta": "planer:klient"}


def _head_of(e):
    d = e.get("description") or ""
    return d.split("\n")[1] if d.startswith("```") and "\n" in d else None


def post_static(rest, ids, log=print):
    """Wstawia albo aktualizuje stałe wiadomości (rozpoznaje je po nagłówku w ramce albo starej stopce)."""
    me = rest.me()
    for chan, msg in static_messages().items():
        cid = ids.get(chan)
        if not cid:
            continue
        msg = _resolve_mentions(msg, ids)
        head = _head_of(msg["embeds"][0])
        old = None
        for m in rest.call("GET", f"/channels/{cid}/messages?limit=50"):
            if m["author"]["id"] != me["id"]:
                continue
            for e in m.get("embeds", []):
                if _head_of(e) == head or (e.get("footer") or {}).get("text") == OLD_TAGS.get(chan):
                    old = m
            if old:
                break
        if old:
            msg.setdefault("components", [])   # usuń stare przyciski, jeśli nowa wersja ich nie ma
            rest.call("PATCH", f"/channels/{cid}/messages/{old['id']}", json=msg)
        else:
            rest.call("POST", f"/channels/{cid}/messages", json=msg)
            log(f"+ wiadomość w {chan}")


def announce(rest, channel_id, title, urls):
    """Ogłoszenie nowego filmu. urls: {'youtube': ..., 'tiktok': ...}"""
    buttons = [(f"Oglądaj na {n}", u) for n, u in (("YouTube", urls.get("youtube")), ("TikTok", urls.get("tiktok"))) if u]
    body = {"embeds": [card("🎬 PLANER × NOWY FILM", quote(f"**{title}**") + "\n\n" +
                            quote("Zostaw łapkę w górę i komentarz – to bardzo pomaga kanałowi."), "nowy-film", RED)],
            "allowed_mentions": {"parse": []}}
    if urls.get("youtube"):
        body["content"] = urls["youtube"]
    if buttons:
        body["components"] = _link_buttons(*buttons)
    return rest.call("POST", f"/channels/{channel_id}/messages", json=body)


def setup(rest, guild_id, log=print):
    ids = ensure_layout(rest, guild_id, log)
    post_static(rest, ids, log)
    return ids


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "setup":
        r = Rest(os.environ.get("DISCORD_TOKEN", "x"))
        print(json.dumps(setup(r, sys.argv[2]), ensure_ascii=False, indent=1))
    else:
        print(__doc__)
