# Stage 4: writes an answer from the chunks that the search has found, and checks its sources.
# Used by: ask.py (and later by the accuracy test and the app).

import re

from config import HISTORY_TURNS
from llm import ask_llm
from prompts import (
    ANSWER_INSTRUCTIONS,
    ANSWER_SCHEMA,
    REWRITE_INSTRUCTIONS,
    REWRITE_SCHEMA,
    make_answer_prompt,
    make_rewrite_prompt,
)
from search import search_reranked

NOT_FOUND = "The documents do not contain the answer to this question."


def answer_question(question, index, history=(), search=search_reranked, api_key=None):
    """Answer one question. Return the answer, its checked statements and the chunks found."""
    full_question = make_full_question(question, history, api_key)
    chunks = search(full_question, index)
    prompt = make_answer_prompt(full_question, chunks)
    reply = ask_llm(ANSWER_INSTRUCTIONS, prompt, ANSWER_SCHEMA, api_key)
    statements = check_statements(reply, full_question, chunks)
    return {
        "question": question,
        "full_question": full_question,
        "answer": " ".join(statement["text"] for statement in statements) or NOT_FOUND,
        "statements": statements,  # An empty list means: not found in the documents
        "missing": reply["missing"] if statements else "",  # The part without an answer
        "chunks": chunks,
    }


def make_full_question(question, history, api_key=None):
    """Turn a follow-up such as "and in 2023?" into a full question, because the search has no memory."""
    if not history:  # The first question needs no rewriting, so we save one request
        return question
    prompt = make_rewrite_prompt(question, history[-HISTORY_TURNS:])
    reply = ask_llm(REWRITE_INSTRUCTIONS, prompt, REWRITE_SCHEMA, api_key)
    return reply["full_question"].strip() or question


def check_statements(reply, question, chunks):
    """Keep only the statements of the AI that have a real source."""
    if not reply["can_answer"]:
        return []
    statements = []
    for statement in reply["statements"]:
        sources = find_sources(statement["passages"], chunks)
        if sources:  # A statement without a real source could be invented, so we drop it
            statements.append({
                "text": statement["text"],
                "sources": sources,
                "unproven_numbers": find_unproven_numbers(statement["text"], question, sources),
            })
    return statements


def find_sources(passage_numbers, chunks):
    """Return the chunks that a statement cites. Numbers that we never sent are ignored."""
    sources = []
    for number in passage_numbers:
        if 1 <= number <= len(chunks) and chunks[number - 1] not in sources:
            sources.append(chunks[number - 1])
    return sources


def find_unproven_numbers(text, question, sources):
    """Return the numbers that are not in the sources: calculated by the AI, or wrong."""
    known_text = question
    for source in sources:
        known_text += f" {source['title']} {source['text']}"
    known_numbers = find_numbers(known_text)
    return [number for number in find_numbers(text) if number not in known_numbers]


def find_numbers(text):
    """Return all numbers of a text, without commas, so that 1,214 and 1214 are the same."""
    return re.findall(r"\d+(?:\.\d+)?", text.replace(",", ""))


def format_source(chunk):
    """Write a source for the user, such as: Economic Survey 2024-25, page 7"""
    return f"{chunk['title']}, page {chunk['page']}"
