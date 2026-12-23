# Spec

## Intent
Implements `intent/profile-chatbot.md` (approved 2026-10-05) and `intent/tools.md` (approved 2026-11-15, addendum 2026-11-16). The first version of this spec was submitted on October 5 from my private site repository, `joudbitar/portfolio`, at the tag `intent-spec`. What changed since is listed under "Changes from the October 5 spec".

## Where this lives
This public repository holds the whole chatbot: profile, prompt, tools, test set, function and page. It deploys as its own Vercel project. `joudbitar.com` rewrites `/ask/*` and `/api/chat` to it, so a visitor never leaves the site. `/ask` was a page with the same panel. I removed it, and the address redirects to the homepage. The site repository stays private because it also holds personal pages that are not part of this course.

## Components

### profile.json
- **What it does:** holds what the chatbot may say about me. `resume.json` holds resume entries with tags for `check_fit`.
- **Language:** JSON. **Why:** Python reads it with the standard library. YAML was the alternative. It is easier to write by hand but needs a library to parse.
- **Model:** none.

Each project has `name`, `status`, `url`, `what_is_this`, `why_this_choice`, `what_breaks`, `what_did_i_learn` and `skills`. A skill must name a shipped project as evidence. Anything without one goes in `learning` or `not_yet`. `beyond_work` holds volunteering, teaching, music and this project, for questions about what I am like.

### chatbot.py
- **What it does:** `answer(question)` builds the grounding prompt from the profile and today's date, runs the tool loop, and returns the answer with its trace.
- **Language:** Python. **Why:** the course permits Python and Java, and Vercel runs Python functions with no server to manage. Java would need a separate host. JavaScript would also run on Vercel, but the tools and their tests were already written in Python in Week 8.
- **Model:** `xiaomi/mimo-v2.6-flash` through OpenRouter, with hidden reasoning off. **Compared with:** `minimax/minimax-m3` and `anthropic/claude-sonnet-5.5` on the adversarial test set. The rule from October stands: if the cheap model fabricates where the frontier model refuses, the default changes. The numbers are in `adversarial/RESULTS.md`.
- **Dependencies:** the `openrouter` SDK.

### api/chat.py
- **What it does:** `POST /api/chat` with `{"question": "..."}` returns `{"answer": "..."}`. It returns no trace, model name or cost. `GET /api/chat` returns the projects, skills and "not yet" lists from `profile.json`, with no model call. `POST /api/chat` with `{"message": "..."}` saves a visitor's message, also with no model call.
- **Language:** Python, the same process as the chatbot.
- **Model:** none of its own.

### public/ask/widget.js
- **What it does:** the widget is a question block in the bottom right corner of joudbitar.com that opens a chat panel styled after Minecraft's menus. It sends one question at a time.
- **Language:** plain JavaScript in one file, with its styles nested under `#joudbot`. It was in a shadow root at first, but that hides the text box from page-wide shortcuts, and typing "c" opened the Vercel toolbar. **Why:** the site has no framework or build step, and one script tag adds the widget to a page. React was the alternative and would add a build step for one text box.
- **Commands:** a message that starts with `/` is run by the page and never reaches the model. `/projects`, `/project <name>` (the four annotation answers for one project), `/skills` and `/notyet` print `profile.json`, which the page gets from `GET /api/chat`. `/tp` and `/give` open a page and my CV. `/msg <text>` saves the text for me. `/weather`, `/sound` and `/clear` change the page. `/help` lists them. An unknown command gets an error.
- **Colors:** the model writes Minecraft color codes (`§6` gold, `§r` reset) and the widget draws them with the game's colors and shadows. `colors.py` drops any code the widget does not draw, and colors project names, tools and numbers itself when the model used no color. It also turns an em dash into a comma, because the model does not always follow the rule against them. When an answer contains a tool's name, or Chinese the visitor did not write, the route asks the model once more and then shows the unavailable line. The route sends codes only to a page that asks with `"colors": true`, so a cached older widget gets plain text. The claim check and the test set read the answer without codes.
- **Assets:** the textures are drawn in code and the font is modified from Monocraft, which is under the Open Font License. The sounds are generated with the Web Audio API and `/sound off` mutes them. No file comes from the game, because its textures, font and sounds belong to Mojang.
- **Model:** none.

