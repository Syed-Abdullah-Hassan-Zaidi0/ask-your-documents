# Tests for the web page. They need no key: the suggested questions use saved answers.
# Run them with: python -m pytest

import json

import pytest
from streamlit.testing.v1 import AppTest

import config
from config import CHUNKS_PATH, PROJECT_FOLDER, SAVED_ANSWERS_PATH, SUGGESTIONS_PATH

pytestmark = pytest.mark.skipif(not CHUNKS_PATH.exists(), reason="run split_documents.py first")


@pytest.fixture
def app(monkeypatch):
    """Open the page for a visitor without a key."""
    monkeypatch.setattr(config, "get_api_key", lambda: None)
    page = AppTest.from_file(PROJECT_FOLDER / "app.py", default_timeout=60).run()
    assert not page.exception
    return page


def click(page, label):
    """Click the button with this label."""
    button = [button for button in page.button if button.label == label][0]
    page = button.click().run()
    assert not page.exception
    return page


def test_choose_a_pdf_and_a_question(app):
    """The visitor chooses a PDF, then sees its questions, then gets a saved answer."""
    page = click(app, "Pakistan Economic Survey 2025-26: Education")
    question = "What was Pakistan's literacy rate in 2024-25?"
    assert question in [button.label for button in page.button]
    page = click(page, question)
    assert "63 percent" in page.text[0].value
    page = click(page, "Choose another PDF")
    assert "Pakistan Economic Survey 2023-24: Inflation" in [button.label for button in page.button]


def test_own_question_without_a_key(app):
    """Without a key, the page must ask for one and must not crash."""
    page = click(app, "All documents together")
    page = page.chat_input[0].set_value("What about cars?").run()
    assert not page.exception
    assert "needs a Gemini API key" in page.info[0].value


def test_every_suggested_question_has_a_saved_answer():
    """Visitors without a key must be able to click every suggestion."""
    suggestions = json.loads(SUGGESTIONS_PATH.read_text(encoding="utf-8"))
    saved = json.loads(SAVED_ANSWERS_PATH.read_text(encoding="utf-8"))
    for document, questions in suggestions.items():
        assert set(questions) <= set(saved[document])
