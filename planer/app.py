"""Planer - prywatny planer publikacji filmów na YouTube i TikToka.

Uruchom:  python app.py   i otwórz  http://localhost:5000
"""
import logging
import os
import secrets
import threading
import time
import traceback
import uuid
from datetime import datetime, timedelta, timezone
from functools import wraps
from zoneinfo import ZoneInfo
from urllib.parse import urlparse, parse_qs

from flask import (Flask, abort, flash, redirect, render_template, request,
                   send_file, session, url_for)
from werkzeug.security import check_password_hash, generate_password_hash
from werkzeug.utils import secure_filename

import db
from platforms import PLATFORMS

DRYRUN = os.environ.get("PLANER_DRYRUN") == "1"   # tryb testowy: nic nie wysyła naprawdę
HOST = os.environ.get("PLANER_HOST", "127.0.0.1")  # domyślnie tylko z tego komputera
PORT = int(os.environ.get("PLANER_PORT", "5000"))
ALLOWED_EXT = {".mp4", ".mov", ".webm", ".m4v"}
MAX_ATTEMPTS = 3

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("planer")

db.init()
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


# ---------- czas ----------
def tz():
    try:
        return ZoneInfo(db.get_setting("timezone", "Europe/Warsaw"))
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
OPEN_ENDPOINTS = {"login", "setup", "static"}


@app.before_request
def guard():
    if request.endpoint in OPEN_ENDPOINTS:
        if request.method == "POST":
            check_csrf()
        return None
    if not db.get_setting("password_hash"):
        return redirect(url_for("setup"))
    if not session.get("ok"):
        return redirect(url_for("login"))
    if request.method == "POST":
        check_csrf()
    return None


def check_csrf():
    sent = request.form.get("csrf") or request.headers.get("X-CSRF")
    if not sent or sent != session.get("csrf"):
        abort(400, "Zły token formularza - odśwież stronę.")


@app.context_processor
def inject():
    if "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {"csrf": session["csrf"], "platforms": PLATFORMS, "dryrun": DRYRUN}


@app.route("/setup", methods=["GET", "POST"])
def setup():
    if db.get_setting("password_hash"):
        return redirect(url_for("login"))
    if request.method == "POST":
        p1, p2 = request.form.get("password", ""), request.form.get("password2", "")
        if len(p1) < 8:
            flash("Hasło musi mieć co najmniej 8 znaków.", "error")
        elif p1 != p2:
            flash("Hasła się różnią.", "error")
        else:
            db.set_setting("password_hash", generate_password_hash(p1))
            session.clear()
            session.permanent = True
            session["ok"] = True
            flash("Hasło ustawione. Teraz podłącz swoje konta.", "ok")
            return redirect(url_for("connections"))
    return render_template("login.html", setup=True)


_fails = {"n": 0}


@app.route("/login", methods=["GET", "POST"])
def login():
    if not db.get_setting("password_hash"):
        return redirect(url_for("setup"))
    if request.method == "POST":
        if check_password_hash(db.get_setting("password_hash"), request.form.get("password", "")):
            _fails["n"] = 0
            session.clear()
            session.permanent = True
            session["ok"] = True
            return redirect(url_for("index"))
        _fails["n"] += 1
        time.sleep(min(10, _fails["n"]))   # spowalnia zgadywanie hasła
        flash("Złe hasło.", "error")
    return render_template("login.html", setup=False)


@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    return redirect(url_for("login"))


# ---------- strona główna ----------
def load_posts():
    posts = [dict(p) for p in db.q("SELECT * FROM posts ORDER BY publish_at")]
    targets = db.q("SELECT * FROM targets ORDER BY id")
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
    accounts = {k: db.get_account(k) for k in PLATFORMS}
    connected = {k: bool(a and a["access_token"]) for k, a in accounts.items()}
    now_local = utcnow().astimezone(tz())
    default_dt = (now_local + timedelta(hours=1)).replace(minute=0, second=0, microsecond=0)
    return render_template("index.html", upcoming=upcoming, history=history, accounts=accounts,
                           connected=connected, default_dt=default_dt.strftime("%Y-%m-%dT%H:%M"),
                           tzname=db.get_setting("timezone", "Europe/Warsaw"))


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
                   if not (db.get_account(p) and db.get_account(p)["access_token"])]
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
    pid = db.run("INSERT INTO posts(title,description,file_path,file_name,publish_at,created_at) VALUES(?,?,?,?,?,?)",
                 (request.form.get("title", "").strip(), request.form.get("description", "").strip(),
                  stored, secure_filename(f.filename) or "film" + ext, iso(publish_at), iso(now)))
    for p in chosen:
        db.run("INSERT INTO targets(post_id,platform,status,run_at,updated_at) VALUES(?,?,?,?,?)",
               (pid, p, "waiting", iso(target_run_at(p, publish_at)), iso(now)))
    when_txt = "teraz" if publish_at <= now + timedelta(minutes=1) else \
        publish_at.astimezone(tz()).strftime("%d.%m o %H:%M")
    flash(f"Zaplanowano: {when_txt} → " + ", ".join(PLATFORMS[p].NAME for p in chosen), "ok")
    WAKE.set()
    return back()


