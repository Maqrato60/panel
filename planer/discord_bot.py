"""Bot Discord Planera (osobna usługa systemd: planer-discord).
Token wpisuje administrator w panelu (zakładka Łącznik). Bot:
  - zakłada kanały, emotki i stałe wiadomości (Components V2) na każdym serwerze, na którym jest (discord_layout),
  - otwiera prywatne zgłoszenia z menu (zakup, pytanie, pomoc, współpraca),
  - zamienia wiadomości w 💡・pomysły w karty z głosowaniem i wątkiem,
  - ogłasza nowe filmy administratora w kanale 🎬・nowe-filmy (z miniaturką z YouTube),
  - ma komendy /embed (szablony + podgląd), /panel, /zakup, /nastepny, /pomoc."""
import asyncio, hashlib, json, logging, random, re, secrets, time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from werkzeug.security import generate_password_hash

import db
import discord_layout as dl

log = logging.getLogger("planer-discord")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def admin_uid():
    us = [u for u in db.users() if u["is_admin"]]
    return us[0]["id"] if us else None


# ---------------------------------------------------------------- konta w panelu (komenda /dostep)
def set_plan(uid, days):
    """Pakiet: days=None -> na zawsze; inaczej przedłuża od dziś albo od końca obecnego okresu. Zwraca datę końca albo None."""
    if days is None:
        db.uset(uid, "access_until", "")
        return None
    now = datetime.now(timezone.utc)
    cur = db.uget(uid, "access_until")
    try:
        start = max(now, datetime.fromisoformat(cur)) if cur else now
    except ValueError:
        start = now
    until = start + timedelta(days=days)
    db.uset(uid, "access_until", until.isoformat())
    return until


def grant_account(discord_id, name, gmail=None, reset=False):
    """Zakłada albo odblokowuje konto w panelu dla osoby z Discorda.
    Zwraca (login, nowe hasło albo None, czy założone teraz). Błąd -> ValueError z opisem."""
    gmail = (gmail or "").strip().lower() or None
    if gmail and not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", gmail):
        raise ValueError("To nie wygląda na adres e-mail.")
    uid = db.uid_by_setting("discord_id", str(discord_id))
    u = db.user(uid)
    if gmail:
        other = db.user_by_email(gmail)
        if other and (not u or other["id"] != u["id"]):
            raise ValueError(f"Ten Gmail jest już przypisany do konta „{other['username']}”.")
    if u:
        pw = None
        if reset or db.uget(u["id"], "blocked") == "1" or not (u["password_hash"] or u["email"] or gmail):
            pw = secrets.token_urlsafe(9)
            db.run("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(pw), u["id"]))
        if gmail:
            db.run("UPDATE users SET email=? WHERE id=?", (gmail, u["id"]))
        db.uset(u["id"], "blocked", "0")
        return u["username"], pw, False
    base = re.sub(r"[^A-Za-z0-9._-]", "", name)[:24]
    base = base if len(base) >= 3 else "klient"
    login, n = base, 1
    while db.user_by_name(login):
        n += 1
        login = f"{base}{n}"
    pw = secrets.token_urlsafe(9)
    uid = db.run("INSERT INTO users(username,password_hash,email,is_admin,created_at) VALUES(?,?,?,0,?)",
                 (login, generate_password_hash(pw), gmail, datetime.now(timezone.utc).isoformat()))
    uid = uid or db.user_by_name(login)["id"]
    db.uset(uid, "discord_id", str(discord_id))
    return login, pw, True


def revoke_account(discord_id):
    """Blokuje logowanie (hasło, Google, klucz API, otwarte sesje). Dane i zaplanowane filmy zostają."""
    u = db.user(db.uid_by_setting("discord_id", str(discord_id)))
    if not u:
        return None
    if u["is_admin"]:
        raise ValueError("To konto administratora – zabierz uprawnienia w panelu, nie tutaj.")
    db.uset(u["id"], "blocked", "1")
    db.run("UPDATE users SET password_hash=NULL WHERE id=?", (u["id"],))
    return u["username"]


def status(text):
    db.set_setting("discord_status", json.dumps({"at": datetime.now(timezone.utc).isoformat(), "text": text}, ensure_ascii=False))


# ---------------------------------------------------------------- zgłoszenia
TICKET = {v: (l, e, d, pre) for v, l, e, d, pre in dl.TICKETS}
TICKET_TEXT = {
    "zakup": dl.quote("Napisz, **który pakiet** wybierasz i **jak chcesz zapłacić**:",
                      "📅 **30 dni** » `30 zł`  ·  ♾️ **Na zawsze** » `100 zł`",
                      "Po opłaceniu dostaniesz login i hasło do panelu w prywatnej wiadomości."),
    "pytanie": dl.quote("Zadaj pytanie – odpowiemy tutaj, zanim cokolwiek kupisz."),
    "pomoc": dl.quote("Opisz, **co nie działa**: która zakładka, co klikasz i jaki komunikat widzisz.",
                      "🖼️ Zrzut ekranu bardzo pomaga."),
    "wspolpraca": dl.quote("Opisz propozycję współpracy – odpiszemy tutaj."),
}


async def open_ticket(it: discord.Interaction, kind: str):
    label, emoji, _d, prefix = TICKET.get(kind, TICKET["zakup"])
    g, u = it.guild, it.user
    cat = discord.utils.get(g.categories, name=dl.TICKETS_CATEGORY)
    for ch in (cat.text_channels if cat else []):
        if ch.topic and str(u.id) in ch.topic and ch.topic.startswith(label):
            await it.response.send_message(f"Masz już otwarte zgłoszenie „{label}”: {ch.mention}", ephemeral=True)
            return
    await it.response.defer(ephemeral=True, thinking=True)
    ow = {g.default_role: discord.PermissionOverwrite(view_channel=False),
          u: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
          g.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)}
    mod = discord.utils.get(g.roles, name=dl.ROLE_NAME["mod"])
    if mod:   # moderatorzy też obsługują zgłoszenia
        ow[mod] = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True)
    name = prefix + "-" + "".join(c for c in u.name.lower() if c.isalnum() or c in "-_")[:20]
    ch = await g.create_text_channel(name, category=cat, overwrites=ow, topic=f"{label} – {u} ({u.id})")
    pay = discord.utils.get(g.text_channels, name="💸・metody-płatności")
    body = dl.ticket_message(label, emoji, u.id, g.owner_id, TICKET_TEXT.get(kind, ""),
                             pay.id if (pay and kind == "zakup") else None)
    bot = it.client
    await asyncio.to_thread(bot.rest.call, "POST", f"/channels/{ch.id}/messages",
                            json=dl.apply_emoji(body, bot.emo.get(g.id)))
    await it.followup.send(f"Otworzyłem prywatne zgłoszenie: {ch.mention}", ephemeral=True)


