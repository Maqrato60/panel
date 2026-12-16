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


BANNER = PANEL_URL + "/static/discord/{}.png?v=4"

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


EMOJI_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "discord", "emoji")
# zwykła emotka -> własna emotka serwera (pl_*); w ramkach (```) zostają zwykłe, bo Discord ich tam nie pokazuje
EMOJI_MAP = {"🔒": "pl_lock", "🎫": "pl_psc", "📱": "pl_blik", "🏦": "pl_bank", "🪙": "pl_crypto", "📅": "pl_kalendarz",
             "🎞️": "pl_seria", "🗂️": "pl_filmiki", "🔴": "pl_live", "🤖": "pl_claude", "👥": "pl_ekipa", "📦": "pl_oferta",
             "💰": "pl_cena", "💸": "pl_cena", "🎟️": "pl_ticket", "🛒": "pl_ticket", "❓": "pl_pomoc", "🛠️": "pl_pomoc",
             "💡": "pl_pomysl", "📣": "pl_megafon", "🎬": "pl_film", "▶️": "pl_film", "📜": "pl_zasady", "💬": "pl_rozmowa",
             "📸": "pl_kanal", "🔗": "pl_kanal", "🔑": "pl_lock", "👍": "pl_ok", "✍️": "pl_zasady", "🔔": "pl_megafon",
             "🤝": "pl_ekipa", "👋": "pl_logo", "⭐": "pl_ok"}


def ensure_emojis(rest, guild_id, log=print):
    """Wgrywa brakujące emotki pl_* na serwer. Zwraca {nazwa: id}."""
    import base64
    have = {e["name"]: e["id"] for e in rest.call("GET", f"/guilds/{guild_id}/emojis")}
    if not os.path.isdir(EMOJI_DIR):
        return have
    for fn in sorted(os.listdir(EMOJI_DIR)):
        name = fn[:-4]
        if not fn.endswith(".png") or name in have:
            continue
        data = base64.b64encode(open(os.path.join(EMOJI_DIR, fn), "rb").read()).decode()
        try:
            e = rest.call("POST", f"/guilds/{guild_id}/emojis", json={"name": name, "image": "data:image/png;base64," + data})
            have[name] = e["id"]
            log(f"+ emotka {name}")
        except RuntimeError as err:   # np. brak miejsca na emotki – zostają zwykłe
            log(f"! emotka {name}: {err}")
    return have


def _swap(text, emo):
    parts = text.split("```")
    for i in range(0, len(parts), 2):   # tylko poza ramkami
        for uni, name in EMOJI_MAP.items():
            if name in emo:
                parts[i] = parts[i].replace(uni, f"<:{name}:{emo[name]}>")
    return "```".join(parts)


def apply_emoji(msg, emo):
    """Podmienia emotki w tekstach, embedach, menu i przyciskach na własne emotki serwera."""
    if not emo:
        return msg

    def walk(x):
        if isinstance(x, list):
            for y in x:
                walk(y)
        elif isinstance(x, dict):
            if x.get("type") == 10 and x.get("content"):
                x["content"] = _swap(x["content"], emo)
            if x.get("description") and "color" in x:   # embed
                x["description"] = _swap(x["description"], emo)
            em = x.get("emoji")
            if isinstance(em, dict) and EMOJI_MAP.get(em.get("name")) in emo:
                n = EMOJI_MAP[em["name"]]
                x["emoji"] = {"id": emo[n], "name": n}
            for k in ("components", "options", "embeds", "accessory"):
                if k in x:
                    walk(x[k])
    walk(msg)
    return msg


# ---------------------------------------------------------------- Components V2 (nowy układ wiadomości)
CV2 = 1 << 15
ICON = PANEL_URL + "/static/discord/emoji/{}.png?k={}"   # k= to znacznik, po którym bot poznaje swoje wiadomości


def quote(*lines):
    return "\n".join("> " + l for l in lines)


def header(text):
    """Stary nagłówek w ramce – został dla zgodności (ogłoszenia w zgłoszeniach itp.)."""
    return f"```\n{text}\n```"


def T(text):
    return {"type": 10, "content": text}


def SEP(big=False, line=True):
    return {"type": 14, "divider": line, "spacing": 2 if big else 1}


