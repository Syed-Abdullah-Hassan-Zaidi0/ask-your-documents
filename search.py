# Stage 3: finds the best chunks for a question, in three different ways.
# Used by: compare_search.py (and later by the answers, the accuracy test and the app).
#
# 1. search_by_meaning: embeddings only
# 2. search_hybrid:     embeddings + keywords, joined with Reciprocal Rank Fusion
# 3. search_reranked:   hybrid, and then Gemini picks the best 5 of the top 20
#
# A "ranking" is a list of chunk positions, the best one first, such as [12, 3, 40].

import json
import re

import numpy as np
from rank_bm25 import BM25Okapi

from config import CANDIDATE_COUNT, CHUNKS_PATH, RESULT_COUNT, RRF_CONSTANT
from embeddings import get_vectors
from llm import ask_llm
from prompts import RERANK_INSTRUCTIONS, RERANK_SCHEMA, make_rerank_prompt


def load_chunks():
    """Load the chunks that split_documents.py has saved."""
    return json.loads(CHUNKS_PATH.read_text(encoding="utf-8"))


def build_index(chunks, api_key=None, save=True):
    """Prepare everything that the searches need: the chunks, their vectors and their words."""
    texts = [make_document_text(chunk) for chunk in chunks]
    return {
        "chunks": chunks,
        "vectors": get_vectors(texts, api_key, save),
        "keywords": build_keyword_index(chunks),
        "api_key": api_key,  # The visitor's own key, or None for the key of the project
        "save": save,  # False for uploaded files: nothing about them is written to the disk
    }


def filter_index(index, document):
    """Return an index with only one document."""
    positions = [i for i, chunk in enumerate(index["chunks"]) if chunk["document"] == document]
    chunks = [index["chunks"][position] for position in positions]
    new_parts = {"chunks": chunks, "vectors": index["vectors"][positions]}
    return {**index, **new_parts, "keywords": build_keyword_index(chunks)}


def make_document_text(chunk):
    """Write a chunk in the form that the embedding model expects."""
    # The three yearly reports have almost the same text. Only the title tells the year.
    return f"title: {chunk['title']} - {chunk['section']} | text: {chunk['text']}"


def make_question_text(question):
    """Write a question in the form that the embedding model expects."""
    return f"task: question answering | query: {question}"


def build_keyword_index(chunks):
    """Prepare the keyword search (BM25)."""
    return BM25Okapi([split_words(f"{chunk['title']} {chunk['text']}") for chunk in chunks])


def split_words(text):
    """Return all words and numbers in small letters, without punctuation."""
    return re.findall(r"[a-z0-9]+", text.lower())


def rank_by_meaning(question, index):
    """Rank the chunks by how similar their meaning is to the question."""
    question_vector = get_vectors([make_question_text(question)], index["api_key"], index["save"])[0]
    # All vectors have length 1, so this multiplication gives the cosine similarity
    scores = index["vectors"] @ question_vector
    return get_best_positions(scores)


def rank_by_keywords(question, index):
    """Rank the chunks by how well their words match the words of the question."""
    scores = index["keywords"].get_scores(split_words(question))
    return get_best_positions(scores)


def get_best_positions(scores):
    """Return the positions of the highest scores, the best one first."""
    # argsort sorts from small to big, so we sort the negative scores
    return np.argsort(-scores, kind="stable")[:CANDIDATE_COUNT].tolist()


def join_rankings(rankings):
    """Join several rankings into one with Reciprocal Rank Fusion."""
    # We use ranks and not scores, because the scores of both methods have different sizes
    points = {}
    for ranking in rankings:
        for rank, position in enumerate(ranking, start=1):
            points[position] = points.get(position, 0) + 1 / (RRF_CONSTANT + rank)
    best_first = sorted(points, key=points.get, reverse=True)
    return best_first[:CANDIDATE_COUNT]


def rank_hybrid(question, index):
    """Rank the chunks with both methods together."""
    return join_rankings([rank_by_meaning(question, index), rank_by_keywords(question, index)])


def rerank(question, chunks, api_key=None):
    """Let Gemini choose the best chunks. The order of the hybrid search fills empty places."""
    prompt = make_rerank_prompt(question, chunks, RESULT_COUNT)
    reply = ask_llm(RERANK_INSTRUCTIONS, prompt, RERANK_SCHEMA, api_key)
    chosen = []
    # The AI can return a wrong number, the same number twice, or too few numbers
    for number in reply["best_passages"] + list(range(1, len(chunks) + 1)):
        if 1 <= number <= len(chunks) and number not in chosen:
            chosen.append(number)
    return [chunks[number - 1] for number in chosen[:RESULT_COUNT]]


def search_by_meaning(question, index):
    """Version 1: return the best chunks by meaning."""
    return [index["chunks"][position] for position in rank_by_meaning(question, index)[:RESULT_COUNT]]


def search_hybrid(question, index):
    """Version 2: return the best chunks by meaning and keywords together."""
    return [index["chunks"][position] for position in rank_hybrid(question, index)[:RESULT_COUNT]]


def search_reranked(question, index):
    """Version 3: return the chunks that Gemini picks from the best 20 of the hybrid search."""
    candidates = [index["chunks"][position] for position in rank_hybrid(question, index)]
    return rerank(question, candidates, index["api_key"])
