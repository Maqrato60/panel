"""TikTok przez Content Posting API (Direct Post).

TikTok nie ma planowania w API, więc planer wysyła film dokładnie o ustawionej
godzinie - komputer z planerem musi wtedy być włączony.
"""
import os
import time
from urllib.parse import urlencode

import requests

NAME = "TikTok"
AUTH_URL = "https://www.tiktok.com/v2/auth/authorize/"
TOKEN_URL = "https://open.tiktokapis.com/v2/oauth/token/"
API = "https://open.tiktokapis.com/v2"
SCOPES = "user.info.basic,video.publish,video.upload"
UPLOADS_EARLY = False

MB = 1024 * 1024


def auth_url(acc, state):
    return AUTH_URL + "?" + urlencode({
        "client_key": acc["client_id"],
        "scope": SCOPES,
        "response_type": "code",
        "redirect_uri": acc["redirect_uri"],
        "state": state,
    })


def _tokens(resp):
    data = resp.json()
    if resp.status_code != 200 or "access_token" not in data:
        raise RuntimeError(f"TikTok: {data.get('error_description') or data}")
    return {"access_token": data["access_token"],
            "refresh_token": data.get("refresh_token"),
            "expires_at": time.time() + int(data.get("expires_in", 86400))}


def exchange(acc, code):
    tok = _tokens(requests.post(TOKEN_URL, data={
        "client_key": acc["client_id"], "client_secret": acc["client_secret"],
        "code": code, "grant_type": "authorization_code", "redirect_uri": acc["redirect_uri"]},
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30))
    try:
        r = requests.get(API + "/user/info/", params={"fields": "display_name"},
                         headers={"Authorization": f"Bearer {tok['access_token']}"}, timeout=30)
        tok["account_name"] = r.json()["data"]["user"]["display_name"]
    except Exception:
        tok["account_name"] = "konto TikTok"
    return tok


def refresh(acc):
    return _tokens(requests.post(TOKEN_URL, data={
        "client_key": acc["client_id"], "client_secret": acc["client_secret"],
        "grant_type": "refresh_token", "refresh_token": acc["refresh_token"]},
        headers={"Content-Type": "application/x-www-form-urlencoded"}, timeout=30))


def _post(token, path, payload):
    r = requests.post(API + path, json=payload, timeout=60,
                      headers={"Authorization": f"Bearer {token}",
                               "Content-Type": "application/json; charset=UTF-8"})
    data = r.json()
    err = (data.get("error") or {})
    if r.status_code != 200 or err.get("code") not in (None, "ok"):
        raise RuntimeError(f"TikTok {path}: {err.get('code')} {err.get('message') or r.text[:300]}")
    return data.get("data") or {}


def _chunks(size):
    # Zasady TikToka: kawałki 5-64 MB, ostatni do 128 MB; plik < 64 MB idzie w całości.
    if size <= 64 * MB:
        return size, 1
    chunk = 10 * MB
    return chunk, size // chunk


def publish(token, post, publish_at_utc, scheduled):
    creator = _post(token, "/post/publish/creator_info/query/", {})
    options = creator.get("privacy_level_options") or ["SELF_ONLY"]
    privacy = "PUBLIC_TO_EVERYONE" if "PUBLIC_TO_EVERYONE" in options else options[0]
    caption = " ".join(x for x in [(post["title"] or "").strip(), (post["description"] or "").strip()] if x)
    size = os.path.getsize(post["file_path"])
    chunk, count = _chunks(size)
    init = _post(token, "/post/publish/video/init/", {
        "post_info": {"title": caption[:2200], "privacy_level": privacy,
                      "disable_duet": False, "disable_comment": False, "disable_stitch": False,
                      "video_cover_timestamp_ms": 1000},
        "source_info": {"source": "FILE_UPLOAD", "video_size": size,
                        "chunk_size": chunk, "total_chunk_count": count},
    })
    upload_url, publish_id = init["upload_url"], init["publish_id"]
    with open(post["file_path"], "rb") as f:
        for i in range(count):
            start = i * chunk
            end = size - 1 if i == count - 1 else start + chunk - 1
            f.seek(start)
            part = f.read(end - start + 1)
            r = requests.put(upload_url, data=part, timeout=60 * 10, headers={
                "Content-Type": "video/mp4", "Content-Length": str(len(part)),
                "Content-Range": f"bytes {start}-{end}/{size}"})
            if r.status_code not in (200, 201, 206):
                raise RuntimeError(f"TikTok (wysyłanie kawałka {i + 1}/{count}): {r.status_code} {r.text[:300]}")
    # Poczekaj chwilę na przetworzenie, żeby pokazać wynik
    status = "PROCESSING"
    for _ in range(20):
        time.sleep(6)
        try:
            st = _post(token, "/post/publish/status/fetch/", {"publish_id": publish_id})
        except RuntimeError:
            break
        status = st.get("status", status)
        if status in ("PUBLISH_COMPLETE", "FAILED"):
            if status == "FAILED":
                raise RuntimeError(f"TikTok odrzucił film: {st.get('fail_reason')}")
            break
    note = "opublikowany" if privacy == "PUBLIC_TO_EVERYONE" else \
        f"wysłany jako {privacy} (aplikacja TikTok bez audytu może tylko prywatnie)"
    if status != "PUBLISH_COMPLETE":
        note += f" - status: {status}"
    return "https://www.tiktok.com/", note
