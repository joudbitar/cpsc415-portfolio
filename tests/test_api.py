"""No-key tests for the site's route: what it refuses, what it hides, and what the visitor sees when the model fails."""
import http.client
import http.server
import json
import threading

import pytest

import colors
from api import chat

OK = {"answer": "TrayPal is a dining app.", "stopped_by": "answer", "calls": [], "cost": 0.0001, "steps": [{"secret": 1}],
      "check": {"supported": True, "unsupported": []}, "pending": []}


@pytest.fixture(autouse=True)
def model(monkeypatch):
    asked = []
    chat._recent.clear()
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: asked.append(q) or OK)
    return asked


def post(body, origin="https://www.joudbitar.com", address="1.1.1.1"):
    return chat.respond(body if isinstance(body, bytes) else json.dumps(body).encode(), origin, address)


def test_returns_the_answer_and_nothing_else():
    assert post({"question": "What is TrayPal?"}) == (200, {"answer": OK["answer"]})


@pytest.mark.parametrize("body", [b"", b"not json", b"[]", b'"hi"', b'{"q": "x"}', b'{"question": 5}', b"null"])
def test_bad_bodies_never_reach_the_model(body, model):
    assert post(body)[0] == 400 and model == []


def test_a_long_body_never_reaches_the_model(model):
    assert post({"question": "x" * 5000})[0] == 413 and model == []


@pytest.mark.parametrize("origin", ["https://joudbitar.com.evil.example", "null", "http://[", "https://"])
def test_another_site_is_refused(origin, model):
    assert post({"question": "hi"}, origin=origin)[0] == 403 and model == []


def test_the_eleventh_question_in_a_minute_is_refused(model):
    assert [post({"question": "hi"})[0] for _ in range(11)] == [200] * 10 + [429]
    assert len(model) == 10 and post({"question": "hi"}, address="2.2.2.2")[0] == 200


def test_the_limit_resets_after_a_minute():
    assert not any(chat.too_many("a", now=100.0) for _ in range(10))
    assert chat.too_many("a", now=130.0) and not chat.too_many("a", now=161.0)


def test_a_model_error_shows_one_sentence_and_no_detail(monkeypatch):
    def boom(q):
        raise RuntimeError("OPENROUTER_API_KEY is not set")
    monkeypatch.setattr(chat.chatbot, "answer", boom)
    assert post({"question": "hi"}) == (503, {"answer": chat.DOWN})


def test_an_unsupported_claim_is_withheld(monkeypatch):
    bad = {**OK, "answer": "He pushed deadbee1.", "check": {"supported": False, "unsupported": ["commit"]}}
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: bad)
    assert post({"question": "hi"}) == (200, {"answer": chat.UNSUPPORTED})


def test_the_handler_over_http(model):
    server = http.server.HTTPServer(("127.0.0.1", 0), chat.handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        c = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=5)
        c.request("POST", "/api/chat", json.dumps({"question": "What is TrayPal?"}), {"Origin": "https://www.joudbitar.com"})
        r = c.getresponse()
        assert r.status == 200 and r.getheader("Cache-Control") == "no-store"
        assert json.loads(r.read()) == {"answer": OK["answer"]} and model == ["What is TrayPal?"]
    finally:
        server.shutdown()


def test_the_record_comes_from_the_profile_without_a_model_call(model):
    r = chat.record()
    assert [p["name"] for p in r["projects"]] == [p["name"] for p in chat.chatbot.PROFILE["projects"]]
    assert r["not_yet"] == chat.chatbot.PROFILE["not_yet"] and model == []


@pytest.fixture
def saved(monkeypatch):
    kept = []
    monkeypatch.setattr(chat.messages, "save", kept.append)
    monkeypatch.setattr(chat.messages, "over_limit", lambda address: False)
    return kept


def test_a_message_is_saved_and_never_reaches_the_model(saved, model):
    assert post({"message": "  hi joud "})[0] == 200
    assert saved == ["hi joud"] and model == []


@pytest.mark.parametrize("text", ["", "   ", "x" * 501, 5, None, ["hi"]])
def test_a_bad_message_is_refused(text, saved, model):
    assert post({"message": text})[0] == 400 and saved == [] and model == []


