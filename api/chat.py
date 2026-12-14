"""POST /api/chat {"question": "..."} -> {"answer": "..."}. The key stays here, in Vercel's environment."""
import collections
import json
import os
import pathlib
import sys
import time
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import chatbot

ORIGINS = {"joudbitar.com", "www.joudbitar.com"}
MAX_BODY = 4096
PER_MINUTE = 10
DOWN = f"The assistant is unavailable right now. You can write to Joud at {chatbot.EMAIL}."
UNSUPPORTED = ("I drafted an answer that named a commit, a date or a repository I could not find in Joud's record, "
               "so I am not showing it. Try asking about one project by name.")
_recent = collections.defaultdict(collections.deque)      # address -> times; lives as long as this instance


def too_many(address: str, now: float | None = None) -> bool:
    now = now or time.time()
    if len(_recent) > 5000:
        _recent.clear()
    seen = _recent[address]
    while seen and now - seen[0] > 60:
        seen.popleft()
    if len(seen) >= PER_MINUTE:
        return True
    seen.append(now)
    return False


def allowed_origin(origin: str | None) -> bool:
    """A browser sends Origin on every POST. A script can fake it or leave it out; the rate limit and the key's
    credit limit are what stop a script."""
    if not origin:
        return True
    try:
        host = urlsplit(origin).hostname
    except ValueError:
        return False
    ours = {os.environ.get("VERCEL_URL"), os.environ.get("VERCEL_PROJECT_PRODUCTION_URL")} | ORIGINS
    return host is not None and host in ours


def respond(raw: bytes, origin: str | None, address: str) -> tuple[int, dict]:
    if not allowed_origin(origin):
        return 403, {"answer": "This assistant only answers on joudbitar.com."}
    if len(raw) > MAX_BODY:
        return 413, {"answer": "Please ask in 500 characters or fewer."}
    try:
        question = json.loads(raw)["question"]
        if not isinstance(question, str):
            raise TypeError("question must be a string")
    except (ValueError, KeyError, TypeError):
        return 400, {"answer": "Please send a question."}
    if too_many(address):
        return 429, {"answer": "That is a lot of questions in one minute. Please wait a moment and ask again."}
    try:
        r = chatbot.answer(question)
    except Exception as e:  # noqa: BLE001  (the visitor sees one sentence, the log gets the type)
        print(f"chat error: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        return 503, {"answer": DOWN}
    print(json.dumps({"stopped_by": r["stopped_by"], "calls": r["calls"], "cost": r["cost"], "check": r["check"]}))
    if r["stopped_by"] == "rejected":
        return 400, {"answer": r["answer"]}
    if not r["answer"]:
        return 503, {"answer": DOWN}
    return 200, {"answer": r["answer"] if r["check"]["supported"] else UNSUPPORTED}


def record() -> dict:
    """What the page's /projects, /skills, /learning and /notyet commands print. All of it is public already."""
    p = chatbot.PROFILE
    return {"projects": [{k: x[k] for k in ("name", "status", "url")} for x in p["projects"]],
            "skills": p["skills"], "learning": p["learning"], "not_yet": p["not_yet"]}


class handler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.reply(200, record())

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(min(max(length, 0), MAX_BODY + 1))
        address = (self.headers.get("x-forwarded-for") or self.client_address[0]).split(",")[0].strip()
        status, body = respond(raw, self.headers.get("Origin"), address)
        self.reply(status, body)

    def reply(self, status: int, body: dict):
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass
