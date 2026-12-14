"""Messages visitors leave with /msg. The site saves them; this file run by hand prints them, newest first.

    vercel env run -e production -- .venv/bin/python messages.py
"""
import datetime
import json
import os
import urllib.request

KEY = "ask:messages"
KEEP = 500
MAX_TEXT = 500


def _redis(*command):
    url, token = os.environ.get("KV_REST_API_URL"), os.environ.get("KV_REST_API_TOKEN")
    if not url or not token:
        raise RuntimeError("KV_REST_API_URL or KV_REST_API_TOKEN is not set")
    req = urllib.request.Request(url, data=json.dumps(command).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.load(resp)["result"]


def save(text: str) -> None:
    """Raises if the store did not take it, so the visitor is never told a lost message was saved."""
    at = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
    if not _redis("LPUSH", KEY, json.dumps({"at": at, "text": text}, ensure_ascii=False)):
        raise RuntimeError("the store did not save the message")
    _redis("LTRIM", KEY, 0, KEEP - 1)


def read() -> list[dict]:
    return [json.loads(x) for x in _redis("LRANGE", KEY, 0, -1)]


if __name__ == "__main__":
    found = read()
    for m in found:
        print(f"{m['at']}  {m['text']}")
    print(f"{len(found)} messages")
