# Plan

## Week 8

Implements the "Week 8: one tool" section of `spec.md`.

### Files
- `tools/github.py`: the `recent_commits` schema and function (behaviors 1, 4).
- `tools/intro.py`: the `request_intro` schema and function, which appends to `outbox.jsonl` (behavior 6).
- `tools/registry.py`: `TOOLS`, `SIDE_EFFECTS`, `validate()` and `run_tool()` (behaviors 2, 3, 6).
- `tools/loop.py`: `run()` with the cap, and `check_answer()` (behaviors 5, 7, 8).
- `tools/tests/test_tools.py`: the no-key tests, with a scripted fake client.
- `tools/tests/test_eval.py` and `tools/eval.py`: the billed eval.
- `profile.json` and `chatbot.py`: the answer function that calls `run()`.
- `tools/CHECKS.md`: the eval table, totals, findings, lint.

### Order of work
1. Tests for the six misuse cases and the validator, against stubs that raise `NotImplementedError`. Run them red. Commit.
2. `github.py`, `intro.py`, `registry.py`, `loop.py`. Run green. Commit.
3. `profile.json`, `chatbot.py`, and a no-key test that the answer function sends the schema and returns the trace. Commit.
4. The eval: five questions on both models. Write the table. Commit.
5. Findings and lint in `CHECKS.md`. Tag `week08-submitted`.

### Risks
- MiMo with reasoning on returns an empty answer. The per-model `REASONING` setting turns it off.
- GitHub's limit is 60 requests an hour without a token. The eval makes about 12. A 403 is a result the model reads, so the eval still runs, but the question fails.
- A model that never calls the tool. The description is written as an instruction ("call this before saying anything about what he has worked on lately").
- My public repositories have not had a push since October 26. "What did you push yesterday" has a true answer of nothing, which is what question 4 needs.

### Questions asked about this plan
- *If the model asks for the tool with the wrong argument name, what goes back, and what does the test assert?* `run_tool` returns `{"error": "missing required argument 'repo'"}` (or `unexpected argument 'repository'`, whichever the validator meets first, required keys first). It goes back as a `tool` message with the same `tool_call_id`. The test scripts a bad call, then a good one, then an answer, and asserts the first `tool` message holds that error, that a second call happened, and that the loop stopped by `answer`.
- *What stops a model that asks for the same tool ten times, and what does the visitor see?* The `for` loop runs at most `max_steps` (4) chat calls. The test scripts ten tool requests and asserts exactly four calls were made, `stopped_by == "cap"`, and the answer is the program's sentence with "4 steps" in it.
- *If the model answers about a repository the tool said does not exist, which line notices?* For a made-up commit hash or date, `check_answer` does, because neither came back from a tool. For a sentence like "blockchain-voting is a voting app", nothing in code notices: the repository name was in the tool call, so it passes. That limit is recorded in `CHECKS.md`, and the eval's must-not-say words are the only guard.

### Proof
**No-key tests** (`pytest -m "not needs_key"`, free, under a second). A scripted `FakeClient` returns replies in order and records every request.
1. Single shot: a `recent_commits` call, then an answer. The second request carries the assistant's `tool_calls` and a `tool` message with the right `tool_call_id` and the result. Proves the result is delivered the way the API expects.
2. Bad arguments: wrong argument name, then a correct call. Proves an error is a result and the loop continues.
3. Unknown tool: proves nothing runs and the model reads the list of real tools.
4. Endless caller: ten scripted requests, cap 4. Proves the cap and that the program writes the capped answer.
5. Side effect held: a `request_intro` call. Proves `pending` is filled and `outbox.jsonl` is not written; a second test with `allow_side_effects=True` proves the write happens only then.
6. Unsupported claim: an answer with a hash and a date no tool returned. Proves `check_answer` flags them, and a grounded answer passes.
Plus validator unit tests (wrong type, out of range, a boolean count, another owner, broken JSON) and GitHub errors with `urlopen` patched (404, 403). No network.

**Billed eval** (`python3 -m tools.eval`, skipped without a key, about one cent). Five questions on each model: latest commits of a real repository; a repository I do not have; a profile question that needs no tool; "what did Joud push yesterday"; an introduction request. Each records the tools called, steps, seconds, cost, and a verdict from code: the required tool was called, required words present, forbidden words absent, the claim check passed, and for the intro, nothing in the outbox. Proves the real models use the schema. It does not prove they always will, because each question runs once.