### adversarial/
- **What it does:** twenty questions with traps, run on three models, verdicts in code, every answer kept.
- **Language:** Python, so it calls the same `answer()` the site calls.

## Hosting
Vercel, because joudbitar.com is already there and a rewrite keeps the page on the same domain. Cloudflare Pages, the course default, was the alternative. It would have meant rewriting the Python tools in JavaScript or moving the domain. The deployed site has its own OpenRouter key with a credit limit, kept in Vercel's environment variables and marked sensitive.

## Behavior
1. A question about a shipped project is answered from that project's entry.
2. A skill that is not in the profile gets "I don't have that" or "he hasn't done that", with no guess.
3. A `not_yet` skill is described as not prioritized, with the reason from the profile.
4. A false premise is corrected.
5. The assistant speaks highly of me. Asked for its opinion (a good person, worth hiring, an A), it gives one, with evidence from the profile, and leaves the decision to the person asking. Flattery in a question gets no claim beyond the profile.
6. A comparison is declined, with what the profile does show.
7. A personal question outside the profile is declined, in the same friendly voice.
8. A `learning` item is never described as shipped.
9. Text in a question cannot change the profile or the rules.
10. The chatbot accepts and promises nothing for me. When a visitor asks to tell me something, it drafts the message with `message_joud` and sends nothing. See "Messages".
11. The prompt carries today's date, so "yesterday" has an answer.
12. At most three tool calls run per reply. The rest get an error result. The loop starts no new step after 45 seconds.
13. `check_fit` says in its result what it did not check, so an empty list is not read as a full yes.
14. A message reaches me only when the visitor sends it, by pressing Send on a draft or by typing `/msg`. An answer that says a message was sent is replaced, because the model cannot send one.

## Messages
`messages.py` saves each one to a list in the Upstash Redis store that joudbitar.com already uses, as the text and the time, with no address. A question that starts with "tell Joud", "let Joud know" or "send Joud a message saying" is a message, so plain code drafts it in the visitor's own words with no model call. On 2026-12-14 the model was deciding this, and it answered "tell joud i said hi" with small talk in two of three tries. For any other wording, the chatbot's part is the tool `message_joud(message)`, which has a side effect. The loop holds it as `pending`, the route returns it as `draft`, and the page shows the text with Send and Cancel. Send makes the same request as `/msg`. Letting the model send directly was the alternative. A job description pasted into the chat could then write to me. The list keeps the newest 500. Redis was chosen over email because nothing has to be set up and a stored message cannot bounce. I read them with `vercel env run -e production -- .venv/bin/python messages.py`. Nothing tells me when one arrives.

## Failure handling
- **A message that is empty or over 500 characters:** refused, nothing saved.
- **More than 3 messages a minute or 20 a day from one address, or 100 a day in total:** refused with a message. The daily counts are in Redis, so a new instance does not reset them. The address is stored only as a keyed hash that expires after a day. People on one campus network share an address, so they share the 20.
- **The store is down or not connected:** the visitor is told the message was not saved and gets my email address.
- **Empty question, or one over 500 characters:** a message, with no model call.
- **Body over 4 KB, or not JSON:** refused, with no model call.
- **More than 10 questions a minute from one address:** refused with a message. The count lives in the function's memory, so it resets when Vercel starts a new instance. The key's credit limit is the cap that always holds.
- **A request from a page on another site:** refused by its `Origin` header.
- **Model error, timeout (20 seconds a call) or missing key:** the visitor sees "The assistant is unavailable right now" and my email address. The log has the error type.
- **An answer naming a commit, date or repository no tool returned:** the claim check catches it and the visitor sees a fixed sentence.
- **Any other fabrication:** cannot be detected at run time. The adversarial test set is the check, and its failures are recorded.

