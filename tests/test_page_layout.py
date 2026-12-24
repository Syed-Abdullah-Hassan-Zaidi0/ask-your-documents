# Tests for difficult page layouts: pdf_columns.py and pdf_tables.py.
# Every test draws a small page that copies a problem we found in the real documents.
# Run them with: python -m pytest

from reportlab.lib.pagesizes import letter
from reportlab.pdfgen.canvas import Canvas

from pdf_reader import read_pdf
from pdf_tables import repeat_merged_labels

LEFT_COLUMN = 80  # Left side of each column, in points
RIGHT_COLUMN = 320
ROW_HEIGHT = 20


def read_drawing(tmp_path, draw):
    """Create a one-page PDF with a drawing function, and return the blocks we read from it."""
    path = tmp_path / "drawing.pdf"
    canvas = Canvas(str(path), pagesize=letter)
    draw(canvas)
    canvas.save()
    return read_pdf(path, "drawing.pdf")[0]["blocks"]


def read_lines(tmp_path, draw):
    """Return all lines of a drawing in reading order."""
    lines = []
    for block in read_drawing(tmp_path, draw):
        lines += block["text"].split("\n")
    return lines


def draw_open_table(canvas, top):
    """Draw a table with a title, but without lines at its left and right side."""
    rows = [["Table 1: Sales", "", ""], ["Year", "North", "South"], ["2023", "10", "20"]]
    for number, row in enumerate(rows):
        canvas.line(80, top - number * ROW_HEIGHT, 530, top - number * ROW_HEIGHT)
        for x, cell in zip([85, 255, 405], row):
            canvas.drawString(x, top - number * ROW_HEIGHT - 14, cell)
    bottom = top - len(rows) * ROW_HEIGHT
    canvas.line(80, bottom, 530, bottom)
    for x in [250, 400]:  # Only the two inner lines, and not through the title row
        canvas.line(x, top - ROW_HEIGHT, x, bottom)


def test_two_columns_are_read_one_after_the_other(tmp_path):
    """The left column must be complete before the right column starts."""
    def draw(canvas):
        for number, height in enumerate([600, 580], start=1):
            canvas.drawString(LEFT_COLUMN, height, f"left line {number}")
            canvas.drawString(RIGHT_COLUMN, height, f"right line {number}")

    lines = read_lines(tmp_path, draw)
    assert lines == ["left line 1", "left line 2", "right line 1", "right line 2"]


def test_columns_start_again_below_a_full_line(tmp_path):
    """Text above a wide title must not be mixed with the columns below it."""
    def draw(canvas):
        canvas.drawString(LEFT_COLUMN, 600, "left above")
        canvas.drawString(RIGHT_COLUMN, 600, "right above")
        canvas.drawString(LEFT_COLUMN, 580, "A wide title that is printed across the middle of the page")
        canvas.drawString(LEFT_COLUMN, 560, "left below")
        canvas.drawString(RIGHT_COLUMN, 560, "right below")

    lines = read_lines(tmp_path, draw)
    assert lines[:2] == ["left above", "right above"]
    assert lines[3:] == ["left below", "right below"]


def test_page_number_is_not_inside_the_text(tmp_path):
    """The page number at the bottom left must come after the right column."""
    def draw(canvas):
        canvas.drawString(LEFT_COLUMN, 600, "left text")
        canvas.drawString(RIGHT_COLUMN, 600, "right text")
        canvas.drawString(LEFT_COLUMN, 20, "264")

    assert read_lines(tmp_path, draw) == ["left text", "right text", "264"]


def test_first_and_last_table_column_are_kept(tmp_path):
    """A table without side lines must keep its title, its labels and its last column."""
    blocks = read_drawing(tmp_path, lambda canvas: draw_open_table(canvas, 600))
    assert len(blocks) == 1 and blocks[0]["type"] == "table"
    rows = blocks[0]["text"].split("\n")
    assert rows[0].startswith("Table 1: Sales")
    assert rows[1:] == ["Year | North | South", "2023 | 10 | 20"]


def test_turned_text_is_not_backwards(tmp_path):
    """Text that is turned by 90 degrees must be readable."""
    def draw(canvas):
        canvas.drawString(LEFT_COLUMN, 600, "This is a normal line of text")
        canvas.translate(100, 300)
        canvas.rotate(90)
        canvas.drawString(0, 0, "Enrolment")

    assert "Enrolment" in read_lines(tmp_path, draw)


def test_page_full_of_numbers_is_one_table(tmp_path):
    """Rows of a statistics page must stay together, although there is a gap in the middle."""
    def draw(canvas):
        for number in range(8):
            height = 600 - number * ROW_HEIGHT
            canvas.drawString(LEFT_COLUMN, height, f"{2010 + number}")
            canvas.drawString(200, height, "124.75")
            canvas.drawString(400, height, "435.98")

    blocks = read_drawing(tmp_path, draw)
    assert len(blocks) == 1 and blocks[0]["type"] == "table"
    assert blocks[0]["text"].split("\n")[0].split() == ["2010", "124.75", "435.98"]


def test_headings_and_paragraphs_are_found(tmp_path):
    """A big colored line is a heading, and a larger gap starts a new paragraph."""
    def draw(canvas):
        canvas.setFillColorRGB(0, 0.4, 0)
        canvas.drawString(LEFT_COLUMN, 600, "Green heading")
        canvas.setFillColorRGB(0, 0, 0)
        canvas.drawString(LEFT_COLUMN, 580, "First paragraph,")
        canvas.drawString(LEFT_COLUMN, 566, "second line.")
        canvas.drawString(LEFT_COLUMN, 540, "Second paragraph.")

    assert read_drawing(tmp_path, draw) == [
        {"type": "heading", "text": "Green heading"},
        {"type": "text", "text": "First paragraph,\nsecond line."},
        {"type": "text", "text": "Second paragraph."},
    ]


def test_merged_year_is_repeated_in_every_row():
    """A year that covers two rows must be in both, but an empty cell must stay empty."""
    rows = [["2024", "Punjab"], [None, "Sindh"], ["", "Total"]]
    assert repeat_merged_labels(rows) == [["2024", "Punjab"], ["2024", "Sindh"], ["", "Total"]]
