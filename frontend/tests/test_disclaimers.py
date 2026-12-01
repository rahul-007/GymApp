from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import api_client

APP = str(Path(__file__).resolve().parents[1] / "app.py")
DISCLAIMER = "Not medical advice"

ITEM = {"id": 1, "name": "Mystery curry", "grams": 200.0, "is_ai_estimate": True, "food_id": None,
        "source_label": "AI estimate, not from a verified database",
        "nutrients": {"energy_kcal": 300, "protein_g": 10, "carbs_g": 30, "fat_g": 10, "fibre_g": 2}}
DAY = {"date": "2026-11-16", "meals": [{"id": 1, "meal_type": "lunch", "eaten_at": "2026-11-16T12:00:00Z", "items": [ITEM],
                                         "totals": ITEM["nutrients"]}], "totals": ITEM["nutrients"]}


@pytest.fixture(autouse=True)
def fake_api(monkeypatch):
    fakes = {
        "me": lambda token: {"id": 1, "email": "a@b.co"},
        "get_profile": lambda token: {"experience_level": "beginner", "goal": "general_fitness",
                                      "diet_preference": "no_preference", "units": "metric"},
        "nutrition_day": lambda token, day: DAY,
        "nutrition_recent": lambda token: [ITEM],
        "nutrition_history": lambda token: [],
        "library_categories": lambda token: [],
        "library_topic": lambda token, slug: {"category": "Muscles and anatomy", "title": "Back Muscles", "body": "Body.",
                                              "source_refs": [], "reviewed_by": None},
        "exercise_groups": lambda token: [],
        "search_exercises": lambda token, q="", group="", phase="": [],
        "ai_enabled": lambda: True,
    }
    st.cache_data.clear()
    for name, fn in fakes.items():
        monkeypatch.setattr(api_client, name, fn)


def page_text(at: AppTest) -> str:
    parts = [e.value for e in (*at.caption, *at.markdown, *at.info, *at.warning)]
    return "\n".join(parts)


def open_page(page: str) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["token"] = "t"
    at.session_state["nav"] = page
    return at.run()


def test_login_screen_shows_disclaimer():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert DISCLAIMER in page_text(at)


@pytest.mark.parametrize("page", ["Home", "Learn", "Exercises", "Nutrition"])
def test_every_page_shows_disclaimer(page):
    at = open_page(page)
    assert not at.exception
    assert DISCLAIMER in page_text(at)


@pytest.mark.parametrize("page", ["Home", "Nutrition"])
def test_ai_estimates_are_labelled(page):
    text = page_text(open_page(page))
    assert "AI estimate" in text
    assert "1 AI-estimated item" in text


def test_nutrition_says_totals_are_estimates():
    assert "Totals are estimates" in page_text(open_page("Nutrition"))


def test_kill_switch_shows_banner_and_hides_chat(monkeypatch):
    monkeypatch.setattr(api_client, "ai_enabled", lambda: False)
    at = open_page("Learn")
    text = page_text(at)
    assert "AI features are temporarily unavailable" in text
    assert not at.chat_input


def test_sidebar_has_report_form_and_terms():
    at = open_page("Home")
    labels = [e.label for e in at.sidebar.expander]
    assert {"Report a problem", "Terms and disclaimer", "Privacy and data"} <= set(labels)


def test_topic_page_shows_image_with_credit():
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["token"] = "t"
    at.session_state["nav"] = "Learn"
    at.session_state["topic"] = "back-muscles"
    at.run()
    assert not at.exception
    assert len(at.get("image")) == 1
    assert "Wikimedia Commons" in page_text(at)
