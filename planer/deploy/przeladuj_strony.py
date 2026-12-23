#!/usr/bin/env python3
"""Przeładowanie stron hostowanych przez planer (uruchamia systemd jako root, gdy panel zmieni .przeladuj).

Bierze prośby z /opt/planer/strony/oczekujace (<id>.caddy - nowa/zmieniona strona, <id>.usun - usunięcie),
sprawdza całą konfigurację Caddy z nową stroną (caddy validate) i dopiero wtedy przenosi ją do /etc/caddy/strony
i przeładowuje Caddy. Zła konfiguracja nie trafia do Caddy. Wynik każdej strony: /var/lib/planer-strony/<id>.json.
Instaluje go deploy/install.sh do /usr/local/lib/planer (kopia należy do roota, panel nie może jej zmienić).
"""
import json, os, re, shutil, stat, subprocess, sys, time

QUEUE = os.environ.get("STRONY_QUEUE", "/opt/planer/strony/oczekujace")
ACTIVE = os.environ.get("STRONY_ACTIVE", "/etc/caddy/strony")
STATUS = os.environ.get("STRONY_STATUS", "/var/lib/planer-strony")
CADDYFILE = os.environ.get("STRONY_CADDYFILE", "/etc/caddy/Caddyfile")
CADDY = shutil.which("caddy") or "/usr/bin/caddy"
RELOAD = os.environ.get("STRONY_RELOAD", "systemctl reload caddy")
ID = re.compile(r"^[a-z0-9]{1,32}$")
# jedyna dozwolona postać konfiguracji (taką generuje planer) - nic innego nie przejdzie
LINE = re.compile(r"^(#[^\n{}]*|[a-z0-9.-]+ \{|\tencode zstd gzip|\treverse_proxy 127\.0\.0\.1:\d{4,5}|"
                  r"\troot \* /opt/planer/strony/[a-z0-9]{1,32}/www|\ttry_files \{path\} \{path\}/ /index\.html|"
                  r"\tfile_server|\})$")


def status(sid, state, msg="", rev=None):
    os.makedirs(STATUS, exist_ok=True)
    p = os.path.join(STATUS, f"{sid}.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump({"state": state, "msg": msg[-1500:], "rev": rev, "at": time.time()}, f, ensure_ascii=False)
    os.chmod(tmp, 0o644)
    os.replace(tmp, p)


def read_request(path):
    """Czyta plik z kolejki bez podążania za dowiązaniami (kolejka należy do panelu, nie do roota)."""
    fd = os.open(path, os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0))
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_size > 20000:
            return None
        return os.read(fd, 20000).decode("utf-8", "strict")
    finally:
        os.close(fd)


def validate():
    r = subprocess.run([CADDY, "validate", "--config", CADDYFILE, "--adapter", "caddyfile"],
                       capture_output=True, text=True, timeout=120)
    return r.returncode == 0, (r.stderr or r.stdout).strip()


def main():
    os.makedirs(ACTIVE, exist_ok=True)
    changed = False
    try:
        names = sorted(os.listdir(QUEUE))
    except OSError:
        names = []
    for name in names:
        path = os.path.join(QUEUE, name)
        sid, _, kind = name.partition(".")
        if not ID.match(sid) or kind not in ("caddy", "usun"):
            continue
        try:
            body = read_request(path)
        except (OSError, UnicodeDecodeError):
            body = None
        try:
            os.remove(path)
        except OSError:
            pass
        active = os.path.join(ACTIVE, f"{sid}.caddy")
        if kind == "usun":
            for p in (active, os.path.join(STATUS, f"{sid}.json")):
                try:
                    os.remove(p)
                    changed = True
                except OSError:
                    pass
            continue
        rev = (re.findall(r"^# rev (\d+)$", body or "", re.M) or [None])[-1]
        rev = int(rev) if rev else None
        if body is None or not all(LINE.match(l) for l in body.rstrip("\n").split("\n")):
            status(sid, "error", "Nieprawidłowa konfiguracja strony - odrzucona.", rev)
            continue
        backup = None
        if os.path.exists(active):
            backup = active + ".bak"
            shutil.copy(active, backup)
        with open(active + ".tmp", "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(active + ".tmp", active)
        ok, out = validate()
        if ok:
            status(sid, "ok", "", rev)
            changed = True
        else:
            if backup:
                os.replace(backup, active)
            else:
                os.remove(active)
            err = [l for l in out.splitlines() if l.startswith("Error")] or out.splitlines()[-1:]
            status(sid, "error", "Caddy odrzucił konfigurację: " + " ".join(err), rev)
        if backup and os.path.exists(backup):
            os.remove(backup)
    if changed:
        r = subprocess.run(RELOAD.split(), capture_output=True, text=True)
        if r.returncode:
            print("Przeładowanie Caddy nieudane:", r.stderr, file=sys.stderr)
            sys.exit(1)


if __name__ == "__main__":
    main()