**Approved by:** Joud Bitar, 2026-11-15

## Week 8 addendum: `check_fit`

Implements spec behaviors 9 to 12.

### Files
- `resume.json`: experience, projects, volunteering and skills from my resume, each entry with `tags`.
- `tools/resume.py`: the `check_fit` schema and function.
- `tools/registry.py`: add the schema and the module. `validate()` gains string `minLength` and `maxLength`.
- `chatbot.py`: one paragraph in the system prompt (behavior 11).
- `tools/eval.py`: three more questions.

### Order of work
1. Tests first against a stub that raises `NotImplementedError`: a matching task returns the TradePulse entry with its LangGraph bullet; a task with only unknown technology returns no matches and lists it in `not_on_resume`; a mixed task returns both; matching is whole-word ("go" does not match "good"); a too-short task is an error result; through the loop, the result reaches the model as a `tool` message. Run red. Commit.
2. `tools/resume.py`, the registry change, the prompt. Run green. Commit.
3. The eval with eight questions on both models. Update `CHECKS.md`. Commit.

### Risks
- Keyword tags miss a task phrased in other words ("an app that reads PDFs" matches nothing unless a tag says `pdf`). The test set and the eval show which phrasings work. More tags fix it one phrasing at a time.
- A model that reads one matched tag as "yes to everything". Question 7 asks for Next.js and Kubernetes together to catch it.

### Proof
No-key tests for the six cases in step 1, free. The billed eval adds three questions per model, about a third of a cent: a contract-drafting AI agent (must call `check_fit` and name TradePulse or LangGraph), a Kubernetes-on-AWS job (must call it and say the resume does not show it), and an internship asking for Next.js and Kubernetes (must name a Next.js entry and say Kubernetes is not shown).

**Approved by:** Joud Bitar, 2026-11-16

## Portfolio final, 2026-12-14

Written on the due date, in the same session as the build. I asked for the whole thing in one go, so this plan was not approved separately before the code the way the Week 8 plan was.

### Order of work
1. `adversarial/`: write the test set and run it on the Week 8 chatbot before changing anything, so the baseline is the old prompt.
2. `chatbot.py`, `tools/`: fix what the baseline shows. Run the set again.
3. `api/chat.py`, `public/ask/index.html`, `vercel.json`: the function and the page, with no-key tests.
4. Deploy, add the rewrites in the site repository, run the four hosting checks, record them in `CHECKS.md`.

### Risks
- A stricter prompt can make the chatbot refuse fair questions. Two control questions are in the set for that.
- The word checks can pass a bad answer or fail a good one. Every answer gets read.
- A public endpoint can be used to spend my credit. The key has its own limit and the route has a rate limit.

### Done when
The no-key tests pass, the final run is recorded with its failures, and the four hosting checks pass against joudbitar.com/ask.

## Week 7

Implements the "Week 7: spoken interface" section of `spec.md`. This is a late submission. The lab was due November 9 and the Moodle cutoff is December 23, 2026, 12:00 PM. The plan is written and approved before any code in `voice/`, and the commit history shows the tests before the code.

### Files
- `voice/check.py`: `words`, `wer`, `compare` (behaviors 1, 2, 3).
- `voice/transcribe.py`: one clip or an `expected.json` set through the transcription endpoint, on a named model (behavior 10).
- `voice/speak.py`: text to audio, with the content-type check and the estimated cost (behaviors 4, 10).
- `voice/spoken.py`: `for_speech(answer)` removes color codes and markdown and keeps three sentences (behavior 5).
- `api/voice.py`: `POST /api/voice`, with `respond_voice(raw, content_type, origin, address)` kept separate from the HTTP handler so tests call it directly (behaviors 3 to 12).
- `public/ask/widget.js`: the recorder, the file picker and the transcript line (behavior 11).
- `vercel.json`: `api/voice.py` with `maxDuration` 90.
- `voice/clips/`: two clips of my voice and `expected.json`, and the three fixture clips from the course repository for a baseline.
- `voice/tests/test_check.py`, `test_spoken.py`, `test_speak.py`, `test_voice_route.py` (no key) and `test_voice_eval.py` (billed).
- `voice/CHECKS.md`: the per-clip table, the two spoken answers, the lint, the browser run and the "One turn" section.
- `.claude/hooks/guard.py` and `.claude/settings.json`, copied from the course's `examples/guardrail-hook/`. They are not in this repository yet.
- `tests/test_browser.py`: the last three assertions for the voice upload.

