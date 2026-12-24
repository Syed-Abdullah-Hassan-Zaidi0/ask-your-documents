# Finds the tables on a PDF page and turns them into text.
# Used by: pdf_reader.py

import textwrap

from config import (
    HEADER_HEIGHT,
    MAX_ROW_HEIGHT,
    MAX_TEXT_DIFFERENCE,
    MIN_ROW_HEIGHT,
    MIN_TABLE_COLUMNS,
    MIN_TABLE_ROWS,
    POINTS_PER_CHARACTER,
    ROTATED_TEXT,
    TOUCH_DISTANCE,
)


def find_tables(page):
    """Return every real table of a page, with its position (box) and its text."""
    tables = []
    for small_table in page.find_tables():
        if is_inside_a_table(small_table.bbox, tables):
            continue  # We already have this part, because we made another table wider
        table = read_full_table(page, small_table.bbox)
        if table is not None:
            tables.append(table)
    return tables


def is_inside_a_table(box, tables):
    """Check if the middle of a box is inside a table that we already found."""
    middle_x = (box[0] + box[2]) / 2
    middle_y = (box[1] + box[3]) / 2
    for table in tables:
        left, top, right, bottom = table["box"]
        if left <= middle_x <= right and top <= middle_y <= bottom:
            return True
    return False


def read_full_table(page, small_box):
    """Read a table with its first and last column. Return None if it is not a real table."""
    left, top, right, bottom = find_full_box(page, small_box)
    # Many tables have no line at the left and right side. pdfplumber then loses the
    # first and the last column. So we tell it where the two missing lines should be.
    settings = {"explicit_vertical_lines": [left, right]}
    table = page.crop((left, top, right, bottom), strict=False).find_table(settings)
    if table is None:
        return None
    rows = remove_empty_columns(table.extract(**ROTATED_TEXT))
    if len(rows) < MIN_TABLE_ROWS or len(rows[0]) < MIN_TABLE_COLUMNS:
        return None
    if not has_all_text(page, table.bbox, table_to_text(rows)):
        return None  # For example a colored box with several small tables in it
    return {"box": table.bbox, "text": table_to_text(repeat_merged_labels(rows))}


def repeat_merged_labels(rows):
    """Write the label of a merged first cell into every row that it covers."""
    # A year is often printed once for several rows. Without it, the AI mixed up the years.
    new_rows = []
    label = None
    for row in rows:
        if row[0] is not None:  # None = covered by the cell above. Empty text = really empty.
            label = row[0]
        new_rows.append([label] + row[1:])
    return new_rows


def has_all_text(page, box, table_text):
    """Check that a table did not lose or repeat text. Otherwise we read it as normal text."""
    printed = len(page.crop(box, strict=False).extract_text().replace(" ", "").replace("\n", ""))
    found = len(table_text.replace(" ", "").replace("|", "").replace("\n", ""))
    return abs(printed - found) <= MAX_TEXT_DIFFERENCE * printed


def find_full_box(page, small_box):
    """Make the box of a table as wide as its horizontal lines, and add its title row."""
    left, top, right, bottom = small_box
    lines = []  # The horizontal lines that touch this table from the left or right
    for edge in page.horizontal_edges:
        if edge["x1"] >= left - TOUCH_DISTANCE and edge["x0"] <= right + TOUCH_DISTANCE:
            lines.append(edge)

    # The title is printed between the table and the next line above it.
    # Without the title, nobody can know what the numbers in the table mean.
    top = find_line_above(lines, top)
    for line in lines:
        if top - TOUCH_DISTANCE <= line["top"] <= bottom + TOUCH_DISTANCE:
            left = min(left, line["x0"])
            right = max(right, line["x1"])
    # One extra point, so that the outer lines are not cut off
    return left, top - 1, right, bottom + 1


def find_line_above(lines, table_top):
    """Return the height of the nearest line above the table, or the table top if there is none."""
    nearest = None
    for line in lines:
        if line["top"] < HEADER_HEIGHT:
            continue  # This line belongs to the page header, not to a table
        distance = table_top - line["top"]
        if MIN_ROW_HEIGHT <= distance <= MAX_ROW_HEIGHT:
            if nearest is None or line["top"] > nearest:
                nearest = line["top"]
    return table_top if nearest is None else nearest


def remove_empty_columns(rows):
    """Remove columns without any text. They come from double lines and decoration."""
    used_columns = []
    for column in range(len(rows[0])):
        if any(clean_cell(row[column]) for row in rows):
            used_columns.append(column)
    return [[row[column] for column in used_columns] for row in rows]


def table_to_text(rows):
    """Turn table rows into text with one line per row, such as: Year | Sales"""
    lines = []
    for row in rows:
        cells = [clean_cell(cell) for cell in row]
        if any(cells):  # Skip rows without any text
            lines.append(" | ".join(cells))
    return "\n".join(lines)


def clean_cell(cell):
    """Return the cell as text on one line. An empty cell becomes an empty text."""
    if cell is None:  # pdfplumber gives None for empty and merged cells
        return ""
    return " ".join(cell.split())


def read_page_as_table(page):
    """Read a page full of numbers. Spaces keep every number below its own column title."""
    text = page.extract_text(layout=True, x_density=POINTS_PER_CHARACTER, **ROTATED_TEXT)
    lines = [line.rstrip() for line in text.split("\n") if line.strip()]
    return textwrap.dedent("\n".join(lines))  # Remove the empty space of the left page margin