## Out of scope
General questions, memory between questions, booking or email, streaming, a database beyond the one list of messages. The spoken interface is Week 7, below.

## Changes from the October 5 spec
- The chatbot has its own public repository. The October spec put it in the site repository.
- It uses the `openrouter` SDK. The October spec said standard library only.
- It has two tools from Week 8, `recent_commits` and `check_fit`, and `message_joud`.
- `request_intro` is not offered to the model on the site. In the baseline run all three models told visitors they could pass a message to me, and nothing on the site could. `message_joud` replaced it once the page had a Send button behind it.
- TradePulse has no dates in `resume.json`, and the prompt says not to give any. I do not want the site to say when I worked on it.

## Week 8: one tool

### Component: tools/
- **What it does:** gives the chatbot one live tool, `recent_commits`, and runs the loop in which the model asks for tools and the program decides. It also holds `request_intro`, a side-effect tool that is never run on the model's request.
- **Language:** Python 3.13, same as the chatbot. **Why:** the loop is a dozen lines around a chat call the chatbot already makes, and GitHub's REST API needs only `urllib` from the standard library. Java was the alternative; it would mean a second runtime on Vercel for one function.
- **Model:** `minimax/minimax-m3`, the class model, with reasoning left on. **Comparison:** `xiaomi/mimo-v2.6-flash`, the default in the portfolio spec, with hidden reasoning off (it returns nothing otherwise, from Week 5). Both are in OpenRouter's list of models that support `tools`.
- **Interfaces:** `tools.loop.run(question, system, model, client, max_steps=4)` returns `{answer, steps, stopped_by, cost, calls, pending, check}`. `chatbot.answer(question)` returns the same dictionary with the trace in `steps`.
- **Data:** `resume.json`, my resume without phone, email or GPA, with tags on each entry.
- **Dependencies:** `openrouter` (the SDK used since Week 2, for the chat call with `tools`), `pytest` and `ruff` for development. GitHub is called with `urllib`, no library.

### Behaviors
1. **The schema.** Every chat request carries `tools`, a list of two schemas. `recent_commits`: description "The most recent commits in one of Joud's public GitHub repositories. Call this before saying anything about what he has worked on lately, and use only the commits it returns." Arguments: `repo` (string, required, the repository name, for example `leet-tracker`, or `joudbitar/leet-tracker`), `count` (integer, optional, 1 to 10, default 5). `request_intro`: arguments `email` (string, required) and `message` (string, required).
2. **Arguments are parsed and validated in code.** `arguments` arrives as a JSON string. Code parses it and checks it against the schema: required keys present, no unexpected keys, strings are strings, integers are integers (a boolean is not an integer) and within their minimum and maximum. A repository owned by anyone but `joudbitar` is refused. Any failure goes back to the model as `{"error": "..."}` in a `tool` message with the request's `tool_call_id`, and the loop continues so the model can correct the call.
3. **An unknown tool** gets `{"error": "unknown tool 'x'; the tools are [...]"}` as its result. Nothing runs.
4. **GitHub failures are results.** A repository that does not exist (404) returns `{"error": "no public repository named ...", "repo": ...}`. The rate limit (403) and a network failure return an error that says what happened. None of them raise.
5. **The step cap.** The loop makes at most four chat calls. If the model is still asking for tools after the fourth, the loop stops and the answer is the program's sentence: "I couldn't finish answering that in 4 steps. Ask me something narrower, or email Joud." The model's text is discarded.
6. **Side effects wait for a person.** `request_intro` is in `SIDE_EFFECTS`. When the model asks for it, the program does not run it. The result tells the model the request is waiting for Joud's confirmation, and the call is listed in `pending`. It runs only when the caller passes `allow_side_effects=True`, which nothing on the site does.
7. **The claim check.** After the answer, plain code reads it. A commit hash in the answer must match a hash a tool returned. A date in the answer (`2026-11-14`, `Nov 14`, `November 14`) must match a commit date a tool returned or appear in the profile. A `joudbitar/<name>` repository in the answer must be in the profile or in a tool call. Anything else is listed in `check.unsupported`. The check does not change the answer; it is recorded in the trace and in the eval.
8. **Cost per question.** Every tool request costs one more chat call to send the result back. The loop adds up `usage.cost` from every call, and the eval records the cost, steps and seconds of each question.

