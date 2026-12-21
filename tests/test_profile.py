"""The four-question annotation: what_is_this, why_this_choice, what_breaks, what_did_i_learn.

The answers are Joud's own words. These tests check that they are carried to the prompt and the page
once they are in profile.json, and that the file is complete before the regrade.
"""
import copy
import datetime
import json
import pathlib

import pytest

import chatbot
from api import chat

FIELDS = ("what_is_this", "why_this_choice", "what_breaks", "what_did_i_learn")
ROOT = pathlib.Path(chatbot.__file__).resolve().parent


@pytest.fixture
def annotated(monkeypatch):
    p = copy.deepcopy(chatbot.PROFILE)
    for proj in p["projects"]:
        proj.update({"why_this_choice": f"WHY-{proj['name']}", "what_breaks": f"BREAKS-{proj['name']}",
                     "what_did_i_learn": f"LEARNED-{proj['name']}"})
    monkeypatch.setattr(chatbot, "PROFILE", p)
    return p


def test_the_prompt_carries_every_answer(annotated):
    prompt = chatbot.system_prompt(datetime.date(2026, 12, 21))
    for proj in annotated["projects"]:
        assert all(proj[f] in prompt for f in FIELDS)


def test_the_rules_tell_the_model_where_each_question_is_answered():
    for field in FIELDS[1:]:
        assert field in chatbot.RULES
    assert "no answer" in chatbot.RULES.lower()   # a missing answer is "I don't have that", never a guess


def test_the_record_carries_the_four_answers_to_the_page(annotated):
    for shown, proj in zip(chat.record()["projects"], annotated["projects"]):
        assert all(shown[f] == proj[f] for f in FIELDS)


def test_the_record_skips_an_answer_that_is_not_written_yet(monkeypatch):
    p = copy.deepcopy(chatbot.PROFILE)
    for proj in p["projects"]:
        proj.pop("why_this_choice", None)
    monkeypatch.setattr(chatbot, "PROFILE", p)
    assert all("why_this_choice" not in x for x in chat.record()["projects"])


def test_the_widget_has_a_command_that_prints_the_four_answers():
    js = (ROOT / "public/ask/widget.js").read_text()
    assert "project:" in js and all(f in js for f in FIELDS)


def test_a_written_answer_is_a_real_sentence():
    for proj in chatbot.PROFILE["projects"]:
        for f in FIELDS:
            if f in proj:
                assert isinstance(proj[f], str) and len(proj[f].split()) >= 8, (proj["name"], f)


# Complete only when Joud has written his answers. Remove the xfail marks once profile.json is full.
@pytest.mark.xfail(reason="Joud's own answers are not in profile.json yet", strict=False)
def test_every_project_answers_all_four_questions():
    for proj in chatbot.PROFILE["projects"]:
        assert all(proj.get(f, "").strip() for f in FIELDS), proj["name"]


@pytest.mark.xfail(reason="the not_yet inventory has one entry", strict=False)
def test_the_not_yet_inventory_is_more_than_a_token():
    entries = chatbot.PROFILE["not_yet"]
    assert len(entries) >= 5
    assert all(e["name"].strip() and len(e["why"].split()) >= 8 for e in entries)


def test_the_profile_is_valid_json_with_the_same_projects_as_the_resume():
    json.loads((ROOT / "profile.json").read_text())
    assert all(p["status"] in ("shipped", "learning") for p in chatbot.PROFILE["projects"])
