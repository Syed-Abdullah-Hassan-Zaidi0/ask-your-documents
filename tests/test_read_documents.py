# Tests for Stage 1: pdf_reader.py and read_documents.py.
# Run them with: python -m pytest

import pytest
from make_test_pdf import make_test_pdf

from pdf_reader import read_pdf
from read_documents import find_source_problems, read_all, summarize_document


@pytest.fixture
def pages(tmp_path):
    """Create the test PDF in a temporary folder and read it."""
    path = tmp_path / "test.pdf"
    make_test_pdf(path)
    return read_pdf(path, "test.pdf")


def test_page_numbers_start_at_one(pages):
    """The page number must be the same as in a PDF viewer."""
    assert [page["page"] for page in pages] == [1, 2, 3]
    assert "third page" in pages[2]["blocks"][0]["text"]


def test_table_stays_between_the_text(pages):
    """The order on the page must be kept: text, table, text."""
    blocks = pages[0]["blocks"]
    assert [block["type"] for block in blocks] == ["text", "table", "text"]
    assert blocks[1]["text"] == "Year | Sales\n2022 | 100\n2023 | 150"


def test_table_is_not_repeated_as_text(pages):
    """A table cell must not appear a second time in the normal text."""
    blocks = pages[0]["blocks"]
    assert "150" not in blocks[0]["text"] + blocks[2]["text"]


def test_page_without_text_is_reported(pages):
    """An empty or scanned page must be kept and reported, not skipped."""
    summary = summarize_document(pages)
    assert summary == {"pages": 3, "tables": 1, "no_text": [2]}


def test_broken_pdf_is_reported(tmp_path):
    """A broken file must not stop the program."""
    broken = tmp_path / "broken.pdf"
    broken.write_text("this is not a pdf")
    good = tmp_path / "good.pdf"
    make_test_pdf(good)
    all_pages, failed_files = read_all([broken, good])
    assert len(all_pages) == 3
    assert len(failed_files) == 1 and "broken.pdf" in failed_files[0]


def test_source_problems_are_found():
    """Files that are missing in the folder or in sources.csv must be reported."""
    problems = find_source_problems(["a.pdf", "b.pdf"], ["b.pdf", "c.pdf"])
    assert len(problems) == 2
    assert "a.pdf" in problems[0] and "c.pdf" in problems[1]
