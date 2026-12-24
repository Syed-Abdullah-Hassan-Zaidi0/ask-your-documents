# All settings live in this one file, so they are easy to find and change.
# Used by: every other file in the project.

import os
import tomllib
from pathlib import Path

PROJECT_FOLDER = Path(__file__).parent

# Stage 1: read the documents
DOCUMENTS_FOLDER = PROJECT_FOLDER / "documents"  # Put the PDF files here
SOURCES_PATH = PROJECT_FOLDER / "sources.csv"  # File name, title and download link of each PDF
PAGES_PATH = PROJECT_FOLDER / "data" / "pages.json"  # The result of read_documents.py

MIN_PAGE_CHARACTERS = 20  # A page with fewer characters counts as "no text" (probably a scan)

# Sizes on a PDF page are measured in points. 72 points = 1 inch.
HEADER_HEIGHT = 80  # The top part of a page, with the running title
FOOTER_HEIGHT = 45  # The bottom part of a page, with the page number
MIN_COLUMN_GAP = 12  # The empty space between two text columns is at least this wide
SAME_LINE_DISTANCE = 2  # Words with almost the same height belong to one line

PARAGRAPH_GAP = 1.35  # A new paragraph starts if the next line is lower than 1.35 x the text height
MIN_HEADING_SIZE = 10.5  # Headings are colored and at least this big. Colored sources are smaller.
MIN_COLOR_DIFFERENCE = 0.1  # Black, gray and white have equal parts of red, green and blue

MIN_TABLE_ROWS = 2  # Smaller "tables" are usually just a box drawn around some text
MIN_TABLE_COLUMNS = 2
TOUCH_DISTANCE = 3  # Two lines that are this close count as touching
MIN_ROW_HEIGHT = 6  # A smaller distance between two lines is a double line, not a row
MAX_ROW_HEIGHT = 30  # A title row above a table is not higher than this

MAX_TEXT_DIFFERENCE = 0.05  # A table may lose or repeat at most 5% of its characters

# Text that is turned by 90 degrees is printed from bottom to top. Without this it comes out backwards.
ROTATED_TEXT = {"char_dir_rotated": "btt", "line_dir_rotated": "ltr"}

MAX_NUMBER_SHARE = 0.5  # More than half of the characters in numbers: the page is one big table
POINTS_PER_CHARACTER = 4  # How closely we copy the empty space of such a page. Smaller = wider

# Stage 2: split the pages into chunks. All sizes are in words.
CHUNKS_PATH = PROJECT_FOLDER / "data" / "chunks.json"  # The result of split_documents.py
MIN_CHUNK_WORDS = 300  # A new heading starts a new chunk only after this many words
MAX_CHUNK_WORDS = 500  # Only a big table or one very long paragraph may be longer
OVERLAP_WORDS = 40  # The end of a chunk is repeated at the start of the next one
MIN_LAST_CHUNK_WORDS = 100  # A smaller rest at the end of a page joins the chunk before it

# Gemini
ANSWER_MODEL = "gemini-3.5-flash-lite"  # Reranks the chunks (and later writes the answers)
EMBEDDING_MODEL = "gemini-embedding-2"  # Turns text into vectors
KEY_NAME = "GEMINI_API_KEY"  # The name of the key, in the environment or in the secrets file
SECRETS_PATH = PROJECT_FOLDER / ".streamlit" / "secrets.toml"
GEMINI_TIMEOUT_SECONDS = 60  # Stop waiting for one request after this time
GEMINI_ATTEMPTS = 2  # If Gemini is busy, try one more time and then give up

# Stage 3: search
EMBEDDINGS_PATH = PROJECT_FOLDER / "data" / "embeddings.npz"  # Saved vectors
VECTOR_SIZE = 768  # Numbers per vector. Google recommends 768, 1536 or 3072. 768 is the smallest file.
TEXTS_PER_REQUEST = 10  # How many texts we send to the embedding model at once
LIMIT_WAIT_SECONDS = 60  # The free limit counts per minute, so we wait one minute
LIMIT_MAX_WAITS = 10  # After this many waits, the daily limit is probably used up
CANDIDATE_COUNT = 20  # Every search method gives its best 20 chunks
RESULT_COUNT = 5  # The answer is written from the best 5 chunks
RRF_CONSTANT = 60  # The usual value for Reciprocal Rank Fusion. Bigger = rank 1 counts less extra.

# Stage 4: answer
HISTORY_TURNS = 3  # A follow-up question may refer to the last 3 questions and answers

# Stage 5: accuracy test
QUESTIONS_PATH = PROJECT_FOLDER / "eval" / "questions.json"
EVAL_RESULTS_FOLDER = PROJECT_FOLDER / "eval" / "results"
EVAL_WAIT_SECONDS = 20  # Wait this long when Gemini is busy, and then ask again

# Stage 6: app
DESIGN_FOLDER = PROJECT_FOLDER / "design"  # HTML and CSS of the retro design
SAVED_ANSWERS_PATH = PROJECT_FOLDER / "saved_answers.json"  # Made by save_answers.py
MAX_UPLOAD_PAGES = 40  # A bigger file would use up the free limit
SUGGESTIONS_PATH = PROJECT_FOLDER / "suggested_questions.json"  # Questions per document
ALL_DOCUMENTS = "all"  # The choice to search in every document


def get_api_key():
    """Find the Gemini key. Return None if there is no key. Never print the key."""
    if os.environ.get(KEY_NAME):
        return os.environ[KEY_NAME]
    if SECRETS_PATH.exists():
        # utf-8-sig, because Notepad sometimes adds an invisible mark at the start of a file
        return tomllib.loads(SECRETS_PATH.read_text(encoding="utf-8-sig")).get(KEY_NAME)
    return None
