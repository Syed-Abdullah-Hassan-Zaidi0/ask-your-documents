# Stage 1: reads all PDFs in documents/, prints a report and saves the pages in data/pages.json.
# Run it with: python read_documents.py
# Used by: you, once, and again whenever you add or remove a PDF.

import json

import pandas as pd

from config import DOCUMENTS_FOLDER, PAGES_PATH, SOURCES_PATH
from pdf_reader import read_pdf


def main():
    """Read all documents, show the report and save the result."""
    pdf_paths = sorted(DOCUMENTS_FOLDER.glob("*.pdf"))
    if not pdf_paths:
        print("The documents/ folder is empty. Please put 8 to 10 PDF files in it.")
        return

    print_source_problems(pdf_paths)
    all_pages, failed_files = read_all(pdf_paths)
    print_report(all_pages, failed_files)
    save_pages(all_pages)


def read_all(pdf_paths):
    """Read every PDF. Return all pages, and the files that could not be opened."""
    all_pages = []
    failed_files = []
    for path in pdf_paths:
        print(f"Reading {path.name} ...")
        try:
            all_pages.extend(read_pdf(path, path.name))
        except Exception as error:  # One broken PDF must not stop the other files
            failed_files.append(f"{path.name} ({type(error).__name__})")
    return all_pages, failed_files


def find_source_problems(pdf_names, listed_names):
    """Compare the folder with sources.csv, because every answer must have a known source."""
    problems = []
    for name in sorted(set(pdf_names) - set(listed_names)):
        problems.append(f"{name} is in documents/ but not in sources.csv")
    for name in sorted(set(listed_names) - set(pdf_names)):
        problems.append(f"{name} is in sources.csv but not in documents/")
    return problems


def print_source_problems(pdf_paths):
    """Print every difference between documents/ and sources.csv."""
    sources = pd.read_csv(SOURCES_PATH)
    pdf_names = [path.name for path in pdf_paths]
    for problem in find_source_problems(pdf_names, sources["file"]):
        print("WARNING:", problem)


def summarize_document(pages):
    """Count the pages and tables of one document, and list its pages without text."""
    table_count = 0
    pages_without_text = []
    for page in pages:
        if not page["has_text"]:
            pages_without_text.append(page["page"])
        for block in page["blocks"]:
            if block["type"] == "table":
                table_count += 1
    return {"pages": len(pages), "tables": table_count, "no_text": pages_without_text}


def print_report(all_pages, failed_files):
    """Print one line per document, so that problems are visible and not hidden."""
    print("\nREPORT")
    for name in sorted({page["document"] for page in all_pages}):
        pages = [page for page in all_pages if page["document"] == name]
        summary = summarize_document(pages)
        print(f"{name}: {summary['pages']} pages, {summary['tables']} tables")
        if summary["no_text"]:
            print(f"  WARNING: no text on pages {summary['no_text']} (scan, picture or empty page)")
    for failed_file in failed_files:
        print(f"ERROR: could not read {failed_file}")


def save_pages(all_pages):
    """Save the pages as JSON, so the next stage does not have to read the PDFs again."""
    PAGES_PATH.parent.mkdir(exist_ok=True)
    text = json.dumps(all_pages, ensure_ascii=False, indent=2)
    PAGES_PATH.write_text(text, encoding="utf-8")
    print(f"\nSaved {len(all_pages)} pages in {PAGES_PATH.name}")


if __name__ == "__main__":
    main()