def status_view(text, color=dl.COBALT):
    v = discord.ui.LayoutView()
    v.add_item(discord.ui.Container(discord.ui.TextDisplay(text), accent_colour=discord.Colour(color)))
    return v


async def toggle_role(it: discord.Interaction, key: str):
    """Przycisk w 🎭・role: daje albo zdejmuje rolę powiadomień."""
    if key not in {k for k, *_ in dl.SELF_ROLES}:
        return
    role = discord.utils.get(it.guild.roles, name=dl.ROLE_NAME[key])
    if not role:
        await it.response.send_message("Tej roli jeszcze nie ma – administracja musi zrestartować bota.", ephemeral=True)
        return
    if role in it.user.roles:
        await it.user.remove_roles(role, reason="🎭・role")
        await it.response.send_message(view=status_view(f"➖ Zdjęto rolę **{role.name}**.", 0x5A5F6E), ephemeral=True)
    else:
        await it.user.add_roles(role, reason="🎭・role")
        await it.response.send_message(view=status_view(f"✅ Masz rolę **{role.name}**.", 0x1D7D47), ephemeral=True)


NO_RANK = ("Bot nie może nadać tej roli – jego rola **Planer** jest za nisko. "
           "Administracja: Ustawienia serwera → Role → przeciągnij **Planer** na samą górę.")

VERIFY_POOL = ["🍎", "🎬", "🚀", "🎧", "🌵", "⚽", "🍕", "🐱", "🎸", "🌙"]


def verify_view(role, wrong=False):
    """Prosty test na boty: kliknij wskazaną emotkę spośród czterech."""
    pick = random.sample(VERIFY_POOL, 4)
    target = random.choice(pick)
    v = discord.ui.LayoutView(timeout=300)
    row = discord.ui.ActionRow()
    for e in pick:
        b = discord.ui.Button(emoji=e, style=discord.ButtonStyle.secondary)

        async def cb(i: discord.Interaction, e=e):
            if e != target:
                await i.response.edit_message(view=verify_view(role, wrong=True))
                return
            try:
                await i.user.add_roles(role, reason="weryfikacja")
            except discord.Forbidden:
                await i.response.edit_message(view=status_view(NO_RANK, dl.RED))
                return
            await i.response.edit_message(view=status_view(
                "### 🔓 Gotowe!\nMasz rolę **Użytkownik** – kanały są już widoczne po lewej.\n"
                "-# Zacznij od 👋・witaj, a powiadomienia ustawisz w 🎭・role.", 0x1D7D47))
        b.callback = cb
        row.add_item(b)
    v.add_item(discord.ui.Container(
        discord.ui.TextDisplay(("-# ❌ To nie ta emotka – spróbuj jeszcze raz.\n" if wrong else "") +
                               f"### Kliknij {target}"),
        discord.ui.TextDisplay("-# Wybierz tę samą emotkę z przycisków poniżej."),
        row, accent_colour=discord.Colour(dl.RED if wrong else 0x1D7D47)))
    return v


