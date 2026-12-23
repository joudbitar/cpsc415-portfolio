"""POST /api/chat {"question": "..."} -> {"answer": "..."}, or {"message": "..."} to leave Joud a message.
The key stays here, in Vercel's environment."""
import collections
import json
import os
import pathlib
import re
import sys
import time
from http.server import BaseHTTPRequestHandler
from urllib.parse import urlsplit

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import chatbot
import colors
import messages

ORIGINS = {"joudbitar.com", "www.joudbitar.com"}
MAX_BODY = 4096
PER_MINUTE = 10
MESSAGES_PER_MINUTE = 3
DOWN = f"The assistant is unavailable right now. You can write to Joud at {chatbot.EMAIL}."
UNSUPPORTED = ("I drafted an answer that named a commit, a date or a repository I could not find in Joud's record, "
               "so I am not showing it. Try asking about one project by name.")
# The model can only draft. An answer that says the message went out is replaced.
SENT = re.compile(r"\bi(?:'ve| have)? (?:just |already |now )?(?:sent|passed|forwarded|delivered|relayed|saved)\b"
                  r"|\b(?:your|the|this) (?:message|note) (?:has been|was|is) (?:now )?(?:sent|passed|forwarded|delivered|relayed|saved)\b",
                  re.IGNORECASE)
# ... and so is one that points to a draft when there is none.
NO_DRAFT = re.compile(r"\b(?:press|hit|click|tap) (?:on )?send\b|\bdraft(?:'s| is)? (?:ready|up|done)\b|\b(?:here's|here is) (?:the|your) draft\b", re.IGNORECASE)
READY = "Here is your message. It goes to Joud when you press Send."
NOTHING_SENT = 'Nothing has been sent to Joud. Ask me again with your whole message, starting with "Tell Joud".'
_recent = collections.defaultdict(collections.deque)      # address -> times; lives as long as this instance


def too_many(address: str, now: float | None = None, limit: int = PER_MINUTE) -> bool:
    now = now or time.time()
    if len(_recent) > 5000:
        _recent.clear()
    seen = _recent[address]
    while seen and now - seen[0] > 60:
        seen.popleft()
    if len(seen) >= limit:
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


def leave(text, address: str) -> tuple[int, dict]:
    """Save a visitor's message. No model is involved."""
    text = text.strip() if isinstance(text, str) else ""
    if not text or len(text) > messages.MAX_TEXT:
        return 400, {"answer": f"A message needs 1 to {messages.MAX_TEXT} characters."}
    if too_many(f"message {address}", limit=MESSAGES_PER_MINUTE):
        return 429, {"answer": "That is a lot of messages in one minute. Please wait a moment."}
    try:
        if messages.over_limit(address):
            return 429, {"answer": f"That is the limit for messages today. You can write to Joud at {chatbot.EMAIL}."}
        messages.save(text)
    except Exception as e:  # noqa: BLE001  (the visitor must know it was not saved, the log gets the type)
        print(f"message error: {type(e).__name__}", file=sys.stderr)
        return 503, {"answer": f"Your message was not saved. You can write to Joud at {chatbot.EMAIL}."}
    return 200, {"answer": "Saved for Joud. Leave your email in a message if you want a reply."}


TOOLS = ("check_fit", "recent_commits", "message_joud")
CHINESE = re.compile(r"[\u4e00-\u9fff]")
EAST_ASIAN = re.compile(r"[\u3040-\u30ff\u4e00-\u9fff]|chinese|mandarin|cantonese|japanese", re.IGNORECASE)
RETRY_WITHIN = 20                                                # seconds; one answer can take 65 and the function stops at 90


def garbled(question: str, answer: str) -> str | None:
    """A slip that is worth asking again for: the tool call typed as the answer, or Chinese the visitor did not bring up."""
    if any(tool in answer and tool not in question for tool in TOOLS):
        return "tool call"
    if CHINESE.search(answer) and not EAST_ASIAN.search(question):
        return "chinese"
    return None


def ask(question: str) -> dict:
    started = time.monotonic()
    r = chatbot.answer(question)
    log(r)
    if garbled(question, r["answer"] or "") and time.monotonic() - started < RETRY_WITHIN:
        r = chatbot.answer(question)
        log(r)
    if garbled(question, r["answer"] or "") == "tool call":
        raise RuntimeError("tool call in the answer")
    return r


def log(r: dict) -> None:
    print(json.dumps({"stopped_by": r["stopped_by"], "calls": r["calls"], "cost": r["cost"], "check": r["check"]}))


def respond(raw: bytes, origin: str | None, address: str, trace: dict | None = None) -> tuple[int, dict]:
    """The voice route passes a trace. It has counted the visitor already, and it wants the cost back."""
    if not allowed_origin(origin):
        return 403, {"answer": "This assistant only answers on joudbitar.com."}
    if len(raw) > MAX_BODY:
        return 413, {"answer": "Please ask in 500 characters or fewer."}
    try:
        body = json.loads(raw)
        if isinstance(body, dict) and "message" in body:
            return leave(body["message"], address)
        question = body["question"]
        if not isinstance(question, str):
            raise TypeError("question must be a string")
    except (ValueError, KeyError, TypeError):
        return 400, {"answer": "Please send a question."}
    if trace is None and too_many(address):
        return 429, {"answer": "That is a lot of questions in one minute. Please wait a moment and ask again."}
    try:
        r = ask(question)
    except Exception as e:  # noqa: BLE001  (the visitor sees one sentence, the log gets the type)
        print(f"chat error: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        return 503, {"answer": DOWN}
    if trace is not None:
        trace["cost"] = r["cost"]
    if r["stopped_by"] == "rejected":
        return 400, {"answer": r["answer"]}
    if not r["answer"] and not r["pending"]:
        return 503, {"answer": DOWN}
    # A page that cached the widget from before the colors does not ask for them, and would show the codes as text.
    tidy = colors.tidy(r["answer"])
    words = colors.plain(tidy)
    shown = colors.tint(colors.clean(tidy), chatbot.PROFILE) if body.get("colors") is True else words
    draft = next((p["arguments"]["message"].strip() for p in r["pending"] if p["tool"] == "message_joud"), None)
    if draft and "§" not in question:                            # a section sign the visitor typed is theirs
        draft = colors.plain(draft)
    claims_sent = SENT.search(words.replace("\u2019", "'")) is not None
    if draft:
        ok = r["check"]["supported"] and r["stopped_by"] == "answer" and not claims_sent
        return 200, {"answer": shown if ok else READY, "draft": draft}
    if claims_sent or NO_DRAFT.search(words.replace("\u2019", "'")):
        return 200, {"answer": NOTHING_SENT}
    return 200, {"answer": shown if r["check"]["supported"] else UNSUPPORTED}


def record() -> dict:
    """What the page's /projects, /project, /skills and /notyet commands print. All of it is public already."""
    p = chatbot.PROFILE
    shown = ("name", "status", "url", "what_is_this", "why_this_choice", "what_breaks", "what_did_i_learn")
    return {"projects": [{k: x[k] for k in shown if k in x} for x in p["projects"]],
            "skills": p["skills"], "not_yet": p["not_yet"]}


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