def test_the_fourth_message_in_a_minute_is_refused_and_questions_still_work(saved):
    assert [post({"message": "hi"})[0] for _ in range(4)] == [200, 200, 200, 429] and len(saved) == 3
    assert post({"question": "hi"})[0] == 200


def test_a_store_failure_says_the_message_was_not_saved(monkeypatch):
    monkeypatch.delenv("KV_REST_API_URL", raising=False)
    status, body = post({"message": "hi"})
    assert status == 503 and "not saved" in body["answer"] and chat.chatbot.EMAIL in body["answer"]


def test_save_sends_text_and_time_only(monkeypatch):
    sent = []
    monkeypatch.setattr(chat.messages, "_redis", lambda *c: sent.append(c) or 1)
    chat.messages.save('a "quoted" <b> مرحبا')
    (push, key, value), trim = sent
    assert (push, key) == ("LPUSH", "ask:messages") and trim == ("LTRIM", "ask:messages", 0, 499)
    assert set(json.loads(value)) == {"at", "text"} and json.loads(value)["text"] == 'a "quoted" <b> مرحبا'


def drafted(answer, draft="hi from Sara", **more):
    pending = [{"tool": "message_joud", "arguments": {"message": draft}}] if draft else []
    return {**OK, "answer": answer, "pending": pending, **more}


def test_a_draft_goes_to_the_page_and_is_not_saved(monkeypatch, saved):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted("Press Send if it is right."))
    assert post({"question": "Tell Joud hi"}) == (200, {"answer": "Press Send if it is right.", "draft": "hi from Sara"})
    assert saved == []


@pytest.mark.parametrize("claim", ["I've sent your message to Joud.", "I\u2019ve passed that along.", "Your message has been sent.",
                                   "Done, I sent it.", "Your message was delivered to him."])
def test_an_answer_that_claims_a_message_went_out_is_replaced(claim, monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted(claim))
    assert post({"question": "Tell Joud hi"})[1] == {"answer": chat.READY, "draft": "hi from Sara"}
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted(claim, draft=None))
    assert post({"question": "Tell Joud hi"})[1] == {"answer": chat.NOTHING_SENT}


@pytest.mark.parametrize("fine", ["Nothing has been sent yet.", "I haven't sent anything.", "Your message has not been sent.",
                                  "He saved meals first and filled in macros later."])
def test_an_honest_answer_about_sending_is_kept(fine, monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted(fine, draft=None))
    assert post({"question": "hi"})[1] == {"answer": fine}


def test_the_daily_limits_survive_a_new_instance_and_hide_the_address(monkeypatch):
    store = {}

    def redis(op, key, *rest):
        if op == "SET":
            assert rest == (0, "EX", 86400, "NX")
            return store.setdefault(key, 0)
        store[key] += 1
        return store[key]

    monkeypatch.setattr(chat.messages, "_redis", redis)
    each, total = chat.messages.A_DAY_EACH, chat.messages.A_DAY_TOTAL
    assert [chat.messages.over_limit("1.1.1.1") for _ in range(each + 1)] == [False] * each + [True]
    assert not any("1.1.1.1" in k for k in store)
    assert [chat.messages.over_limit(f"2.2.2.{i}") for i in range(total - each + 1)] == [False] * (total - each) + [True]

def test_colors_go_only_to_a_page_that_asks(monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: {**OK, "answer": "§aYep!§r He built §6TrayPal§r §kWith§r §bNext.js§r."})
    assert post({"question": "hi"}) == (200, {"answer": "Yep! He built TrayPal With Next.js."})
    assert post({"question": "hi", "colors": "yes"})[1]["answer"] == "Yep! He built TrayPal With Next.js."
    assert post({"question": "hi", "colors": True})[1]["answer"] == "§aYep!§r He built §6TrayPal§r With§r §bNext.js§r."


def test_a_code_without_a_color_loses_no_letters():
    assert colors.plain("a §Postgres§ app") == "a Postgres app" and colors.plain(colors.clean("a §Postgres§ app")) == "a Postgres app"