async def verify(it: discord.Interaction):
    role = discord.utils.get(it.guild.roles, name=dl.ROLE_NAME["user"])
    if not role:
        await it.response.send_message("Weryfikacja jeszcze nie działa – administracja musi zrestartować bota.", ephemeral=True)
        return
    if role in it.user.roles:
        await it.response.send_message(view=status_view("✅ Już jesteś zweryfikowany – wszystkie kanały są widoczne.",
                                                         0x1D7D47), ephemeral=True)
        return
    await it.response.send_message(view=verify_view(role), ephemeral=True)


async def close_ticket(it: discord.Interaction):
    ch = it.channel
    mine = getattr(ch, "topic", None) and str(it.user.id) in ch.topic
    if not (mine or it.user.guild_permissions.manage_channels):
        await it.response.send_message("Zgłoszenie może zamknąć jego autor albo administracja.", ephemeral=True)
        return
    await it.response.send_message("🔒 Zamykam zgłoszenie za 5 sekund.")
    await asyncio.sleep(5)
    await ch.delete(reason=f"Zamknięte przez {it.user}")


# ---------------------------------------------------------------- bot
class Bot(discord.Client):
    def __init__(self, token, content=True):
        intents = discord.Intents.default()
        intents.message_content = content   # treść wiadomości: potrzebna do pomysłów (włącz w Developer Portal)
        super().__init__(intents=intents)
        self.content = content
        self.tree = app_commands.CommandTree(self)
        self.token = token
        self.rest = dl.Rest(token)
        self.news = {}   # guild_id -> id kanału nowe-filmy
        self.ping = {}   # guild_id -> id roli 🔔 Nowe filmy
        self.emo = {}    # guild_id -> {nazwa emotki: id}

    async def setup_hook(self):
        register(self.tree)
        self.loop.create_task(self.sync_commands())
        self.loop.create_task(self.announcer())
        self.loop.create_task(self.watch_token())
        self.loop.create_task(self.expiry_watch())

    async def on_interaction(self, it: discord.Interaction):
        """Menu i przyciski z wiadomości wysłanych przez REST (Components V2) – obsługa po custom_id."""
        if it.type != discord.InteractionType.component:
            return
        cid = (it.data or {}).get("custom_id")
        try:
            if cid == "planer_ticket_select":
                await open_ticket(it, (it.data.get("values") or ["zakup"])[0])
            elif cid == "planer_ticket_open":
                await open_ticket(it, "zakup")
            elif cid == "planer_ticket_close":
                await close_ticket(it)
            elif cid == "planer_verify":
                await verify(it)
            elif cid and cid.startswith("planer_role:"):
                await toggle_role(it, cid.split(":", 1)[1])
        except discord.Forbidden:
            if not it.response.is_done():
                await it.response.send_message(view=status_view(NO_RANK, dl.RED), ephemeral=True)
        except Exception as e:
            log.exception("interakcja %s: %s", cid, e)
            if not it.response.is_done():
                await it.response.send_message("Coś poszło nie tak – spróbuj jeszcze raz za chwilę.", ephemeral=True)

    async def sync_commands(self):
        """Wgrywa komendy w tle i tylko gdy się zmieniły - restart nie czeka na limit Discorda."""
        sig = hashlib.sha1(json.dumps([c.to_dict(self.tree) for c in self.tree.get_commands()],
                                      sort_keys=True, default=str).encode()).hexdigest()
        if db.get_setting("discord_cmds") == sig:
            return
        try:
            await self.tree.sync()
            db.set_setting("discord_cmds", sig)
            log.info("komendy wgrane")
        except Exception as e:
            log.warning("komendy: %s", e)

    async def watch_token(self):
        """Token zmieniony albo usunięty w panelu - zamknij, main() wystartuje z nowym."""
        while not self.is_closed():
            await asyncio.sleep(30)
            if db.get_setting("discord_token") != self.token:
                log.info("token zmieniony w panelu - restart bota")
                await self.close()

    async def prepare(self, guild):
        try:
            ids, emo = await asyncio.to_thread(dl.setup, self.rest, guild.id, lambda m: log.info("%s: %s", guild.name, m))
            self.news[guild.id] = ids.get("🎬・nowe-filmy")
            self.ping[guild.id] = ids.get("@filmy")
            self.emo[guild.id] = emo
        except Exception as e:
            log.exception("układ kanałów na %s: %s", guild.name, e)

    async def on_ready(self):
        log.info("zalogowany jako %s, serwery: %s", self.user, [g.name for g in self.guilds])
        for g in self.guilds:
            if g.id not in self.emo:   # on_ready wraca po każdym zerwaniu połączenia - układ robimy raz
                await self.prepare(g)
        status(f"działa jako {self.user} na: " + ", ".join(g.name for g in self.guilds) +
               ("" if self.content else " – pomysły nie działają: włącz Message Content Intent w Developer Portal"))

    async def on_message(self, msg: discord.Message):
        """💡・pomysły: każda wiadomość zamienia się w kartę z głosowaniem i wątkiem."""
        if msg.author.bot or not msg.guild or not getattr(msg.channel, "name", "").endswith("pomysły"):
            return
        text = (msg.content or "").strip()
        att = next((a for a in msg.attachments if (a.content_type or "").startswith("image/")), None)
        if not text and not att:
            return
        n = int(db.get_setting("discord_idea_n") or 0) + 1
        db.set_setting("discord_idea_n", str(n))
        cid = msg.channel.id
        try:
            if att:   # obrazek musi przeżyć skasowanie oryginału – wgrywamy go jeszcze raz
                data = await att.read()
                fn = re.sub(r"[^\w.-]", "_", att.filename) or "obraz.png"
                body = dl.idea_message(n, msg.author.display_name, msg.author.display_avatar.url, text,
                                       f"attachment://{fn}", msg.created_at.timestamp())
                out = await asyncio.to_thread(dl.post_with_file, self.rest, cid, body, fn, data)
            else:
                body = dl.idea_message(n, msg.author.display_name, msg.author.display_avatar.url, text,
                                       None, msg.created_at.timestamp())
                out = await asyncio.to_thread(self.rest.call, "POST", f"/channels/{cid}/messages", json=body)
            for r in ("👍", "👎"):
                await asyncio.to_thread(dl.react, self.rest, cid, out["id"], r)
            try:
                await asyncio.to_thread(dl.thread, self.rest, cid, out["id"], f"Pomysł #{n} – {msg.author.display_name}")
            except RuntimeError:
                pass
            await msg.delete()
        except Exception as e:
            log.exception("pomysł: %s", e)

    async def on_guild_join(self, guild):
        await self.prepare(guild)

    async def notify(self, discord_id, text, color):
        try:
            u = await self.fetch_user(int(discord_id))
            await u.send(view=status_view(text, color))
        except discord.HTTPException:
            pass

    async def expiry_watch(self):
        """Co 10 minut: przypomnienie 3 dni przed końcem pakietu, a po końcu zdjęcie roli Klient i wiadomość."""
        await self.wait_until_ready()
        while not self.is_closed():
            try:
                now = datetime.now(timezone.utc)
                for r in db.q("SELECT user_id, value FROM user_settings WHERE key='access_until' AND value<>''"):
                    uid, until = r["user_id"], datetime.fromisoformat(r["value"])
                    did = db.uget(uid, "discord_id")
                    if not did or db.uget(uid, "blocked") == "1":
                        continue
                    ts = int(until.timestamp())
                    if until <= now and db.uget(uid, "expired_note") != r["value"]:
                        db.uset(uid, "expired_note", r["value"])
                        for g in self.guilds:
                            role = discord.utils.get(g.roles, name=dl.CLIENT_ROLE)
                            try:
                                m = await g.fetch_member(int(did))
                                if role and role in m.roles:
                                    await m.remove_roles(role, reason="pakiet wygasł")
                            except discord.HTTPException:
                                pass
                        await self.notify(did, "### ⏰ Twój dostęp do Planera wygasł\n"
                                          "Zaplanowane filmy zostały na koncie. Przedłużysz go zgłoszeniem **Kup dostęp** "
                                          "na serwerze – 30 dni za `30 zł` albo na zawsze za `100 zł`.", dl.RED)
                        log.info("dostęp wygasł: konto %s", uid)
                    elif now < until <= now + timedelta(days=3) and db.uget(uid, "remind_note") != r["value"]:
                        db.uset(uid, "remind_note", r["value"])
                        await self.notify(did, f"### 🔔 Dostęp do Planera kończy się <t:{ts}:R>\n"
                                          f"Ważny do <t:{ts}:f>. Przedłużysz go zgłoszeniem **Kup dostęp** na serwerze – "
                                          "kolejne 30 dni doliczymy do końca obecnego okresu.", 0xE8A33D)
            except Exception as e:
                log.exception("wygasanie: %s", e)
            await asyncio.sleep(600)

    async def announcer(self):
        """Co minutę: filmy administratora, które już się opublikowały na YouTube, a nie były ogłoszone."""
        await self.wait_until_ready()
        first = db.get_setting("discord_announced") is None
        while not self.is_closed():
            try:
                done = set(json.loads(db.get_setting("discord_announced") or "[]"))
                uid = admin_uid()
                now = datetime.now(timezone.utc).isoformat()
                rows = db.q("""SELECT p.id, p.title, p.file_name, t.platform, t.url FROM posts p JOIN targets t ON t.post_id = p.id
                               WHERE p.user_id = ? AND t.status = 'done' AND t.url IS NOT NULL AND p.publish_at <= ?""", (uid, now))
                posts = {}
                for r in rows:
                    posts.setdefault(r["id"], {"title": r["title"] or r["file_name"], "urls": {}})["urls"][r["platform"]] = r["url"]
                new = [pid for pid in sorted(posts) if pid not in done]
                if first:   # pierwsze uruchomienie: nie zalewaj kanału starymi filmami
                    done |= set(new); new = []; first = False
                for pid in new:
                    if "youtube" not in posts[pid]["urls"]:
                        continue   # czekamy, aż YouTube też będzie gotowy
                    for gid, cid in self.news.items():
                        if cid:
                            await asyncio.to_thread(dl.announce, self.rest, cid, posts[pid]["title"], posts[pid]["urls"],
                                                    self.emo.get(gid), self.ping.get(gid))
                    done.add(pid)
                db.set_setting("discord_announced", json.dumps(sorted(done)))
            except Exception as e:
                log.exception("ogłoszenia: %s", e)
            await asyncio.sleep(60)


