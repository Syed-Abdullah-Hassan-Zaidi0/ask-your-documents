# Reads one PDF file and returns its text and tables, page by page.
# Used by: read_documents.py (and later by the app, for uploaded files).

import pdfplumber

from config import MAX_NUMBER_SHARE, MIN_PAGE_CHARACTERS
from pdf_columns import belongs_together, get_line_pieces, make_table_piece, sort_pieces
from pdf_tables import find_tables, read_page_as_table


def read_pdf(pdf_file, document_name):
    """Read every page of one PDF. Return a list with one dictionary per page."""
    pages = []
    with pdfplumber.open(pdf_file) as pdf:
        # Count from 1, because people and PDF viewers call the first page "page 1"
        for page_number, page in enumerate(pdf.pages, start=1):
            blocks = read_blocks(page)
            pages.append({
                "document": document_name,
                "page": page_number,
                "has_text": count_characters(blocks) >= MIN_PAGE_CHARACTERS,
                "blocks": blocks,
            })
    return pages


def read_blocks(page):
    """Return the text and tables of one page as a list of blocks, in reading order."""
    mark_turned_letters(page)
    tables = find_tables(page)
    # Without this step, the table cells would appear twice: as a table and as normal text
    page_without_tables = page
    for table in tables:
        page_without_tables = page_without_tables.outside_bbox(table["box"], strict=False)

    pieces = get_line_pieces(page_without_tables)
    if is_mostly_numbers(pieces):
        return [{"type": "table", "text": read_page_as_table(page)}]

    for table in tables:
        pieces.append(make_table_piece(table, page.width / 2))
    return join_text_lines(sort_pieces(pieces))


def mark_turned_letters(page):
    """Correct the "upright" mark of every letter. Some PDFs mark turned letters as normal ones."""
    for letter in page.chars:
        # The first two matrix numbers say how far the writing goes to the right and upwards
        to_the_right, upwards = letter["matrix"][:2]
        letter["upright"] = abs(to_the_right) >= abs(upwards)


def is_mostly_numbers(pieces):
    """Check if the text outside the tables is mostly numbers. Then the page is one big table."""
    words = []
    for piece in pieces:
        words += piece["text"].split()
    all_characters = sum(len(word) for word in words)
    if all_characters < MIN_PAGE_CHARACTERS:
        return False  # Almost no text, for example only a page number
    # We count characters and not words, because a chart also has many short numbers
    numbers = [word for word in words if not any(letter.isalpha() for letter in word)]
    return sum(len(number) for number in numbers) / all_characters > MAX_NUMBER_SHARE


def join_text_lines(pieces):
    """Join the lines of a paragraph or heading into one block. Every table is its own block."""
    blocks = []
    previous = None
    for piece in pieces:
        if previous is not None and belongs_together(previous, piece):
            blocks[-1]["text"] += "\n" + piece["text"]
        else:
            blocks.append({"type": piece["type"], "text": piece["text"]})
        previous = piece
    return blocks


def count_characters(blocks):
    """Count all characters on a page. Almost none means that the page is a scan or empty."""
    total = 0
    for block in blocks:
        total += len(block["text"].strip())
    return total