def target_run_at(platform, publish_at):
    """YouTube wysyłamy od razu (sam upubliczni o czasie), resztę dokładnie o godzinie."""
    if PLATFORMS[platform].UPLOADS_EARLY and publish_at > utcnow() + timedelta(minutes=15):
        return utcnow()
    return publish_at


def get_post_or_404(pid):
    p = db.q("SELECT * FROM posts WHERE id=?", (pid,), one=True)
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


@app.route("/posts/<int:pid>/delete", methods=["POST"])
def post_delete(pid):
    p = get_post_or_404(pid)
    if db.q("SELECT 1 FROM targets WHERE post_id=? AND status='running'", (pid,)):
        flash("Ten film właśnie się wysyła - poczekaj chwilę.", "error")
        return redirect(url_for("index"))
    db.run("DELETE FROM targets WHERE post_id=?", (pid,))
    db.run("DELETE FROM posts WHERE id=?", (pid,))
    try:
        os.remove(p["file_path"])
    except OSError:
        pass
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
    if not os.path.exists(p["file_path"]):
        abort(404)
    return send_file(p["file_path"], conditional=True)


# ---------- połączenia ----------
def default_redirect(platform):
    if platform == "youtube":
        return request.host_url.rstrip("/") + url_for("oauth_callback", platform="youtube")
    return ""


@app.route("/connections")
def connections():
    accounts = {k: db.get_account(k) for k in PLATFORMS}
    defaults = {k: default_redirect(k) for k in PLATFORMS}
    return render_template("connections.html", accounts=accounts, defaults=defaults,
                           tzname=db.get_setting("timezone", "Europe/Warsaw"))


@app.route("/connections/<platform>/save", methods=["POST"])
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
    acc = db.get_account(platform)
    if platform not in PLATFORMS or not acc or not acc["client_id"] or not acc["client_secret"]:
        flash("Najpierw wpisz i zapisz klucze aplikacji.", "error")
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
        tok = PLATFORMS[platform].exchange(db.get_account(platform), code)
    except Exception as e:  # noqa: BLE001
        flash(f"Nie udało się połączyć: {e}", "error")
        return redirect(url_for("connections"))
    db.save_account(platform, **tok)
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
    db.save_account(platform, access_token=None, refresh_token=None, expires_at=None, account_name=None)
    flash(f"Odłączono {PLATFORMS[platform].NAME}.", "ok")
    return redirect(url_for("connections"))


@app.route("/settings", methods=["POST"])
def settings():
    tzname = request.form.get("timezone", "").strip()
    if tzname:
        try:
            ZoneInfo(tzname)
            db.set_setting("timezone", tzname)
        except Exception:
            flash("Nieznana strefa czasowa (np. Europe/Warsaw).", "error")
            return redirect(url_for("connections"))
    new = request.form.get("new_password", "")
    if new:
        if not check_password_hash(db.get_setting("password_hash"), request.form.get("old_password", "")):
            flash("Stare hasło się nie zgadza.", "error")
            return redirect(url_for("connections"))
        if len(new) < 8:
            flash("Nowe hasło musi mieć co najmniej 8 znaków.", "error")
            return redirect(url_for("connections"))
        db.set_setting("password_hash", generate_password_hash(new))
    flash("Zapisano ustawienia.", "ok")
    return redirect(url_for("connections"))


# ---------- wysyłanie w tle ----------
WAKE = threading.Event()


def ensure_token(platform):
    acc = db.get_account(platform)
    if not acc or not acc["access_token"]:
        raise RuntimeError(f"{PLATFORMS[platform].NAME} nie jest podłączony.")
    if acc["expires_at"] and acc["expires_at"] < time.time() + 120:
        if not acc["refresh_token"]:
            raise RuntimeError("Token wygasł - połącz konto ponownie.")
        db.save_account(platform, **PLATFORMS[platform].refresh(acc))
        acc = db.get_account(platform)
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
        if not os.path.exists(post["file_path"]):
            raise RuntimeError("Brak pliku z filmem na dysku.")
        if DRYRUN:
            time.sleep(1)
            url, note = "https://example.com/test", "TEST - nic nie wysłano (PLANER_DRYRUN=1)"
        else:
            url, note = mod.publish(ensure_token(t["platform"]), post, publish_at, scheduled)
        db.run("UPDATE targets SET status='done', url=?, result=?, updated_at=? WHERE id=?",
               (url, note, iso(utcnow()), t["id"]))
        log.info("OK: %s %s", t["platform"], url)
    except Exception as e:  # noqa: BLE001
        log.error("Błąd %s: %s\n%s", t["platform"], e, traceback.format_exc())
        attempts = (t["attempts"] or 0) + 1
        if attempts < MAX_ATTEMPTS:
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
            due = db.q("SELECT * FROM targets WHERE status='waiting' AND run_at<=? ORDER BY run_at",
                       (iso(utcnow()),))
            for t in due:
                process(t)
        except Exception:  # noqa: BLE001
            log.error("Błąd planera:\n%s", traceback.format_exc())
        WAKE.wait(15)
        WAKE.clear()


def start_worker():
    threading.Thread(target=worker, daemon=True, name="planer-worker").start()


if __name__ == "__main__":
    start_worker()
    print(f"\n  Planer działa:  http://localhost:{PORT}\n  (zamknij to okno, żeby wyłączyć)\n")
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
