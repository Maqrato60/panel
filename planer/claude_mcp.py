"""Wtyczka MCP: łączy Claude (Desktop / Code na tym komputerze) z planerem.

Konfiguracja gotowa do wklejenia jest w planerze, zakładka „Łącznik”.
Zmienne: PLANER_URL (domyślnie http://127.0.0.1:5000), PLANER_TOKEN (klucz API z zakładki Łącznik).
Nie wymaga dodatkowych bibliotek poza `requests` (jest w requirements.txt).
"""
import json
import os
import sys

import requests

URL = os.environ.get("PLANER_URL", "http://127.0.0.1:5000").rstrip("/")
TOKEN = os.environ.get("PLANER_TOKEN", "")

TOOLS = [
    {"name": "planer_status",
     "description": "Stan planera: podłączone platformy, strefa czasowa, ostatnie sprawdzenie kolejki.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "planer_list",
     "description": "Lista zaplanowanych i ostatnio wysłanych filmów.",
     "inputSchema": {"type": "object", "properties": {}}},
    {"name": "planer_schedule",
     "description": "Zaplanuj film z dysku tego komputera na wybraną godzinę (czas lokalny planera).",
     "inputSchema": {"type": "object", "required": ["path", "title", "publish_at"], "properties": {
         "path": {"type": "string", "description": "Pełna ścieżka do pliku mp4/mov/webm/m4v"},
         "title": {"type": "string", "description": "Tytuł (do 100 znaków)"},
         "description": {"type": "string", "description": "Opis z hasztagami"},
         "publish_at": {"type": "string", "description": "RRRR-MM-DDTGG:MM, np. 2026-12-19T18:00, albo 'now'"},
         "platforms": {"type": "array", "items": {"type": "string", "enum": ["youtube", "tiktok"]},
                       "description": "Domyślnie wszystkie podłączone"}}}},
    {"name": "planer_sync",
     "description": "Sprawdź teraz kolejkę na GitHubie (łącznik) i zaplanuj nowe wpisy.",
     "inputSchema": {"type": "object", "properties": {}}},
]


def api(method, path, **kw):
    r = requests.request(method, URL + path, headers={"Authorization": f"Bearer {TOKEN}"}, timeout=600, **kw)
    try:
        data = r.json()
    except ValueError:
        data = {"error": r.text[:500]}
    if r.status_code >= 400:
        raise RuntimeError(data.get("error") or f"HTTP {r.status_code}")
    return data


def call(name, args):
    if name == "planer_status":
        return api("GET", "/api/status")
    if name == "planer_list":
        return api("GET", "/api/posts")
    if name == "planer_sync":
        return api("POST", "/api/sync")
    if name == "planer_schedule":
        path = os.path.expanduser(args["path"])
        if not os.path.isfile(path):
            raise RuntimeError(f"Nie ma pliku: {path}")
        with open(path, "rb") as f:
            return api("POST", "/api/posts", files={"video": (os.path.basename(path), f)}, data={
                "title": args.get("title", ""), "description": args.get("description", ""),
                "publish_at": args.get("publish_at", ""), "platforms": ",".join(args.get("platforms") or [])})
    raise RuntimeError(f"Nieznane narzędzie: {name}")


def reply(mid, result=None, error=None):
    msg = {"jsonrpc": "2.0", "id": mid}
    if error:
        msg["error"] = error
    else:
        msg["result"] = result
    sys.stdout.write(json.dumps(msg, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def main():
    for line in sys.stdin:
        line = line.strip()
        if not line:
            continue
        try:
            req = json.loads(line)
        except ValueError:
            continue
        mid, method = req.get("id"), req.get("method")
        if mid is None:          # powiadomienia (np. notifications/initialized)
            continue
        if method == "initialize":
            reply(mid, {"protocolVersion": req.get("params", {}).get("protocolVersion", "2024-11-05"),
                        "capabilities": {"tools": {}},
                        "serverInfo": {"name": "planer", "version": "1.0"}})
        elif method == "tools/list":
            reply(mid, {"tools": TOOLS})
        elif method == "tools/call":
            p = req.get("params", {})
            try:
                out = call(p.get("name"), p.get("arguments") or {})
                reply(mid, {"content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}]})
            except Exception as e:  # noqa: BLE001
                reply(mid, {"content": [{"type": "text", "text": f"Błąd: {e}"}], "isError": True})
        elif method == "ping":
            reply(mid, {})
        else:
            reply(mid, error={"code": -32601, "message": f"Nieznana metoda: {method}"})


if __name__ == "__main__":
    main()