# ---------------------------------------------------------------- /embed: szablony, podgląd, Components V2
# szablon: (etykieta, ikona, kolor, baner, nagłówek, treść, przyciski)
TEMPLATES = {
    "ogloszenie": ("📣 Ogłoszenie", "pl_megafon", dl.COBALT, "ogloszenia", "📣 Ogłoszenie",
                   "> Napisz tu, co chcesz ogłosić.\n> Druga linia w cytacie.\n\n**Najważniejsza informacja pogrubiona.**", ""),
    "nowosc": ("✨ Nowość w Planerze", "pl_ok", 0x1D7D47, "oferta", "✨ Nowość w Planerze",
               "### Co nowego\n> 📅 × **Nazwa funkcji** » krótki opis\n> 🎞️ × **Druga zmiana** » krótki opis\n\n"
               "-# Działa już u wszystkich – odśwież panel.", f"Otwórz panel | {dl.PANEL_URL}"),
    "aktualizacja": ("🛠️ Aktualizacja", "pl_zasady", 0x5A5F6E, "ogloszenia", "🛠️ Aktualizacja",
                     "### Zmiany\n- poprawka pierwsza\n- poprawka druga\n- poprawka trzecia", ""),
    "promocja": ("💰 Promocja", "pl_cena", dl.RED, "prowizje", "💰 Promocja",
                 "### Tylko do niedzieli\n> 🎟️ Otwórz zgłoszenie i napisz hasło **PROMO**.\n> 💸 Rabat doliczamy w zgłoszeniu.",
                 ""),
    "przerwa": ("⚠️ Przerwa techniczna", "pl_megafon", 0xE8A33D, None, "⚠️ Przerwa techniczna",
                "> 🕐 **Kiedy:** dziś 22:00–23:00\n> 🔧 **Co:** aktualizacja serwera\n\n"
                "Zaplanowane filmy wyjdą normalnie – planer nadrobi po przerwie.", ""),
    "wlasny": ("📝 Własny", "pl_logo", dl.COBALT, None, "", "", ""),
}


