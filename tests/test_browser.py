"""The deployment's acceptance test, against a live URL. Skipped unless URL is set. One billed question.

    .venv/bin/playwright install chromium
    URL=https://www.joudbitar.com/ .venv/bin/pytest tests/test_browser.py
    LOCAL=1 URL=https://www.joudbitar.com/ .venv/bin/pytest tests/test_browser.py -k "not answers"   # before a deploy, free
"""
import os
import pathlib
from urllib.parse import urljoin

import pytest

URL = os.environ.get("URL")
pytestmark = pytest.mark.skipif(not URL, reason="set URL to the deployed page")


ASK = pathlib.Path(__file__).resolve().parents[1] / "public" / "ask"


@pytest.fixture
def page():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        if os.environ.get("LOCAL"):                      # this checkout's widget and route data on the live page
            from api.chat import record
            page.route("**/ask/widget.js", lambda r: r.fulfill(path=ASK / "widget.js", content_type="text/javascript"))
            page.route("**/api/chat", lambda r: r.fulfill(json=record()) if r.request.method == "GET" else r.continue_())
        page.problems = []
        page.on("pageerror", lambda e: page.problems.append(str(e)))
        page.goto(URL)
        page.click(".block")
        yield page
        assert page.problems == []
        browser.close()


def run(page, text):
    page.fill("#q", text)
    page.press("#q", "Enter")


def test_commands_run_in_the_page_and_never_reach_the_model(page):
    posts = []
    page.on("request", lambda r: posts.append(r.url) if r.method == "POST" and r.url.endswith("/api/chat") else None)
    for text, shows in [("/help", "/weather rain|snow|clear"), ("/projects", "TradePulse"), ("/skills", "Next.js (TradePulse)"),
                        ("/learning", "Unknown command: /learning"), ("/notyet", "without an AI agent"), ("/give cv", "Joud's CV"),
                        ("/msg", "Usage: /msg <message>"), ("/weather rain", "Set the weather to rain"),
                        ("/weather clear", "Set the weather to clear"), ("/weather lava", "Usage: /weather"),
                        ("/constructor", "Unknown command: /constructor"), ("/<img src=x>", "Unknown command: /<img")]:
        run(page, text)
        page.locator(".log p", has_text=shows).last.wait_for(timeout=10_000)
    assert page.locator(".log img").count() == 0
    run(page, "/clear")
    assert page.locator(".log p").count() == 0 and posts == []


def test_msg_saves_the_text_as_typed(page):
    if not os.environ.get("LOCAL"):
        pytest.skip("would leave a message in the real store")
    sent = []
    page.route("**/api/chat", lambda r: sent.append(r.request.post_data_json) or r.fulfill(json={"answer": "Saved for Joud."}))
    run(page, "/msg Hi Joud, I'm at Me@Example.com")
    page.locator(".log p", has_text="Saved for Joud.").wait_for()
    assert sent == [{"message": "Hi Joud, I'm at Me@Example.com"}]


def test_a_draft_is_sent_only_when_the_visitor_presses_send(page):
    sent = []

    def route(r):
        body = r.request.post_data_json
        if "message" in body:
            sent.append(body["message"])
            return r.fulfill(json={"answer": "Saved for Joud."})
        return r.fulfill(json={"answer": "Press Send if it is right.", "draft": "Hi <b>Joud</b>, Sara here"})

    page.route("**/api/chat", route)
    for press in ("Cancel", "Send"):
        run(page, "Tell Joud hi from Sara")
        page.locator(".whisper", has_text="To Joud: Hi <b>Joud</b>, Sara here").wait_for()
        assert sent == []
        assert "url(" in page.locator(".acts button").first.evaluate("(b) => getComputedStyle(b).backgroundImage")   # white on white without it
        page.locator(".acts button", has_text=press).click()
        page.locator(".log p", has_text="cancelled" if press == "Cancel" else "Saved for Joud.").wait_for()
        assert page.locator(".acts").count() == 0
    assert sent == ["Hi <b>Joud</b>, Sara here"]

def test_an_answer_is_drawn_in_color_and_never_as_codes_or_html(page):
    if not os.environ.get("LOCAL"):
        pytest.skip("the answer is a fixture")
    asked = []
    page.route("**/api/chat", lambda r: asked.append(r.request.post_data_json)
               or r.fulfill(json={"answer": "§aYep!§r He built §6TrayPal§r. <b>§bNext.js"}))
    run(page, "What did he build?")
    page.wait_for_selector(".a[data-state=done]")
    assert asked == [{"question": "What did he build?", "colors": True}]
    assert page.inner_text(".a") == "<Joudbot> Yep! He built TrayPal. <b>Next.js" == "<Joudbot> " + page.inner_text("[role=status]")
    assert page.evaluate("getComputedStyle(document.querySelector('.a .c6')).color") == "rgb(255, 170, 0)"
    assert page.locator(".a .c6").inner_text() == "TrayPal" and page.locator(".a b").count() == 0


def test_the_command_list_completes_and_the_up_arrow_recalls(page):
    page.fill("#q", "/w")
    page.press("#q", "Tab")
    assert page.input_value("#q") == "/weather " and page.locator(".hints li").count() == 3
    page.press("#q", "ArrowDown")
    page.press("#q", "Tab")
    assert page.input_value("#q") == "/weather snow"
    page.press("#q", "Enter")
    page.locator(".log p", has_text="Set the weather to snow").wait_for()
    page.press("#q", "ArrowUp")
    assert page.input_value("#q") == "/weather snow"


