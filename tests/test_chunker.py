# Tests for Stage 2: chunker.py.
# Run them with: python -m pytest

from chunker import get_parts, split_pages
from config import MAX_CHUNK_WORDS, OVERLAP_WORDS


def make_words(word, count):
    """Create a text with numbered words, such as: a0 a1 a2"""
    return " ".join(f"{word}{number}" for number in range(count))


def make_page(number, *blocks):
    """Create one page in the same form as read_pdf does. A block is a (type, text) pair."""
    block_list = [{"type": block_type, "text": text} for block_type, text in blocks]
    return {"document": "test.pdf", "page": number, "blocks": block_list}


def test_chunk_has_document_page_and_section():
    """Every chunk must know where it comes from, because the answer shows its source."""
    chunk = split_pages([make_page(7, ("heading", "Inflation"), ("text", "It fell."))])[0]
    assert chunk == {
        "id": "test.pdf-p7-c1",
        "document": "test.pdf",
        "page": 7,
        "section": "Inflation",
        "text": "Inflation\nIt fell.",
    }


def test_section_continues_on_the_next_page():
    """Text without a new heading belongs to the last heading of the page before."""
    pages = [make_page(1, ("heading", "Inflation"), ("text", "One.")), make_page(2, ("text", "Two."))]
    assert split_pages(pages)[1]["section"] == "Inflation"


def test_main_section_is_used():
    """If a chunk has two sections, the section with more words gives the name."""
    blocks = [("heading", "Small"), ("text", "One."), ("heading", "Big"), ("text", make_words("a", 50))]
    assert split_pages([make_page(1, *blocks)])[0]["section"] == "Big"


def test_long_page_is_split_with_overlap():
    """The end of the first chunk must be repeated at the start of the second chunk."""
    page = make_page(1, ("text", make_words("a", 400)), ("text", make_words("b", 400)))
    first, second = split_pages([page])
    assert len(first["text"].split()) <= MAX_CHUNK_WORDS
    assert second["text"].split()[:OVERLAP_WORDS] == first["text"].split()[-OVERLAP_WORDS:]


def test_new_heading_starts_a_new_chunk():
    """A chunk that is big enough ends at the next heading, without overlap."""
    page = make_page(
        1, ("text", make_words("a", 320)), ("heading", "Next topic"), ("text", make_words("b", 120))
    )
    chunks = split_pages([page])
    assert len(chunks) == 2
    assert chunks[1]["text"].startswith("Next topic\nb0")


def test_big_table_is_never_cut():
    """A table must stay complete, even if it is longer than the limit."""
    table = "\n".join(f"{year} | 10 | 20" for year in range(MAX_CHUNK_WORDS))
    page = make_page(1, ("text", make_words("a", 200)), ("table", table), ("text", make_words("b", 200)))
    chunks = split_pages([page])
    assert sum(table in chunk["text"] for chunk in chunks) == 1


def test_heading_stays_with_its_table():
    """A heading must not become a chunk of its own when a big table follows."""
    page = make_page(1, ("heading", "Sales"), ("table", make_words("x", MAX_CHUNK_WORDS)))
    chunks = split_pages([page])
    assert len(chunks) == 1 and chunks[0]["text"].startswith("Sales\nx0")


def test_small_rest_joins_the_chunk_before():
    """A few words at the end of a page must not become a chunk, and nothing is repeated."""
    page = make_page(1, ("text", make_words("a", 480)), ("text", make_words("b", 30)))
    chunks = split_pages([page])
    assert len(chunks) == 1
    assert chunks[0]["text"].split().count("a479") == 1


def test_running_title_and_broken_words():
    """Page numbers are left out, and a word with a hyphen at the line end is joined."""
    parts = get_parts([{"type": "margin", "text": "264"}, {"type": "text", "text": "high-\nspeed net -\nnew"}], "")
    assert [part["text"] for part in parts] == ["high-speed net - new"]


def test_statistics_page_uses_its_own_title():
    """A page with one big table gets its section name from the first two lines."""
    page = make_page(1, ("table", "TABLE  7.4\nAVERAGE   PRICES\n2010  1.5"))
    assert split_pages([page])[0]["section"] == "TABLE 7.4 AVERAGE PRICES"
