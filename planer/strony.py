"""Hosting stron na tym samym serwerze (tylko admin).

Panel (użytkownik `planer`) zapisuje tylko:
  STRONY_DIR/<id>/strona.json, STRONY_DIR/<id>/www/ (pliki strony),
  STRONY_DIR/oczekujace/<id>.caddy albo <id>.usun (prośba o zmianę) i dotyka STRONY_DIR/.przeladuj.
Skrypt deploy/przeladuj_strony.py (root, uruchamiany przez systemd po zmianie .przeladuj) sprawdza konfigurację
Caddy z nową stroną, przenosi ją do /etc/caddy/strony i przeładowuje Caddy. Zła konfiguracja nie trafia do Caddy,
więc nie popsuje planera ani innych stron. Wynik zapisuje w STATUS_DIR/<id>.json.
"""
import json, os, re, shutil, socket, time, uuid, zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
_DATA = os.environ.get("PLANER_DATA", os.path.join(_HERE, "data"))
STRONY_DIR = os.environ.get("PLANER_STRONY") or os.path.join(os.path.dirname(os.path.abspath(_DATA)), "strony")
STATUS_DIR = os.environ.get("PLANER_STRONY_STATUS", "/var/lib/planer-strony")
QUEUE = os.path.join(STRONY_DIR, "oczekujace")
TRIGGER = os.path.join(STRONY_DIR, ".przeladuj")
MAX_UNPACKED = 300 * 1024 * 1024
RESERVED_PORTS = {5000, 2019}
DOMAIN_RE = re.compile(r"^(?=.{4,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$")


def available():
    """Czy na serwerze działa mechanizm przeładowania (instaluje go deploy/install.sh)."""
    return os.path.isdir(STATUS_DIR)


def _w(path, data):
    tmp = f"{path}.{uuid.uuid4().hex}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(data)
    os.chmod(tmp, 0o644)
    os.replace(tmp, path)


def _dir(path):
    os.makedirs(path, exist_ok=True)
    os.chmod(path, 0o755)   # Caddy (użytkownik caddy) musi czytać pliki stron


def site_dir(sid):
    if not re.fullmatch(r"[a-z0-9]{1,32}", sid or ""):
        raise ValueError("zły identyfikator strony")
    return os.path.join(STRONY_DIR, sid)


def _cfg(sid):
    try:
        return json.load(open(os.path.join(site_dir(sid), "strona.json"), encoding="utf-8"))
    except (OSError, ValueError):
        return None


def all_sites():
    out = []
    if not os.path.isdir(STRONY_DIR):
        return out
    for sid in os.listdir(STRONY_DIR):
        if re.fullmatch(r"[a-z0-9]{1,32}", sid) and os.path.isdir(os.path.join(STRONY_DIR, sid)):
            c = _cfg(sid)
            if c:
                out.append(info(sid, c))
    return sorted(out, key=lambda s: s["created"])


def info(sid, c=None):
    c = c or _cfg(sid)
    if not c:
        return None
    try:
        st = json.load(open(os.path.join(STATUS_DIR, f"{sid}.json"), encoding="utf-8"))
    except (OSError, ValueError):
        st = {}
    if os.path.exists(os.path.join(QUEUE, f"{sid}.caddy")):
        st = {"state": "pending", "msg": "czeka na przeładowanie serwera…"}
    elif st.get("rev") not in (None, c.get("rev")) and st.get("state") == "ok":
        st = {"state": "pending", "msg": "czeka na przeładowanie serwera…"}
    www = os.path.join(site_dir(sid), "www")
    files = sum(len(fs) for _, _, fs in os.walk(www)) if os.path.isdir(www) else 0
    return dict(c, id=sid, status=st, files=files)


# ---------------------------------------------------------------- walidacja
def clean_domain(d, own_domain=None, sid=None):
    d = (d or "").strip().lower().removeprefix("https://").removeprefix("http://").split("/")[0]
    if not DOMAIN_RE.match(d):
        raise ValueError("Wpisz samą domenę, np. mojastrona.duckdns.org (bez https:// i ukośników).")
    if own_domain and d == own_domain.lower():
        raise ValueError("To jest domena samego planera - wybierz inną (np. drugą subdomenę na duckdns.org).")
    for s in all_sites():
        if s["domain"] == d and s["id"] != sid:
            raise ValueError(f"Domena {d} jest już używana przez inną stronę.")
    return d


def clean_port(p):
    try:
        p = int(p)
    except (TypeError, ValueError):
        raise ValueError("Port to liczba, np. 3000.")
    if not 1024 <= p <= 65535 or p in RESERVED_PORTS:
        raise ValueError("Port musi być między 1024 a 65535 (5000 i 2019 są zajęte przez planer i Caddy).")
    return p


def dns_check(domain, own_domain):
    """(ok, wiadomość): czy domena wskazuje na ten sam serwer co planer."""
    try:
        mine = {a[4][0] for a in socket.getaddrinfo(own_domain, 443)} if own_domain else set()
    except OSError:
        mine = set()
    try:
        theirs = {a[4][0] for a in socket.getaddrinfo(domain, 443)}
    except OSError:
        return False, "domena jeszcze nie istnieje w DNS"
    if mine and not (mine & theirs):
        return False, f"wskazuje na {', '.join(sorted(theirs))}, a serwer ma {', '.join(sorted(mine))}"
    return True, "wskazuje na ten serwer"