def _hex(c, default=dl.COBALT):
    c = (c or "").strip().lstrip("#")
    return int(c, 16) if re.fullmatch(r"[0-9a-fA-F]{6}", c) else default


def _custom_emoji(text, emo):
    """:pl_ok: -> <:pl_ok:id> (emotki serwera)."""
    return re.sub(r"(?<![<\w]):(pl_[a-z_]+):",
                  lambda m: f"<:{m.group(1)}:{emo[m.group(1)]}>" if m.group(1) in emo else m.group(0), text)


def _buttons(spec):
    """'Etykieta | https://…' w osobnych liniach -> lista (etykieta, url), maks. 3."""
    out = []
    for line in (spec or "").splitlines():
        if "|" in line:
            label, url = [x.strip() for x in line.split("|", 1)]
            if label and url.startswith(("https://", "http://")):
                out.append((label[:80], url))
    return out[:3]


def build_layout(title, body, image=None, color=None, buttons="", emo=None, icon="pl_logo", author=None, role=None):
    """Kontener Components V2: nagłówek z ikonką, treść, obrazek, stopka i przyciski."""
    emo = emo or {}
    fix = lambda t: _custom_emoji(dl._swap(t, emo), emo)
    view = discord.ui.LayoutView(timeout=None)
    if role:
        view.add_item(discord.ui.TextDisplay(role.mention))
    head = discord.ui.Section(discord.ui.TextDisplay("# " + fix(title.strip())),
                              discord.ui.TextDisplay("-# " + dl.SUB),
                              accessory=discord.ui.Thumbnail(dl.ICON.format(icon, "embed")))
    items = [head, discord.ui.Separator(spacing=discord.SeparatorSpacing.large)]
    if body.strip():
        items.append(discord.ui.TextDisplay(fix(body.strip())))
    if image:
        items += [discord.ui.Separator(visible=False), discord.ui.MediaGallery(discord.MediaGalleryItem(image.strip()))]
    stamp = int(datetime.now(timezone.utc).timestamp())
    items += [discord.ui.Separator(), discord.ui.TextDisplay(f"-# {author + ' · ' if author else ''}<t:{stamp}:f>")]
    links = _buttons(buttons)
    if links:
        row = discord.ui.ActionRow()
        for label, url in links:
            row.add_item(discord.ui.Button(label=label, url=url))
        items.append(row)
    view.add_item(discord.ui.Container(*items, accent_colour=discord.Colour(_hex(color))))
    return view


