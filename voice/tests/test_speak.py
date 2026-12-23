"""No-key tests for the speaker: what it refuses, and the estimated cost (Week 7, behavior 4)."""
from types import SimpleNamespace

import pytest

from voice.speak import DEFAULT_MODEL, speak


def client(ctype, data=b"ID3"):
    reply = SimpleNamespace(headers={"content-type": ctype}, read=lambda: data)
    return SimpleNamespace(tts=SimpleNamespace(create_speech=lambda **k: reply))


def test_audio_comes_back_with_its_estimated_cost():
    r = speak(client("audio/mpeg"), "x" * 100)
    assert r["audio"] == b"ID3" and r["chars"] == 100 and r["model"] == DEFAULT_MODEL
    assert r["cost"] == pytest.approx(0.0015) and r["cost_is_estimate"]


@pytest.mark.parametrize("ctype", ["application/json", "text/html", ""])
def test_a_reply_that_is_not_audio_raises_with_the_message(ctype):
    with pytest.raises(RuntimeError, match="voice not found"):
        speak(client(ctype, b'{"error": "voice not found"}'), "hi")


def test_an_empty_reply_is_not_audio():
    with pytest.raises(RuntimeError):
        speak(client("audio/mpeg", b""), "hi")
