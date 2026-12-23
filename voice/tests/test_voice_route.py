"""No-key tests for POST /api/voice. The transcriber, the chatbot and the speaker are fakes (Week 7, behaviors 3 to 11)."""
import http.client
import http.server
import io
import json
import threading
import wave

import pytest

from api import chat
from api import voice as route

SITE = "https://www.joudbitar.com"
ANSWER = {"answer": "§6TrayPal§r is one. Two. Three. Four.", "stopped_by": "answer", "calls": [], "cost": 0.0001, "steps": [],
          "check": {"supported": True, "unsupported": []}, "pending": []}


class Rejected(Exception):
    status_code = 400


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    seen = {"stt": [], "chat": [], "tts": [], "text": "What is TrayPal?", "seconds": 3.0}
    chat._recent.clear()
    monkeypatch.setattr(route, "_client", lambda: None)

    def hear(client, audio, fmt):
        seen["stt"].append(fmt)
        return {"text": seen["text"], "audio_seconds": seen["seconds"], "cost": 0.0002, "seconds": 0.5}

    def say(client, text):
        seen["tts"].append(text)
        return {"audio": b"ID3", "cost": 0.003, "seconds": 0.5}

    monkeypatch.setattr(route, "transcribe", hear)
    monkeypatch.setattr(route, "speak", say)
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: seen["chat"].append(q) or ANSWER)
    return seen


def post(raw=b"audio", ctype="audio/webm;codecs=opus", origin=SITE, address="1.1.1.1"):
    return route.respond_voice(raw, ctype, origin, address)


def wav(seconds):
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(8000)
        w.writeframes(b"\0\0" * 8000 * seconds)
    return out.getvalue()


def test_a_turn_returns_the_transcript_the_full_answer_the_audio_and_the_costs(fakes):
    status, body = post()
    assert status == 200 and body["transcript"] == "What is TrayPal?"
    assert "Four." in body["answer"] and fakes["tts"] == ["TrayPal is one. Two. Three."]
    assert body["audio_b64"] == "SUQz" and body["tts_error"] is None
    assert body["cost"] == {"stt": 0.0002, "chat": 0.0001, "tts": 0.003, "total": 0.0033}


@pytest.mark.parametrize("text", ["", "   ", None])
def test_an_empty_transcript_asks_again_and_calls_nothing_else(text, fakes):
    fakes["text"] = text
    status, body = post()
    assert status == 200 and body["answer"] == route.AGAIN and body["audio_b64"] is None
    assert fakes["chat"] == [] and fakes["tts"] == []


def test_a_recording_the_model_rejects_is_an_empty_transcript(monkeypatch, fakes):
    def reject(*a):
        raise Rejected("bad audio")
    monkeypatch.setattr(route, "transcribe", reject)
    assert post()[1]["answer"] == route.AGAIN and fakes["chat"] == []


def test_a_transcription_outage_is_503_without_detail(monkeypatch, fakes):
    def down(*a):
        raise RuntimeError("OPENROUTER_API_KEY sk-or-secret")
    monkeypatch.setattr(route, "transcribe", down)
    assert post() == (503, {"answer": chat.DOWN}) and fakes["chat"] == []


@pytest.mark.parametrize(("raw", "ctype", "origin", "status"), [
    (b"x" * (5 * 1024 * 1024), "audio/webm", SITE, 413), (b"x", "text/html", SITE, 415), (b"x", None, SITE, 415),
    (b"x", "audio/webm", "https://evil.example", 403), (b"", "audio/webm", SITE, 400)])
def test_refused_before_any_model_call(raw, ctype, origin, status, fakes):
    assert post(raw, ctype, origin)[0] == status and fakes["stt"] == []


def test_a_wav_over_30_seconds_never_reaches_a_model(fakes):
    assert post(wav(31), "audio/wav")[0] == 413 and fakes["stt"] == []
    assert post(wav(2), "audio/wav")[0] == 200


def test_another_format_over_30_seconds_stops_after_transcription(fakes):
    fakes["seconds"] = 61.0
    assert post()[0] == 413 and fakes["chat"] == []


def test_a_speech_failure_keeps_the_written_answer(monkeypatch):
    def fail(*a):
        raise RuntimeError("provider said microsoft/mai-voice is down")
    monkeypatch.setattr(route, "speak", fail)
    status, body = post()
    assert status == 200 and "TrayPal" in body["answer"] and body["audio_b64"] is None
    assert body["tts_error"] == route.NO_SPEECH and "microsoft" not in json.dumps(body)


def test_speech_and_typing_share_one_limit(fakes):
    typed = json.dumps({"question": "hi"}).encode()
    assert [chat.respond(typed, SITE, "1.1.1.1")[0] for _ in range(6)] == [200] * 6
    assert [post()[0] for _ in range(5)] == [200] * 4 + [429] and len(fakes["stt"]) == 4


def test_a_long_transcript_is_cut_like_a_typed_question(fakes):
    fakes["text"] = "word " * 300
    assert post()[0] == 200 and len(fakes["chat"][0]) <= 500


def test_an_unsupported_claim_is_not_spoken(monkeypatch, fakes):
    bad = {**ANSWER, "answer": "He pushed deadbee1.", "check": {"supported": False, "unsupported": ["commit"]}}
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: bad)
    assert post()[1]["answer"] == chat.UNSUPPORTED and "deadbee1" not in fakes["tts"][0]


def test_no_provider_or_model_name_in_the_response():
    assert not any(w in json.dumps(post()[1]).lower() for w in ("openrouter", "whisper", "mai-voice", "mimo", "sk-or"))


def test_the_handler_over_http():
    server = http.server.HTTPServer(("127.0.0.1", 0), route.handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        c.request("POST", "/api/voice", b"audio", {"Origin": SITE, "Content-Type": "audio/mp4"})
        r = c.getresponse()
        assert r.status == 200 and json.loads(r.read())["transcript"] == "What is TrayPal?"
    finally:
        server.shutdown()