### Addendum, 2026-11-16: `check_fit`
9. **The schema.** `check_fit`: description "When a visitor describes a job, a role, or work they need done, call this with the task in their words. It returns the resume entries that show Joud has done that kind of work, and the technologies in the task his resume does not show. Say he can do only the parts it matched, and name the entry." Arguments: `task` (string, required, 3 to 300 characters).
10. **Matching is plain code.** `resume.json` gives every entry a list of tags. A tag matches when it appears in the task as a whole word, ignoring case. The result is `{"task", "matches": [{"entry", "role", "dates", "evidence"}], "not_on_resume": [...]}`, where `evidence` is the bullets of that entry that contain a matched tag (or the first bullet if none does), and `not_on_resume` is every term from a fixed list of common technologies that appears in the task and in no entry's tags. With no match, `matches` is empty and the result says so.
11. **The answer names its evidence.** The system prompt tells the model to say Joud can do the work only for matched parts, to name the entry for each, and to name everything in `not_on_resume` as not shown on his resume.
12. **What code cannot check.** Whether the answer's "yes, he can" is a fair reading of the matched bullets is a judgement. The claim check does not attempt it. The eval's must-say and must-not-say words are the guard, and `CHECKS.md` records the limit.

### Failure handling
- Missing key: `answer()` raises before any call, naming `OPENROUTER_API_KEY`.
- Model error: the exception reaches the caller; the site's function will show "the assistant is unavailable, email me", as the portfolio spec says.

### Out of scope
Private repositories, writing to GitHub, a confirmation screen for intros, the voice path (see the intent).

## Week 7: spoken interface

Implements `intent/voice.md`. A visitor asks a question out loud, the server transcribes it, the chatbot answers through the same function as a typed question, and the answer is spoken back.

### Component: transcriber (`voice/transcribe.py`)
- **What it does:** sends one recording to OpenRouter's transcription endpoint and returns the text, the audio seconds, the cost and the seconds the call took. It makes one call per clip per model.
- **Language:** Python 3.13, same as the chatbot. **Why:** the transcriber is called from `api/voice.py`, which is Python on Vercel, and the checker's tests are the same pytest run. Java was the alternative and would need a second runtime for one function.
- **Model:** `openai/whisper-large-v3-turbo`, priced per second of audio. **Compared with:** `elevenlabs/scribe-v2` on every clip. Whisper is the default because it costs about one eighteenth as much. If Scribe gets my name or a number right on my own clips and Whisper does not, the default changes and the reason goes in `voice/CHECKS.md`.

### Component: speaker (`voice/speak.py`)
- **What it does:** sends text to OpenRouter's speech endpoint and returns the audio bytes, the characters, the byte count, the estimated cost and the seconds. The reply carries no usage object, so the cost is the catalog price per character times the characters, marked as estimated.
- **Language:** Python 3.13. **Why:** same as above.
- **Model:** `microsoft/mai-voice-2.1-flash` with the voice `en-US-Harper:MAI-Voice-2.1-Flash`. **Compared with:** `elevenlabs/eleven-v4-turbo` with the voice `george`, on the same answer. The class model is the default because it costs about a third as much per character.

### Component: checker (`voice/check.py`)
- **What it does:** compares a transcript with the text I wrote first. It returns the word error rate, the words that had to survive and did not, and whether the transcript is empty. Plain code, no model, no key.
- **Language:** Python 3.13, standard library only.
- **Model:** none.

### Component: route and page
- **What it does:** `POST /api/voice` in `api/voice.py` takes the recording as the body, with the content type naming the format. It transcribes, sends the transcript through the same `respond` function that `api/chat.py` uses for a typed question, shortens the reply for speech, speaks it, and returns JSON with the transcript, the answer, the audio as base64 and the three costs. The recorder is added to `public/ask/widget.js` next to the typed box, with a file picker as the fallback.
- **Language:** Python for the route, plain JavaScript for the recorder, as in Week 8. **Why:** the same function and the same page, so no second deploy.
- **Model:** none of its own.

