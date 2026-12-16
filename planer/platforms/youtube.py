"""YouTube (Shorts) przez YouTube Data API v3.

Sztuczka: jeśli godzina publikacji jest w przyszłości, film wysyłamy od razu jako
prywatny z ustawionym `publishAt` - YouTube sam go upubliczni o tej godzinie,
nawet gdy Twój komputer będzie wyłączony.
"""
import json
import os
import time
from urllib.parse import urlencode

import requests

NAME = "YouTube"
AUTH_URL = "https://accounts.google.com/o/oauth2/v2/auth"
TOKEN_URL = "https://oauth2.googleapis.com/token"
UPLOAD_URL = "https://www.googleapis.com/upload/youtube/v3/videos"
CHANNELS_URL = "https://www.googleapis.com/youtube/v3/channels"
SCOPES = "https://www.googleapis.com/auth/youtube.upload https://www.googleapis.com/auth/youtube.readonly"
# YouTube sam publikuje o czasie, więc wysyłamy wcześniej
UPLOADS_EARLY = True


def auth_url(acc, state):
    return AUTH_URL + "?" + urlencode({
        "client_id": acc["client_id"],
        "redirect_uri": acc["redirect_uri"],
        "response_type": "code",
        "scope": SCOPES,
        "access_type": "offline",
        "prompt": "consent",
        "include_granted_scopes": "true",
        "state": state,
    })


def _tokens(resp):
    data = resp.json()
    if resp.status_code != 200 or "access_token" not in data:
        raise RuntimeError(f"Google: {data.get('error_description') or data}")
    out = {"access_token": data["access_token"],
           "expires_at": time.time() + int(data.get("expires_in", 3600))}
    if data.get("refresh_token"):
        out["refresh_token"] = data["refresh_token"]
    return out


def exchange(acc, code):
    tok = _tokens(requests.post(TOKEN_URL, data={
        "code": code, "client_id": acc["client_id"], "client_secret": acc["client_secret"],
        "redirect_uri": acc["redirect_uri"], "grant_type": "authorization_code"}, timeout=30))
    try:
        r = requests.get(CHANNELS_URL, params={"part": "snippet", "mine": "true"},
                         headers={"Authorization": f"Bearer {tok['access_token']}"}, timeout=30)
        items = r.json().get("items") or []
        tok["account_name"] = items[0]["snippet"]["title"] if items else "kanał YouTube"
    except Exception:
        tok["account_name"] = "kanał YouTube"
    return tok


def refresh(acc):
    return _tokens(requests.post(TOKEN_URL, data={
        "client_id": acc["client_id"], "client_secret": acc["client_secret"],
        "refresh_token": acc["refresh_token"], "grant_type": "refresh_token"}, timeout=30))


def publish(token, post, publish_at_utc, scheduled):
    """Wysyła film. scheduled=True -> prywatny z publishAt (YouTube upubliczni sam)."""
    title = (post["title"] or "").strip() or os.path.splitext(post["file_name"])[0]
    if "#shorts" not in (title + (post["description"] or "")).lower():
        desc = (post["description"] or "").rstrip() + "\n\n#Shorts"
    else:
        desc = post["description"] or ""
    status = {"selfDeclaredMadeForKids": False}
    if scheduled:
        status["privacyStatus"] = "private"
        status["publishAt"] = publish_at_utc.strftime("%Y-%m-%dT%H:%M:%S.000Z")
    else:
        status["privacyStatus"] = "public"
    body = {"snippet": {"title": title[:100], "description": desc[:5000], "categoryId": "24"},
            "status": status}
    size = os.path.getsize(post["file_path"])
    init = requests.post(UPLOAD_URL, params={"uploadType": "resumable", "part": "snippet,status"},
                         headers={"Authorization": f"Bearer {token}",
                                  "Content-Type": "application/json; charset=UTF-8",
                                  "X-Upload-Content-Type": "video/*",
                                  "X-Upload-Content-Length": str(size)},
                         data=json.dumps(body), timeout=60)
    if init.status_code != 200 or "Location" not in init.headers:
        raise RuntimeError(f"YouTube (start wysyłania): {init.status_code} {init.text[:400]}")
    with open(post["file_path"], "rb") as f:
        up = requests.put(init.headers["Location"], data=f,
                          headers={"Authorization": f"Bearer {token}",
                                   "Content-Type": "video/*", "Content-Length": str(size)},
                          timeout=60 * 30)
    if up.status_code not in (200, 201):
        raise RuntimeError(f"YouTube (wysyłanie): {up.status_code} {up.text[:400]}")
    vid = up.json()["id"]
    note = "zaplanowany w YouTube" if scheduled else "opublikowany"
    return f"https://youtube.com/shorts/{vid}", note


def channel_uploads(token, limit=500):
    """Lista filmów z kanału (tytuł, data, widoczność) - do sprawdzenia, co już wyszło."""
    h = {"Authorization": f"Bearer {token}"}
    r = requests.get(CHANNELS_URL, params={"part": "contentDetails", "mine": "true"}, headers=h, timeout=30)
    r.raise_for_status()
    items = r.json().get("items") or []
    if not items:
        return []
    playlist = items[0]["contentDetails"]["relatedPlaylists"]["uploads"]
    out, page = [], None
    while len(out) < limit:
        params = {"part": "snippet,status", "playlistId": playlist, "maxResults": 50}
        if page:
            params["pageToken"] = page
        r = requests.get("https://www.googleapis.com/youtube/v3/playlistItems", params=params, headers=h, timeout=30)
        r.raise_for_status()
        data = r.json()
        for it in data.get("items", []):
            out.append({"title": it["snippet"]["title"], "published": it["snippet"].get("publishedAt"),
                        "privacy": (it.get("status") or {}).get("privacyStatus"),
                        "id": it["snippet"]["resourceId"].get("videoId")})
        page = data.get("nextPageToken")
        if not page:
            break
    return out