class EmbedDraft:
    def __init__(self, channel, tpl, role=None):
        _l, self.icon, self.color, banner, self.title, self.body, self.buttons = TEMPLATES[tpl]
        self.channel, self.role = channel, role
        self.image = dl.BANNER.format(banner) if banner else ""
        self.color_hex = f"#{self.color:06X}"


class EmbedModal(discord.ui.Modal, title="Embed – Components V2"):
    def __init__(self, draft: EmbedDraft):
        super().__init__()
        self.draft = draft
        self.tytul = discord.ui.TextInput(label="Nagłówek", max_length=200, default=draft.title or None,
                                          placeholder="📣 Nowość w Planerze")
        self.tresc = discord.ui.TextInput(label="Treść (markdown, > cytat, :pl_ok:)",
                                          style=discord.TextStyle.paragraph, max_length=3500, required=False,
                                          default=draft.body or None, placeholder="> Linia w cytacie\n**pogrubienie**, - lista")
        self.obraz = discord.ui.TextInput(label="Obrazek / baner (link, opcjonalnie)", required=False, max_length=500,
                                          default=draft.image or None, placeholder="https://…/baner.png")
        self.przyciski = discord.ui.TextInput(label="Przyciski: Etykieta | link (do 3)",
                                              style=discord.TextStyle.paragraph, required=False, max_length=600,
                                              default=draft.buttons or None,
                                              placeholder="Otwórz panel | https://plannerxd.duckdns.org")
        self.kolor = discord.ui.TextInput(label="Kolor paska (hex)", required=False, max_length=7,
                                          default=draft.color_hex, placeholder="#2A43D4")
        for x in (self.tytul, self.tresc, self.obraz, self.przyciski, self.kolor):
            self.add_item(x)

    async def on_submit(self, it: discord.Interaction):
        d = self.draft
        d.title, d.body, d.image = self.tytul.value, self.tresc.value, self.obraz.value.strip()
        d.buttons, d.color_hex = self.przyciski.value, self.kolor.value
        if d.image and not d.image.startswith(("https://", "http://")):
            await it.response.send_message("Obrazek musi być linkiem zaczynającym się od https://", ephemeral=True)
            return
        await it.response.send_message(view=preview_view(it, d), ephemeral=True)


def preview_view(it: discord.Interaction, d: EmbedDraft):
    """Podgląd + przyciski Wyślij / Edytuj / Anuluj (widzi tylko autor)."""
    emo = getattr(it.client, "emo", {}).get(it.guild.id) or {}
    v = build_layout(d.title, d.body, d.image or None, d.color_hex, d.buttons, emo, d.icon,
                     it.user.display_name, d.role)
    v.timeout = 900
    send = discord.ui.Button(label=f"Wyślij na #{d.channel.name}", style=discord.ButtonStyle.success, emoji="✅")
    edit = discord.ui.Button(label="Edytuj", style=discord.ButtonStyle.secondary, emoji="✏️")
    cancel = discord.ui.Button(label="Anuluj", style=discord.ButtonStyle.danger, emoji="🗑️")

    async def on_send(i: discord.Interaction):
        final = build_layout(d.title, d.body, d.image or None, d.color_hex, d.buttons, emo, d.icon,
                             i.user.display_name, d.role)
        try:
            msg = await d.channel.send(view=final, allowed_mentions=discord.AllowedMentions(
                roles=[d.role] if d.role else False, everyone=bool(d.role and d.role.is_default()), users=False))
        except discord.HTTPException as e:
            await i.response.send_message(f"Discord odrzucił wiadomość: {e.text or e}", ephemeral=True)
            return
        done = discord.ui.LayoutView()
        done.add_item(discord.ui.Container(discord.ui.TextDisplay(f"✅ **Wysłane:** {msg.jump_url}"),
                                           accent_colour=discord.Colour(0x1D7D47)))
        await i.response.edit_message(view=done)

    async def on_edit(i: discord.Interaction):
        await i.response.send_modal(EmbedModal(d))

    async def on_cancel(i: discord.Interaction):
        gone = discord.ui.LayoutView()
        gone.add_item(discord.ui.TextDisplay("🗑️ Anulowano."))
        await i.response.edit_message(view=gone)

    send.callback, edit.callback, cancel.callback = on_send, on_edit, on_cancel
    v.add_item(discord.ui.TextDisplay("-# **Podgląd** – widzisz go tylko Ty."))
    v.add_item(discord.ui.ActionRow(send, edit, cancel))
    return v


