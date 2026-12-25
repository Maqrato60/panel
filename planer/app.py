"""Planer - prywatny planer publikacji filmów na YouTube i TikToka.

Uruchom:  python app.py   i otwórz  http://localhost:5000
"""
import hmac
import logging
import os
import sys
import secrets
import threading
import time
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, parse_qs

from flask import (Flask, abort, flash, g, has_request_context, jsonify, redirect, render_template,
                   request, send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import requests

import db
import ai_planer
import boty
import strony
import demo
import lacznik
import envfile
import live
from platforms import PLATFORMS

DRYRUN = os.environ.get("PLANER_DRYRUN") == "1"   # tryb testowy: nic nie wysyła naprawdę
HOST = os.environ.get("PLANER_HOST", "127.0.0.1")  # domyślnie tylko z tego komputera
PORT = int(os.environ.get("PLANER_PORT", "5000"))
# Tryb serwera: publiczny adres https, pod którym planer stoi za serwerem proxy (np. Caddy).
PUBLIC_URL = os.environ.get("PLANER_PUBLIC_URL", "").rstrip("/")
ALLOWED_EXT = {".mp4", ".mov", ".webm", ".m4v"}
MAX_ATTEMPTS = 3
EARLY_UPLOAD = timedelta(hours=int(os.environ.get("PLANER_EARLY_HOURS", "24")))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("planer")

db.init()
envfile.ensure()
app = Flask(__name__)
_key_file = os.path.join(db.DATA_DIR, "secret.key")
if not os.path.exists(_key_file):
    with open(_key_file, "w") as f:
        f.write(secrets.token_hex(32))
with open(_key_file) as f:
    app.secret_key = f.read().strip()
app.config.update(
    MAX_CONTENT_LENGTH=4 * 1024 ** 3,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    PERMANENT_SESSION_LIFETIME=timedelta(days=30),
)
if PUBLIC_URL:
    from werkzeug.middleware.proxy_fix import ProxyFix
    app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.config["SESSION_COOKIE_SECURE"] = PUBLIC_URL.startswith("https://")


# ---------- czas ----------
def cur_uid():
    return g.get("uid") if has_request_context() else None


def tzname(uid=None):
    return db.uget(uid or cur_uid() or 1, "timezone") or "Europe/Warsaw"


def tz(uid=None):
    try:
        return ZoneInfo(tzname(uid))
    except Exception:
        return ZoneInfo("UTC")


def utcnow():
    return datetime.now(timezone.utc)


def iso(dt):
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+00:00")


def parse(s):
    return datetime.fromisoformat(s)


@app.template_filter("local")
def local_filter(s, fmt="%d.%m.%Y %H:%M"):
    return parse(s).astimezone(tz()).strftime(fmt) if s else ""


DAYS = ["poniedziałek", "wtorek", "środa", "czwartek", "piątek", "sobota", "niedziela"]


@app.template_filter("day")
def day_filter(s):
    d = parse(s).astimezone(tz()).date()
    today = utcnow().astimezone(tz()).date()
    if d == today:
        return "Dziś"
    if d == today + timedelta(days=1):
        return "Jutro"
    return f"{DAYS[d.weekday()].capitalize()}, {d.strftime('%d.%m')}"


# ---------- logowanie i ochrona ----------
OPEN_ENDPOINTS = {"login", "setup", "static", "login_google", "login_google_callback", "demo_start"}
GOOGLE_AUTH = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN = "https://oauth2.googleapis.com/token"
GOOGLE_USERINFO = "https://openidconnect.googleapis.com/v1/userinfo"


def api_uid():
    sent = request.headers.get("Authorization", "")
    if not sent.startswith("Bearer ") or len(sent) < 20:
        return None
    uid = db.uid_by_setting("api_token", sent[7:].strip())
    if uid and hmac.compare_digest((db.uget(uid, "api_token") or "").encode(), sent[7:].strip().encode()):
        return uid
    return None


@app.before_request
def guard():
    if request.path.startswith("/api/"):
        uid = api_uid()
        if not uid or not db.user(uid) or db.access_problem(uid):
            return jsonify(error="Zły albo brak klucza API (zakładka Łącznik)."), 401
        g.uid, g.user = uid, db.user(uid)
        return None
    u = db.user(session.get("uid"))
    if u and db.access_problem(u["id"]):   # dostęp zabrany albo wygasł (np. pakiet 30 dni)
        flash(db.access_problem(u["id"]), "error")
        session.pop("uid", None)
        return redirect(url_for("login"))
    if u and demo.is_demo(u["id"]):
        left = demo.expires(u["id"])
        if not left or left <= utcnow():   # demo wygasło
            demo.delete(u["id"])
            session.pop("uid", None)
            flash("Demo wygasło. Podoba się? Kup dostęp na naszym Discordzie.", "ok")
            return redirect(url_for("login"))
        g.demo_left = left
        if request.method == "POST" and request.endpoint not in ("logout",):
            flash("To wersja demo – tu nic się nie zapisuje ani nie wysyła. Pełny dostęp kupisz na Discordzie.", "error")
            return redirect(request.referrer or url_for("index"))
    if u:
        g.uid, g.user = u["id"], u
    if request.endpoint in OPEN_ENDPOINTS:
        if request.method == "POST":
            check_csrf()
        return None
    if not db.users():
        return redirect(url_for("setup"))
    if not u:
        session.pop("uid", None)
        if request.endpoint == "index" and request.method == "GET":
            return render_template("start.html")
        return redirect(url_for("login"))
    if request.method == "POST":
        check_csrf()
    return None


def admin_only(fn):
    @wraps(fn)
    def wrapper(*a, **kw):
        if not (g.get("user") and g.user["is_admin"]):
            abort(403)
        return fn(*a, **kw)
    return wrapper


def check_csrf():
    sent = request.form.get("csrf") or request.headers.get("X-CSRF")
    if not sent or sent != session.get("csrf"):
        abort(400, "Zły token formularza - odśwież stronę.")


@app.context_processor
def inject():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    me = g.get("user")
    left = g.get("demo_left")
    return {"csrf": session["csrf"], "platforms": PLATFORMS, "dryrun": DRYRUN, "me": me,
            "is_admin": bool(me and me["is_admin"]),
            "demo_hours": max(1, round((left - utcnow()).total_seconds() / 3600)) if left else None}


def sign_in(u, remember):
    csrf = session.get("csrf")
    session.clear()
    session.permanent = bool(remember)     # „Zapamiętaj mnie” = 30 dni, inaczej do zamknięcia przeglądarki
    session["uid"] = u["id"]
    session["csrf"] = csrf or secrets.token_hex(16)


def google_ready():
    a = db.get_account("youtube")
    return bool(a and a["client_id"] and a["client_secret"])


def google_redirect():
    return (PUBLIC_URL or request.host_url.rstrip("/")) + url_for("login_google_callback")


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if db.users():
        return redirect(url_for("login"))
    if request.method == "POST":
        name = request.form.get("username", "").strip()
        p1, p2 = request.form.get("password", ""), request.form.get("password2", "")
        if not valid_username(name):
            flash("Login: 3-30 znaków, litery, cyfry, kropka, myślnik albo podkreślnik.", "error")
        elif len(p1) < 8:
            flash("Hasło musi mieć co najmniej 8 znaków.", "error")
        elif p1 != p2:
            flash("Hasła się różnią.", "error")
        else:
            uid = db.run("INSERT INTO users(username,password_hash,is_admin,created_at) VALUES(?,?,1,?)",
                         (name, generate_password_hash(p1), iso(utcnow())))
            sign_in(db.user(uid), True)
            flash("Konto administratora gotowe. Teraz podłącz swoje kanały.", "ok")
            return redirect(url_for("connections"))
    return render_template("login.html", setup=True)


def valid_username(name):
    import re
    return bool(re.fullmatch(r"[A-Za-z0-9._-]{3,30}", name or ""))


_fails = {}


@app.route("/login", methods=["GET", "POST"])
def login():
    if not db.users():
        return redirect(url_for("setup"))
    if g.get("user"):
        return redirect(url_for("index"))
    if request.method == "POST":
        name = request.form.get("username", "").strip()
        u = db.user_by_name(name)
        if u and u["password_hash"] and check_password_hash(u["password_hash"], request.form.get("password", "")):
            _fails.pop(name.lower(), None)
            if db.access_problem(u["id"]):
                flash(db.access_problem(u["id"]), "error")
                return render_template("login.html", setup=False, google=google_ready())
            sign_in(u, request.form.get("remember"))
            return redirect(url_for("index"))
        n = _fails[name.lower()] = _fails.get(name.lower(), 0) + 1
        time.sleep(min(10, n))   # spowalnia zgadywanie hasła
        flash("Zły login albo hasło.", "error")
    return render_template("login.html", setup=False, google=google_ready())


@app.route("/login/google")
def login_google():
    if not google_ready():
        flash("Logowanie przez Google nie jest skonfigurowane.", "error")
        return redirect(url_for("login"))
    a = db.get_account("youtube")
    state = secrets.token_urlsafe(16)
    session["g_state"] = state
    session["g_remember"] = bool(request.args.get("remember"))
    from urllib.parse import urlencode
    return redirect(GOOGLE_AUTH + "?" + urlencode({
        "client_id": a["client_id"], "redirect_uri": google_redirect(), "response_type": "code",
        "scope": "openid email", "state": state, "prompt": "select_account"}))


@app.route("/login/google/callback")
def login_google_callback():
    if not request.args.get("state") or request.args.get("state") != session.pop("g_state", None):
        flash("Logowanie wygasło - spróbuj jeszcze raz.", "error")
        return redirect(url_for("login"))
    if request.args.get("error"):
        flash("Anulowano logowanie przez Google.", "error")
        return redirect(url_for("login"))
    a = db.get_account("youtube")
    try:
        r = requests.post(GOOGLE_TOKEN, data={
            "code": request.args.get("code", ""), "client_id": a["client_id"], "client_secret": a["client_secret"],
            "redirect_uri": google_redirect(), "grant_type": "authorization_code"}, timeout=30)
        tok = r.json()
        if "access_token" not in tok:
            raise RuntimeError(tok.get("error_description") or tok.get("error") or r.status_code)
        info = requests.get(GOOGLE_USERINFO, headers={"Authorization": f"Bearer {tok['access_token']}"},
                            timeout=30).json()
    except Exception as e:  # noqa: BLE001
        flash(f"Google: {e}", "error")
        return redirect(url_for("login"))
    email = (info.get("email") or "").lower()
    u = db.user_by_email(email) if info.get("email_verified") else None
    if u and db.access_problem(u["id"]):
        flash(db.access_problem(u["id"]), "error")
        return redirect(url_for("login"))
    if not u:
        flash(f"Konto Google {email or ''} nie ma dostępu do planera. Poproś administratora, "
              "żeby dopisał ten adres do Twojego konta.", "error")
        return redirect(url_for("login"))
    sign_in(u, session.get("g_remember"))
    return redirect(url_for("index"))


@app.route("/demo")
def demo_start():
    """Wypróbuj demo: osobne konto z przykładowymi filmami, ważne DEMO_HOURS godzin."""
    if g.get("user"):
        return redirect(url_for("index"))
    err = demo.too_many(request.remote_addr)
    if err:
        flash(err, "error")
        return redirect(url_for("login"))
    uid = demo.create(tz())
    sign_in(db.user(uid), False)
    flash(f"Witaj w demo! Rozejrzyj się – konto zniknie samo za {demo.DEMO_HOURS} godziny.", "ok")
    return redirect(url_for("index"))


@app.route("/logout", methods=["POST"])
def logout():
    if g.get("uid") and demo.is_demo(g.uid):
        demo.delete(g.uid)
    session.clear()
    return redirect(url_for("login"))


# ---------- AI (scenariusze, tytuły, ocena tytułów) ----------
@app.route("/ai")
def ai_page():
    return render_template("ai.html", st=ai_planer.status())


def _ai_call(fn):
    st = ai_planer.status()
    try:
        return jsonify(ok=True, **fn(st))
    except RuntimeError as e:
        return jsonify(ok=False, error=str(e)), 400
    except Exception as e:  # noqa: BLE001
        log.error("AI: %s\n%s", e, traceback.format_exc())
        return jsonify(ok=False, error=f"Błąd AI: {e}"), 500


def _need(st, llm=False, pred=False):
    if llm and not (st["llm"] and st["has_llama"]):
        raise RuntimeError("Model językowy nie jest jeszcze wgrany na serwer (admin: zakładka AI → Model).")
    if pred and not (st["pred"] and st["has_onnx"]):
        raise RuntimeError("Predyktor wyświetleń nie jest jeszcze wgrany na serwer (admin: zakładka AI → Model).")


@app.route("/ai/scenariusz", methods=["POST"])
def ai_scenariusz():
    marka = request.form.get("marka", "").strip()[:60]
    if not marka:
        return jsonify(ok=False, error="Wpisz nazwę marki."), 400
    return _ai_call(lambda st: (_need(st, llm=True), {"wynik": ai_planer.scenariusz(marka)})[1])


@app.route("/ai/tytuly", methods=["POST"])
def ai_tytuly():
    tresc = request.form.get("tresc", "").strip()[:2000]
    if len(tresc) < 10:
        return jsonify(ok=False, error="Opisz film albo wklej tekst lektora (min. 10 znaków)."), 400
    return _ai_call(lambda st: (_need(st, llm=True), {"wynik": ai_planer.tytuly(tresc)})[1])


@app.route("/ai/ocena", methods=["POST"])
def ai_ocena():
    titles = [t.strip() for t in request.form.get("tytuly", "").splitlines() if t.strip()][:20]
    if not titles:
        return jsonify(ok=False, error="Wpisz co najmniej jeden tytuł."), 400
    return _ai_call(lambda st: (_need(st, pred=True),
                                {"wynik": sorted(ai_planer.score([t[:150] for t in titles]), key=lambda x: -x["score"])})[1])


@app.route("/ai/model", methods=["POST"])
@admin_only
def ai_model():
    try:
        g_ = request.files.get("gguf")
        p_ = request.files.get("pred")
        if g_ and g_.filename:
            ai_planer.save_gguf(g_)
            flash("Model językowy wgrany.", "ok")
        if p_ and p_.filename:
            ai_planer.save_pred(p_)
            flash("Predyktor wyświetleń wgrany.", "ok")
        if not ((g_ and g_.filename) or (p_ and p_.filename)):
            flash("Wybierz plik planer-ai.gguf albo predyktor.zip.", "error")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("ai_page"))