def SECTION(texts, thumb):
    return {"type": 9, "components": [T(t) for t in texts], "accessory": {"type": 11, "media": {"url": thumb}}}


def GALLERY(*urls):
    return {"type": 12, "items": [{"media": {"url": u}} for u in urls]}


def ROW(*items):
    return {"type": 1, "components": list(items)}


def LINK(label, url, emoji=None):
    b = {"type": 2, "style": 5, "label": label, "url": url}
    if emoji:
        b["emoji"] = {"name": emoji}
    return b


def BUTTON(label, custom_id, style=2, emoji=None):
    b = {"type": 2, "style": style, "label": label, "custom_id": custom_id}
    if emoji:
        b["emoji"] = {"name": emoji}
    return b


def CONTAINER(color, *comps):
    return {"type": 17, "accent_color": color, "components": [c for c in comps if c]}


def cv2(*containers, ping_users=False):
    return {"flags": CV2, "components": list(containers),
            "allowed_mentions": {"parse": ["users"] if ping_users else []}}


def card(key, icon, title, subtitle, parts, banner=None, color=COBALT, footer=None, rows=()):
    """Karta: nagłówek z ikonką, podtytuł, sekcje treści, baner, stopka, przyciski – w jednym kontenerze."""
    comps = [SECTION([f"# {title}", f"-# {subtitle}"], ICON.format(icon, key)), SEP(big=True)]
    for i, p in enumerate(parts):
        if i:
            comps.append(SEP(line=False))
        comps.append(T(p))
    if banner:
        comps += [SEP(big=True, line=False), GALLERY(BANNER.format(banner))]
    if footer or rows:
        comps.append(SEP())
    if footer:
        comps.append(T(f"-# {footer}"))
    comps += list(rows)
    return CONTAINER(color, *comps)


def ticket_select():
    return ROW({"type": 3, "custom_id": "planer_ticket_select", "placeholder": "Kliknij, aby wybrać opcję",
                "min_values": 1, "max_values": 1,
                "options": [{"label": l, "value": v, "description": d, "emoji": {"name": e}} for v, l, e, d, _p in TICKETS]})


def payments_lines():
    return [f"{e} × **{n}** » `{fee}`" for e, n, fee in PAYMENTS]


SUB = "Planer · YouTube i TikTok według Twojego planu"


