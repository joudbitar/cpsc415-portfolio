# cpsc415-portfolio

An AI assistant for my portfolio site that answers one question, should we work together? It answers from a profile, my resume and my public GitHub commits, and says so when they don't cover something. It runs behind the question block on [joudbitar.com](https://www.joudbitar.com) and at [joudbitar.com/ask](https://www.joudbitar.com/ask).

This is my individual portfolio for CPSC 415. It grew out of the Week 8 lab, and the rest of the site is in a private repository.

## Run it

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt -r requirements-dev.txt
.venv/bin/pytest -m "not needs_key"                    # no key, under a second
export OPENROUTER_API_KEY=...
.venv/bin/python chatbot.py "What is TrayPal?"
.venv/bin/python -m adversarial.run --label final      # twenty trap questions, three models, about 16 cents
```

## Where things are

`profile.json` and `resume.json` hold everything the assistant may say. `chatbot.py` has the grounding prompt. `tools/` has the tool loop, the two tools and the claim check. `api/chat.py` is the function Vercel runs, and `public/ask/` is the widget and the page.

The trap questions are in `adversarial/cases.py`, and `adversarial/RESULTS.md` has the scores, what the checks got wrong and what is still open. `CHECKS.md` has the hosting checks. The intent, spec and plan are in `intent/`, `spec.md` and `plan.md`.
