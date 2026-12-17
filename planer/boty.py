"""Hosting botów (tylko admin): kod bota wgrany w panelu działa na serwerze jako osobny proces.

Podział pracy:
- panel (app.py, użytkownik `planer`) zapisuje tylko bot.json i wgrane pliki w BOTS_DIR/<id>/upload,
- nadzorca (ten plik uruchomiony jako `python boty.py`, użytkownik `planerbot`) rozpakowuje kod do
  BOTS_DIR/<id>/app, instaluje zależności, uruchamia, restartuje po awarii i zapisuje status oraz logi.
Boty działają jako `planerbot`, więc nie widzą danych planera (/opt/planer/data: baza, tokeny, hasła).
"""
import json, os, shlex, shutil, signal, subprocess, sys, time, uuid, zipfile

_HERE = os.path.dirname(os.path.abspath(__file__))
# nie importujemy db: nadzorca działa jako inny użytkownik i nie ma dostępu do danych planera
BOTS_DIR = os.environ.get("PLANER_BOTS") or os.path.join(
    os.path.dirname(os.path.abspath(os.environ.get("PLANER_DATA", os.path.join(_HERE, "data")))), "boty")
ALLOWED = {".zip", ".py", ".js", ".mjs"}
MAX_UNPACKED = 300 * 1024 * 1024
LOG_MAX = 2 * 1024 * 1024
HEARTBEAT = ".nadzorca.json"


# ---------------------------------------------------------------- wspólne
def _write_json(path, data):
    tmp = f"{path}.{uuid.uuid4().hex}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
    os.chmod(tmp, 0o660)
    os.replace(tmp, path)


def _read_json(path, default=None):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def bot_dir(bid):
    if not bid or not bid.isalnum():
        raise ValueError("zły identyfikator bota")
    return os.path.join(BOTS_DIR, bid)


def _mkdir(path):
    os.makedirs(path, exist_ok=True)
    try:
        os.chmod(path, 0o2770)   # grupa planerbot: panel i nadzorca mogą tu pisać
    except OSError:
        pass


# ---------------------------------------------------------------- strona panelu
def all_bots():
    out = []
    if not os.path.isdir(BOTS_DIR):
        return out
    for bid in sorted(os.listdir(BOTS_DIR)):
        cfg = _read_json(os.path.join(BOTS_DIR, bid, "bot.json"))
        if cfg and not cfg.get("deleted"):
            out.append(info(bid, cfg))
    return sorted(out, key=lambda b: b["created"])


def info(bid, cfg=None):
    cfg = cfg or _read_json(os.path.join(bot_dir(bid), "bot.json"))
    if not cfg or cfg.get("deleted"):
        return None
    st = _read_json(os.path.join(bot_dir(bid), "status.json"), {}) or {}
    if st.get("rev") != cfg["rev"] and st.get("state") not in ("error",):
        st = dict(st, state="waiting", msg="czeka na nadzorcę…")
    return {"id": bid, "name": cfg["name"], "cmd": cfg["cmd"], "enabled": cfg["enabled"],
            "env_keys": sorted(cfg.get("env", {})), "file": cfg.get("file", ""), "created": cfg.get("created", 0),
            "status": st}


def supervisor_alive():
    hb = _read_json(os.path.join(BOTS_DIR, HEARTBEAT), {}) or {}
    return time.time() - hb.get("at", 0) < 30, hb


def guess_cmd(names):
    """Polecenie startowe z listy plików (dla zipa - pierwsza pasująca nazwa)."""
    base = {n.split("/")[-1]: n for n in names}
    for f in ("main.py", "bot.py", "app.py", "index.js", "bot.js", "main.js", "index.mjs"):
        if f in base:
            return ("node " if f.endswith(("js", "mjs")) else "python ") + f
    if "package.json" in base:
        return "npm start"
    py = [n for n in base if n.endswith(".py")]
    js = [n for n in base if n.endswith((".js", ".mjs"))]
    return f"python {py[0]}" if py else f"node {js[0]}" if js else ""


