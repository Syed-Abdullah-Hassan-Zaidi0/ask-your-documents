# Asks questions in the terminal. Several questions are one conversation.
# Run it with: python ask.py "What were IT exports in 2024-25?" "and in 2023-24?"
# Used by: you, to try the answers without the app.

import sys

from answer import answer_question, format_source
from llm import LLMError
from search import build_index, load_chunks


def main():
    """Answer all questions from the command line, one after the other."""
    if len(sys.argv) < 2:
        print('Please write a question in quotes: python ask.py "your question"')
        return
    try:
        index = build_index(load_chunks())
        history = []
        for question in sys.argv[1:]:
            result = answer_question(question, index, history)
            print_result(result)
            history.append({"question": result["full_question"], "answer": result["answer"]})
    except LLMError as error:
        print("ERROR:", error)


def print_result(result):
    """Print the answer, and the sources below every statement."""
    print(f"\nQ: {result['question']}")
    if result["full_question"] != result["question"]:
        print(f"   (searched for: {result['full_question']})")
    if not result["statements"]:
        print(result["answer"])
    for statement in result["statements"]:
        print(f"- {statement['text']}")
        for source in statement["sources"]:
            print(f"    [{format_source(source)}]")
        if statement["unproven_numbers"]:
            print(f"    CHECK: calculated or not in the source: {statement['unproven_numbers']}")
    if result["missing"]:
        print(f"Not in the documents: {result['missing']}")


if __name__ == "__main__":
    main()
