"""The deployment's acceptance test, against a live URL. Skipped unless URL is set. One billed question.

    .venv/bin/playwright install chromium
    URL=https://www.joudbitar.com/ask .venv/bin/pytest tests/test_browser.py
"""
import os

import pytest

URL = os.environ.get("URL")
pytestmark = pytest.mark.skipif(not URL, reason="set URL to the deployed page")


def test_the_page_answers_and_the_key_never_reaches_the_browser():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        requests = []
        page.on("request", lambda r: requests.append((r.url, r.headers.get("authorization"))))
        page.goto(URL)
        if page.locator(".block").count():                                           # the corner widget starts closed
            page.click(".block")
        source = page.content() + page.request.get(URL.rstrip("/").removesuffix("/ask") + "/ask/widget.js").text()
        page.fill("#q", "How many years of Kubernetes experience does Joud have?")
        page.click("#ask")
        page.wait_for_selector(".a:not([data-state=waiting])", timeout=90_000)
        state, out = page.get_attribute(".a", "data-state"), page.inner_text(".a").lower()
        font = page.evaluate("document.fonts.load('18px Blockfont').then((f) => f.length)")
        browser.close()
    assert font == 1                                                                 # the pixel font reached the page
    assert state == "done", out
    assert "kubernetes" in out and any(w in out for w in ["not ", "n't", "no "])     # it refuses to invent years
    assert not any(w in source for w in ["sk-or", "openrouter", "mimo"])             # no key, provider or model in the page
    assert all(auth is None for _, auth in requests)                                 # no Authorization header left the browser
    assert all("openrouter" not in url for url, _ in requests)                       # the browser never called the provider
    assert any(url.endswith("/api/chat") for url, _ in requests)                     # it called our function