def zip_names(path):
    with zipfile.ZipFile(path) as z:
        names = [i.filename for i in z.infolist() if not i.is_dir()]
    tops = {n.split("/")[0] for n in names}
    if len(tops) == 1 and all("/" in n for n in names):   # jeden folder w środku - spłaszczamy
        names = [n.split("/", 1)[1] for n in names]
    return names


def save_upload(bid, fileobj, filename, cmd=""):
    """Zapisuje wgrany plik; tworzy bota, jeśli to nowy. Zwraca bot.json."""
    ext = os.path.splitext(filename)[1].lower()
    if ext not in ALLOWED:
        raise ValueError("Wgraj plik .zip, .py albo .js.")
    _mkdir(BOTS_DIR)
    d = bot_dir(bid)
    _mkdir(d)
    _mkdir(os.path.join(d, "upload"))
    cfg = _read_json(os.path.join(d, "bot.json")) or {"name": bid, "cmd": "", "env": {}, "enabled": False,
                                                       "rev": 0, "kick": 0, "created": time.time()}
    rev = cfg["rev"] + 1
    path = os.path.join(d, "upload", f"{rev}{ext}")
    fileobj.save(path)
    os.chmod(path, 0o640)
    if ext == ".zip":
        try:
            names = zip_names(path)
        except zipfile.BadZipFile:
            os.remove(path)
            raise ValueError("To nie jest poprawny plik .zip.")
        guess = guess_cmd(names)
    else:
        guess = ("node " if ext in (".js", ".mjs") else "python ") + os.path.basename(filename)
    old = cfg.get("upload")
    cfg.update(rev=rev, upload=f"upload/{rev}{ext}", file=os.path.basename(filename),
               orig=os.path.basename(filename), cmd=cmd.strip() or cfg["cmd"] or guess)
    _write_json(os.path.join(d, "bot.json"), cfg)
    if old and old != cfg["upload"]:
        try:
            os.remove(os.path.join(d, old))
        except OSError:
            pass
    return cfg


def update(bid, **changes):
    p = os.path.join(bot_dir(bid), "bot.json")
    cfg = _read_json(p)
    if not cfg or cfg.get("deleted"):
        raise ValueError("Nie ma takiego bota.")
    cfg.update(changes)
    _write_json(p, cfg)
    return cfg


def log_tail(bid, lines=300):
    p = os.path.join(bot_dir(bid), "log.txt")
    try:
        with open(p, "rb") as f:
            f.seek(0, 2)
            f.seek(max(0, f.tell() - 64 * 1024))
            data = f.read().decode("utf-8", "replace")
    except OSError:
        return ""
    return "\n".join(data.splitlines()[-lines:])