# ---------- hosting stron (admin) ----------
def _own_domain():
    return urlparse(PUBLIC_URL).hostname if PUBLIC_URL else None


@app.route("/strony")
@admin_only
def strony_page():
    own = _own_domain()
    sites = strony.all_sites()
    for s_ in sites:
        s_["dns_ok"], s_["dns_msg"] = strony.dns_check(s_["domain"], own)
    return render_template("strony.html", sites=sites, own=own, ip=strony.server_ip(own), available=strony.available(),
                           bots=boty.all_bots())


@app.route("/strony/nowa", methods=["POST"])
@admin_only
def strony_nowa():
    sid = uuid.uuid4().hex[:12]
    try:
        domain = strony.clean_domain(request.form.get("domain"), _own_domain())
        kind = "proxy" if request.form.get("type") == "proxy" else "static"
        port = strony.clean_port(request.form.get("port")) if kind == "proxy" else None
        f = request.files.get("plik")
        strony.save(sid, domain=domain, type=kind, port=port, spa=bool(request.form.get("spa")))
        if kind == "static" and f and f.filename:
            strony.save_files(sid, f, f.filename)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("strony_page"))
    flash(f"Strona {domain} dodana. Za chwilę serwer ją włączy i pobierze certyfikat HTTPS.", "ok")
    return redirect(url_for("strony_page") + f"#s-{sid}")


