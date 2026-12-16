"""Bot Discord Planera (osobna usługa systemd: planer-discord).
Token wpisuje administrator w panelu (zakładka Łącznik). Bot:
  - zakłada kanały i stałe wiadomości na każdym serwerze, na którym jest (discord_layout),
  - otwiera prywatne zgłoszenia zakupu po kliknięciu „Kup dostęp”,
  - ogłasza nowe filmy administratora w kanale 🎬・nowe-filmy,
  - ma komendy /embed, /panel, /zakup, /nastepny, /pomoc."""
import asyncio, json, logging, os, time
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

import discord
from discord import app_commands

import db
import discord_layout as dl

log = logging.getLogger("planer-discord")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")


def admin_uid():
    us = [u for u in db.users() if u["is_admin"]]
    return us[0]["id"] if us else None


def status(text):
    db.set_setting("discord_status", json.dumps({"at": datetime.now(timezone.utc).isoformat(), "text": text}, ensure_ascii=False))


# ---------------------------------------------------------------- zgłoszenia (trwałe – działają też po restarcie bota)
TICKET = {v: (l, e, d, pre) for v, l, e, d, pre in dl.TICKETS}


async def open_ticket(it: discord.Interaction, kind: str):
    label, emoji, _d, prefix = TICKET.get(kind, TICKET["zakup"])
    g, u = it.guild, it.user
    cat = discord.utils.get(g.categories, name=dl.TICKETS_CATEGORY)
    for ch in (cat.text_channels if cat else []):
        if ch.topic and str(u.id) in ch.topic and ch.topic.startswith(label):
            await it.response.send_message(f"Masz już otwarte zgłoszenie „{label}”: {ch.mention}", ephemeral=True)
            return
    ow = {g.default_role: discord.PermissionOverwrite(view_channel=False),
          u: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
          g.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True)}
    name = prefix + "-" + "".join(c for c in u.name.lower() if c.isalnum() or c in "-_")[:20]
    ch = await g.create_text_channel(name, category=cat, overwrites=ow, topic=f"{label} – {u} ({u.id})")
    pay = discord.utils.get(g.text_channels, name="💸・metody-płatności")
    extra = {
        "zakup": dl.quote("Napisz, **ile kanałów** chcesz podłączyć (YouTube, TikTok) i **jak chcesz zapłacić**.",
                          "💸 Metody płatności » " + (pay.mention if pay else "#metody-płatności")),
        "pytanie": dl.quote("Zadaj pytanie – odpowiemy tutaj, zanim cokolwiek kupisz."),
        "pomoc": dl.quote("Opisz, **co nie działa**: która zakładka, co klikasz i jaki komunikat widzisz.",
                          "Zrzut ekranu bardzo pomaga."),
        "wspolpraca": dl.quote("Opisz propozycję współpracy – odpiszemy tutaj."),
    }.get(kind, "")
    body = (dl.quote(f"Cześć {u.mention}! Temat: {emoji} **{label}**") + "\n\n" + extra + "\n\n" +
            "**Nie wysyłaj tu haseł ani kluczy – konto w panelu założy administrator.**")
    body = dl._swap(body, getattr(it.client, "emo", {}).get(g.id) or {})
    e = discord.Embed(description=dl.header(f"🎟️ PLANER × {label.upper()}") + "\n" + body, color=dl.COBALT)
    owner = f"<@{g.owner_id}>" if g.owner_id else ""
    await ch.send(content=f"{u.mention} {owner}", embed=e, view=TicketClose(),
                  allowed_mentions=discord.AllowedMentions(users=True))
    await it.response.send_message(f"Otworzyłem prywatne zgłoszenie: {ch.mention}", ephemeral=True)


