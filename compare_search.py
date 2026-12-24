# Shows the results of the three search versions for one question, side by side.
# Run it with: python compare_search.py "What were IT exports in 2024-25?"
# Used by: you, to see how the versions differ.

import sys

from llm import LLMError
from search import build_index, load_chunks, search_by_meaning, search_hybrid, search_reranked

VERSIONS = {"1. Meaning": search_by_meaning, "2. Hybrid": search_hybrid, "3. Reranked": search_reranked}


def main():
    """Read the question from the command line and print the results of every version."""
    if len(sys.argv) != 2:
        print('Please write one question in quotes: python compare_search.py "your question"')
        return
    try:
        index = build_index(load_chunks())
        for name, search in VERSIONS.items():
            print_results(name, search(sys.argv[1], index))
    except LLMError as error:
        print("ERROR:", error)


def print_results(name, chunks):
    """Print document, page and section of every chunk."""
    print(f"\n{name}")
    for rank, chunk in enumerate(chunks, start=1):
        print(f"  {rank}. {chunk['document']}, page {chunk['page']}: {chunk['section']}")


if __name__ == "__main__":
    main()