def server_ip(own_domain):
    try:
        return sorted({a[4][0] for a in socket.getaddrinfo(own_domain, 443, socket.AF_INET)})[0]
    except (OSError, IndexError, TypeError):
        return None


# ---------------------------------------------------------------- pliki strony
def save_files(sid, fileobj, filename):
    ext = os.path.splitext(filename)[1].lower()
    d = site_dir(sid)
    new = os.path.join(d, "www.new")
    shutil.rmtree(new, ignore_errors=True)
    _dir(new)
    if ext == ".zip":
        tmp = os.path.join(d, "upload.zip")
        fileobj.save(tmp)
        try:
            _unzip(tmp, new)
        except zipfile.BadZipFile:
            raise ValueError("To nie jest poprawny plik .zip.")
        finally:
            os.remove(tmp)
    elif ext in (".html", ".htm"):
        fileobj.save(os.path.join(new, "index.html"))
        os.chmod(os.path.join(new, "index.html"), 0o644)
    else:
        shutil.rmtree(new, ignore_errors=True)
        raise ValueError("Wgraj .zip z plikami strony albo pojedynczy plik .html.")
    if not os.path.exists(os.path.join(new, "index.html")):
        shutil.rmtree(new, ignore_errors=True)
        raise ValueError("W paczce brakuje index.html (strona główna).")
    old = os.path.join(d, "www")
    trash = os.path.join(d, "www.old")
    shutil.rmtree(trash, ignore_errors=True)
    if os.path.exists(old):
        os.replace(old, trash)
    os.replace(new, old)
    shutil.rmtree(trash, ignore_errors=True)


def _unzip(src, dest):
    with zipfile.ZipFile(src) as z:
        infos = [i for i in z.infolist() if not i.is_dir()]
        if sum(i.file_size for i in infos) > MAX_UNPACKED:
            raise ValueError("Po rozpakowaniu strona jest za duża (limit 300 MB).")
        names = [i.filename for i in infos]
        strip = len({n.split("/")[0] for n in names}) == 1 and all("/" in n for n in names)
        root = os.path.realpath(dest)
        for i in infos:
            if (i.external_attr >> 16) & 0o170000 == 0o120000:   # dowiązania symboliczne pomijamy
                continue
            name = i.filename.split("/", 1)[1] if strip else i.filename
            out = os.path.realpath(os.path.join(dest, name))
            if not out.startswith(root + os.sep):
                raise ValueError(f"Niebezpieczna ścieżka w zipie: {i.filename}")
            os.makedirs(os.path.dirname(out), exist_ok=True)
            with z.open(i) as fsrc, open(out, "wb") as fdst:
                shutil.copyfileobj(fsrc, fdst)
            os.chmod(out, 0o644)
        for r, ds, _ in os.walk(dest):
            for x in ds:
                os.chmod(os.path.join(r, x), 0o755)


# ---------------------------------------------------------------- konfiguracja Caddy
def snippet(sid, c):
    lines = [f"# strona {sid} z planera (nie edytuj ręcznie - zmieniaj w zakładce Strony)", f"{c['domain']} {{",
             "\tencode zstd gzip"]
    if c["type"] == "proxy":
        lines.append(f"\treverse_proxy 127.0.0.1:{int(c['port'])}")
    else:
        lines.append(f"\troot * {os.path.join(STRONY_DIR, sid, 'www')}")
        if c.get("spa"):
            lines.append("\ttry_files {path} {path}/ /index.html")
        lines.append("\tfile_server")
    lines.append("}")
    return "\n".join(lines) + "\n"


def _request(sid, kind, body=""):
    _dir(QUEUE)
    for k in ("caddy", "usun"):
        try:
            os.remove(os.path.join(QUEUE, f"{sid}.{k}"))
        except OSError:
            pass
    _w(os.path.join(QUEUE, f"{sid}.{kind}"), body)
    _w(TRIGGER, str(time.time()))


def save(sid, **changes):
    """Tworzy albo zmienia stronę i prosi serwer o przeładowanie Caddy."""
    _dir(STRONY_DIR)
    d = site_dir(sid)
    _dir(d)
    c = _cfg(sid) or {"created": time.time(), "rev": 0, "type": "static", "spa": False, "port": None}
    c.update(changes)
    c["rev"] = c.get("rev", 0) + 1
    if c["type"] == "static":
        _dir(os.path.join(d, "www"))
        if not os.listdir(os.path.join(d, "www")):
            _w(os.path.join(d, "www", "index.html"),
               f"<!doctype html><meta charset=utf-8><title>{c['domain']}</title>"
               "<p style='font:20px system-ui;margin:3em'>Strona działa. Wgraj jej pliki w planerze (zakładka Strony).</p>")
    _w(os.path.join(d, "strona.json"), json.dumps(c, ensure_ascii=False))
    _request(sid, "caddy", snippet(sid, c) + f"# rev {c['rev']}\n")
    return c


def delete(sid):
    d = site_dir(sid)
    _request(sid, "usun")
    shutil.rmtree(d, ignore_errors=True)
