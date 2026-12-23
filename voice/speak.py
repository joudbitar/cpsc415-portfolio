"""Text in, audio out, through OpenRouter's speech endpoint (spec.md, Week 7).

    .venv/bin/python -m voice.speak "Hello from CPSC 415." --out hello.mp3          # needs OPENROUTER_API_KEY
    .venv/bin/python -m voice.speak "Hello." --model elevenlabs/eleven-v4-turbo --voice george --out hello-11.mp3

The reply is audio bytes with no usage object, so the cost is the catalog price per character times the characters.
"""
import argparse
import os
import pathlib
import sys
import time

DEFAULT_MODEL = "microsoft/mai-voice-2.1-flash"
DEFAULT_VOICE = "en-US-Harper:MAI-Voice-2.1-Flash"
PER_CHARACTER = {"microsoft/mai-voice-2.1-flash": 0.000015, "elevenlabs/eleven-v4-turbo": 0.00004}   # catalog, 2026-12-23


def speak(client, text: str, model: str = DEFAULT_MODEL, voice: str = DEFAULT_VOICE) -> dict:
    """One speech call. Raises when the reply is not audio, so an error body is never saved or played as sound."""
    started = time.monotonic()
    reply = client.tts.create_speech(model=model, input=text, voice=voice, response_format="mp3")
    data = reply.read()
    ctype = reply.headers.get("content-type", "")
    if not ctype.startswith("audio/") or not data:
        raise RuntimeError(f"expected audio, got {ctype or 'no content type'}: {data[:300].decode(errors='replace')}")
    price = PER_CHARACTER.get(model)
    return {"audio": data, "model": model, "voice": voice, "chars": len(text), "bytes": len(data),
            "seconds": round(time.monotonic() - started, 1),
            "cost": None if price is None else round(price * len(text), 6), "cost_is_estimate": True}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("text")
    ap.add_argument("--out", type=pathlib.Path, default=pathlib.Path("speech.mp3"))
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--voice", default=DEFAULT_VOICE)
    a = ap.parse_args()
    key = os.environ.get("OPENROUTER_API_KEY")
    if not key:
        sys.exit("OPENROUTER_API_KEY is not set; nothing was billed.")
    from openrouter import OpenRouter
    r = speak(OpenRouter(api_key=key), a.text, a.model, a.voice)
    a.out.write_bytes(r.pop("audio"))
    print(a.out, r)


if __name__ == "__main__":
    main()
