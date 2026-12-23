"""Audio in, text out, through OpenRouter's transcription endpoint (spec.md, Week 7).

    .venv/bin/python -m voice.transcribe --set voice/clips/expected.json --out voice/transcripts-whisper.json
    .venv/bin/python -m voice.transcribe --set voice/clips/expected.json --model elevenlabs/scribe-v2 --out voice/transcripts-scribe.json

Needs OPENROUTER_API_KEY. One billed call per clip.
"""
import argparse
import base64
import json
import os
import pathlib
import sys
import time

from voice.check import compare

DEFAULT_MODEL = "openai/whisper-large-v3-turbo"


def transcribe(client, audio: bytes, fmt: str, model: str = DEFAULT_MODEL) -> dict:
    started = time.monotonic()
    r = client.stt.create_transcription(model=model, input_audio={"data": base64.b64encode(audio).decode(), "format": fmt})
    return {"text": r.text, "model": model, "audio_seconds": r.usage.seconds if r.usage else None,
            "cost": r.usage.cost if r.usage else None, "seconds": round(time.monotonic() - started, 1)}


def transcribe_set(client, expected: pathlib.Path, model: str = DEFAULT_MODEL) -> list[dict]:
    """Every clip in expected.json once, checked against the text written before the model heard it."""
    results = []
    for clip in json.loads(expected.read_text()):
        path = expected.parent / clip["file"]
        r = transcribe(client, path.read_bytes(), path.suffix[1:], model)
        results.append({"file": clip["file"], **r,
                        "check": compare(clip["text"], r["text"], clip.get("must_contain"), clip.get("max_wer", 0.15))})
    return results


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--set", type=pathlib.Path, required=True)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set; nothing was billed.")
    from openrouter import OpenRouter
    results = transcribe_set(OpenRouter(api_key=key), a.set, a.model)
    a.out.write_text(json.dumps(results, indent=2) + "\n")
    for r in results:
        print(r["file"], r["check"], r["audio_seconds"], r["cost"], r["seconds"], repr(r["text"]))


if __name__ == "__main__":
    main()