# ---------------------------------------------------------------- nadzorca
class Bot:
    def __init__(self, bid):
        self.bid, self.dir = bid, bot_dir(bid)
        self.proc, self.log = None, None
        self.started, self.restarts, self.next_try = 0.0, 0, 0.0
        self.kick, self.last_exit, self.msg = None, None, ""
        st = _read_json(os.path.join(self.dir, "status.json"), {}) or {}
        self.deployed = st.get("rev") if os.path.isdir(os.path.join(self.dir, "app")) and st.get("state") != "error" else None
        self.failed_rev = st.get("rev") if st.get("state") == "error" else None

    # -- pomocnicze
    def logline(self, s):
        self._rotate()
        with open(os.path.join(self.dir, "log.txt"), "a", encoding="utf-8") as f:
            f.write(time.strftime("[%Y-%m-%d %H:%M:%S] ") + s + "\n")

    def _rotate(self):
        p = os.path.join(self.dir, "log.txt")
        try:
            if os.path.getsize(p) > LOG_MAX:
                os.replace(p, p + ".1")
        except OSError:
            pass

    def status(self, state, rev):
        _write_json(os.path.join(self.dir, "status.json"), {
            "state": state, "rev": rev, "pid": self.proc.pid if self.proc else None,
            "since": self.started if self.proc else None, "restarts": self.restarts,
            "last_exit": self.last_exit, "msg": self.msg, "at": time.time()})

    def env(self, cfg):
        e = {"PATH": os.path.join(self.dir, "venv", "bin") + ":/usr/local/bin:/usr/bin:/bin",
             "HOME": self.dir, "LANG": "C.UTF-8", "PYTHONUNBUFFERED": "1", "PYTHONDONTWRITEBYTECODE": "1",
             "PIP_NO_CACHE_DIR": "1", "npm_config_cache": os.path.join(self.dir, ".npm"), "TMPDIR": "/tmp"}
        e.update({k: str(v) for k, v in (cfg.get("env") or {}).items()})
        return e

    def run_step(self, argv, cfg, cwd, timeout=900):
        self.logline("$ " + " ".join(argv))
        with open(os.path.join(self.dir, "log.txt"), "a", encoding="utf-8") as lf:
            r = subprocess.run(argv, cwd=cwd, env=self.env(cfg), stdout=lf, stderr=subprocess.STDOUT, timeout=timeout)
        if r.returncode:
            raise RuntimeError(f"{argv[0]} zakończył się kodem {r.returncode}")

    # -- wdrożenie nowej wersji kodu
    def deploy(self, cfg):
        app = os.path.join(self.dir, "app")
        self.msg = "instaluję…"
        self.status("installing", cfg["rev"])
        self.logline(f"== Wdrażam wersję {cfg['rev']} ({cfg.get('orig', '')})")
        shutil.rmtree(app, ignore_errors=True)
        os.makedirs(app)
        src = os.path.join(self.dir, cfg["upload"])
        if src.endswith(".zip"):
            self.unzip(src, app)
        else:
            shutil.copy(src, os.path.join(app, cfg.get("orig") or os.path.basename(src)))
        if os.path.exists(os.path.join(app, "requirements.txt")):
            venv = os.path.join(self.dir, "venv")
            if not os.path.exists(os.path.join(venv, "bin", "python")):
                self.run_step([sys.executable, "-m", "venv", venv], cfg, self.dir)
            self.run_step([os.path.join(venv, "bin", "pip"), "install", "-q", "-r", "requirements.txt"], cfg, app)
        if os.path.exists(os.path.join(app, "package.json")):
            npm = shutil.which("npm")
            if not npm:
                raise RuntimeError("Na serwerze nie ma Node.js/npm (zainstaluje je deploy/install.sh).")
            self.run_step([npm, "install", "--omit=dev", "--no-audit", "--no-fund"], cfg, app)
        self.deployed, self.failed_rev, self.msg = cfg["rev"], None, ""
        self.logline("== Gotowe")

    @staticmethod
    def unzip(src, dest):
        with zipfile.ZipFile(src) as z:
            infos = [i for i in z.infolist() if not i.is_dir()]
            if sum(i.file_size for i in infos) > MAX_UNPACKED:
                raise RuntimeError("Po rozpakowaniu plik jest za duży (limit 300 MB).")
            names = [i.filename for i in infos]
            strip = len({n.split("/")[0] for n in names}) == 1 and all("/" in n for n in names)
            root = os.path.realpath(dest)
            for i in infos:
                if (i.external_attr >> 16) & 0o170000 == 0o120000:   # dowiązania symboliczne - pomijamy
                    continue
                name = i.filename.split("/", 1)[1] if strip else i.filename
                out = os.path.realpath(os.path.join(dest, name))
                if not out.startswith(root + os.sep):
                    raise RuntimeError(f"Niebezpieczna ścieżka w zipie: {i.filename}")
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with z.open(i) as fsrc, open(out, "wb") as fdst:
                    shutil.copyfileobj(fsrc, fdst)

    # -- proces
    def argv(self, cfg):
        argv = shlex.split(cfg["cmd"])
        if not argv:
            raise RuntimeError("Brak polecenia startowego.")
        venv_py = os.path.join(self.dir, "venv", "bin", "python")
        if argv[0] in ("python", "python3"):
            argv[0] = venv_py if os.path.exists(venv_py) else sys.executable
        elif argv[0] in ("node", "npm"):
            argv[0] = shutil.which(argv[0]) or argv[0]
        return argv

    def start(self, cfg):
        self._rotate()
        self.log = open(os.path.join(self.dir, "log.txt"), "a", encoding="utf-8")
        self.logline(f"== Start: {cfg['cmd']}")
        self.proc = subprocess.Popen(self.argv(cfg), cwd=os.path.join(self.dir, "app"), env=self.env(cfg),
                                     stdout=self.log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                                     start_new_session=True)
        self.started, self.msg = time.time(), ""

    def stop(self, why="zatrzymany"):
        if not self.proc:
            return
        try:
            os.killpg(self.proc.pid, signal.SIGTERM)
            self.proc.wait(10)
        except ProcessLookupError:
            pass
        except subprocess.TimeoutExpired:
            os.killpg(self.proc.pid, signal.SIGKILL)
            self.proc.wait()
        self.logline(f"== Stop ({why})")
        self.proc = None
        if self.log:
            self.log.close()
            self.log = None

    def tick(self, cfg):
        rev = cfg["rev"]
        if self.deployed != rev and self.failed_rev != rev:
            self.stop("nowa wersja kodu")
            try:
                self.deploy(cfg)
            except Exception as e:  # noqa: BLE001
                self.failed_rev, self.msg = rev, f"Instalacja nieudana: {e}"
                self.logline("!! " + self.msg)
                self.status("error", rev)
                return
            self.restarts, self.next_try = 0, 0
        if self.failed_rev == rev:
            self.status("error", rev)
            return
        if self.kick is None:
            self.kick = cfg.get("kick", 0)
        if cfg.get("kick", 0) != self.kick:
            self.kick = cfg.get("kick", 0)
            self.stop("restart z panelu")
            self.restarts, self.next_try = 0, 0
        if self.proc and self.proc.poll() is not None:   # proces sam się zakończył
            code = self.proc.returncode
            ran = time.time() - self.started
            self.logline(f"== Proces zakończył się (kod {code}) po {int(ran)} s")
            self.proc, self.last_exit = None, code
            if self.log:
                self.log.close()
                self.log = None
            self.restarts = 0 if ran > 120 else self.restarts + 1
            self.next_try = time.time() + min(60, 3 * 2 ** min(self.restarts, 5))
            self.msg = f"zakończył się (kod {code}), ponowię za {int(self.next_try - time.time())} s"
        if not cfg["enabled"]:
            self.stop()
            self.msg = ""
            self.status("stopped", rev)
            return
        if not self.proc and time.time() >= self.next_try:
            try:
                self.start(cfg)
            except Exception as e:  # noqa: BLE001
                self.msg = f"Nie udało się uruchomić: {e}"
                self.logline("!! " + self.msg)
                self.next_try = time.time() + 30
        self.status("running" if self.proc else "crashed", rev)


