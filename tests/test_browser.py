# Tests for the live demo: the requests that the browser sends to Gemini. They need no key.
# Run them with: python -m pytest

import json
import sys
from types import SimpleNamespace

import pytest

import llm


class FakeRequest:
    """Plays the browser: it remembers the request and gives a prepared reply."""
    status = 200
    reply = {}
    sent = None

    @classmethod
    def new(cls):
        return cls()

    def open(self, method, address, wait):
        self.address = address

    def setRequestHeader(self, name, value):
        pass

    def send(self, text):
        FakeRequest.sent = {"address": self.address, "message": json.loads(text)}
        self.responseText = json.dumps(FakeRequest.reply)


@pytest.fixture
def browser(monkeypatch):
    """Let the project think that it runs in a browser."""
    monkeypatch.setitem(sys.modules, "js", SimpleNamespace(XMLHttpRequest=FakeRequest))
    monkeypatch.setattr(llm, "IN_BROWSER", True)
    monkeypatch.setattr(FakeRequest, "status", 200)
    return FakeRequest


def test_answer_from_browser(browser):
    """The JSON inside the reply comes back as a dictionary."""
    browser.reply = {"candidates": [{"content": {"parts": [{"text": '{"best": [2]}'}]}}]}
    assert llm.ask_llm("rules", "question", {"type": "object"}, api_key="fake") == {"best": [2]}
    assert browser.sent["address"].endswith(f"{llm.ANSWER_MODEL}:generateContent")


def test_vectors_from_browser(browser):
    """Every text gets its own request and its own vector."""
    browser.reply = {"embeddings": [{"values": [1, 0]}, {"values": [0, 1]}]}
    assert llm.embed_texts(["a", "b"], api_key="fake") == [[1, 0], [0, 1]]
    assert len(browser.sent["message"]["requests"]) == 2


def test_clear_errors(browser, monkeypatch):
    """A wrong key and an empty reply become a clear message without the key."""
    browser.reply = {}
    with pytest.raises(llm.LLMError):
        llm.ask_llm("rules", "question", {}, api_key="fake-key")
    monkeypatch.setattr(browser, "status", 400)
    with pytest.raises(llm.LLMError) as error:
        llm.embed_texts(["a"], api_key="fake-key")
    assert "API key is correct" in str(error.value) and "fake-key" not in str(error.value)
