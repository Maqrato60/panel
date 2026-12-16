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
        ("🛒・kup-dostęp", TEXT, "ro", "Kliknij przycisk, żeby otworzyć prywatne zgłoszenie zakupu."),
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


def _embed(title, desc, color=COBALT, fields=None, footer=None):
    e = {"title": title, "description": desc, "color": color}
    if fields:
        e["fields"] = [{"name": n, "value": v, "inline": False} for n, v in fields]
    if footer:
        e["footer"] = {"text": footer}
    return e


def _link_buttons(*pairs):
    return [{"type": 1, "components": [{"type": 2, "style": 5, "label": l, "url": u} for l, u in pairs]}]


# stałe wiadomości: kanał -> (znacznik w stopce, treść)
def static_messages():
    return {
        "👋・witaj": {
            "embeds": [_embed("Witaj na serwerze Planera 👋",
                              "Planer sam publikuje Twoje shorty na **YouTube** i **TikToku** o godzinie, którą wybierzesz. "
                              "Działa na serwerze, więc komputer możesz wyłączyć.",
                              fields=[("Od czego zacząć", "1. Zobacz <#oferta>.\n2. Kup dostęp w <#kup-dostęp>.\n3. Pytania zadawaj w <#pomoc>."),
                                      ("Nowe filmy", "Każdy nowy film z kanału pojawia się w <#nowe-filmy>.")],
                              footer="planer:witaj")],
            "components": _link_buttons(("Otwórz panel", PANEL_URL)),
        },
        "📜・regulamin": {
            "embeds": [_embed("Regulamin",
                              "1. Szanuj innych. Bez obrażania, spamu i reklam bez zgody.\n"
                              "2. Pisz na temat kanału, na którym jesteś.\n"
                              "3. Nie wrzucaj cudzych danych, haseł ani kluczy API – także swoich.\n"
                              "4. Sprawy zakupu i konta załatwiasz w prywatnym zgłoszeniu z <#kup-dostęp>.\n"
                              "5. Administracja może usunąć wiadomość lub osobę, która łamie zasady.",
                              color=RED, footer="planer:regulamin")],
        },
        "💳・oferta": {
            "embeds": [_embed("Co dostajesz w Planerze",
                              "Własne konto w panelu, z którego planujesz filmy na swoje kanały.",
                              fields=[("📅 Kalendarz", "Film, tytuł, opis i godzina – planer opublikuje go na YouTube i TikToku."),
                                      ("🎞️ Seria", "Kilkadziesiąt filmów naraz, po jednym dziennie."),
                                      ("🗂️ Filmiki", "Biblioteka gotowych filmów na serwerze, wrzucanych jednym kliknięciem."),
                                      ("🔴 Live", "Transmisja na żywo, w której Twoje filmy lecą w kółko."),
                                      ("🤖 Łącznik z Claude", "Klucz API: Claude planuje filmy za Ciebie."),
                                      ("💰 Cena", "Cenę i formę płatności ustalisz w zgłoszeniu z <#kup-dostęp>.")],
                              footer="planer:oferta")],
        },
        "🛒・kup-dostęp": {
            "embeds": [_embed("Kup dostęp do Planera",
                              "Kliknij przycisk poniżej. Bot otworzy prywatny kanał, który widzisz tylko Ty i administracja. "
                              "Napisz w nim, ile kanałów chcesz podłączyć – odpiszemy z ceną i dalszymi krokami.",
                              footer="planer:kup")],
            "components": [{"type": 1, "components": [
                {"type": 2, "style": 1, "label": "Kup dostęp", "custom_id": "planer_ticket_open", "emoji": {"name": "🛒"}}]}],
        },
        "⭐・strefa-klienta": {
            "embeds": [_embed("Strefa klienta ⭐",
                              "Masz konto w Planerze? Tu pytasz o wszystko i dostajesz pierwszeństwo w pomocy.",
                              fields=[("Logowanie", PANEL_URL + "/login")], footer="planer:klient")],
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


def post_static(rest, ids, log=print):
    """Wstawia albo aktualizuje stałe wiadomości (po znaczniku w stopce)."""
    me = rest.me()
    for chan, msg in static_messages().items():
        cid = ids.get(chan)
        if not cid:
            continue
        msg = _resolve_mentions(msg, ids)
        tag = msg["embeds"][0]["footer"]["text"]
        old = None
        for m in rest.call("GET", f"/channels/{cid}/messages?limit=50"):
            if m["author"]["id"] == me["id"] and any((e.get("footer") or {}).get("text") == tag for e in m.get("embeds", [])):
                old = m
                break
        if old:
            rest.call("PATCH", f"/channels/{cid}/messages/{old['id']}", json=msg)
        else:
            rest.call("POST", f"/channels/{cid}/messages", json=msg)
            log(f"+ wiadomość w {chan}")


def announce(rest, channel_id, title, urls):
    """Ogłoszenie nowego filmu. urls: {'youtube': ..., 'tiktok': ...}"""
    buttons = [(n, u) for n, u in (("YouTube", urls.get("youtube")), ("TikTok", urls.get("tiktok"))) if u]
    body = {"content": f"🎬 **Nowy film:** {title}" + (f"\n{urls['youtube']}" if urls.get("youtube") else ""),
            "allowed_mentions": {"parse": []}}
    if buttons:
        body["components"] = _link_buttons(*[(f"Oglądaj na {n}", u) for n, u in buttons])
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
