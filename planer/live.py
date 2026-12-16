"""Live: filmy z planera lecą po kolei, w kółko, na transmisji (RTMP, np. YouTube Live).

Każde konto w planerze ma własną transmisję (własny klucz i własną listę filmów).
Działa w tle w procesie planera: pilnuje ffmpeg-a, wznawia go po błędzie albo restarcie serwera
i przebudowuje listę, gdy dojdą nowe filmy albo jakieś znikną.
"""
import collections
import logging
import os
import shutil
import subprocess
import threading
import time

import db

log = logging.getLogger("planer.live")

DEFAULT_URL = "rtmp://a.rtmp.youtube.com/live2"
CHECK_EVERY = 20          # s - jak często sprawdzać stan i listę filmów
RETRY_AFTER = 15          # s - przerwa przed ponownym startem po błędzie

_states = {}              # uid -> stan transmisji
_lock = threading.Lock()
_wake = threading.Event()
_files_fn = None
_users_fn = None
_dryrun = False


def _st(uid):
    with _lock:
        if uid not in _states:
            _states[uid] = {"proc": None, "started": None, "sig": None, "count": 0, "error": "",
                            "restarts": 0, "died_at": 0, "log": collections.deque(maxlen=40)}
        return _states[uid]


def settings(uid):
    return {"url": db.uget(uid, "live_url") or DEFAULT_URL,
            "has_key": bool(db.uget(uid, "live_key")),
            "on": db.uget(uid, "live_on") == "1"}


def save(uid, url, key):
    db.uset(uid, "live_url", (url or DEFAULT_URL).strip().rstrip("/"))
    if key:
        db.uset(uid, "live_key", key.strip())
    restart(uid)


def turn(uid, on):
    db.uset(uid, "live_on", "1" if on else "0")
    if not on:
        _stop(uid)
    _wake.set()


def restart(uid):
    _stop(uid)
    _wake.set()


def status(uid):
    s = _st(uid)
    p = s["proc"]
    running = bool(p and p.poll() is None)
    return {"running": running, "started": s["started"] if running else None,
            "count": s["count"], "error": s["error"], "log": list(s["log"]),
            "ffmpeg": bool(shutil.which("ffmpeg"))}


def _mask(uid, line):
    key = db.uget(uid, "live_key")
    return line.replace(key, "••••") if key else line


def _playlist(uid, files):
    path = os.path.join(db.DATA_DIR, f"live-{uid}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("ffconcat version 1.0\n")
        for p in files:
            f.write("file '" + p.replace("'", "'\\''") + "'\n")
    return path


def _command(uid, listfile):
    target = settings(uid)["url"] + "/" + (db.uget(uid, "live_key") or "")
    out = ["-f", "null", "-"] if _dryrun else ["-f", "flv", target]
    return ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostdin",
            "-re", "-fflags", "+genpts", "-stream_loop", "-1", "-f", "concat", "-safe", "0", "-i", listfile,
            "-vf", "scale=720:1280:force_original_aspect_ratio=decrease,"
                   "pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p",
            "-af", "aresample=async=1",
            "-c:v", "libx264", "-preset", "veryfast", "-b:v", "2500k", "-maxrate", "2500k",
            "-bufsize", "5000k", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"] + out


def _reader(uid, proc):
    s = _st(uid)
    for raw in iter(proc.stderr.readline, b""):
        line = _mask(uid, raw.decode("utf-8", "replace").rstrip())
        if line:
            s["log"].append(time.strftime("%H:%M:%S ") + line)


def _stop(uid):
    s = _st(uid)
    with _lock:
        p, s["proc"] = s["proc"], None
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()


def _start(uid, files):
    s = _st(uid)
    proc = subprocess.Popen(_command(uid, _playlist(uid, files)), stdin=subprocess.DEVNULL,
                            stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    threading.Thread(target=_reader, args=(uid, proc), daemon=True, name=f"live-log-{uid}").start()
    with _lock:
        s.update(proc=proc, started=time.time(), sig=tuple(sorted(files)), count=len(files), error="")
    log.info("Live (konto %s): start, %d filmów", uid, len(files))


def _tick(uid):
    s, cfg = _st(uid), settings(uid)
    p = s["proc"]
    running = bool(p and p.poll() is None)
    if not cfg["on"]:
        if running:
            _stop(uid)
        return
    if not shutil.which("ffmpeg"):
        s["error"] = "Na serwerze nie ma ffmpeg - uruchom ponownie deploy/install.sh."
        return
    if not cfg["has_key"] and not _dryrun:
        s["error"] = "Wpisz klucz transmisji."
        return
    files = [f for f in _files_fn(uid) if os.path.exists(f)]
    if not files:
        _stop(uid)
        s["error"] = "Czekam na pierwszy opublikowany film."
        return
    if running and tuple(sorted(files)) != s["sig"]:
        log.info("Live (konto %s): zmieniła się lista filmów - wznawiam z nową", uid)
        _stop(uid)
        running = False
    if not running:
        if p is not None and p.poll() is not None:          # ffmpeg sam się wyłączył = błąd
            s["restarts"] += 1
            s["error"] = "Transmisja przerwana - wznawiam. " + (s["log"][-1] if s["log"] else "")
            s["proc"] = None
            s["died_at"] = time.time()
        if time.time() - s["died_at"] < RETRY_AFTER:
            return                                           # odczekaj chwilę przed ponowną próbą
        _start(uid, files)


def _loop():
    while True:
        for uid in _users_fn():
            try:
                _tick(uid)
            except Exception as e:  # noqa: BLE001
                log.error("Live (konto %s): %s", uid, e)
                _st(uid)["error"] = str(e)
        _wake.wait(CHECK_EVERY if not any(_st(u)["died_at"] for u in list(_states)) else RETRY_AFTER)
        _wake.clear()


def start(files_fn, users_fn, dryrun=False):
    """files_fn(uid) -> ścieżki filmów w kolejności; users_fn() -> lista id kont."""
    global _files_fn, _users_fn, _dryrun
    _files_fn, _users_fn, _dryrun = files_fn, users_fn, dryrun
    threading.Thread(target=_loop, daemon=True, name="live").start()
