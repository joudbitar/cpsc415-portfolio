"""No-key tests for the site's route: what it refuses, what it hides, and what the visitor sees when the model fails."""
import json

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


def test_another_site_is_refused(model):
    assert post({"question": "hi"}, origin="https://joudbitar.com.evil.example")[0] == 403 and model == []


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
