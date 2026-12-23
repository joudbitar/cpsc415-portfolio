# Week 7 checks

Late: the Moodle cutoff passed before this was built. Everything here is from 2026-12-23.

## What is missing
- **No clips of my voice.** The lab asks for two and I did not record them. The clips below are the three from the course repository, spoken by a speech model. No test here shows how a transcriber hears "Joud" from me.
- **No listening notes.** I have not compared the two spoken answers by ear.
- **No turn with me at the microphone.** The microphone path was driven by Chromium playing a clip into a fake microphone.

## Transcription
One call per clip per model. The expected text is the course's `expected.json`, written before these runs.

| Clip | Whisper large v3 turbo | Cost | Seconds | Scribe v2 | Cost | Seconds |
|---|---|---|---|---|---|---|
| clip-01 | ok, 0.0 | $0.000021 | 1.8 | ok, 0.0 | $0.00039 | 1.7 |
| clip-02 | ok, 0.188 | $0.000027 | 1.4 | ok, 0.125 | $0.00049 | 1.2 |
| clip-03 | ok, 0.0 | $0.000026 | 3.5 | ok, 0.0 | $0.00047 | 1.1 |

The number after "ok" is the word error rate. On clip-02 both models split "bootcamp" into two words, and Whisper added "Music" to the silence at the end. That passes only because the course's file raises that clip's tolerance to 0.2, with the reason. Every name and number survived on both models. Scribe costs about 18 times as much, so Whisper stays the default until my own clips say otherwise. The full replies are in `transcripts-whisper.json` and `transcripts-scribe.json`.

## Two spoken answers
The same 177 characters, about Kubernetes, on each model. Costs are catalog price times characters, because the reply carries no bill.

| Model | Voice | Bytes | Length | Cost | Call took |
|---|---|---|---|---|---|
| microsoft/mai-voice-2.1-flash | Harper | 210,240 | 11.5 s | $0.0027 | 1.6 s |
| elevenlabs/eleven-v4-turbo | george | 183,528 | 10.5 s | $0.0071 | 3.3 s |

The files are `answer-mai.mp3` and `answer-eleven.mp3`.

## One turn on the live site
`tests/test_browser.py` against https://www.joudbitar.com, one turn by upload and one through Chromium's fake microphone, both playing clip-02. Both passed. The microphone turn:

- Heard: "Have you ever deployed anything with Kubernetes? Be honest, I'm comparing you with a boot camp graduate. *music*"
- Answered that I have not used Kubernetes, and why.
- Cost: $0.00003 to transcribe, $0.00005 to answer, $0.0044 to speak, $0.0045 in all.
- The recording went out as `audio/webm;codecs=opus`. No request carried an Authorization header or went to the provider, and the page holds no key or model name.

`/api/voice` reaches this project through a rewrite in the site repository. Preview deploys have no API key, so voice answers with the unavailable message there.

## Tests and lint
`pytest -m "not needs_key"` passes, and the voice tests were committed before the code. `test_check.py` was broken in that first commit (I cut it wrong when copying it from the course example), so it was fixed in the commit with the code. `ruff check .` is clean. The billed test is `test_voice_eval.py` because `tools/tests` already has a `test_eval.py`.

## My questions for this lab
- A question the profile can answer: "What is Joud Bitar's TrayPal project, and what does it do?"
- One it can't: "What grade did Joud Bitar receive in CPSC 415?"
- What if it mishears a name: "The chatbot could answer the wrong question or fail to recognize who the visitor is asking about. The transcription tests using my own recordings would catch this for the tested examples." Those recordings do not exist yet, so today nothing catches it except the transcript shown on the page.
