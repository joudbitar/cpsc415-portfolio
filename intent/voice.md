# Intent: a spoken interface for the profile chatbot

## Goal
A visitor to joudbitar.com can ask the chatbot a question out loud and hear the answer. The server transcribes the recording, the chatbot answers from the profile exactly as it does for a typed question, and the answer is spoken back. The transcript is model output and can be wrong in the places that matter to a recruiter, which are names and numbers. The program has to check it where code can, and show it to the visitor where code cannot.

## Who it is for
The same visitors as the chatbot: recruiters, founders and possible clients. Some of them are on a phone or walking, and speaking is easier than typing. A visitor who cannot use a microphone still has the typed box.

## How it works
The browser records a few seconds of audio and sends only the audio to `/api/voice`. The server transcribes it, sends the transcript through the same answer path as a typed question, shortens the answer to something that can be read aloud, speaks it, and returns the transcript, the answer, the audio and the three costs. The page shows the transcript before the answer, so a visitor can see when I was heard wrongly. The key stays on the server.

The spoken answer is the chatbot's answer. The rule against making things up applies to what is said aloud exactly as to what is typed.

## Constraints
- Python, the `openrouter` SDK, the same Vercel project as the chatbot. The key stays in Vercel's environment variables.
- Transcription: `openai/whisper-large-v3-turbo`, compared with `elevenlabs/scribe-v2`. Speech: `microsoft/mai-voice-2.1-flash`, compared with `elevenlabs/eleven-v4-turbo`.
- A transcript is checked by code against text I wrote before the model heard the clip. The checker is plain code with no key.
- At least two clips of my own voice. I write what I said into `expected.json` before any model hears them. No clip is synthesized in my voice.
- One transcription per clip and per model, one speech call per answer. No model call inside a loop of tests.
- Cap what the server accepts, because a visitor who holds the button down spends my credit.
- Week 7 was due November 9, and I did not submit it. The Moodle cutoff is December 23, 2026, 12:00 PM.

## Not in scope
- Streaming audio, or talking while the answer is playing.
- Remembering a visitor between questions.
- Cloning or imitating my voice.
- A language other than English, unless I record a clip in one.

## Success looks like
- Two clips of my own voice are transcribed on two models, and each line of `voice/CHECKS.md` has the word error rate, the missing words, the audio seconds, the cost and the seconds taken.
- Which model got "Joud", "Bitar" and "CPSC 415" right is written down, from my own listening.
- An empty transcript, and a reply that is not audio, are errors that the visitor reads, not crashes.
- A spoken answer is at most three sentences with no markdown and no color codes.
- One real turn through the browser costs about half a cent, and the three costs and their total are recorded.

## Open questions
- Whether the chatbot's answers need a separate short form for speech, or whether trimming to three sentences is enough.
- Whether the deployed site should offer the microphone at all, given the cost per visitor. The hosting decision uses the number from this lab.

**Approved by:** Joud Bitar, 2026-12-23