@app.route("/strony/<sid>/zapisz", methods=["POST"])
@admin_only
def strony_zapisz(sid):
    try:
        cur = strony.info(sid) or abort(404)
        kind = "proxy" if request.form.get("type") == "proxy" else "static"
        port = strony.clean_port(request.form.get("port")) if kind == "proxy" else None
        domain = strony.clean_domain(request.form.get("domain") or cur["domain"], _own_domain(), sid)
        f = request.files.get("plik")
        if kind == "static" and f and f.filename:
            strony.save_files(sid, f, f.filename)
        strony.save(sid, domain=domain, type=kind, port=port, spa=bool(request.form.get("spa")))
        flash("Zapisano." + (" Nowe pliki są już na stronie." if f and f.filename else ""), "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("strony_page") + f"#s-{sid}")


@app.route("/strony/<sid>/usun", methods=["POST"])
@admin_only
def strony_usun(sid):
    try:
        cur = strony.info(sid) or abort(404)
        strony.delete(sid)
        flash(f"Strona {cur['domain']} usunięta.", "ok")
    except ValueError:
        abort(404)
    return redirect(url_for("strony_page"))


# ---------- hosting botów (admin) ----------
def _bot_or_404(bid):
    try:
        b = boty.info(bid)
    except ValueError:
        b = None
    return b or abort(404)


def _parse_env(text):
    env = {}
    for n, line in enumerate((text or "").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        k, sep, v = line.partition("=")
        k = k.strip()
        if not sep or not k.replace("_", "").isalnum() or k[0].isdigit():
            raise ValueError(f"Linia {n}: wpisz jako NAZWA=wartość (litery, cyfry, _).")
        env[k] = v.strip()
    return env


@app.route("/boty")
@admin_only
def boty_page():
    alive, hb = boty.supervisor_alive()
    return render_template("boty.html", bots=boty.all_bots(), alive=alive, has_node=hb.get("node"))


@app.route("/boty/nowy", methods=["POST"])
@admin_only
def boty_nowy():
    f = request.files.get("plik")
    name = request.form.get("name", "").strip()[:60]
    if not f or not f.filename:
        flash("Wybierz plik z kodem bota (.zip, .py albo .js).", "error")
        return redirect(url_for("boty_page"))
    bid = uuid.uuid4().hex[:12]
    try:
        boty.save_upload(bid, f, f.filename, request.form.get("cmd", ""))
        env = _parse_env(request.form.get("env"))
        cfg = boty.update(bid, name=name or os.path.splitext(f.filename)[0], env=env, enabled=True)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("boty_page"))
    flash(f"Bot „{cfg['name']}” dodany. Polecenie startowe: {cfg['cmd'] or '(brak - ustaw je)'}", "ok")
    return redirect(url_for("boty_bot", bid=bid))


@app.route("/boty/<bid>")
@admin_only
def boty_bot(bid):
    return render_template("bot.html", b=_bot_or_404(bid), log=boty.log_tail(bid),
                           alive=boty.supervisor_alive()[0])


@app.route("/boty/<bid>/logi.json")
@admin_only
def boty_logi(bid):
    b = _bot_or_404(bid)
    return jsonify(log=boty.log_tail(bid), status=b["status"], enabled=b["enabled"])


@app.route("/boty/<bid>/akcja", methods=["POST"])
@admin_only
def boty_akcja(bid):
    b = _bot_or_404(bid)
    a = request.form.get("a")
    if a == "start":
        boty.update(bid, enabled=True)
        flash("Uruchamiam bota.", "ok")
    elif a == "stop":
        boty.update(bid, enabled=False)
        flash("Zatrzymuję bota.", "ok")
    elif a == "restart":
        cfg = boty.update(bid, enabled=True)
        boty.update(bid, kick=cfg.get("kick", 0) + 1)
        flash("Restartuję bota.", "ok")
    elif a == "usun":
        boty.update(bid, deleted=True, enabled=False, env={})
        flash(f"Bot „{b['name']}” usunięty.", "ok")
        return redirect(url_for("boty_page"))
    return redirect(url_for("boty_bot", bid=bid))


@app.route("/boty/<bid>/zapisz", methods=["POST"])
@admin_only
def boty_zapisz(bid):
    b = _bot_or_404(bid)
    try:
        cfg = boty.update(bid)   # świeży odczyt (z wartościami zmiennych)
        env = {k: v for k, v in cfg.get("env", {}).items() if k not in request.form.getlist("del_env")}
        env.update(_parse_env(request.form.get("env")))
        changes = {"name": request.form.get("name", "").strip()[:60] or b["name"], "env": env,
                   "cmd": request.form.get("cmd", "").strip() or b["cmd"]}
        f = request.files.get("plik")
        if f and f.filename:
            boty.save_upload(bid, f, f.filename)
            flash("Nowy kod wgrany - bot zainstaluje go i uruchomi się ponownie.", "ok")
        cfg = boty.update(bid, **changes)
        if not (f and f.filename):
            boty.update(bid, kick=cfg.get("kick", 0) + 1)   # nowe zmienne/polecenie działają po restarcie
        flash("Zapisano.", "ok")
    except ValueError as e:
        flash(str(e), "error")
    return redirect(url_for("boty_bot", bid=bid))


# ---------- konta użytkowników (admin) ----------
@app.route("/uzytkownicy")
@admin_only
def uzytkownicy():
    rows = []
    for u in db.users():
        if demo.is_demo(u["id"]):
            continue
        until = db.uget(u["id"], "access_until")
        access = ("zablokowany" if db.uget(u["id"], "blocked") == "1" else
                  (("wygasł " if datetime.fromisoformat(until) <= utcnow() else "do ") +
                   datetime.fromisoformat(until).astimezone(tz()).strftime("%d.%m.%Y")) if until else
                  "na zawsze")
        rows.append({"access": access, "u": u, "posts": db.q("SELECT COUNT(*) n FROM posts WHERE user_id=?", (u["id"],), one=True)["n"],
                     "channels": [PLATFORMS[r["platform"]].NAME for r in
                                  db.q("SELECT platform FROM user_accounts WHERE user_id=? AND access_token IS NOT NULL",
                                       (u["id"],)) if r["platform"] in PLATFORMS]})
    return render_template("uzytkownicy.html", rows=rows, google=google_ready(),
                           google_cb=google_redirect())


@app.route("/uzytkownicy/dodaj", methods=["POST"])
@admin_only
def uzytkownicy_dodaj():
    name = request.form.get("username", "").strip()
    pw = request.form.get("password", "")
    email = request.form.get("email", "").strip().lower()
    if not valid_username(name):
        flash("Login: 3-30 znaków, litery, cyfry, kropka, myślnik albo podkreślnik.", "error")
    elif db.user_by_name(name):
        flash("Taki login już istnieje.", "error")
    elif pw and len(pw) < 8:
        flash("Hasło musi mieć co najmniej 8 znaków.", "error")
    elif not pw and not email:
        flash("Podaj hasło albo Gmail (do logowania przez Google).", "error")
    elif email and db.user_by_email(email):
        flash("Ten Gmail jest już przypisany do innego konta.", "error")
    else:
        db.run("INSERT INTO users(username,password_hash,email,is_admin,created_at) VALUES(?,?,?,?,?)",
               (name, generate_password_hash(pw) if pw else None, email or None,
                1 if request.form.get("is_admin") else 0, iso(utcnow())))
        flash(f"Dodano konto „{name}”.", "ok")
    return redirect(url_for("uzytkownicy"))


@app.route("/uzytkownicy/<int:uid>/zmien", methods=["POST"])
@admin_only
def uzytkownicy_zmien(uid):
    u = db.user(uid) or abort(404)
    email = request.form.get("email", "").strip().lower()
    other = db.user_by_email(email) if email else None
    if other and other["id"] != uid:
        flash("Ten Gmail jest już przypisany do innego konta.", "error")
        return redirect(url_for("uzytkownicy"))
    db.run("UPDATE users SET email=? WHERE id=?", (email or None, uid))
    pw = request.form.get("password", "")
    if pw:
        if len(pw) < 8:
            flash("Hasło musi mieć co najmniej 8 znaków.", "error")
            return redirect(url_for("uzytkownicy"))
        db.run("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(pw), uid))
    if uid != g.uid:
        db.run("UPDATE users SET is_admin=? WHERE id=?", (1 if request.form.get("is_admin") else 0, uid))
    flash(f"Zapisano „{u['username']}”.", "ok")
    return redirect(url_for("uzytkownicy"))


@app.route("/uzytkownicy/<int:uid>/usun", methods=["POST"])
@admin_only
def uzytkownicy_usun(uid):
    u = db.user(uid) or abort(404)
    if uid == g.uid:
        flash("Nie możesz usunąć własnego konta.", "error")
        return redirect(url_for("uzytkownicy"))
    live.turn(uid, False)
    for p in db.q("SELECT * FROM posts WHERE user_id=?", (uid,)):
        db.run("DELETE FROM targets WHERE post_id=?", (p["id"],))
        try:
            os.remove(video_path(p))
        except OSError:
            pass
    for r in db.q("SELECT * FROM library WHERE user_id=?", (uid,)):
        try:
            os.remove(r["file_path"])
        except OSError:
            pass
    for t in ("posts", "library", "user_settings", "user_accounts"):
        db.run(f"DELETE FROM {t} WHERE user_id=?", (uid,))
    db.run("DELETE FROM users WHERE id=?", (uid,))
    flash(f"Usunięto konto „{u['username']}” razem z jego filmami.", "ok")
    return redirect(url_for("uzytkownicy"))


# ---------- strona główna ----------
def load_posts():
    posts = [dict(p) for p in db.q("SELECT * FROM posts WHERE user_id=? ORDER BY publish_at", (g.uid,))]
    targets = db.q("SELECT t.* FROM targets t JOIN posts p ON p.id=t.post_id WHERE p.user_id=? ORDER BY t.id",
                   (g.uid,))
    by_post = {}
    for t in targets:
        by_post.setdefault(t["post_id"], []).append(dict(t))
    upcoming, history = [], []
    for p in posts:
        p["targets"] = by_post.get(p["id"], [])
        if any(t["status"] in ("waiting", "running") for t in p["targets"]):
            upcoming.append(p)
        else:
            history.append(p)
    history.sort(key=lambda p: p["publish_at"], reverse=True)
    return upcoming, history[:30]


@app.route("/")
def index():
    upcoming, history = load_posts()
    accounts = {k: db.account_for(g.uid, k) for k in PLATFORMS}
    connected = {k: bool(a and a["access_token"]) for k, a in accounts.items()}
    now_local = utcnow().astimezone(tz())
    default_dt = (now_local + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    return render_template("index.html", upcoming=upcoming, history=history, accounts=accounts,
                           connected=connected, default_dt=default_dt.strftime("%Y-%m-%dT%H:%M"),
                           tzname=tzname())


def back():
    """Po wysłaniu formularza przez XHR (pasek postępu) nie przekierowuj - komunikat zostaje na następną stronę."""
    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return "", 204
    return redirect(url_for("index"))


@app.route("/posts", methods=["POST"])
def create_post():
    f = request.files.get("video")
    chosen = [p for p in PLATFORMS if request.form.get(f"pf_{p}")]
    if not f or not f.filename:
        flash("Wybierz plik z filmem.", "error")
        return back()
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        flash("Obsługiwane pliki: mp4, mov, webm, m4v.", "error")
        return back()
    if not chosen:
        flash("Zaznacz przynajmniej jedną platformę.", "error")
        return back()
    if not DRYRUN:
        missing = [PLATFORMS[p].NAME for p in chosen
                   if p not in connected_platforms()]
        if missing:
            flash("Najpierw podłącz: " + ", ".join(missing) + " (zakładka Połączenia).", "error")
            return back()

    when = request.form.get("when", "").strip()
    now = utcnow()
    if request.form.get("mode") == "now" or not when:
        publish_at = now
    else:
        try:
            publish_at = datetime.strptime(when, "%Y-%m-%dT%H:%M").replace(tzinfo=tz()).astimezone(timezone.utc)
        except ValueError:
            flash("Zła data.", "error")
            return back()
        if publish_at < now - timedelta(minutes=1):
            flash("Ta godzina już minęła - wybierz przyszłą albo „Opublikuj teraz”.", "error")
            return back()

    stored = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    f.save(stored)
    schedule(stored, secure_filename(f.filename) or "film" + ext, request.form.get("title", "").strip(),
             request.form.get("description", "").strip(), publish_at, chosen)
    when_txt = "teraz" if publish_at <= now + timedelta(minutes=1) else \
        publish_at.astimezone(tz()).strftime("%d.%m o %H:%M")
    flash(f"Zaplanowano: {when_txt} → " + ", ".join(PLATFORMS[p].NAME for p in chosen), "ok")
    return back()


@app.route("/seria")
def seria():
    accounts = {k: db.account_for(g.uid, k) for k in PLATFORMS}
    connected = {k: bool(a and a["access_token"]) for k, a in accounts.items()}
    start = (utcnow().astimezone(tz()) + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    return render_template("seria.html", accounts=accounts, connected=connected,
                           default_dt=start.strftime("%Y-%m-%dT%H:%M"),
                           tzname=tzname())


@app.route("/seria/plik", methods=["POST"])
def seria_plik():
    """Jeden film z serii (strona wysyła je po kolei). Odpowiada JSON-em, bez komunikatów flash."""
    f = request.files.get("video")
    chosen = [p for p in PLATFORMS if request.form.get(f"pf_{p}")]
    if not f or not f.filename:
        return jsonify(error="Brak pliku."), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify(error="Obsługiwane pliki: mp4, mov, webm, m4v."), 400
    if not chosen:
        return jsonify(error="Zaznacz przynajmniej jedną platformę."), 400
    if not DRYRUN:
        missing = [PLATFORMS[p].NAME for p in chosen
                   if p not in connected_platforms()]
        if missing:
            return jsonify(error="Najpierw podłącz: " + ", ".join(missing)), 400
    try:
        publish_at = datetime.strptime(request.form.get("when", "").strip(), "%Y-%m-%dT%H:%M") \
            .replace(tzinfo=tz()).astimezone(timezone.utc)
    except ValueError:
        return jsonify(error="Zła data."), 400
    if publish_at < utcnow() - timedelta(minutes=1):
        return jsonify(error="Ta godzina już minęła."), 400
    stored = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    f.save(stored)
    pid = schedule(stored, secure_filename(f.filename) or "film" + ext, request.form.get("title", "").strip()[:100],
                   request.form.get("description", "").strip(), publish_at, chosen)
    return jsonify(id=pid, publish_at=iso(publish_at))


def schedule(file_path, file_name, title, description, publish_at, platforms, uid=None):
    """Dodaje film do planera (używane przez formularz, API i łącznik z GitHubem)."""
    uid = uid or g.uid
    now = utcnow()
    publish_at = max(publish_at, now)
    pid = db.run("INSERT INTO posts(title,description,file_path,file_name,publish_at,created_at,user_id) "
                 "VALUES(?,?,?,?,?,?,?)", (title, description, file_path, file_name, iso(publish_at), iso(now), uid))
    for p in platforms:
        db.run("INSERT INTO targets(post_id,platform,status,run_at,updated_at) VALUES(?,?,?,?,?)",
               (pid, p, "waiting", iso(target_run_at(p, publish_at)), iso(now)))
    WAKE.set()
    return pid


def connected_platforms(uid=None):
    if DRYRUN:
        return list(PLATFORMS)
    uid = uid or g.uid
    return [p for p in PLATFORMS if (db.get_uacc(uid, p) and db.get_uacc(uid, p)["access_token"])]


def admin_uid():
    r = db.q("SELECT id FROM users WHERE is_admin=1 ORDER BY id LIMIT 1", one=True)
    return r["id"] if r else 1


def run_sync():
    """Kolejka z GitHuba trafia do kalendarza administratora."""
    uid = admin_uid()
    return lacznik.sync(lambda *a: schedule(*a, uid=uid), lambda: connected_platforms(uid), tz(uid), utcnow)


def target_run_at(platform, publish_at):
    """YouTube wysyłamy ~doba przed publikacją (sam upubliczni o czasie), resztę dokładnie o godzinie.
    Nie wcześniej, bo limit API YouTube to ok. 6 wysyłek dziennie - przy długiej kolejce
    wysłanie wszystkiego naraz skończyłoby się błędem „quotaExceeded”."""
    if PLATFORMS[platform].UPLOADS_EARLY and publish_at > utcnow() + timedelta(minutes=15):
        return max(utcnow(), publish_at - EARLY_UPLOAD)
    return publish_at


def video_path(post):
    """Plik filmu; po przeniesieniu folderu data na inny komputer szuka go w data/uploads."""
    p = post["file_path"]
    if p and os.path.exists(p):
        return p
    return os.path.join(db.UPLOAD_DIR, os.path.basename((p or "").replace("\\", "/")))


def get_post_or_404(pid):
    p = db.q("SELECT * FROM posts WHERE id=? AND user_id=?", (pid, g.uid), one=True)
    if not p:
        abort(404)
    return p


@app.route("/posts/<int:pid>/now", methods=["POST"])
def post_now(pid):
    get_post_or_404(pid)
    now = iso(utcnow())
    db.run("UPDATE posts SET publish_at=? WHERE id=?", (now, pid))
    db.run("UPDATE targets SET run_at=? WHERE post_id=? AND status='waiting'", (now, pid))
    flash("Wysyłam teraz.", "ok")
    WAKE.set()
    return redirect(url_for("index"))


def remove_post(p):
    """Usuwa post; plik filmu kasuje tylko, gdy nie używa go żaden inny post (duplikaty dzielą plik)."""
    db.run("DELETE FROM targets WHERE post_id=?", (p["id"],))
    db.run("DELETE FROM posts WHERE id=?", (p["id"],))
    path = video_path(p)
    if not any(video_path(o) == path for o in db.q("SELECT * FROM posts")):
        try:
            os.remove(path)
        except OSError:
            pass


@app.route("/posts/<int:pid>/delete", methods=["POST"])
def post_delete(pid):
    p = get_post_or_404(pid)
    if db.q("SELECT 1 FROM targets WHERE post_id=? AND status='running'", (pid,)):
        flash("Ten film właśnie się wysyła - poczekaj chwilę.", "error")
        return redirect(url_for("index"))
    remove_post(p)
    flash("Usunięto z planera.", "ok")
    return redirect(url_for("index"))


@app.route("/targets/<int:tid>/retry", methods=["POST"])
def target_retry(tid):
    t = db.q("SELECT * FROM targets WHERE id=?", (tid,), one=True)
    if not t:
        abort(404)
    p = get_post_or_404(t["post_id"])
    run_at = max(parse(p["publish_at"]), utcnow()) if not PLATFORMS[t["platform"]].UPLOADS_EARLY else utcnow()
    db.run("UPDATE targets SET status='waiting', attempts=0, result=NULL, run_at=? WHERE id=?", (iso(run_at), tid))
    flash("Spróbuję jeszcze raz.", "ok")
    WAKE.set()
    return redirect(url_for("index"))


@app.route("/media/<int:pid>")
def media(pid):
    p = get_post_or_404(pid)
    if not os.path.exists(video_path(p)):
        abort(404)
    return send_file(video_path(p), conditional=True)


# ---------- Filmiki: biblioteka filmów na serwerze, wrzucane jednym kliknięciem ----------
def library_add(f, title, description, published=False):
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        raise ValueError("Obsługiwane pliki: mp4, mov, webm, m4v.")
    stored = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    f.save(stored)
    name = secure_filename(f.filename) or "film" + ext
    if not title:
        title = os.path.splitext(f.filename)[0].replace("-", " ").replace("_", " ").strip()
    return db.run("INSERT INTO library(title,description,file_path,file_name,size,created_at,published,user_id) "
                  "VALUES(?,?,?,?,?,?,?,?)",
                  (title[:100], description[:5000], stored, name, os.path.getsize(stored), iso(utcnow()),
                   1 if published else 0, g.uid))


def library_item_or_404(lid):
    it = db.q("SELECT * FROM library WHERE id=? AND user_id=?", (lid, g.uid), one=True)
    if not it:
        abort(404)
    return it


def library_publish(it, chosen, publish_at):
    """Przenosi film z biblioteki do kalendarza (plik zostaje ten sam)."""
    pid = schedule(it["file_path"], it["file_name"], it["title"] or "", it["description"] or "", publish_at, chosen)
    db.run("DELETE FROM library WHERE id=?", (it["id"],))
    return pid


def chosen_platforms(form):
    chosen = [p for p in PLATFORMS if form.get(f"pf_{p}")]
    if not chosen:
        raise ValueError("Zaznacz przynajmniej jedną platformę.")
    if not DRYRUN:
        missing = [PLATFORMS[p].NAME for p in chosen if p not in connected_platforms()]
        if missing:
            raise ValueError("Najpierw podłącz: " + ", ".join(missing) + " (zakładka Połączenia).")
    return chosen


@app.route("/filmiki")
def filmiki():
    accounts = {k: db.account_for(g.uid, k) for k in PLATFORMS}
    connected = {k: bool(a and a["access_token"]) for k, a in accounts.items()}
    items = db.q("SELECT * FROM library WHERE user_id=? ORDER BY id", (g.uid,))
    default = (utcnow().astimezone(tz()) + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    return render_template("filmiki.html", items=items, accounts=accounts, connected=connected,
                           default_dt=default.strftime("%Y-%m-%dT%H:%M"),
                           tzname=tzname())


@app.route("/filmiki/plik", methods=["POST"])
def filmiki_plik():
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Brak pliku."), 400
    try:
        lid = library_add(f, request.form.get("title", "").strip(), request.form.get("description", "").strip())
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(id=lid)


@app.route("/filmiki/<int:lid>/zapisz", methods=["POST"])
def filmiki_zapisz(lid):
    library_item_or_404(lid)
    db.run("UPDATE library SET title=?, description=?, published=? WHERE id=?",
           (request.form.get("title", "").strip()[:100], request.form.get("description", "").strip()[:5000],
            1 if request.form.get("published") else 0, lid))
    flash("Zapisano.", "ok")
    return redirect(url_for("filmiki") + f"#f{lid}")


@app.route("/filmiki/<int:lid>/wrzuc", methods=["POST"])
def filmiki_wrzuc(lid):
    it = dict(library_item_or_404(lid))
    if "title" in request.form:
        it["title"] = request.form.get("title", "").strip()[:100]
        it["description"] = request.form.get("description", "").strip()[:5000]
    try:
        chosen = chosen_platforms(request.form)
    except ValueError as e:
        flash(str(e), "error")
        return redirect(url_for("filmiki") + f"#f{lid}")
    now = utcnow()
    when = request.form.get("when", "").strip()
    if request.form.get("mode") == "plan" and when:
        try:
            publish_at = datetime.strptime(when, "%Y-%m-%dT%H:%M").replace(tzinfo=tz()).astimezone(timezone.utc)
        except ValueError:
            flash("Zła data.", "error")
            return redirect(url_for("filmiki") + f"#f{lid}")
        if publish_at < now - timedelta(minutes=1):
            flash("Ta godzina już minęła.", "error")
            return redirect(url_for("filmiki") + f"#f{lid}")
    else:
        publish_at = now
    library_publish(it, chosen, publish_at)
    names = ", ".join(PLATFORMS[p].NAME for p in chosen)
    if publish_at <= now + timedelta(minutes=1):
        flash(f"„{it['title']}” – wrzucam teraz na: {names}. Postęp widać w Kalendarzu.", "ok")
    else:
        flash(f"„{it['title']}” zaplanowany na {publish_at.astimezone(tz()).strftime('%d.%m o %H:%M')} → {names}.", "ok")
    return redirect(url_for("filmiki"))


@app.route("/filmiki/<int:lid>/usun", methods=["POST"])
def filmiki_usun(lid):
    it = library_item_or_404(lid)
    db.run("DELETE FROM library WHERE id=?", (lid,))
    try:
        os.remove(it["file_path"])
    except OSError:
        pass
    flash("Usunięto film z serwera.", "ok")
    return redirect(url_for("filmiki"))


@app.route("/filmiki/<int:lid>/podglad")
def filmiki_podglad(lid):
    it = library_item_or_404(lid)
    if not os.path.exists(it["file_path"]):
        abort(404)
    return send_file(it["file_path"], conditional=True)


@app.route("/api/library", methods=["GET"])
def api_library():
    return jsonify(items=[{"id": r["id"], "title": r["title"], "file_name": r["file_name"], "size": r["size"]}
                          for r in db.q("SELECT * FROM library WHERE user_id=? ORDER BY id", (g.uid,))])


@app.route("/api/library", methods=["POST"])
def api_library_add():
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Brak pliku (pole „video”)."), 400
    try:
        lid = library_add(f, request.form.get("title", "").strip(), request.form.get("description", "").strip(),
                          request.form.get("published") in ("1", "on", "true"))
    except ValueError as e:
        return jsonify(error=str(e)), 400
    return jsonify(ok=True, id=lid), 201


@app.route("/api/youtube/uploads")
def api_youtube_uploads():
    if DRYRUN:
        return jsonify(items=[])
    try:
        return jsonify(items=PLATFORMS["youtube"].channel_uploads(ensure_token("youtube", g.uid)))
    except Exception as e:  # noqa: BLE001
        return jsonify(error=str(e)), 502


# ---------- Live: wszystkie filmy w kółko na transmisji ----------
def live_posts(uid):
    """Tylko filmy, które już wyszły: termin minął i przynajmniej jedna platforma ma status „done”."""
    now = iso(utcnow())
    return db.q("SELECT p.* FROM posts p WHERE p.user_id=? AND p.publish_at<=? AND EXISTS "
                "(SELECT 1 FROM targets t WHERE t.post_id=p.id AND t.status='done') ORDER BY p.publish_at",
                (uid, now))


def live_items(uid):
    """(ścieżka, tytuł): najpierw filmy oznaczone w Filmikach jako „już wyszedł”, potem opublikowane z kalendarza."""
    out, seen = [], set()
    rows = [(r["file_path"], r["title"] or r["file_name"])
            for r in db.q("SELECT * FROM library WHERE user_id=? AND published=1 ORDER BY id", (uid,))]
    rows += [(video_path(p), p["title"] or p["file_name"]) for p in live_posts(uid)]
    for path, title in rows:
        if path and path not in seen and os.path.exists(path):
            seen.add(path)
            out.append((path, title))
    return out


def live_files(uid):
    return [p for p, _ in live_items(uid)]


def live_titles(uid):
    return [t for _, t in live_items(uid)]


@app.route("/live")
def live_page():
    st = live.status(g.uid)
    up = ""
    if st["started"]:
        m = int((time.time() - st["started"]) // 60)
        up = f"{m // 60} h {m % 60} min" if m >= 60 else f"{m} min"
    return render_template("live.html", s=live.settings(g.uid), st=st, uptime=up, titles=live_titles(g.uid))


@app.route("/live/zapisz", methods=["POST"])
def live_zapisz():
    live.save(g.uid, request.form.get("url", ""), request.form.get("key", ""))
    flash("Zapisano ustawienia transmisji.", "ok")
    return redirect(url_for("live_page"))


@app.route("/live/<akcja>", methods=["POST"])
def live_akcja(akcja):
    if akcja == "start":
        live.turn(g.uid, True)
        flash("Startuję transmisję - za ok. pół minuty pojawi się w YouTube Studio.", "ok")
    elif akcja == "stop":
        live.turn(g.uid, False)
        flash("Transmisja zatrzymana.", "ok")
    elif akcja == "restart":
        live.restart(g.uid)
        flash("Wznawiam transmisję od początku listy.", "ok")
    else:
        abort(404)
    return redirect(url_for("live_page"))


# ---------- połączenia ----------
def base_url():
    return PUBLIC_URL or request.host_url.rstrip("/")


def default_redirect(platform):
    if platform == "youtube":
        return base_url() + url_for("oauth_callback", platform="youtube")
    return ""


@app.route("/connections")
def connections():
    envfile.apply(default_redirect)
    accounts = {k: db.account_for(g.uid, k) for k in PLATFORMS}
    defaults = {k: default_redirect(k) for k in PLATFORMS}
    return render_template("connections.html", accounts=accounts, defaults=defaults,
                           tzname=tzname(), db_path=db.DB_PATH, env_path=envfile.PATH)


@app.route("/connections/<platform>/save", methods=["POST"])
@admin_only
def connection_save(platform):
    if platform not in PLATFORMS:
        abort(404)
    fields = {"client_id": request.form.get("client_id", "").strip(),
              "redirect_uri": request.form.get("redirect_uri", "").strip() or default_redirect(platform)}
    secret = request.form.get("client_secret", "").strip()
    if secret:
        fields["client_secret"] = secret
    db.save_account(platform, **fields)
    flash(f"{PLATFORMS[platform].NAME}: zapisano klucze. Kliknij „Połącz konto”.", "ok")
    return redirect(url_for("connections") + f"#{platform}")


@app.route("/connections/<platform>/connect", methods=["POST"])
def connection_connect(platform):
    envfile.apply(default_redirect)
    if platform not in PLATFORMS:
        abort(404)
    acc = db.account_for(g.uid, platform)
    if not acc["client_id"] or not acc["client_secret"]:
        flash("Administrator musi najpierw wpisać klucze aplikacji.", "error")
        return redirect(url_for("connections"))
    state = secrets.token_urlsafe(16)
    session["oauth_state"] = {"platform": platform, "state": state}
    return redirect(PLATFORMS[platform].auth_url(acc, state))


def finish_oauth(platform, code, state):
    expected = session.pop("oauth_state", None) or {}
    if expected.get("platform") != platform or expected.get("state") != state:
        flash("Logowanie wygasło albo pochodzi z innej karty - kliknij „Połącz konto” jeszcze raz.", "error")
        return redirect(url_for("connections"))
    try:
        tok = PLATFORMS[platform].exchange(db.account_for(g.uid, platform), code)
    except Exception as e:  # noqa: BLE001
        flash(f"Nie udało się połączyć: {e}", "error")
        return redirect(url_for("connections"))
    db.save_uacc(g.uid, platform, **tok)
    flash(f"Połączono {PLATFORMS[platform].NAME}: {tok.get('account_name', '')}", "ok")
    return redirect(url_for("connections"))


@app.route("/oauth/<platform>/callback")
def oauth_callback(platform):
    if platform not in PLATFORMS:
        abort(404)
    if request.args.get("error"):
        flash(f"Odmówiono dostępu: {request.args.get('error_description') or request.args['error']}", "error")
        return redirect(url_for("connections"))
    return finish_oauth(platform, request.args.get("code", ""), request.args.get("state", ""))


@app.route("/connections/<platform>/paste", methods=["POST"])
def connection_paste(platform):
    """Dla TikToka: wklejasz adres, na który TikTok przekierował po zalogowaniu."""
    if platform not in PLATFORMS:
        abort(404)
    qs = parse_qs(urlparse(request.form.get("url", "").strip()).query)
    if not qs.get("code"):
        flash("W tym adresie nie ma „code=”. Skopiuj cały adres z paska przeglądarki.", "error")
        return redirect(url_for("connections") + f"#{platform}")
    return finish_oauth(platform, qs["code"][0], (qs.get("state") or [""])[0])


@app.route("/connections/<platform>/disconnect", methods=["POST"])
def connection_disconnect(platform):
    if platform not in PLATFORMS:
        abort(404)
    db.save_uacc(g.uid, platform, access_token=None, refresh_token=None, expires_at=None, account_name=None)
    flash(f"Odłączono {PLATFORMS[platform].NAME}.", "ok")
    return redirect(url_for("connections"))


@app.route("/settings", methods=["POST"])
def settings():
    tzname = request.form.get("timezone", "").strip()
    if tzname:
        try:
            ZoneInfo(tzname)
            db.uset(g.uid, "timezone", tzname)
        except Exception:
            flash("Nieznana strefa czasowa (np. Europe/Warsaw).", "error")
            return redirect(url_for("connections"))
    new = request.form.get("new_password", "")
    if new:
        if g.user["password_hash"] and not check_password_hash(g.user["password_hash"],
                                                                request.form.get("old_password", "")):
            flash("Stare hasło się nie zgadza.", "error")
            return redirect(url_for("connections"))
        if len(new) < 8:
            flash("Nowe hasło musi mieć co najmniej 8 znaków.", "error")
            return redirect(url_for("connections"))
        db.run("UPDATE users SET password_hash=? WHERE id=?", (generate_password_hash(new), g.uid))
    flash("Zapisano ustawienia.", "ok")
    return redirect(url_for("connections"))


# ---------- łącznik (GitHub) i API dla Claude ----------
MCP_SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "claude_mcp.py")


@app.route("/lacznik")
def lacznik_page():
    tok = db.uget(g.uid, "api_token")
    mcp_cfg = None
    if tok:
        import json as _json
        mcp_cfg = _json.dumps({"mcpServers": {"planer": {
            "command": sys.executable or "python",
            "args": [MCP_SCRIPT],
            "env": {"PLANER_URL": PUBLIC_URL or f"http://127.0.0.1:{PORT}", "PLANER_TOKEN": tok}}}},
            indent=2, ensure_ascii=False)
    return render_template("lacznik.html", enabled=lacznik.enabled(),
                           repo=lacznik.cfg("gh_repo"), branch=lacznik.cfg("gh_branch"),
                           queue=lacznik.cfg("gh_queue"), has_gh_token=bool(db.get_setting("gh_token")),
                           last=lacznik.last(), api_token=tok, mcp_cfg=mcp_cfg, public_url=PUBLIC_URL,
                           api_host=urlparse(PUBLIC_URL).hostname if PUBLIC_URL else None,
                           connected=connected_platforms(), discord=discord_info())


def discord_info():
    import base64, json as _json
    tok = db.get_setting("discord_token") or ""
    app_id = None
    if tok:
        try:   # pierwsza część tokena to zakodowane id bota (= id aplikacji)
            part = tok.split(".")[0]
            app_id = base64.b64decode(part + "=" * (-len(part) % 4)).decode()
            app_id = app_id if app_id.isdigit() else None
        except Exception:
            app_id = None
    try:
        st = _json.loads(db.get_setting("discord_status") or "null")
    except ValueError:
        st = None
    invite = (f"https://discord.com/oauth2/authorize?client_id={app_id}&scope=bot+applications.commands&permissions=8"
              if app_id else None)
    return {"has_token": bool(tok), "status": st, "invite": invite}


@app.route("/lacznik/discord", methods=["POST"])
@admin_only
def lacznik_discord():
    if request.form.get("clear"):
        db.set_setting("discord_token", "")
        flash("Token bota usunięty. Bot się wyłączy w ciągu minuty.", "ok")
    elif request.form.get("token", "").strip():
        db.set_setting("discord_token", request.form["token"].strip())
        flash("Token zapisany. Bot wystartuje w ciągu minuty.", "ok")
    return redirect(url_for("lacznik_page") + "#discord")


@app.route("/lacznik/save", methods=["POST"])
@admin_only
def lacznik_save():
    repo = request.form.get("repo", "").strip()
    if repo and (repo.count("/") != 1 or " " in repo):
        flash("Repozytorium wpisz jako właściciel/nazwa, np. maqrato60/panel.", "error")
        return redirect(url_for("lacznik_page"))
    db.set_setting("gh_enabled", "1" if request.form.get("enabled") else "0")
    for key, field in (("gh_repo", "repo"), ("gh_branch", "branch"), ("gh_queue", "queue")):
        val = request.form.get(field, "").strip()
        db.set_setting(key, val or lacznik.DEFAULTS[key])
    if request.form.get("gh_token", "").strip():
        db.set_setting("gh_token", request.form["gh_token"].strip())
    if request.form.get("gh_token_clear"):
        db.set_setting("gh_token", "")
    flash("Zapisano ustawienia łącznika." + (" Sprawdzam kolejkę co 10 minut." if lacznik.enabled() else ""), "ok")
    WAKE.set()
    return redirect(url_for("lacznik_page"))


@app.route("/lacznik/sync", methods=["POST"])
@admin_only
def lacznik_sync():
    res = run_sync()
    msg = f"Kolejka sprawdzona: dodano {len(res['added'])}, pominięto {len(res['skipped'])}"
    flash(msg + (f", błędy: {len(res['errors'])}" if res["errors"] else "") + ".",
          "error" if res["errors"] else "ok")
    return redirect(url_for("lacznik_page"))


@app.route("/lacznik/token", methods=["POST"])
def lacznik_token():
    if request.form.get("off"):
        db.uset(g.uid, "api_token", "")
        flash("API wyłączone.", "ok")
    else:
        db.uset(g.uid, "api_token", secrets.token_urlsafe(32))
        flash("Nowy klucz API gotowy. Stary przestał działać.", "ok")
    return redirect(url_for("lacznik_page"))


def post_json(p, targets):
    return {"id": p["id"], "title": p["title"], "publish_at": p["publish_at"],
            "publish_at_local": parse(p["publish_at"]).astimezone(tz()).strftime("%Y-%m-%d %H:%M"),
            "targets": [{"platform": t["platform"], "status": t["status"], "url": t["url"], "result": t["result"]}
                        for t in targets]}


@app.route("/api/status")
def api_status():
    return jsonify(connected=connected_platforms(), timezone=tzname(),
                   dryrun=DRYRUN, github_sync=lacznik.enabled(), last_sync=lacznik.last())


@app.route("/api/posts", methods=["GET"])
def api_posts():
    upcoming, history = load_posts()
    return jsonify(upcoming=[post_json(p, p["targets"]) for p in upcoming],
                   history=[post_json(p, p["targets"]) for p in history])


@app.route("/api/posts", methods=["POST"])
def api_create():
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Brak pliku (pole „video”)."), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify(error="Obsługiwane pliki: mp4, mov, webm, m4v."), 400
    conn = connected_platforms()
    want = [p.strip() for p in request.form.get("platforms", "").split(",") if p.strip()] or conn
    bad = [p for p in want if p not in conn]
    if bad:
        return jsonify(error="Niepodłączone albo nieznane platformy: " + ", ".join(bad), connected=conn), 400
    if not want:
        return jsonify(error="Żadna platforma nie jest podłączona."), 400
    when = request.form.get("publish_at", "").strip()
    try:
        publish_at = utcnow() if not when or when == "now" else lacznik._parse_when(when, tz())
    except ValueError:
        return jsonify(error="Zła data. Użyj formatu RRRR-MM-DDTGG:MM, np. 2026-12-19T18:00."), 400
    if publish_at < utcnow() - timedelta(minutes=1):
        return jsonify(error="Ta godzina już minęła."), 400
    stored = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    f.save(stored)
    pid = schedule(stored, secure_filename(f.filename) or "film" + ext, request.form.get("title", "").strip()[:100],
                   request.form.get("description", "").strip()[:5000], publish_at, want)
    p = db.q("SELECT * FROM posts WHERE id=? AND user_id=?", (pid, g.uid), one=True)
    return jsonify(ok=True, post=post_json(p, db.q("SELECT * FROM targets WHERE post_id=?", (pid,)))), 201


@app.route("/api/posts/<int:pid>", methods=["DELETE"])
def api_delete(pid):
    """Usuwa post z planera (np. duplikat). Nie da się usunąć posta, który właśnie się wysyła."""
    p = db.q("SELECT * FROM posts WHERE id=? AND user_id=?", (pid, g.uid), one=True)
    if not p:
        return jsonify(error="Nie ma takiego posta."), 404
    if db.q("SELECT 1 FROM targets WHERE post_id=? AND status='running'", (pid,)):
        return jsonify(error="Ten film właśnie się wysyła - spróbuj za chwilę."), 409
    remove_post(p)
    return jsonify(ok=True)


@app.route("/api/posts/<int:pid>/video", methods=["POST"])
def api_replace_video(pid):
    """Podmiana filmu (i opcjonalnie tytułu/opisu) w zaplanowanym poście.
    Platformy, na które już wysłano, zostają bez zmian - nowy plik dostaną tylko czekające."""
    p = db.q("SELECT * FROM posts WHERE id=? AND user_id=?", (pid, g.uid), one=True)
    if not p:
        return jsonify(error="Nie ma takiego posta."), 404
    targets = db.q("SELECT * FROM targets WHERE post_id=?", (pid,))
    if any(t["status"] == "running" for t in targets):
        return jsonify(error="Ten film właśnie się wysyła - spróbuj za chwilę."), 409
    if not any(t["status"] in ("waiting", "error") for t in targets):
        return jsonify(error="Ten post jest już wysłany wszędzie - nie ma czego podmieniać."), 409
    f = request.files.get("video")
    if not f or not f.filename:
        return jsonify(error="Brak pliku (pole „video”)."), 400
    ext = os.path.splitext(f.filename)[1].lower()
    if ext not in ALLOWED_EXT:
        return jsonify(error="Obsługiwane pliki: mp4, mov, webm, m4v."), 400
    stored = os.path.join(db.UPLOAD_DIR, uuid.uuid4().hex + ext)
    f.save(stored)
    title = request.form.get("title", "").strip()[:100] or p["title"]
    desc = request.form.get("description")
    desc = p["description"] if desc is None else desc.strip()[:5000]
    old = video_path(p)
    db.run("UPDATE posts SET file_path=?, file_name=?, title=?, description=? WHERE id=?",
           (stored, secure_filename(f.filename) or "film" + ext, title, desc, pid))
    if not any(video_path(o) == old for o in db.q("SELECT * FROM posts WHERE id!=?", (pid,))):
        try:
            os.remove(old)
        except OSError:
            pass
    p = db.q("SELECT * FROM posts WHERE id=?", (pid,), one=True)
    return jsonify(ok=True, post=post_json(p, db.q("SELECT * FROM targets WHERE post_id=?", (pid,))))


@app.route("/api/sync", methods=["POST"])
@admin_only
def api_sync():
    return jsonify(run_sync())


# ---------- wysyłanie w tle ----------
WAKE = threading.Event()


def ensure_token(platform, uid):
    acc = db.account_for(uid, platform)
    if not acc["access_token"]:
        raise RuntimeError(f"{PLATFORMS[platform].NAME} nie jest podłączony.")
    if acc["expires_at"] and acc["expires_at"] < time.time() + 120:
        if not acc["refresh_token"]:
            raise RuntimeError("Token wygasł - połącz konto ponownie.")
        db.save_uacc(uid, platform, **PLATFORMS[platform].refresh(acc))
        acc = db.account_for(uid, platform)
    return acc["access_token"]


def process(t):
    post = db.q("SELECT * FROM posts WHERE id=?", (t["post_id"],), one=True)
    if not post:
        return
    db.run("UPDATE targets SET status='running', updated_at=? WHERE id=?", (iso(utcnow()), t["id"]))
    mod = PLATFORMS[t["platform"]]
    publish_at = parse(post["publish_at"])
    scheduled = mod.UPLOADS_EARLY and publish_at > utcnow() + timedelta(minutes=10)
    log.info("Wysyłam post %s na %s (planowany=%s)", post["id"], t["platform"], scheduled)
    try:
        post = dict(post)
        post["file_path"] = video_path(post)
        if not os.path.exists(post["file_path"]):
            raise RuntimeError("Brak pliku z filmem na dysku.")
        if DRYRUN:
            time.sleep(1)
            url, note = "https://example.com/test", "TEST - nic nie wysłano (PLANER_DRYRUN=1)"
        else:
            url, note = mod.publish(ensure_token(t["platform"], post["user_id"] or 1), post, publish_at, scheduled)
        db.run("UPDATE targets SET status='done', url=?, result=?, updated_at=? WHERE id=?",
               (url, note, iso(utcnow()), t["id"]))
        log.info("OK: %s %s", t["platform"], url)
    except Exception as e:  # noqa: BLE001
        log.error("Błąd %s: %s\n%s", t["platform"], e, traceback.format_exc())
        attempts = (t["attempts"] or 0) + 1
        if "quota" in str(e).lower():
            # dzienny limit API wyczerpany - to nie błąd filmu, spróbuj za 3 h (bez liczenia próby)
            db.run("UPDATE targets SET status='waiting', run_at=?, result=?, updated_at=? WHERE id=?",
                   (iso(utcnow() + timedelta(hours=3)), f"Limit API na dziś wyczerpany, ponowię za 3 h: {e}",
                    iso(utcnow()), t["id"]))
        elif attempts < MAX_ATTEMPTS:
            db.run("UPDATE targets SET status='waiting', attempts=?, run_at=?, result=?, updated_at=? WHERE id=?",
                   (attempts, iso(utcnow() + timedelta(minutes=5)),
                    f"Próba {attempts}/{MAX_ATTEMPTS} nieudana, ponowię za 5 min: {e}", iso(utcnow()), t["id"]))
        else:
            db.run("UPDATE targets SET status='error', attempts=?, result=?, updated_at=? WHERE id=?",
                   (attempts, str(e), iso(utcnow()), t["id"]))


def worker():
    # po restarcie dokończ to, co zostało przerwane
    db.run("UPDATE targets SET status='waiting' WHERE status='running'")
    while True:
        try:
            due = db.q("SELECT * FROM targets WHERE status='waiting' AND run_at<=? "
                       f"AND post_id NOT IN ({demo.DEMO_POSTS_SQL}) ORDER BY run_at", (iso(utcnow()),))
            demo.cleanup()
            for t in due:
                process(t)
            if lacznik.due(utcnow):
                run_sync()
        except Exception:  # noqa: BLE001
            log.error("Błąd planera:\n%s", traceback.format_exc())
        WAKE.wait(15)
        WAKE.clear()


def start_worker():
    threading.Thread(target=worker, daemon=True, name="planer-worker").start()


if __name__ == "__main__":
    start_worker()
    live.start(live_files, lambda: [u["id"] for u in db.users()], dryrun=DRYRUN)
    print(f"\n  Planer działa:  {PUBLIC_URL or f'http://localhost:{PORT}'}\n  (zamknij to okno, żeby wyłączyć)\n")
    try:
        from waitress import serve   # serwer produkcyjny (na serwerze)
    except ImportError:
        app.run(host=HOST, port=PORT, debug=False, threaded=True)
    else:
        serve(app, host=HOST, port=PORT, threads=8, max_request_body_size=4 * 1024 ** 3,
              channel_timeout=600, ident="planer")
