"""Live: wszystkie filmy z planera lecą po kolei, w kółko, na transmisji (RTMP, np. YouTube Live).

Działa w tle w procesie planera: pilnuje ffmpeg-a, wznawia go po błędzie albo restarcie serwera
i przebudowuje listę, gdy w planerze pojawią się nowe filmy albo jakieś znikną.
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

_state = {"proc": None, "started": None, "sig": None, "count": 0, "error": "", "restarts": 0}
_log = collections.deque(maxlen=40)
_lock = threading.Lock()
_wake = threading.Event()
_files_fn = None
_dryrun = False


def settings():
    return {"url": db.get_setting("live_url") or DEFAULT_URL,
            "has_key": bool(db.get_setting("live_key")),
            "on": db.get_setting("live_on") == "1"}


def save(url, key):
    db.set_setting("live_url", (url or DEFAULT_URL).strip().rstrip("/"))
    if key:
        db.set_setting("live_key", key.strip())
    restart()


def turn(on):
    db.set_setting("live_on", "1" if on else "0")
    if not on:
        _stop()
    _wake.set()


def restart():
    _stop()
    _wake.set()


def status():
    with _lock:
        p = _state["proc"]
        running = bool(p and p.poll() is None)
        return {"running": running, "started": _state["started"] if running else None,
                "count": _state["count"], "error": _state["error"], "log": list(_log),
                "ffmpeg": bool(shutil.which("ffmpeg"))}


def _mask(line):
    key = db.get_setting("live_key")
    return line.replace(key, "••••") if key else line


def _playlist(files):
    path = os.path.join(db.DATA_DIR, "live.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write("ffconcat version 1.0\n")
        for p in files:
            f.write("file '" + p.replace("'", "'\\''") + "'\n")
    return path


def _command(listfile):
    s = settings()
    target = s["url"] + "/" + (db.get_setting("live_key") or "")
    out = ["-f", "null", "-"] if _dryrun else ["-f", "flv", target]
    return ["ffmpeg", "-hide_banner", "-loglevel", "warning", "-nostdin",
            "-re", "-fflags", "+genpts", "-stream_loop", "-1", "-f", "concat", "-safe", "0", "-i", listfile,
            "-vf", "scale=720:1280:force_original_aspect_ratio=decrease,"
                   "pad=720:1280:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p",
            "-af", "aresample=async=1",
            "-c:v", "libx264", "-preset", "veryfast", "-b:v", "2500k", "-maxrate", "2500k",
            "-bufsize", "5000k", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0",
            "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2"] + out


def _reader(proc):
    for raw in iter(proc.stderr.readline, b""):
        line = _mask(raw.decode("utf-8", "replace").rstrip())
        if line:
            _log.append(time.strftime("%H:%M:%S ") + line)


def _stop():
    with _lock:
        p = _state["proc"]
        _state["proc"] = None
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()


def _start(files):
    listfile = _playlist(files)
    proc = subprocess.Popen(_command(listfile), stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                            stderr=subprocess.PIPE)
    threading.Thread(target=_reader, args=(proc,), daemon=True, name="live-log").start()
    with _lock:
        _state.update(proc=proc, started=time.time(), sig=tuple(sorted(files)), count=len(files), error="")
    log.info("Live: start, %d filmów", len(files))


def _loop():
    while True:
        try:
            _tick()
        except Exception as e:  # noqa: BLE001
            log.error("Live: %s", e)
            _state["error"] = str(e)
        _wake.wait(CHECK_EVERY)
        _wake.clear()


def _tick():
    s = settings()
    with _lock:
        p = _state["proc"]
    running = bool(p and p.poll() is None)
    if not s["on"]:
        if running:
            _stop()
        return
    if not shutil.which("ffmpeg"):
        _state["error"] = "Na serwerze nie ma ffmpeg - uruchom ponownie deploy/install.sh."
        return
    if not s["has_key"] and not _dryrun:
        _state["error"] = "Wpisz klucz transmisji."
        return
    files = [f for f in _files_fn() if os.path.exists(f)]
    if not files:
        _stop()
        _state["error"] = "Czekam na pierwszy opublikowany film."
        return
    if running and tuple(sorted(files)) != _state["sig"]:
        log.info("Live: zmieniła się lista filmów - wznawiam z nową")
        _stop()
        running = False
    if not running:
        if p is not None and p.poll() is not None:          # ffmpeg sam się wyłączył = błąd
            _state["restarts"] += 1
            _state["error"] = "Transmisja przerwana - wznawiam. " + (_log[-1] if _log else "")
            with _lock:
                _state["proc"] = None
            time.sleep(RETRY_AFTER)
        _start(files)


def start(files_fn, dryrun=False):
    """files_fn() -> lista ścieżek do filmów w kolejności odtwarzania."""
    global _files_fn, _dryrun
    _files_fn, _dryrun = files_fn, dryrun
    threading.Thread(target=_loop, daemon=True, name="live").start()
