# Puts the text of a page in the order in which a person reads it, also with two columns.
# Used by: pdf_reader.py
#
# A "piece" is one text line or one table: {"type", "text", "top", "side", "height"}.
# The type is "text", "heading", "table" or "margin" (running title and page number).
# The side is "left", "right" or "full" (as wide as both columns).

from pdfplumber.utils import cluster_objects

from config import (
    FOOTER_HEIGHT,
    HEADER_HEIGHT,
    MIN_COLOR_DIFFERENCE,
    MIN_COLUMN_GAP,
    MIN_HEADING_SIZE,
    PARAGRAPH_GAP,
    ROTATED_TEXT,
    SAME_LINE_DISTANCE,
)


def get_line_pieces(page):
    """Return all text lines of a page. A line that runs over two columns becomes two pieces."""
    words = page.extract_words(y_tolerance=SAME_LINE_DISTANCE, return_chars=True, **ROTATED_TEXT)
    middle = page.width / 2
    pieces = []
    for line_words in cluster_objects(words, "top", SAME_LINE_DISTANCE):
        line_words = sorted(line_words, key=get_left_side)
        if is_header_or_footer(line_words, page.height):
            # A page number must not end up in the middle of a sentence
            piece = make_line_piece(line_words, "full")
            piece["type"] = "margin"
            pieces.append(piece)
        else:
            pieces.extend(split_line(line_words, middle))
    return pieces


def get_left_side(word):
    """Return the left position of a word. Used for sorting."""
    return word["x0"]


def is_header_or_footer(line_words, page_height):
    """Check if a line is at the very top or at the very bottom of the page."""
    top = line_words[0]["top"]
    return top < HEADER_HEIGHT or top > page_height - FOOTER_HEIGHT


def split_line(line_words, middle):
    """Split a line at the middle of the page, but only if there is a column gap."""
    left_words = [word for word in line_words if word["x1"] <= middle]
    right_words = [word for word in line_words if word["x0"] >= middle]
    if len(left_words) + len(right_words) < len(line_words):
        return [make_line_piece(line_words, "full")]  # One word is printed across the middle
    if not right_words:
        return [make_line_piece(left_words, "left")]
    if not left_words:
        return [make_line_piece(right_words, "right")]

    gap = right_words[0]["x0"] - left_words[-1]["x1"]
    if gap < MIN_COLUMN_GAP:  # Just a normal space between two words
        return [make_line_piece(line_words, "full")]
    return [make_line_piece(left_words, "left"), make_line_piece(right_words, "right")]


def make_line_piece(words, side):
    """Create one text piece from the words of a line."""
    text = " ".join(word["text"] for word in words)
    line_type = "heading" if is_heading(words) else "text"
    height = words[0]["bottom"] - words[0]["top"]
    return {"type": line_type, "text": text, "top": words[0]["top"], "side": side, "height": height}


def is_heading(words):
    """Check if a line is a heading: every word is colored and not smaller than normal text."""
    for word in words:
        first_letter = word["chars"][0]
        if first_letter["size"] < MIN_HEADING_SIZE or not is_colored(first_letter):
            return False
    return True


def is_colored(letter):
    """Check if a letter has a real color, so not black, gray or white."""
    color = letter["non_stroking_color"]
    if not isinstance(color, (tuple, list)) or len(color) != 3:  # 3 numbers = red, green, blue
        return False
    return max(color) - min(color) > MIN_COLOR_DIFFERENCE


def belongs_together(previous, piece):
    """Check if a line continues the paragraph or the heading of the line before it."""
    if previous["type"] != piece["type"] or piece["type"] == "table":
        return False
    if previous["side"] != piece["side"]:
        return True  # A sentence often continues at the top of the next column
    return piece["top"] - previous["top"] <= PARAGRAPH_GAP * piece["height"]


def make_table_piece(table, middle):
    """Create one piece from a table, and find out in which column it is."""
    left, top, right, _bottom = table["box"]
    side = "full"
    if right <= middle:
        side = "left"
    elif left >= middle:
        side = "right"
    return {"type": "table", "text": table["text"], "top": top, "side": side, "height": 0}


def sort_pieces(pieces):
    """Sort like a reader: the left column, then the right column, then the next full piece."""
    ordered = []
    left_column = []
    right_column = []
    for piece in sorted(pieces, key=get_top):
        if piece["side"] == "left":
            left_column.append(piece)
        elif piece["side"] == "right":
            right_column.append(piece)
        else:  # A full piece ends both columns. Below it, they start again.
            ordered += left_column + right_column + [piece]
            left_column = []
            right_column = []
    return ordered + left_column + right_column


def get_top(piece):
    """Return the distance of a piece from the top of the page. Used for sorting."""
    return piece["top"]