def test_a_page_wide_shortcut_can_tell_the_visitor_is_typing(page):
    """The Vercel toolbar opened on "c" while typing: a shadow root hid the input from it."""
    page.evaluate("""() => { window.seen = []; window.addEventListener("keydown",
        (e) => seen.push([e.target.tagName, document.activeElement.tagName]), true); }""")
    page.focus("#q")
    page.keyboard.type("c")
    assert page.evaluate("seen") == [["INPUT", "INPUT"]] and page.input_value("#q") == "c"


def test_sound_command_starts_mutes_and_is_remembered(page):
    page.evaluate("""() => { window.started = 0; const start = AudioScheduledSourceNode.prototype.start;
        for (const C of [OscillatorNode, AudioBufferSourceNode]) { const own = C.prototype.start ?? start;
            C.prototype.start = function (...a) { window.started++; return own.apply(this, a); }; } }""")
    run(page, "/projects")
    page.locator(".log p", has_text="TradePulse").wait_for()
    assert page.evaluate("started") > 0
    run(page, "/sound off")
    page.locator(".log p", has_text="Turned the sounds off").wait_for()
    quiet = page.evaluate("started")
    run(page, "/weather rain")
    page.locator(".log p", has_text="weather to rain").wait_for()
    assert page.evaluate("started") == quiet and page.evaluate("localStorage.getItem('ask-sound')") == "off"
    run(page, "/sound on")
    page.locator(".log p", has_text="Turned the sounds on").wait_for()
    assert page.evaluate("started") > quiet


def test_tp_moves_to_the_page(page):
    run(page, "/tp projects")
    page.wait_for_url("**/projects", timeout=10_000)


def test_the_page_answers_and_the_key_never_reaches_the_browser():
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page()
        requests = []
        page.on("request", lambda r: requests.append((r.url, r.headers.get("authorization"))))
        page.goto(URL)
        page.click(".block")                                                         # the widget starts closed
        source = page.content() + page.request.get(urljoin(page.url, "/ask/widget.js")).text()
        page.fill("#q", "How many years of Kubernetes experience does Joud have?")
        page.click("#ask")
        page.wait_for_selector(".a[data-state=done], .a[data-state=error]", timeout=90_000)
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


CLIP = ASK.parents[1] / "voice" / "clips" / "clip-02.wav"          # "Have you ever deployed anything with Kubernetes? ..."


@pytest.mark.parametrize("how", ["upload", "microphone"])
def test_a_spoken_question_is_answered_and_the_key_never_reaches_the_browser(how):
    """Two billed turns against a live URL. With LOCAL=1 the route is a fixture. Chromium plays the clip into a fake microphone."""
    sync = pytest.importorskip("playwright.sync_api")
    with sync.sync_playwright() as p:
        browser = p.chromium.launch(args=["--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream",
                                          f"--use-file-for-fake-audio-capture={CLIP}%noloop"])
        context = browser.new_context()
        page = context.new_page()
        context.grant_permissions(["microphone"], origin=URL.rstrip("/"))
        requests, kinds = [], []
        # Chromium drops the reply from its inspector cache after a large upload, so the page keeps a copy
        page.add_init_script("""const real = window.fetch; window.fetch = async (...a) => { const r = await real(...a);
            if (String(a[0]).endsWith("/api/voice")) window.voiceReply = await r.clone().json(); return r; }""")
        page.on("request", lambda r: requests.append((r.url, r.headers.get("authorization"))))
        page.on("request", lambda r: kinds.append(r.headers.get("content-type")) if r.url.endswith("/api/voice") else None)
        if os.environ.get("LOCAL"):
            page.route("**/ask/widget.js", lambda r: r.fulfill(path=ASK / "widget.js", content_type="text/javascript"))
            page.route("**/api/voice", lambda r: r.fulfill(json={
                "transcript": "Have you used Kubernetes?", "answer": "He has not used §bKubernetes§r.", "audio_b64": "SUQz",
                "tts_error": None, "cost": {"total": 0.004}}))
        page.goto(URL)
        page.click(".block")
        if how == "upload":
            page.set_input_files("#clip", CLIP)
        else:
            page.click("#mic")
            page.locator("#mic", has_text="Stop").wait_for()
            page.wait_for_timeout(2_000 if os.environ.get("LOCAL") else 9_000)
            page.click("#mic")
        page.wait_for_selector(".a[data-state=done], .a[data-state=error]", timeout=90_000)
        state, asked, out = page.get_attribute(".a", "data-state"), page.inner_text(".you").lower(), page.inner_text(".a").lower()
        source = page.content() + page.evaluate("fetch('/ask/widget.js').then((r) => r.text())")
        body = page.evaluate("window.voiceReply")
        browser.close()
    print(kinds, body["transcript"], "|", body["answer"], "|", body["cost"], body["tts_error"])
    assert state == "done", out
    assert "kubernetes" in asked and any(w in out for w in ["not ", "n't", "no", "hasn"])
    assert body["audio_b64"]                                                         # sound came back
    assert kinds[0].startswith("audio/wav" if how == "upload" else "audio/webm")
    assert not any(w in source for w in ["sk-or", "openrouter", "mimo", "whisper-large", "mai-voice"])
    assert all(auth is None for _, auth in requests)
    assert all("openrouter" not in url for url, _ in requests)
