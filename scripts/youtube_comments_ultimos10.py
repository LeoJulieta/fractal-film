#!/usr/bin/env python3
"""Lee los ultimos 10 comentarios publicados del canal Daily Info Trend (YouTube Data API v3).

Solo lectura. No modifica nada. Uso: python scripts/youtube_comments_ultimos10.py
"""
import json
import sys
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KEY_FILE = ROOT / ".keys" / "youtube.key"
CHANNEL_ID = "UCaoWCpHRMff22BFMLg146cw"
API = "https://www.googleapis.com/youtube/v3/"
MAX_VIDEOS = 15
MAX_COMMENTS_PER_VIDEO = 100


def fail(msg):
    print("ERROR:", msg)
    sys.exit(1)


def api(path, **params):
    if not KEY_FILE.exists():
        fail("no existe .keys/youtube.key")
    key = KEY_FILE.read_text(encoding="utf-8").strip()
    if not key:
        fail("youtube.key vacio")
    params["key"] = key
    url = API + path + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "fractal-film/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        fail(f"HTTP {e.code} en {path}: {body[:400]}")
    except urllib.error.URLError as e:
        fail(f"red: {e.reason}")


def main():
    uploads = "UU" + CHANNEL_ID[2:]
    videos = []
    token = None
    while len(videos) < MAX_VIDEOS:
        params = {"part": "contentDetails", "playlistId": uploads, "maxResults": 50}
        if token:
            params["pageToken"] = token
        d = api("playlistItems", **params)
        for it in d.get("items", []):
            videos.append(it["contentDetails"]["videoId"])
        token = d.get("nextPageToken")
        if not token:
            break

    comments = []
    counts = {}
    for vid in videos[:5]:
        d = api("videos", part="status", id=vid)
        items = d.get("items", [])
        disabled = items[0]["status"].get("commentsDisabled") if items else None
        print(f"VIDEO {vid} commentsDisabled={disabled}")
    for vid in videos[:MAX_VIDEOS]:
        token = None
        local = 0
        while True:
            params = {
                "part": "snippet",
                "videoId": vid,
                "maxResults": MAX_COMMENTS_PER_VIDEO,
                "order": "time",
            }
            if token:
                params["pageToken"] = token
            d = api("commentThreads", **params)
            for it in d.get("items", []):
                sn = it["snippet"]["topLevelComment"]["snippet"]
                comments.append(
                    {
                        "videoId": vid,
                        "author": sn.get("authorDisplayName", ""),
                        "text": sn.get("textDisplay", ""),
                        "published": sn.get("publishedAt", ""),
                        "likes": sn.get("likeCount", 0),
                        "replyCount": sn.get("totalReplyCount", 0),
                    }
                )
                local += 1
            counts[vid] = local
            token = d.get("nextPageToken")
            if not token:
                break

    comments.sort(key=lambda c: c["published"], reverse=True)
    last10 = comments[:10]
    print(json.dumps(last10, ensure_ascii=False, indent=1))
    print("\nPOR_VIDEO=" + json.dumps(counts, ensure_ascii=False))
    print(f"\nTOTAL_LEIDOS={len(comments)} VIDEOS={len(videos)}")


if __name__ == "__main__":
    main()