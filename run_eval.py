# Stage 5: the accuracy test. Asks all questions with one search version and saves every result.
# Run it with: python run_eval.py meaning   (or: hybrid, reranked). It continues where it stopped.
# Show the comparison with: python run_eval.py table
# Used by: you. The app shows the same table.

import json
import sys
import time

from answer import answer_question
from config import EVAL_RESULTS_FOLDER, EVAL_WAIT_SECONDS, LIMIT_MAX_WAITS, QUESTIONS_PATH
from llm import LLMError
from search import build_index, load_chunks, search_by_meaning, search_hybrid, search_reranked

VERSIONS = {"meaning": search_by_meaning, "hybrid": search_hybrid, "reranked": search_reranked}


def main():
    """Run one version, or print the table."""
    name = sys.argv[1] if len(sys.argv) == 2 else ""
    if name in VERSIONS:
        run_version(name)
    elif name == "table":
        for row in make_table():
            print(row)
    else:
        print("Please write one of these: meaning, hybrid, reranked, table")


def run_version(name):
    """Ask all questions that have no saved result yet."""
    questions = json.loads(QUESTIONS_PATH.read_text(encoding="utf-8"))
    results = load_results(name)
    done = {result["id"] for result in results}
    index = build_index(load_chunks())
    for question in questions:
        if question["id"] in done:
            continue
        reply = ask_with_waiting(question["question"], index, VERSIONS[name])
        results.append(grade(question, reply))
        path = EVAL_RESULTS_FOLDER / f"{name}.json"
        path.write_text(json.dumps(results, ensure_ascii=False, indent=1), encoding="utf-8")
        print(name, question["id"], "correct" if results[-1]["correct"] else "WRONG", flush=True)


def ask_with_waiting(question, index, search):
    """Ask one question. If Gemini is busy or the limit is reached, wait and try again."""
    for _ in range(LIMIT_MAX_WAITS):
        try:
            return answer_question(question, index, search=search)
        except LLMError as error:
            print(f"{error} Waiting {EVAL_WAIT_SECONDS} seconds ...", flush=True)
            time.sleep(EVAL_WAIT_SECONDS)
    raise LLMError("The limit is still reached. Run the same command again later.")


def grade(question, reply):
    """Compare one reply with the correct pages and the correct answer."""
    found = [{"document": chunk["document"], "page": chunk["page"]} for chunk in reply["chunks"]]
    return {
        "id": question["id"],
        "type": question["type"],
        "reply": reply["answer"],
        "found_pages": found,
        "pages_found": has_all_pages(question["pages"], found),
        "first_is_correct": any(found[0] in group for group in question["pages"]),
        "correct": is_correct(question, reply),
    }


def has_all_pages(groups, found):
    """Check that every needed page was found. A group holds pages with the same fact."""
    return all(any(page in found for page in group) for group in groups)


def is_correct(question, reply):
    """Check that the reply contains every needed fact, or says that there is no answer."""
    if question["type"] == "no answer":
        return not reply["statements"]
    text = reply["answer"].lower()
    return all(any(fact in text for fact in choices) for choices in question["must_contain"])


def load_results(name):
    """Load the saved results of one version."""
    path = EVAL_RESULTS_FOLDER / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def make_table():
    """Count the results of every version. Return one dictionary per version."""
    rows = []
    for name in VERSIONS:
        results = load_results(name)
        with_pages = [result for result in results if result["type"] != "no answer"]
        rows.append({
            "Search": name,
            "Pages in top 5": count(with_pages, "pages_found"),
            "Correct page first": count(with_pages, "first_is_correct"),
            "Correct answers": count(results, "correct"),
        })
        for kind in ["direct", "two pages", "no answer"]:
            rows[-1][f"Correct: {kind}"] = count([r for r in results if r["type"] == kind], "correct")
    return rows


def count(results, field):
    """Write a score, such as: 30 / 35"""
    return f"{sum(result[field] for result in results)} / {len(results)}"


if __name__ == "__main__":
    main()
