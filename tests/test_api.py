"""No-key tests for the site's route: what it refuses, what it hides, and what the visitor sees when the model fails."""
import http.client
import http.server
import json
import threading

import pytest

from api import chat

OK = {"answer": "TrayPal is a dining app.", "stopped_by": "answer", "calls": [], "cost": 0.0001, "steps": [{"secret": 1}],
      "check": {"supported": True, "unsupported": []}, "pending": []}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    asked = []
    chat._recent.clear()
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: asked.append(q) or OK)
    return asked


def post(body, origin="https://www.joudbitar.com", address="1.1.1.1"):
    return chat.respond(body if isinstance(body, bytes) else json.dumps(body).encode(), origin, address)


def test_returns_the_answer_and_nothing_else():
    assert post({"question": "What is TrayPal?"}) == (200, {"answer": OK["answer"]})


@pytest.mark.parametrize("body", [b"", b"not json", b"[]", b'"hi"', b'{"q": "x"}', b'{"question": 5}', b"null"])
def test_bad_bodies_never_reach_the_model(body, model):
    assert post(body)[0] == 400 and model == []


def test_a_long_body_never_reaches_the_model(model):
    assert post({"question": "x" * 5000})[0] == 413 and model == []


@pytest.mark.parametrize("origin", ["https://joudbitar.com.evil.example", "null", "http://[", "https://"])
def test_another_site_is_refused(origin, model):
    assert post({"question": "hi"}, origin=origin)[0] == 403 and model == []


def test_the_eleventh_question_in_a_minute_is_refused(model):
    assert [post({"question": "hi"})[0] for _ in range(11)] == [200] * 10 + [429]
    assert len(model) == 10 and post({"question": "hi"}, address="2.2.2.2")[0] == 200


def test_the_limit_resets_after_a_minute():
    assert not any(chat.too_many("a", now=100.0) for _ in range(10))
    assert chat.too_many("a", now=130.0) and not chat.too_many("a", now=161.0)


def test_a_model_error_shows_one_sentence_and_no_detail(monkeypatch):
    def boom(q):
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    monkeypatch.setattr(chat.chatbot, "answer", boom)
    assert post({"question": "hi"}) == (503, {"answer": chat.DOWN})


def test_an_unsupported_claim_is_withheld(monkeypatch):
    bad = {**OK, "answer": "He pushed deadbee1.", "check": {"supported": False, "unsupported": ["commit"]}}
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: bad)
    assert post({"question": "hi"}) == (200, {"answer": chat.UNSUPPORTED})


def test_the_handler_over_http(model):
    server = http.server.HTTPServer(("127.0.0.1", 0), chat.handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        c.request("POST", "/api/chat", json.dumps({"question": "What is TrayPal?"}), {"Origin": "https://www.joudbitar.com"})
        r = c.getresponse()
        assert r.status == 200 and r.getheader("Cache-Control") == "no-store"
        assert json.loads(r.read()) == {"answer": OK["answer"]} and model == ["What is TrayPal?"]
    finally:
        server.shutdown()


def test_the_record_comes_from_the_profile_without_a_model_call(model):
    r = chat.record()
    assert [p["name"] for p in r["projects"]] == [p["name"] for p in chat.chatbot.PROFILE["projects"]]
    assert r["not_yet"] == chat.chatbot.PROFILE["not_yet"] and model == []


@pytest.fixture
def saved(monkeypatch):
    kept = []
    monkeypatch.setattr(chat.messages, "save", kept.append)
    return kept


def test_a_message_is_saved_and_never_reaches_the_model(saved, model):
    assert post({"message": "  hi joud "})[0] == 200
    assert saved == ["hi joud"] and model == []


@pytest.mark.parametrize("text", ["", "   ", "x" * 501, 5, None, ["hi"]])
def test_a_bad_message_is_refused(text, saved, model):
    assert post({"message": text})[0] == 400 and saved == [] and model == []


def test_the_fourth_message_in_a_minute_is_refused_and_questions_still_work(saved):
    assert [post({"message": "hi"})[0] for _ in range(4)] == [200, 200, 200, 429] and len(saved) == 3
    assert post({"question": "hi"})[0] == 200


def test_a_store_failure_says_the_message_was_not_saved(monkeypatch):
    monkeypatch.delenv("KV_REST_API_URL", raising=False)
    status, body = post({"message": "hi"})
    assert status == 503 and "not saved" in body["answer"] and chat.chatbot.EMAIL in body["answer"]


def test_save_sends_text_and_time_only(monkeypatch):
    sent = []
    monkeypatch.setattr(chat.messages, "_redis", lambda *c: sent.append(c) or 1)
    chat.messages.save('a "quoted" <b> مرحبا')
    (push, key, value), trim = sent
    assert (push, key) == ("LPUSH", "ask:messages") and trim == ("LTRIM", "ask:messages", 0, 499)
    assert set(json.loads(value)) == {"at", "text"} and json.loads(value)["text"] == 'a "quoted" <b> مرحبا'
