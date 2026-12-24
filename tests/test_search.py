# Tests for Stage 3: search.py and embeddings.py. They use fake vectors, so they need no key.
# Run them with: python -m pytest

import numpy as np
import pytest

import embeddings
import search
from llm import LIMIT_REACHED, LLMError


def make_chunk(number, text):
    """Create a small chunk for the tests."""
    return {"title": "Report", "section": "", "text": text, "document": "a.pdf", "page": number}


@pytest.fixture
def sent_texts(tmp_path, monkeypatch):
    """Replace Gemini with a fake, and return the list of all texts that were sent to it."""
    sent = []

    def fake_embed_texts(texts, _api_key):
        sent.extend(texts)
        return [[float(len(text)), 1.0] for text in texts]

    monkeypatch.setattr(embeddings, "embed_texts", fake_embed_texts)
    monkeypatch.setattr(embeddings, "EMBEDDINGS_PATH", tmp_path / "embeddings.npz")
    return sent


def test_same_text_is_sent_only_once(sent_texts):
    """The second call must read the vectors from the file."""
    first = embeddings.get_vectors(["one", "three", "one"])
    second = embeddings.get_vectors(["three", "one"])
    assert sent_texts == ["one", "three"]
    assert first[:, 0].tolist() == [3, 5, 3]
    assert second[:, 0].tolist() == [5, 3]


def test_waiting_when_the_limit_is_reached(monkeypatch):
    """The program must wait and try again when Gemini says "too many requests"."""
    replies = [LLMError("limit", LIMIT_REACHED), [[1.0]]]
    waits = []

    def fake_embed_texts(_texts, _api_key):
        reply = replies.pop(0)
        if isinstance(reply, LLMError):
            raise reply
        return reply

    monkeypatch.setattr(embeddings, "embed_texts", fake_embed_texts)
    monkeypatch.setattr(embeddings.time, "sleep", waits.append)
    assert embeddings.embed_with_waiting(["text"]) == [[1.0]]
    assert len(waits) == 1


def test_meaning_search_finds_the_nearest_vector(monkeypatch):
    """The chunk whose vector points in the same direction must be first."""
    vectors = np.array([[1.0, 0.0], [0.0, 1.0], [0.7, 0.7]])
    index = {"vectors": vectors, "api_key": None, "save": False}
    monkeypatch.setattr(search, "get_vectors", lambda *_: np.array([[0.0, 1.0]]))
    assert search.rank_by_meaning("question", index) == [1, 2, 0]


def test_keyword_search_finds_exact_words():
    """A rare word such as a project name must bring its chunk to the first place."""
    chunks = [make_chunk(1, "prices went up"), make_chunk(2, "the TAKAMOL program"), make_chunk(3, "schools")]
    index = {"keywords": search.build_keyword_index(chunks)}
    assert search.rank_by_keywords("What is Takamol?", index)[0] == 1


def test_join_rankings_prefers_chunks_in_both_lists():
    """A chunk that both methods find must beat a chunk that only one method finds."""
    assert search.join_rankings([[1, 2], [3, 2]])[0] == 2


def test_rerank_repairs_a_bad_reply(monkeypatch):
    """Wrong and repeated numbers are ignored, and missing places are filled."""
    chunks = [make_chunk(number, "text") for number in range(1, 8)]
    monkeypatch.setattr(search, "ask_llm", lambda *_: {"best_passages": [4, 4, 99, 0, 2]})
    pages = [chunk["page"] for chunk in search.rerank("question", chunks)]
    assert pages == [4, 2, 1, 3, 5]


def test_filter_keeps_only_the_chosen_document():
    """After choosing one PDF, no chunk or vector of another PDF may be left."""
    chunks = [make_chunk(1, "schools"), {**make_chunk(2, "prices"), "document": "b.pdf"}]
    index = {"chunks": chunks, "vectors": np.array([[1.0], [2.0]]), "api_key": None, "save": False}
    filtered = search.filter_index(index, "b.pdf")
    assert filtered["chunks"] == [chunks[1]]
    assert filtered["vectors"].tolist() == [[2.0]]
