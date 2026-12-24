# Draws the retro design: colors, title window and the waiting animation.
# The design itself is in the folder "design" (HTML and CSS). Used by: app.py

import base64
from contextlib import contextmanager

import streamlit as st

from config import DESIGN_FOLDER


def draw_header():
    """Load the retro style and draw the title with the flying PDF pages."""
    st.html(DESIGN_FOLDER / "retro.css")
    html = (DESIGN_FOLDER / "header.html").read_text(encoding="utf-8")
    for name in ["title.svg", "flying_pages.svg"]:
        html = html.replace(name, make_image_address(name))
    st.html(html)


def make_image_address(name):
    """Return a drawing as text for the page, because Streamlit does not serve our folder."""
    data = base64.b64encode((DESIGN_FOLDER / name).read_bytes()).decode()
    return f"data:image/svg+xml;base64,{data}"


@contextmanager
def show_scanner(message):
    """Show the scanner as long as the code inside the "with" block is running."""
    place = st.empty()
    html = (DESIGN_FOLDER / "scanner.html").read_text(encoding="utf-8")
    place.html(html.replace("MESSAGE", message))
    try:
        yield
    finally:  # Also after an error, because the scanner would run forever
        place.empty()