def static_messages():
    """kanał -> (klucz, wiadomość, przypiąć?)"""
    G, Y = 0x1D7D47, 0xE8A33D
    return {
        "👋・witaj": ("witaj", cv2(card(
            "witaj", "pl_logo", "Witaj w Planerze", SUB,
            ["Planer sam publikuje Twoje shorty na **YouTube** i **TikToku** o godzinie, którą wybierzesz. "
             "Działa na serwerze, więc komputer możesz wyłączyć.",
             "### Od czego zacząć\n" + quote("📦 Zobacz <#oferta>", "💸 Sprawdź <#metody-płatności>",
                                             "🎟️ Otwórz zgłoszenie w <#kup-dostęp>"),
             "### Na serwerze\n" + quote("🎬 Nowe filmy » <#nowe-filmy>", "💬 Rozmowy » <#ogólny>", "❓ Pomoc » <#pomoc>")],
            "witaj", footer="Zasady serwera znajdziesz w <#regulamin>.",
            rows=[ROW(LINK("Otwórz panel", PANEL_URL, "🌐"), LINK("Zaproś znajomego", DISCORD_INVITE, "📨"))])), False),
        "📜・regulamin": ("regulamin", cv2(card(
            "regulamin", "pl_zasady", "Regulamin", "Wchodząc na serwer, akceptujesz zasady",
            ["### Zachowanie\n" + quote("**1.** Szanuj innych. Bez obrażania, spamu i reklam bez zgody.",
                                        "**2.** Pisz na temat kanału, na którym jesteś."),
             "### Bezpieczeństwo\n" + quote("**3.** Nie wrzucaj cudzych danych, haseł ani kluczy API – także swoich.",
                                            "**4.** Zakup i sprawy konta załatwiasz w zgłoszeniu z <#kup-dostęp>."),
             "### Konsekwencje\n" + quote("**5.** Administracja może usunąć wiadomość lub osobę, która łamie zasady.")],
            "regulamin", RED, footer="Pytania o zasady? Otwórz zgłoszenie „Pytanie” w <#kup-dostęp>.")), False),
        "📣・ogłoszenia": ("ogloszenia", cv2(card(
            "ogloszenia", "pl_megafon", "Ogłoszenia", "Nowości w Planerze",
            ["Tu pojawiają się **nowe funkcje**, zmiany i przerwy techniczne.",
             quote("🔔 Włącz powiadomienia dla tego kanału, żeby nic Cię nie ominęło.", "💬 Rozmawiać możesz na <#ogólny>.")],
            "ogloszenia")), False),
        "🎬・nowe-filmy": ("nowe-filmy", cv2(card(
            "nowe-filmy", "pl_film", "Nowe filmy", "Bot wrzuca je tu sam",
            ["Każdy nowy film z kanału pojawia się tu, **gdy tylko wyjdzie na YouTube** – z miniaturką i linkami.",
             quote("▶️ Oglądaj, zostaw łapkę i komentarz – to bardzo pomaga kanałowi.", "📅 Kiedy następny? Wpisz **/nastepny**.")],
            "nowe-filmy", RED)), False),
        "💳・oferta": ("oferta", cv2(card(
            "oferta", "pl_oferta", "Oferta", "Własne konto w panelu Planera",
            ["### W panelu dostajesz\n" + quote("📅 × **Kalendarz** » film, tytuł, opis i godzina",
                                                "🎞️ × **Seria** » kilkadziesiąt filmów naraz, po jednym dziennie",
                                                "🗂️ × **Filmiki** » biblioteka filmów na serwerze",
                                                "🔴 × **Live** » transmisja, w której filmy lecą w kółko",
                                                "🤖 × **Łącznik z Claude** » Claude planuje za Ciebie",
                                                "👥 × **Konta dla ekipy** » logowanie hasłem albo przez Google"),
             "### Cena\n" + quote("💰 Ustalana w zgłoszeniu » <#kup-dostęp>", "💸 Płatności » <#metody-płatności>")],
            "oferta", footer="Konto zakłada administrator po opłaceniu zgłoszenia.",
            rows=[ROW(LINK("Zobacz panel", PANEL_URL, "🌐"))])), False),
        "🛒・kup-dostęp": ("zgloszenia", cv2(card(
            "zgloszenia", "pl_ticket", "Zgłoszenia", "Zakup, pytania i pomoc",
            ["Chcesz **kupić dostęp** albo masz pytanie? Wybierz **odpowiednią opcję z menu poniżej** – "
             "bot otworzy prywatny kanał, który widzisz tylko Ty i administracja.",
             quote("📦 Oferta » <#oferta>", "💸 Metody płatności » <#metody-płatności>"),
             "**Nie oznaczaj nadmiernie administracji. Nie przyspieszy to odpowiedzi.**"],
            "zgloszenia", rows=[ticket_select()])), False),
        "💸・metody-płatności": ("prowizje", cv2(card(
            "prowizje", "pl_cena", "Metody płatności", "Prowizje doliczane do ceny",
            ["### Prowizje\n" + quote(*payments_lines()),
             quote("Inne metody płatności » <#kup-dostęp>")],
            "prowizje", RED, footer="Płatność potwierdzasz w swoim zgłoszeniu.")), False),
        "⭐・strefa-klienta": ("klienci", cv2(card(
            "klienci", "pl_ok", "Strefa klienta", "Dla osób z kontem w Planerze",
            ["Tu pytasz o wszystko i dostajesz **pierwszeństwo w pomocy**.",
             quote("🛠️ Coś nie działa » zgłoszenie „Pomoc techniczna” w <#kup-dostęp>")],
            "klienci", G, rows=[ROW(LINK("Zaloguj się", PANEL_URL + "/login", "🔑"))])), False),
        "💬・ogólny": ("ogolny", cv2(card(
            "ogolny", "pl_rozmowa", "Rozmowy", "Shorty, YouTube, TikTok i wszystko inne",
            ["Pisz śmiało – tu rozmawia cała społeczność.",
             quote("📜 Zasady » <#regulamin>", "❓ Problem z Planerem » <#pomoc>", "💡 Pomysł na funkcję » <#pomysły>")],
            "ogolny")), True),
        "❓・pomoc": ("pomoc", cv2(card(
            "pomoc", "pl_pomoc", "Pomoc", "Odpowiada społeczność i administracja",
            ["### Jak zapytać\n" + quote("✍️ Opisz, co robisz i jaki komunikat widzisz.", "🖼️ Dołącz zrzut ekranu.",
                                         "🔒 Nigdy nie wklejaj haseł ani kluczy API."),
             quote("🛠️ Sprawa z Twoim kontem » zgłoszenie **Pomoc techniczna** w <#kup-dostęp>")],
            "pomoc", G)), True),
        "💡・pomysły": ("pomysly", cv2(card(
            "pomysly", "pl_pomysl", "Pomysły", "Napisz, czego brakuje w Planerze",
            ["Napisz pomysł zwykłą wiadomością – **bot zamieni go w kartę z głosowaniem i wątkiem**.",
             quote("👍 Głosuj reakcjami pod pomysłami innych.", "📣 Co weszło, ogłaszamy na <#ogłoszenia>.")],
            "pomysly", Y)), True),
        "📸・pokaż-kanał": ("pokaz-kanal", cv2(card(
            "pokaz-kanal", "pl_kanal", "Pokaż swój kanał", "Pochwal się shortami",
            [quote("🔗 Jeden link na raz, bez spamu.", "💬 Daj innym znać, co Ci się podoba w ich filmach.")],
            "pokaz-kanal", RED)), True),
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
# nagłówki wiadomości z poprzedniej wersji (embedy) – bot je kasuje i wstawia nowy układ
OLD_HEADS = {"👋・witaj": "👋 PLANER × WITAJ", "📜・regulamin": "📜 PLANER × REGULAMIN", "📣・ogłoszenia": "📣 PLANER × OGŁOSZENIA",
             "🎬・nowe-filmy": "🎬 PLANER × NOWE FILMY", "💳・oferta": "📦 PLANER × OFERTA",
             "🛒・kup-dostęp": "🎟️ PLANER × ZGŁOSZENIA", "💸・metody-płatności": "💸 PLANER × PROWIZJE",
             "⭐・strefa-klienta": "⭐ PLANER × STREFA KLIENTA", "💬・ogólny": "💬 PLANER × ROZMOWY",
             "❓・pomoc": "❓ PLANER × POMOC", "💡・pomysły": "💡 PLANER × POMYSŁY", "📸・pokaż-kanał": "📸 PLANER × TWÓJ KANAŁ"}


def _head_of(e):
    d = e.get("description") or ""
    return d.split("\n")[1] if d.startswith("```") and "\n" in d else None


def _is_old(m, chan):
    return any(_head_of(e) == OLD_HEADS.get(chan) or (e.get("footer") or {}).get("text") == OLD_TAGS.get(chan)
               for e in m.get("embeds", []))


def _has_key(m, key):
    return f"k={key}" in json.dumps(m.get("components", []))


def post_static(rest, ids, log=print, emo=None):
    """Wstawia albo aktualizuje stałe wiadomości (Components V2). Stare embedy bota z tych kanałów kasuje."""
    me = rest.me()
    for chan, (key, msg, pin) in static_messages().items():
        cid = ids.get(chan)
        if not cid:
            continue
        msg = apply_emoji(_resolve_mentions(msg, ids), emo)
        seen, mine = set(), []
        try:   # w kanałach z czatem wiadomość może być daleko w górze – ale jest przypięta
            pins = rest.call("GET", f"/channels/{cid}/pins")
        except RuntimeError:
            pins = []
        for m in list(pins or []) + rest.call("GET", f"/channels/{cid}/messages?limit=50"):
            if m["author"]["id"] == me["id"] and m["id"] not in seen:
                seen.add(m["id"]); mine.append(m)
        cur = next((m for m in mine if _has_key(m, key)), None)
        for old in [m for m in mine if _is_old(m, chan)]:
            rest.call("DELETE", f"/channels/{cid}/messages/{old['id']}")
            log(f"- stary embed w {chan}")
        if cur:
            rest.call("PATCH", f"/channels/{cid}/messages/{cur['id']}", json=msg)
        else:
            cur = rest.call("POST", f"/channels/{cid}/messages", json=msg)
            log(f"+ wiadomość w {chan}")
        if pin and not cur.get("pinned"):
            try:
                rest.call("PUT", f"/channels/{cid}/pins/{cur['id']}")
            except RuntimeError as e:
                log(f"! nie przypięto w {chan}: {e}")


def yt_id(url):
    import re
    m = re.search(r"(?:shorts/|v=|youtu\.be/)([\w-]{11})", url or "")
    return m.group(1) if m else None


def announce(rest, channel_id, title, urls, emo=None):
    """Ogłoszenie nowego filmu: karta z miniaturką z YouTube i przyciskami."""
    vid = yt_id(urls.get("youtube"))
    links = [LINK(f"Oglądaj na {n}", u, e) for n, u, e in
             (("YouTube", urls.get("youtube"), "▶️"), ("TikTok", urls.get("tiktok"), "🎵")) if u]
    comps = [SECTION(["# 🎬 Nowy film", f"-# {SUB}"], ICON.format("pl_film", "film")), SEP(big=True),
             T(f"### {title}")]
    if vid:
        comps.append(GALLERY(f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg"))
    comps += [T(quote("Zostaw łapkę w górę i komentarz – to bardzo pomaga kanałowi.")), SEP()]
    if links:
        comps.append(ROW(*links))
    body = cv2(CONTAINER(RED, *comps))
    return rest.call("POST", f"/channels/{channel_id}/messages", json=apply_emoji(body, emo))


def ticket_message(label, emoji, user_id, owner_id, extra, pay_channel=None):
    """Pierwsza wiadomość w prywatnym kanale zgłoszenia."""
    parts = [f"Cześć <@{user_id}>! Temat: {emoji} **{label}**", extra]
    if pay_channel:
        parts.append(quote(f"💸 Metody płatności » <#{pay_channel}>"))
    comps = [SECTION([f"# {emoji} {label}", "-# Prywatne zgłoszenie · widzisz je tylko Ty i administracja"],
                     ICON.format("pl_ticket", "ticket")), SEP(big=True)]
    for i, p in enumerate(parts):
        if i:
            comps.append(SEP(line=False))
        comps.append(T(p))
    comps += [SEP(), T(f"-# Administracja: <@{owner_id}> · nie wysyłaj tu haseł ani kluczy" if owner_id else
                      "-# Nie wysyłaj tu haseł ani kluczy"),
              ROW(BUTTON("Zamknij zgłoszenie", "planer_ticket_close", 4, "🔒"))]
    return cv2(CONTAINER(COBALT, *comps), ping_users=True)


def idea_message(n, name, avatar, text, image=None, ts=None):
    """Karta pomysłu w 💡・pomysły."""
    sub = f"-# od **{name}**" + (f" · <t:{int(ts)}:R>" if ts else "")
    comps = [SECTION([f"# 💡 Pomysł #{n}", sub], avatar), SEP(big=True)]
    if text:
        comps.append(T(quote(*(text[:3000].splitlines() or [" "]))))
    if image:
        comps.append(GALLERY(image))
    comps += [SEP(), T("-# 👍 tak · 👎 nie · 💬 dyskusja w wątku poniżej")]
    return cv2(CONTAINER(0xE8A33D, *comps))


def post_with_file(rest, channel_id, body, filename, data):
    """Wiadomość z załącznikiem (np. obrazek z pomysłu – oryginał zostaje skasowany)."""
    body = dict(body, attachments=[{"id": 0, "filename": filename}])
    return rest.call("POST", f"/channels/{channel_id}/messages",
                     data={"payload_json": json.dumps(body)}, files={"files[0]": (filename, data)})


def react(rest, channel_id, message_id, emoji):
    from urllib.parse import quote as q
    rest.call("PUT", f"/channels/{channel_id}/messages/{message_id}/reactions/{q(emoji)}/@me")


def thread(rest, channel_id, message_id, name):
    return rest.call("POST", f"/channels/{channel_id}/messages/{message_id}/threads",
                     json={"name": name[:90], "auto_archive_duration": 10080})


def setup(rest, guild_id, log=print):
    """Zwraca (kanały, emotki)."""
    ids = ensure_layout(rest, guild_id, log)
    emo = ensure_emojis(rest, guild_id, log)
    post_static(rest, ids, log, emo)
    return ids, emo


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "setup":
        r = Rest(os.environ.get("DISCORD_TOKEN", "x"))
        print(json.dumps(setup(r, sys.argv[2])[0], ensure_ascii=False, indent=1))
    else:
        print(__doc__)