class TicketMenu(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.select(custom_id="planer_ticket_select", placeholder="🎟️ Kliknij, aby wybrać opcję", min_values=1, max_values=1,
                       options=[discord.SelectOption(label=l, value=v, description=d, emoji=e) for v, l, e, d, _p in dl.TICKETS])
    async def pick(self, it: discord.Interaction, sel: discord.ui.Select):
        await open_ticket(it, sel.values[0])


class TicketOpen(discord.ui.View):
    """Stary przycisk „Kup dostęp” (wiadomości sprzed menu) i komenda /zakup."""
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Kup dostęp", style=discord.ButtonStyle.primary, emoji="🛒", custom_id="planer_ticket_open")
    async def open(self, it: discord.Interaction, _b: discord.ui.Button):
        await open_ticket(it, "zakup")


class TicketClose(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Zamknij zgłoszenie", style=discord.ButtonStyle.secondary, emoji="🔒", custom_id="planer_ticket_close")
    async def close(self, it: discord.Interaction, _b: discord.ui.Button):
        ch = it.channel
        mine = ch.topic and str(it.user.id) in ch.topic
        if not (mine or it.user.guild_permissions.manage_channels):
            await it.response.send_message("Zgłoszenie może zamknąć jego autor albo administracja.", ephemeral=True)
            return
        await it.response.send_message("Zamykam zgłoszenie za 5 sekund.")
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
        self.emo = {}    # guild_id -> {nazwa emotki: id}

    async def setup_hook(self):
        self.add_view(TicketOpen())
        self.add_view(TicketMenu())
        self.add_view(TicketClose())
        register(self.tree)
        self.loop.create_task(self.sync_commands())
        self.loop.create_task(self.announcer())
        self.loop.create_task(self.watch_token())

    async def sync_commands(self):
        """Wgrywa komendy w tle i tylko gdy się zmieniły - restart nie czeka na limit Discorda."""
        import hashlib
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
        """💡・pomysły: każda wiadomość zamienia się w embed z głosowaniem i wątkiem."""
        if msg.author.bot or not msg.guild or not msg.channel.name.endswith("pomysły"):
            return
        text = (msg.content or "").strip()
        img = next((a.url for a in msg.attachments if (a.content_type or "").startswith("image/")), None)
        if not text and not img:
            return
        n = int(db.get_setting("discord_idea_n") or 0) + 1
        db.set_setting("discord_idea_n", str(n))
        body = dl.quote(*(text[:3000].splitlines() or [" "])) if text else ""
        e = discord.Embed(description=dl.header(f"💡 PLANER × POMYSŁ #{n}") + "\n" + body + "\n\n" +
                          "👍 tak  ·  👎 nie  ·  💬 dyskusja w wątku",
                          color=0xE8A33D, timestamp=msg.created_at)
        e.set_author(name=msg.author.display_name, icon_url=msg.author.display_avatar.url)
        if img:
            e.set_image(url=img)
        files = []
        if img:   # obrazek musi przeżyć skasowanie oryginału
            try:
                a = next(a for a in msg.attachments if a.url == img)
                files = [await a.to_file()]
                e.set_image(url=f"attachment://{files[0].filename}")
            except Exception:
                files = []
        out = await msg.channel.send(embed=e, files=files)
        for r in ("👍", "👎"):
            await out.add_reaction(r)
        try:
            await out.create_thread(name=f"Pomysł #{n} – {msg.author.display_name}"[:90], auto_archive_duration=10080)
        except discord.HTTPException:
            pass
        try:
            await msg.delete()
        except discord.HTTPException:
            pass

    async def on_guild_join(self, guild):
        await self.prepare(guild)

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
                                                    self.emo.get(gid))
                    done.add(pid)
                db.set_setting("discord_announced", json.dumps(sorted(done)))
            except Exception as e:
                log.exception("ogłoszenia: %s", e)
            await asyncio.sleep(60)


# ---------------------------------------------------------------- /embed: własne wiadomości w Components V2
import re as _re


def _hex(c, default=dl.COBALT):
    c = (c or "").strip().lstrip("#")
    try:
        return int(c, 16) if _re.fullmatch(r"[0-9a-fA-F]{6}", c) else default
    except ValueError:
        return default


def _custom_emoji(text, emo):
    """:pl_ok: -> <:pl_ok:id> (emotki serwera)."""
    return _re.sub(r"(?<![<\w]):(pl_[a-z_]+):", lambda m: f"<:{m.group(1)}:{emo[m.group(1)]}>" if m.group(1) in emo else m.group(0), text)


def build_layout(title, body, image=None, color=None, button=None, emo=None):
    """Kontener Components V2: nagłówek, separator, treść, obrazek, przycisk."""
    emo = emo or {}
    view = discord.ui.LayoutView(timeout=None)
    items = [discord.ui.TextDisplay("## " + _custom_emoji(title.strip(), emo))]
    items.append(discord.ui.Separator(spacing=discord.SeparatorSpacing.small))
    items.append(discord.ui.TextDisplay(_custom_emoji(dl._swap(body.strip(), emo), emo)))
    if image:
        items.append(discord.ui.MediaGallery(discord.MediaGalleryItem(image.strip())))
    if button and "|" in button:
        label, url = [x.strip() for x in button.split("|", 1)]
        if label and url.startswith(("https://", "http://")):
            items.append(discord.ui.Separator(spacing=discord.SeparatorSpacing.small))
            row = discord.ui.ActionRow()
            row.add_item(discord.ui.Button(label=label[:80], url=url))
            items.append(row)
    view.add_item(discord.ui.Container(*items, accent_colour=discord.Colour(_hex(color))))
    return view


class EmbedModal(discord.ui.Modal, title="Nowy embed (Components V2)"):
    tytul = discord.ui.TextInput(label="Nagłówek", max_length=200, placeholder="📣 Nowość w Planerze")
    tresc = discord.ui.TextInput(label="Treść (markdown, emotki :pl_ok:)", style=discord.TextStyle.paragraph,
                                 max_length=3500, placeholder="> Linia w cytacie\n**pogrubienie**, - lista, [link](https://…)")
    obraz = discord.ui.TextInput(label="Obrazek (link, opcjonalnie)", required=False, max_length=500,
                                 placeholder="https://…/baner.png")
    kolor = discord.ui.TextInput(label="Kolor paska (hex, opcjonalnie)", required=False, max_length=7,
                                 placeholder="#2A43D4")
    przycisk = discord.ui.TextInput(label="Przycisk z linkiem (opcjonalnie)", required=False, max_length=300,
                                    placeholder="Otwórz panel | https://plannerxd.duckdns.org")

    def __init__(self, channel):
        super().__init__()
        self.channel = channel

    async def on_submit(self, it: discord.Interaction):
        emo = getattr(it.client, "emo", {}).get(it.guild.id) or {}
        img = self.obraz.value.strip() or None
        if img and not img.startswith(("https://", "http://")):
            await it.response.send_message("Obrazek musi być linkiem zaczynającym się od https://", ephemeral=True)
            return
        try:
            view = build_layout(self.tytul.value, self.tresc.value, img, self.kolor.value, self.przycisk.value, emo)
            msg = await self.channel.send(view=view, allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException as e:
            await it.response.send_message(f"Discord odrzucił wiadomość: {e.text or e}", ephemeral=True)
            return
        await it.response.send_message(f"Wysłane: {msg.jump_url}", ephemeral=True)


def register(tree):
    @tree.command(name="panel", description="Link do panelu Planera")
    async def panel(it: discord.Interaction):
        v = discord.ui.View()
        v.add_item(discord.ui.Button(label="Otwórz panel", url=dl.PANEL_URL))
        await it.response.send_message("Panel Planera – zaplanuj filmy na YouTube i TikToka:", view=v, ephemeral=True)

    @tree.command(name="zakup", description="Jak kupić dostęp do Planera")
    async def zakup(it: discord.Interaction):
        await it.response.send_message("Wybierz, czego dotyczy zgłoszenie:", view=TicketMenu(), ephemeral=True)

    @tree.command(name="nastepny", description="Kiedy wychodzi następny film na kanale")
    async def nastepny(it: discord.Interaction):
        uid = admin_uid()
        p = db.q("SELECT title, file_name, publish_at FROM posts WHERE user_id = ? AND publish_at > ? ORDER BY publish_at LIMIT 1",
                 (uid, datetime.now(timezone.utc).isoformat()), one=True)
        if not p:
            await it.response.send_message("Na razie nic nie jest zaplanowane.", ephemeral=True)
            return
        tz = ZoneInfo(db.uget(uid, "timezone") or "Europe/Warsaw")
        when = datetime.fromisoformat(p["publish_at"]).astimezone(tz)
        ts = int(when.timestamp())
        await it.response.send_message(f"Następny film: **{p['title'] or p['file_name']}**, <t:{ts}:F> (<t:{ts}:R>).")

    @tree.command(name="embed", description="Utwórz wiadomość w nowym układzie (Components V2)")
    @app_commands.describe(kanal="Gdzie wysłać (domyślnie: ten kanał)")
    @app_commands.default_permissions(manage_messages=True)
    @app_commands.guild_only()
    async def embed(it: discord.Interaction, kanal: discord.TextChannel | None = None):
        ch = kanal or it.channel
        if not ch.permissions_for(it.user).send_messages:
            await it.response.send_message("Nie możesz pisać na tym kanale.", ephemeral=True)
            return
        await it.response.send_modal(EmbedModal(ch))

    @tree.command(name="pomoc", description="Co umie bot Planera")
    async def pomoc(it: discord.Interaction):
        await it.response.send_message(
            "**/embed** – własna wiadomość w nowym układzie (administracja)\n**/panel** – link do panelu\n**/zakup** – otwórz zgłoszenie (zakup, pytanie, pomoc)\n**/nastepny** – kiedy następny film\n"
            "Pytania zadawaj na kanale ❓・pomoc.", ephemeral=True)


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
