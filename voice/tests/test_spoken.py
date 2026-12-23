"""No-key tests for the spoken form of an answer (Week 7, behavior 5)."""
from voice.spoken import for_speech


def test_color_codes_and_markdown_are_removed():
    assert for_speech("§6TrayPal§r is **live** with `Next.js`.") == "TrayPal is live with Next.js."
    assert for_speech("See [the site](https://traypal.com).") == "See the site."


def test_the_fourth_sentence_is_dropped():
    assert for_speech("One. Two! Three? Four.") == "One. Two! Three?"


def test_an_answer_without_a_full_stop_is_kept_whole():
    assert for_speech("no stop here") == "no stop here"


def test_a_dot_inside_a_word_does_not_end_a_sentence():
    assert for_speech("He used Next.js 15.2 there. Yes.") == "He used Next.js 15.2 there. Yes."
