# An empty stand-in, used only by the live demo (see index.html).
# pdfplumber loads the package pypdfium2 to draw pages as pictures. It does not exist for the
# browser, and this app never draws pages. With this file, pdfplumber can still read text.


class PdfiumError(Exception):
    """pdfplumber mentions this error by name."""
