# Saves the answers of the suggested questions, so that visitors can see them without a key.
# Run it with: python save_answers.py   (it continues where it stopped)
# To renew everything after a change, delete saved_answers.json first.

import json

from config import ALL_DOCUMENTS, SAVED_ANSWERS_PATH, SUGGESTIONS_PATH
from run_eval import ask_with_waiting
from search import build_index, filter_index, load_chunks, search_reranked


def main():
    """Ask Gemini the suggested questions of every document."""
    full_index = build_index(load_chunks())
    suggestions = json.loads(SUGGESTIONS_PATH.read_text(encoding="utf-8"))
    saved = load_saved_answers()
    for document, questions in suggestions.items():
        index = full_index
        if document != ALL_DOCUMENTS:
            index = filter_index(full_index, document)
        answers = saved.setdefault(document, {})
        for question in questions:
            if question not in answers:
                answers[question] = ask_with_waiting(question, index, search_reranked)
                save(saved)
                print(document, "|", question, "->", answers[question]["answer"], flush=True)


def load_saved_answers():
    """Load the saved answers: document -> question -> result."""
    if not SAVED_ANSWERS_PATH.exists():
        return {}
    return json.loads(SAVED_ANSWERS_PATH.read_text(encoding="utf-8"))


def save(answers):
    """Write all answers to the file."""
    text = json.dumps(answers, ensure_ascii=False, indent=1)
    SAVED_ANSWERS_PATH.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    main()