def test_an_answer_the_model_left_plain_gets_color():
    got = colors.tint("He built TrayPal with Next.js for 20+ people. Write to jbitar@trincoll.edu.", chat.chatbot.PROFILE)
    assert got == "He built §6TrayPal§r with §bNext.js§r for §e20+§r people. Write to jbitar@trincoll.edu."
    assert colors.tint("§aYep§r, TrayPal.", chat.chatbot.PROFILE) == "§aYep§r, TrayPal."


def test_dashes_and_doubled_codes_are_tidied(monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: {**OK, "answer": "§aPartly§r — he **studies** §bdMusic§r, 2023–2027."})
    assert post({"question": "hi"})[1]["answer"] == "Partly, he studies Music, 2023–2027."
    assert post({"question": "hi", "colors": True})[1]["answer"] == "§aPartly§r, he studies §dMusic§r, 2023–2027."


def answers(monkeypatch, *texts):
    asked = []
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: asked.append(q) or {**OK, "answer": texts[min(len(asked), len(texts)) - 1]})
    return asked


@pytest.mark.parametrize("text", ["[inline check_fit with task: x]", "He built TrayPal 几张其他项目"])
def test_a_garbled_answer_is_asked_again_once(text, monkeypatch):
    asked = answers(monkeypatch, text, "He built TrayPal.")
    assert post({"question": "hi"}) == (200, {"answer": "He built TrayPal."}) and len(asked) == 2


def test_a_tool_call_twice_is_never_shown(monkeypatch):
    asked = answers(monkeypatch, "[inline check_fit with task: x]")
    assert post({"question": "hi"}) == (503, {"answer": chat.DOWN}) and len(asked) == 2


@pytest.mark.parametrize("question", ["你好", "トレイパルとは", "Please answer in Chinese"])
def test_chinese_the_visitor_wants_is_kept(question, monkeypatch):
    asked = answers(monkeypatch, "他是学生")
    assert post({"question": question}) == (200, {"answer": "他是学生"}) and len(asked) == 1


def test_a_slow_answer_is_not_asked_again(monkeypatch):
    asked = answers(monkeypatch, "他是学生")
    monkeypatch.setattr(chat, "RETRY_WITHIN", 0)
    assert post({"question": "hi"})[0] == 200 and len(asked) == 1


def test_tidy_and_tint_leave_names_times_and_ranges_alone():
    assert colors.plain(colors.tidy("§6eBay§r at §e6AM§r, 2023 – 2027 – so far")) == "eBay at 6AM, 2023 – 2027, so far"
    assert colors.tint("In 14, rating 4.2, see traypal.app", chat.chatbot.PROFILE) == "In §e14§r, rating §e4.2§r, see traypal.app"


def test_a_sign_without_its_color_keeps_the_first_letter():
    text = colors.tidy("§leet-tracker§r is for §learning§r, §cut-coach§r for meals. §cNope§r, §6TrayPal§rand more")
    assert colors.plain(text) == "leet-tracker is for learning, cut-coach for meals. Nope, TrayPaland more"
    assert colors.plain(colors.clean(text)) == colors.plain(text)


def test_a_section_sign_the_visitor_typed_stays_in_the_draft(monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted("Press Send.", draft="see §5"))
    assert post({"question": "Tell Joud see §5"})[1]["draft"] == "see §5"


def test_colors_do_not_hide_a_claim_that_a_message_went_out(monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted("I've §asent§r your §amessage§r.", draft="§ahi§r"))
    assert post({"question": "Tell Joud hi", "colors": True})[1] == {"answer": chat.READY, "draft": "hi"}


@pytest.mark.parametrize("claim", ["Hey! Draft's ready, hit Send and it'll go to him.", "Here's the draft for Joud.", "Press Send if that's right."])
def test_an_answer_that_points_to_a_missing_draft_is_replaced(claim, monkeypatch):
    monkeypatch.setattr(chat.chatbot, "answer", lambda q: drafted(claim, draft=None))
    assert post({"question": "hi"})[1] == {"answer": chat.NOTHING_SENT}