def register(tree):
    @tree.command(name="embed", description="Utwórz wiadomość w nowym układzie (szablony, podgląd)")
    @app_commands.describe(szablon="Gotowy wzór", kanal="Gdzie wysłać (domyślnie: ten kanał)",
                           oznacz="Rola do oznaczenia (opcjonalnie)")
    @app_commands.choices(szablon=[app_commands.Choice(name=v[0], value=k) for k, v in TEMPLATES.items()])
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.guild_only()
    async def embed(it: discord.Interaction, szablon: app_commands.Choice[str] | None = None,
                    kanal: discord.TextChannel | None = None, oznacz: discord.Role | None = None):
        ch = kanal or it.channel
        if not ch.permissions_for(it.user).send_messages:
            await it.response.send_message("Nie możesz pisać na tym kanale.", ephemeral=True)
            return
        await it.response.send_modal(EmbedModal(EmbedDraft(ch, szablon.value if szablon else "ogloszenie", oznacz)))

    @tree.command(name="dostep", description="Daj dostęp: rola Klient + konto w panelu (login i hasło idą w prywatnej wiadomości)")
    @app_commands.describe(osoba="Komu", pakiet="30 dni (30 zł) albo na zawsze (100 zł); 30 dni dolicza się do obecnego okresu",
                           gmail="Gmail do logowania przez Google (opcjonalnie)",
                           nowe_haslo="Wygeneruj nowe hasło dla istniejącego konta",
                           zabierz="Zabierz dostęp: rola Klient i logowanie do panelu")
    @app_commands.choices(pakiet=[app_commands.Choice(name=f"{n} – {dl.zl(c)}", value=k) for k, n, _d, c in dl.PLANS])
    @app_commands.default_permissions(administrator=True)
    @app_commands.guild_only()
    async def dostep(it: discord.Interaction, osoba: discord.Member, pakiet: app_commands.Choice[str] | None = None,
                     gmail: str | None = None, nowe_haslo: bool = False, zabierz: bool = False):
        role = discord.utils.get(it.guild.roles, name=dl.CLIENT_ROLE)
        if osoba.bot:
            await it.response.send_message("Botom nie dajemy kont.", ephemeral=True)
            return
        try:
            if zabierz:
                login = await asyncio.to_thread(revoke_account, osoba.id)
                if role and role in osoba.roles:
                    await osoba.remove_roles(role, reason=f"/dostep zabierz – {it.user}")
                await it.response.send_message(view=status_view(
                    f"🔒 {osoba.mention} nie ma już dostępu." +
                    (f"\n-# Konto „{login}” zablokowane – dane i zaplanowane filmy zostają." if login else
                     "\n-# Nie miał konta w panelu – zdjęto tylko rolę."), 0x5A5F6E),
                    ephemeral=True)
                return
            login, pw, created = await asyncio.to_thread(grant_account, osoba.id, osoba.name, gmail, nowe_haslo)
            plan = next(p for p in dl.PLANS if p[0] == (pakiet.value if pakiet else "30"))
            uid = db.uid_by_setting("discord_id", str(osoba.id))
            until = await asyncio.to_thread(set_plan, uid, plan[2])
        except ValueError as e:
            await it.response.send_message(view=status_view(f"❌ {e}", dl.RED), ephemeral=True)
            return
        except discord.Forbidden:
            await it.response.send_message(view=status_view(NO_RANK, dl.RED), ephemeral=True)
            return
        role_ok = True
        if role and role not in osoba.roles:
            try:
                await osoba.add_roles(role, reason=f"/dostep – {it.user}")
            except discord.Forbidden:
                role_ok = False
        # dane logowania – tylko prywatnie
        valid = f"do <t:{int(until.timestamp())}:D>" if until else "na zawsze"
        lines = [f"### 🔑 Twój dostęp do Planera", f"**Pakiet:** {plan[1]} · ważny {valid}", f"**Login:** `{login}`"]
        if pw:
            lines.append(f"**Hasło:** ||`{pw}`||")
        if gmail:
            lines.append(f"**Google:** możesz też klikać „Zaloguj przez Google” kontem `{gmail}`")
        if not pw and not gmail:
            lines.append("Hasło się nie zmieniło – użyj dotychczasowego.")
        dm = discord.ui.LayoutView()
        dm.add_item(discord.ui.Container(
            discord.ui.TextDisplay("\n".join(lines)),
            discord.ui.Separator(),
            discord.ui.TextDisplay("-# Po zalogowaniu zmień hasło w zakładce Łącznik. Nikomu go nie podawaj."),
            discord.ui.ActionRow(discord.ui.Button(label="Zaloguj się", url=dl.PANEL_URL + "/login", emoji="🌐")),
            accent_colour=discord.Colour(0x1D7D47)))
        sent = True
        try:
            await osoba.send(view=dm)
        except discord.HTTPException:
            sent = False
        what = "Założono konto" if created else ("Wygenerowano nowe hasło do konta" if pw else "Odblokowano konto")
        info = f"✅ {what} **{login}** dla {osoba.mention} – pakiet **{plan[1]}**, ważny {valid}" + (" i nadano rolę **Klient**." if role_ok else
                                                                 ".\n⚠️ Roli Klient nie nadano – " + NO_RANK)
        if sent:
            info += "\n-# Login i hasło poszły w prywatnej wiadomości."
        elif pw:
            info += (f"\n⚠️ {osoba.mention} ma zamknięte wiadomości prywatne – przekaż mu dane sam:\n"
                     f"Login: `{login}` · Hasło: ||`{pw}`||")
        await it.response.send_message(view=status_view(info, 0x1D7D47), ephemeral=True)
        klienci = discord.utils.get(it.guild.text_channels, name="⭐・strefa-klienta")
        if created and klienci:
            try:
                await klienci.send(view=status_view(f"### ⭐ Witamy wśród klientów!\n{osoba.mention} ma teraz dostęp do Planera.",
                                                    0x1D7D47), allowed_mentions=discord.AllowedMentions(users=[osoba]))
            except discord.HTTPException:
                pass

    @tree.command(name="panel", description="Link do panelu Planera")
    async def panel(it: discord.Interaction):
        v = discord.ui.View()
        v.add_item(discord.ui.Button(label="Otwórz panel", url=dl.PANEL_URL, emoji="🌐"))
        await it.response.send_message("Panel Planera – zaplanuj filmy na YouTube i TikToka:", view=v, ephemeral=True)

    @tree.command(name="zakup", description="Otwórz zgłoszenie: zakup, pytanie, pomoc")
    async def zakup(it: discord.Interaction):
        v = discord.ui.View(timeout=300)
        sel = discord.ui.Select(placeholder="Kliknij, aby wybrać opcję", options=[
            discord.SelectOption(label=l, value=k, description=d, emoji=e) for k, l, e, d, _p in dl.TICKETS])

        async def pick(i: discord.Interaction):
            await open_ticket(i, sel.values[0])
        sel.callback = pick
        v.add_item(sel)
        await it.response.send_message("Czego dotyczy zgłoszenie?", view=v, ephemeral=True)

    @tree.command(name="nastepny", description="Kiedy wychodzi następny film na kanale")
    async def nastepny(it: discord.Interaction):
        uid = admin_uid()
        p = db.q("SELECT title, file_name, publish_at FROM posts WHERE user_id = ? AND publish_at > ? ORDER BY publish_at LIMIT 1",
                 (uid, datetime.now(timezone.utc).isoformat()), one=True)
        if not p:
            await it.response.send_message("Na razie nic nie jest zaplanowane.", ephemeral=True)
            return
        ts = int(datetime.fromisoformat(p["publish_at"]).timestamp())
        v = discord.ui.LayoutView()
        v.add_item(discord.ui.Container(
            discord.ui.TextDisplay("### 📅 Następny film"),
            discord.ui.TextDisplay(f"**{p['title'] or p['file_name']}**\n<t:{ts}:F> · <t:{ts}:R>"),
            accent_colour=discord.Colour(dl.RED)))
        await it.response.send_message(view=v)

    @tree.command(name="pomoc", description="Co umie bot Planera")
    async def pomoc(it: discord.Interaction):
        v = discord.ui.LayoutView()
        v.add_item(discord.ui.Container(
            discord.ui.TextDisplay("### 🤖 Bot Planera"),
            discord.ui.Separator(),
            discord.ui.TextDisplay("**/zakup** – zgłoszenie: zakup, pytanie, pomoc\n**/nastepny** – kiedy następny film\n"
                                   "**/panel** – link do panelu\n**/embed** – własna wiadomość (administracja)\n"
                                   "**/dostep** – rola Klient + konto w panelu (administracja)\n🎭 Powiadomienia wybierzesz w kanale role"),
            discord.ui.TextDisplay("-# Pytania zadawaj na kanale ❓・pomoc."),
            accent_colour=discord.Colour(dl.COBALT)))
        await it.response.send_message(view=v, ephemeral=True)


def main():
    db.init()
    content = True
    while True:
        token = db.get_setting("discord_token")
        if not token:
            status("czeka na token (zakładka Łącznik)")
            time.sleep(30)
            continue
        bot = Bot(token, content=content)
        try:
            bot.run(token, log_handler=None)
        except discord.PrivilegedIntentsRequired:
            log.warning("Message Content Intent wyłączony w Developer Portal - działam bez pomysłów")
            content = False
            continue
        except discord.LoginFailure:
            status("zły token – wpisz go jeszcze raz w zakładce Łącznik")
            log.error("zły token")
        except Exception as e:
            status(f"błąd: {e}")
            log.exception("bot padł: %s", e)
        # token zmieniony albo błąd – spróbuj ponownie za chwilę
        time.sleep(30)


if __name__ == "__main__":
    main()
