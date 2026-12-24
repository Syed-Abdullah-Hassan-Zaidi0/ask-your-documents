# Turns texts into vectors, and saves them so that the same text is never sent twice.
# Used by: search.py

import hashlib
import time

import numpy as np

from config import (
    EMBEDDING_MODEL,
    EMBEDDINGS_PATH,
    LIMIT_MAX_WAITS,
    LIMIT_WAIT_SECONDS,
    TEXTS_PER_REQUEST,
    VECTOR_SIZE,
)
from llm import LIMIT_REACHED, LLMError, embed_texts


def get_vectors(texts, api_key=None, save=True):
    """Return one vector per text as a NumPy table. Only new texts are sent to Gemini."""
    saved = load_saved_vectors()
    new_texts = []
    for text in texts:
        if make_key(text) not in saved and text not in new_texts:
            new_texts.append(text)

    for start in range(0, len(new_texts), TEXTS_PER_REQUEST):
        batch = new_texts[start:start + TEXTS_PER_REQUEST]
        for text, vector in zip(batch, embed_with_waiting(batch, api_key)):
            saved[make_key(text)] = np.array(vector, dtype=np.float32)
        if save:  # Save after every request, so that a stop loses almost nothing
            save_vectors(saved)
        if len(new_texts) > TEXTS_PER_REQUEST:
            print(f"Embedded {start + len(batch)} of {len(new_texts)} new texts")
    return np.array([saved[make_key(text)] for text in texts])


def make_key(text):
    """Return a short fingerprint of a text. Another model or size gives another fingerprint."""
    full_text = f"{EMBEDDING_MODEL}|{VECTOR_SIZE}|{text}"
    return hashlib.sha256(full_text.encode("utf-8")).hexdigest()


def embed_with_waiting(texts, api_key=None):
    """Send texts to Gemini. If the free limit per minute is reached, wait and try again."""
    for _ in range(LIMIT_MAX_WAITS):
        try:
            return embed_texts(texts, api_key)
        except LLMError as error:
            if error.status_code != LIMIT_REACHED:
                raise
            print(f"Free limit reached. Waiting {LIMIT_WAIT_SECONDS} seconds ...")
            time.sleep(LIMIT_WAIT_SECONDS)
    raise LLMError("The free limit is still reached. Please run this again tomorrow.", LIMIT_REACHED)


def load_saved_vectors():
    """Load the saved vectors as a dictionary: fingerprint -> vector."""
    if not EMBEDDINGS_PATH.exists():
        return {}
    with np.load(EMBEDDINGS_PATH) as file:
        return dict(zip(file["keys"].tolist(), file["vectors"]))


def save_vectors(saved):
    """Save all vectors in one NumPy file."""
    EMBEDDINGS_PATH.parent.mkdir(exist_ok=True)
    np.savez(EMBEDDINGS_PATH, keys=np.array(list(saved)), vectors=np.array(list(saved.values())))
