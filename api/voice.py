"""POST /api/voice, body = a recording -> the transcript, the chatbot's answer, and the answer spoken.

The question goes through the same respond() as a typed one, so its limits and checks apply here too.
"""
import base64
import io
import json
import os
import pathlib
import sys
import wave
from http.server import BaseHTTPRequestHandler

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from api import chat
from voice.speak import speak
from voice.spoken import for_speech
from voice.transcribe import transcribe

MAX_BODY = 4 * 1024 * 1024                                        # Vercel refuses a body over 4.5 MB
MAX_SECONDS = 30
FORMATS = {"audio/webm": "webm", "video/webm": "webm", "audio/wav": "wav", "audio/x-wav": "wav", "audio/wave": "wav",
           "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/ogg": "ogg", "audio/mp4": "m4a", "audio/x-m4a": "m4a", "audio/flac": "flac"}
AGAIN = "I didn't catch that. Please try again, or type your question."
TOO_LONG = "Please keep a recording under 30 seconds."
NO_SPEECH = "I could not say this one out loud."


def _client():
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    from openrouter import OpenRouter
    return OpenRouter(api_key=key, timeout_ms=20_000)


def wav_seconds(raw: bytes) -> float:
    try:
        with wave.open(io.BytesIO(raw)) as w:
            return w.getnframes() / w.getframerate()
    except (wave.Error, EOFError, ZeroDivisionError):
        return 0.0                                                # not a readable WAV: the transcriber decides


def respond_voice(raw: bytes, content_type: str | None, origin: str | None, address: str) -> tuple[int, dict]:
    if not chat.allowed_origin(origin):
        return 403, {"answer": "This assistant only answers on joudbitar.com."}
    if len(raw) > MAX_BODY:
        return 413, {"answer": TOO_LONG}
    fmt = FORMATS.get((content_type or "").split(";")[0].strip().lower())
    if not fmt:
        return 415, {"answer": "I can't read that kind of recording. Please send webm, wav, mp3, ogg, m4a or flac."}
    if not raw:
        return 400, {"answer": AGAIN}
    if fmt == "wav" and wav_seconds(raw) > MAX_SECONDS:
        return 413, {"answer": TOO_LONG}
    if chat.too_many(address):                                    # before the first paid call; respond() does not count it again
        return 429, {"answer": "That is a lot of questions in one minute. Please wait a moment and ask again."}
    try:
        client = _client()
        heard = transcribe(client, raw, fmt)
    except Exception as e:  # noqa: BLE001  (the visitor sees one sentence, the log gets the type)
        print(f"transcription error: {type(e).__name__}", file=sys.stderr)
        if getattr(e, "status_code", None) in (400, 415, 422):    # the model could not read this recording
            heard = {"text": "", "cost": None, "audio_seconds": None}
        else:
            return 503, {"answer": chat.DOWN}
    if (heard["audio_seconds"] or 0) > MAX_SECONDS + 1:
        return 413, {"answer": TOO_LONG}
    transcript = (heard["text"] or "").strip()[:500]
    cost = {"stt": heard["cost"], "chat": 0, "tts": 0}
    if not transcript:
        return 200, {"transcript": "", "answer": AGAIN, "audio_b64": None, "tts_error": None, "cost": total(cost)}
    trace = {}
    question = json.dumps({"question": transcript, "colors": True}).encode()
    status, body = chat.respond(question, origin, address, trace=trace)
    if status != 200:
        return status, {"transcript": transcript, **body}
    cost["chat"] = trace.get("cost")
    audio, error = None, None
    try:
        said = speak(client, for_speech(body["answer"]))
        audio, cost["tts"] = base64.b64encode(said["audio"]).decode(), said["cost"]
    except Exception as e:  # noqa: BLE001  (the written answer is still good)
        print(f"speech error: {type(e).__name__}: {str(e)[:200]}", file=sys.stderr)
        error = NO_SPEECH
    return 200, {"transcript": transcript, **body, "audio_b64": audio, "tts_error": error, "cost": total(cost)}


def total(cost: dict) -> dict:
    return {**cost, "total": round(sum(c or 0 for c in cost.values()), 6)}


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError:
            length = 0
        raw = self.rfile.read(min(max(length, 0), MAX_BODY + 1))
        address = (self.headers.get("x-forwarded-for") or self.client_address[0]).split(",")[0].strip()
        status, body = respond_voice(raw, self.headers.get("Content-Type"), self.headers.get("Origin"), address)
        data = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)
