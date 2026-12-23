# Project conventions

## What this repository is
The AI-enabled profile site for CPSC 415: the chatbot behind the question block on joudbitar.com, its profile, tools, test set and widget. It started as the Week 8 lab. The rest of joudbitar.com is in the private repository `joudbitar/portfolio`, which rewrites `/ask/*` and `/api/chat` here. `/ask` itself redirects to the homepage.

## Commands
```
.venv/bin/pytest -m "not needs_key"                 # no-key tests
.venv/bin/pytest                                    # all tests (eval needs OPENROUTER_API_KEY)
.venv/bin/python chatbot.py "What has Joud pushed to leet-tracker lately?"
.venv/bin/python -m tools.eval                      # the billed tool eval, about a cent
.venv/bin/python -m adversarial.run --label final   # the billed adversarial set, about 20 cents with Sonnet
URL=https://www.joudbitar.com/ .venv/bin/pytest tests/test_browser.py   # the live site, one question
.venv/bin/ruff check .
vercel env run -e production -- .venv/bin/python messages.py               # read what visitors left with /msg
```

## Working rules
- Write or update `intent/` and `spec.md` before code. Get `plan.md` approved before implementing.
- Never commit `.env` or `.claude/settings.local.json`. No API key in the repository.
- Week 8: the chatbot's tools live in tools/. Stages assigned: intent, spec,
  plan, tests.
- Week 7: the spoken interface lives in voice/. Stages assigned: intent, spec,
  plan, tests. Transcription and speech calls are billed: one transcription per clip
  and model, one speech call per answer, never a model call inside a loop of tests.
  Fixture clips are WAV; expected.json is written by a person before the model
  hears it. The spoken answer is the chatbot's answer, so the refuse-to-fabricate
  rule applies to what is said aloud exactly as to what is typed.
- Code changes go through a pull request reviewed against REVIEW.md.
- Joud writes the four-question annotations himself. Do not draft them in his name.
- The model never runs anything. Every tool request is validated and run (or
  refused) by our code; every problem goes back to the model as a result, not
  an exception. Tools with side effects are never run on the model's request
  alone. The loop has a step cap.
- No model call inside a test that runs without a key; the billed eval is
  separate and skipped when OPENROUTER_API_KEY is unset.

## Common mistakes
Add to this list as they happen.
- A forbidden phrase in the eval ("has been sent") matched an answer that said "nothing has been sent". Forbidden phrases name the claim with its subject ("I sent", "has been sent to Joud").
- The chatbot offered to pass messages to Joud, because a tool it could see was called `request_intro`. Do not show the model a tool the site cannot carry out. `message_joud` is shown because the page has a Send button that carries it out.