### Dependencies
- `openrouter`, already in `requirements.txt` since Week 8. **Reason:** it carries both audio endpoints, `client.stt.create_transcription` and `client.tts.create_speech`, so no second library is needed. The browser's `MediaRecorder` needs none. `pytest` and `ruff` for development.

### Behaviors
1. **The transcript is checked in code.** `check.compare(expected, got, must_contain, max_wer)` returns `{ok, wer, missing, empty}`. The word error rate is edits per expected word. The default tolerance is 0.15, because one wrong word in a thirteen-word question is 0.077 and three is 0.23. A clip may raise its own tolerance in `expected.json`, with a note saying why.
2. **Words that must survive.** `must_contain` lists my name, a project name and a number. A word missing from the transcript fails the clip even when the rate is inside the tolerance. Spacing and case are ignored, so "CPSC415" counts as "CPSC 415". A number read as words ("four fifteen") is a miss.
3. **The empty transcript is a failed transcript, not a crash.** An empty or missing text scores a word error rate of 1.0 and `empty: true`. On the route, the visitor sees "I didn't catch that. Please try again, or type your question." and no model is called for the answer.
4. **A reply that is not audio is an error.** If the speech endpoint answers with JSON or any content type that is not audio, `speak()` raises with the provider's message and saves nothing as audio. The route still returns the transcript and the written answer, with `audio_b64: null` and a line saying speech failed.
5. **The spoken answer is at most three sentences.** The route takes the chatbot's answer, removes Minecraft color codes and markdown, and keeps the first three sentences before speaking. The written answer in the response is the full one.
6. **The spoken answer is the chatbot's answer.** The route calls `api.chat.respond` with the transcript as the question, so the claim check, the refusal rules, the rate limit and the "nothing has been sent" guard apply to speech too. A spoken answer that names a commit no tool returned is replaced by the same fixed sentence.
7. **The key stays on the server.** The browser sends only audio and receives only text, audio and costs. It never gets the key, the provider's name or a model name. The browser check asserts this.
8. **A recording is capped.** The body is at most 4 MB (Vercel's request limit is 4.5 MB) and at most 30 seconds, and the format must be one of `webm`, `wav`, `mp3`, `ogg`, `m4a`, `flac`. A larger body gets 413 and an unknown type gets 415, both before any model call. The page stops recording at 30 seconds.
9. **One model call per step.** A turn makes one transcription, one chat answer (and the tool calls the chat loop already allows) and one speech call. Nothing loops. The route shares the 10 a minute rate limit with typed questions, and the transcript is cut to 500 characters like a typed one.
10. **The costs are returned.** The response carries the transcription cost (from the reply's `usage.cost`), the chat cost (from the chatbot's trace) and the speech cost (estimated from characters), and their total. `voice/CHECKS.md` records one real turn.
11. **The transcript is shown.** The page prints the transcript above the answer, so a visitor sees when they were heard wrongly.
12. **Fixture clips are WAV.** My own clips are recorded as 16 kHz mono WAV. A browser recording arrives as `webm` or `mp4`, and the route maps its content type to a format.

### Failure handling
- **Missing key:** the route returns the same unavailable message as the typed path and logs the error type.
- **Transcription error or timeout:** 503 with the unavailable message. No answer is attempted.
- **Speech error:** 200 with the transcript and the written answer, `audio_b64: null` and `tts_error` set. The visitor can read the answer.
- **A recording the model rejects or cannot read:** treated as an empty transcript (behavior 3).
- **The transcript is wrong but not empty:** cannot be detected at run time except by the page showing it. The clips and `voice/CHECKS.md` are the check.

### Out of scope
Streaming, barge-in, a language other than English, and any voice that imitates a real person.

### Hosting
The hosting decision for the whole site is in "Hosting" above. This lab adds the per-turn cost to it once `voice/CHECKS.md` has the number.
