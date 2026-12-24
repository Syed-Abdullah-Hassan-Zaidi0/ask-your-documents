# Creates a small PDF for the tests, so that we know exactly what is on each page.
# Used by: tests/test_read_documents.py

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

TABLE_ROWS = [["Year", "Sales"], ["2022", "100"], ["2023", "150"]]


def make_test_pdf(path):
    """Create 3 pages: 1 = text, table, text. 2 = empty, like a scan. 3 = text."""
    normal = getSampleStyleSheet()["Normal"]
    table = Table(TABLE_ROWS)
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 1, colors.black)]))
    content = [
        Paragraph("This sentence is before the table.", normal),
        Spacer(1, 20),
        table,
        Spacer(1, 20),
        Paragraph("This sentence is after the table.", normal),
        PageBreak(),
        Spacer(1, 20),  # Page 2 has no text at all
        PageBreak(),
        Paragraph("This sentence is on the third page.", normal),
    ]
    SimpleDocTemplate(str(path), pagesize=A4).build(content)