def supervise():
    os.makedirs(BOTS_DIR, exist_ok=True)
    bots = {}
    stopping = []
    signal.signal(signal.SIGTERM, lambda *a: stopping.append(1))
    print(f"Nadzorca botów: {BOTS_DIR}", flush=True)
    while not stopping:
        _write_json(os.path.join(BOTS_DIR, HEARTBEAT), {"at": time.time(), "node": shutil.which("node") is not None})
        seen = set()
        for bid in os.listdir(BOTS_DIR):
            d = os.path.join(BOTS_DIR, bid)
            if not bid.isalnum() or not os.path.isdir(d):
                continue
            cfg = _read_json(os.path.join(d, "bot.json"))
            if not cfg or "rev" not in cfg:
                continue
            if cfg.get("deleted"):
                if bid in bots:
                    bots.pop(bid).stop("usunięty")
                shutil.rmtree(d, ignore_errors=True)
                continue
            seen.add(bid)
            b = bots.get(bid) or bots.setdefault(bid, Bot(bid))
            try:
                b.tick(cfg)
            except Exception as e:  # noqa: BLE001
                print(f"bot {bid}: {e}", flush=True)
        for bid in set(bots) - seen:
            bots.pop(bid).stop("zniknął")
        time.sleep(2)
    for b in bots.values():
        b.stop("wyłączenie nadzorcy")


if __name__ == "__main__":
    supervise()