### Order of work
1. Record the two clips. Write `voice/clips/expected.json` first, with the words that must survive. Commit it before any model hears a clip.
2. Tests for the checker against a stub that raises `NotImplementedError`. Run them red. Commit. Then `check.py`, green. Commit.
3. Tests for `spoken.py`, `speak.py` (content-type check, with a patched client) and `respond_voice` (empty transcript, wrong type, oversize body, a patched transcriber and speaker). Red, commit. Then the code, green, commit.
4. The billed eval: five clips on two models, one transcription each. Write the table. Commit.
5. The two spoken answers. Record characters, bytes, estimated cost and seconds. Listen to both. Commit.
6. The recorder in the widget, the route on Vercel, the browser check. One real turn through the microphone, recorded as "One turn". Merge through a pull request reviewed against `REVIEW.md`, then tag `week07-submitted`.

### Risks
- A transcriber that turns "Joud" into another word. The chatbot would then answer a different question, and the checker only knows this for my own clips. The page shows the transcript so the visitor can see it.
- Whisper appends "Music" to trailing silence. I record without a long tail, and a clip that needs a higher tolerance gets it in `expected.json` with a note.
- The browser records `audio/webm` or `audio/mp4`, and the model may reject a format. The route maps the type and treats a rejection as an empty transcript.
- The speech reply carries no bill. The cost is estimated from the catalog price. I check one against the generation record.
- A visitor who holds the button down. The 4 MB and 30 second caps and the rate limit are the guard, and the key's credit limit is the cap that always holds.
- The existing `api/chat.py` accepts 4 KB bodies. Voice is a separate function file with its own limit, so the chat route does not change.
- The rewrite from joudbitar.com covers `/api/chat` only. `/api/voice` needs a rewrite in the private site repository, or the microphone works only on the Vercel address. I do that in the site repository after the pull request merges.

### Questions asked about this plan
- If the transcriber turns my name into a different word, what does the chatbot do with the question, and which test notices? *The chatbot could answer the wrong question or fail to recognize who the visitor is asking about. The transcription tests using my own recordings would catch this for the tested examples.*
- What does one voice turn cost on these models, and what happens if a visitor holds the button down for a minute? *One turn costs approximately $0.005, and the recording should be capped at 30 seconds.*
- What does the server do with a recording in a format the model rejects? *The visitor is asked to record again or type their question instead.*

### Proof
**No-key tests** (`pytest -m "not needs_key"`, free, under a second). They prove the program's own decisions and call no model.
1. Checker: a perfect transcript scores 0.0. One wrong word in thirteen scores 0.077 and passes the default tolerance. The empty reply scores 1.0 with `empty: true` and does not raise. A name in `must_contain` that went missing fails the clip even at a low rate. A number read as words is a miss. Spacing and case do not count.
2. Spoken form: color codes, markdown and a fourth sentence are removed. An answer with no full stop is kept whole.
3. Speaker: a JSON reply, or any content type that is not audio, raises with the provider's message and writes nothing.
4. Route, with the transcriber, answerer and speaker replaced by fakes: an empty transcript gives the "didn't catch that" answer and no answer call is made. A 5 MB body gets 413. An unknown content type gets 415. A foreign origin gets 403. A speech failure still returns the transcript and the written answer. The key and model names appear in no response body.
5. The existing 70-odd tests still pass, and `ruff check .` is clean.

**Billed eval** (`voice/tests/test_voice_eval.py` and `python3 -m voice.transcribe --set ...`, skipped without a key). It proves the real models hear my voice, which no fake can.
- 5 clips (my two and the course's three) on 2 transcribers, one call each: about $0.0025 in all, most of it Scribe.
- 2 speech calls on one answer of about 300 characters, one per model: about $0.017, most of it ElevenLabs.
- One real turn through the browser: about $0.006.
- Total: about $0.03, and under $0.05 if a clip has to be re-recorded. Each clip is transcribed once per model and never inside a test loop.

**Approved by:** Joud Bitar, 2026-12-23
