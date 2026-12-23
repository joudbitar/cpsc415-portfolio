"""The billed transcription eval. Skipped without OPENROUTER_API_KEY. One call per clip per model, about $0.002.

    .venv/bin/pytest voice/tests/test_voice_eval.py -s
"""
import os
import pathlib

import pytest

from voice.transcribe import DEFAULT_MODEL, transcribe_set

KEY = os.environ.get("OPENROUTER_API_KEY")
pytestmark = [pytest.mark.needs_key, pytest.mark.skipif(not KEY, reason="OPENROUTER_API_KEY not set")]
CLIPS = pathlib.Path(__file__).resolve().parents[1] / "clips" / "expected.json"


@pytest.mark.parametrize("model", [DEFAULT_MODEL, "elevenlabs/scribe-v2"])
def test_every_clip_survives_transcription(model):
    from openrouter import OpenRouter
    results = transcribe_set(OpenRouter(api_key=KEY), CLIPS, model)
    print(results)
    assert [r["file"] for r in results if not r["check"]["ok"]] == []
