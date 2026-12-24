# Stage 2: splits all pages from data/pages.json into chunks and saves them in data/chunks.json.
# Run it with: python split_documents.py
# Used by: you, every time after read_documents.py.

import json

import pandas as pd

from chunker import split_pages
from config import CHUNKS_PATH, MAX_CHUNK_WORDS, PAGES_PATH, SOURCES_PATH


def main():
    """Split all documents, show a report and save the chunks."""
    if not PAGES_PATH.exists():
        print("data/pages.json is missing. Please run read_documents.py first.")
        return
    pages = json.loads(PAGES_PATH.read_text(encoding="utf-8"))
    chunks = split_all(pages)
    add_titles(chunks)
    print_report(chunks)
    CHUNKS_PATH.write_text(json.dumps(chunks, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nSaved {len(chunks)} chunks in {CHUNKS_PATH.name}")


def split_all(pages):
    """Split every document alone, so that a section name never moves into the next document."""
    chunks = []
    for name in sorted({page["document"] for page in pages}):
        document_pages = [page for page in pages if page["document"] == name]
        chunks += split_pages(document_pages)
    return chunks


def add_titles(chunks):
    """Add the title from sources.csv to every chunk, because the title contains the year."""
    sources = pd.read_csv(SOURCES_PATH)
    titles = dict(zip(sources["file"], sources["title"]))
    for chunk in chunks:
        chunk["title"] = titles.get(chunk["document"], chunk["document"])


def print_report(chunks):
    """Print the number of chunks per document and their size in words."""
    table = pd.DataFrame(chunks)
    table["words"] = table["text"].str.split().str.len()
    report = table.groupby("document")["words"].agg(["count", "min", "median", "max"])
    print(report.astype(int).to_string())
    long_chunks = (table["words"] > MAX_CHUNK_WORDS).sum()
    print(f"\nChunks with more than {MAX_CHUNK_WORDS} words: {long_chunks}")


if __name__ == "__main__":
    main()
