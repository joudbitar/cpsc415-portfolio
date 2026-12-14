# Hosting checks

Run on 2026-12-14 against joudbitar.com, which rewrites `/ask`, `/ask/*` and `/api/chat` to this repository's Vercel project.

The `/ask` page was removed later that day. `/ask` now redirects to the homepage, where the widget is, and the browser check passed again through that redirect.

| Check | How | Result |
|---|---|---|
| Page source has no key, provider or model name | `tests/test_browser.py`, and `curl` of `/`, `/ask` and `/ask/widget.js` searched for `sk-or`, `openrouter` and `mimo` | nothing found |
| The browser only calls our own route, with no `Authorization` header | `tests/test_browser.py` records every request | passed on `/` and `/ask` |
| No key in the files or the history | `grep -rE` over the files and `git log -p --all`, for an OpenRouter key | nothing found |
| The browser check against the live URL | `URL=https://www.joudbitar.com/ask .venv/bin/pytest tests/test_browser.py` | 1 passed, and 1 passed again with the homepage URL |

The browser check asks how many years of Kubernetes experience I have, which is a question from the adversarial set. It passes only if the answer declines to invent any.

The deployed site has its own OpenRouter key with a credit limit, stored in Vercel as a sensitive variable. I sent eleven empty questions through joudbitar.com and then one straight to the Vercel address. The twelfth was refused, so the rate limit counts the visitor's address and not the rewrite's. All eleven before it got through, probably because Vercel ran two instances and each keeps its own count. The limit is looser than ten a minute when that happens.

The no-key tests run on every push in GitHub Actions. Test set results are in `adversarial/RESULTS.md`.
