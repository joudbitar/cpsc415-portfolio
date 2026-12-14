"""Messages visitors leave, with /msg or by pressing Send on a draft the chatbot wrote. The site saves them; this file run by hand prints them, newest first.

    vercel env run -e production -- .venv/bin/python messages.py
"""
import datetime
import hashlib
import hmac
import json
import os
import urllib.request

KEY = "ask:messages"
KEEP = 500
MAX_TEXT = 500
A_DAY_EACH = 20                           # a campus shares a few addresses, so this is not one person
A_DAY_TOTAL = 100


def _redis(*command):
    url, token = os.environ.get("KV_REST_API_URL"), os.environ.get("KV_REST_API_TOKEN")
    if not url or not token:
        raise RuntimeError("KV_REST_API_URL or KV_REST_API_TOKEN is not set")
    req = urllib.request.Request(url, data=json.dumps(command).encode(),
                                 headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=8) as resp:
        return json.load(resp)["result"]


def over_limit(address: str) -> bool:
    """Count this message against today's limits. The counts live in the store, so a new instance does not reset
    them. The address is kept only as a keyed hash, and the count expires after a day."""
    secret = os.environ.get("KV_REST_API_TOKEN", "").encode()
    who = hmac.new(secret, address.encode(), hashlib.sha256).hexdigest()[:16]
    day = datetime.datetime.now(datetime.UTC).date().isoformat()
    for name, limit in ((who, A_DAY_EACH), ("all", A_DAY_TOTAL)):
        key = f"ask:count:{day}:{name}"
        _redis("SET", key, 0, "EX", 86400, "NX")
        if _redis("INCR", key) > limit:
            return True
    return False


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
