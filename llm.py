# The only file that talks to Google Gemini.
# Used by: embeddings.py (vectors), search.py (reranking) and answer.py (answers).
#
# There are two ways to reach Gemini:
# 1. On a computer: with Google's official library
# 2. In the live demo: Python runs inside the visitor's browser, so the browser sends the request

import json
import sys

from config import (
    ANSWER_MODEL,
    EMBEDDING_MODEL,
    GEMINI_ATTEMPTS,
    GEMINI_TIMEOUT_SECONDS,
    VECTOR_SIZE,
    get_api_key,
)

LIMIT_REACHED = 429  # The HTTP code for "too many requests"
IN_BROWSER = sys.platform == "emscripten"  # True in the live demo
GEMINI_ADDRESS = "https://generativelanguage.googleapis.com/v1beta/models"


class LLMError(Exception):
    """A Gemini problem, with a message that is safe to show. The key is never part of it."""

    def __init__(self, message, status_code=None):
        super().__init__(message)
        self.status_code = status_code


def explain_error(status_code):
    """Turn an HTTP code into a clear message."""
    if status_code == LIMIT_REACHED:
        return "The free Gemini limit was reached. Try again in a minute, or tomorrow."
    if status_code == 503:
        return "Gemini is very busy right now. Please try again in a few minutes."
    if status_code in (400, 401, 403):
        return "Gemini refused the request. Please check that your API key is correct."
    if status_code == 404:
        return "The Gemini model was not found. Check the model names in config.py."
    return "Gemini did not give a usable reply. Please try again."


def find_key(api_key):
    """Return the given key, or the key of the project."""
    key = api_key or get_api_key()
    if not key:
        raise LLMError("This needs a Gemini API key. Paste your own free key in the side panel, "
                       "or put it in .streamlit/secrets.toml.")
    return key


def make_client(api_key):
    """Connect to Gemini with Google's official library."""
    # Loaded here and not at the top, because the browser does not have this library
    from google import genai
    from google.genai import types

    key = find_key(api_key)
    # Without this limit, the library keeps trying for minutes while the user waits
    retry = types.HttpRetryOptions(attempts=GEMINI_ATTEMPTS)
    timeout = GEMINI_TIMEOUT_SECONDS * 1000  # The library wants milliseconds
    return genai.Client(api_key=key, http_options=types.HttpOptions(retry_options=retry, timeout=timeout))


def make_error(error):
    """Turn any error of the library into our own simple error."""
    # Different parts of the library use different names for the HTTP code
    status_code = getattr(error, "status_code", None) or getattr(error, "code", None)
    return LLMError(explain_error(status_code), status_code)


def ask_llm(instructions, prompt, schema, api_key=None):
    """Send one prompt to Gemini. Return the reply as a dictionary with the fields of the schema."""
    if IN_BROWSER:
        return ask_from_browser(instructions, prompt, schema, api_key)
    client = make_client(api_key)
    try:
        reply = client.interactions.create(
            model=ANSWER_MODEL,
            system_instruction=instructions,
            input=prompt,
            response_format={"type": "text", "mime_type": "application/json", "schema": schema},
            store=False,  # Ask Google not to keep this request in its history
            timeout=GEMINI_TIMEOUT_SECONDS,
        )
        return json.loads(reply.output_text)
    except Exception as error:
        raise make_error(error) from error


def embed_texts(texts, api_key=None):
    """Turn a list of texts into a list of vectors, in the same order."""
    if IN_BROWSER:
        return embed_from_browser(texts, api_key)
    from google.genai import types

    client = make_client(api_key)
    # Every text needs its own Content. A plain list would give ONE vector for all texts together.
    contents = [types.Content(parts=[types.Part.from_text(text=text)]) for text in texts]
    settings = types.EmbedContentConfig(output_dimensionality=VECTOR_SIZE)
    try:
        reply = client.models.embed_content(model=EMBEDDING_MODEL, contents=contents, config=settings)
    except Exception as error:
        raise make_error(error) from error
    if len(reply.embeddings) != len(texts):
        raise LLMError("Gemini returned the wrong number of vectors.")
    return [embedding.values for embedding in reply.embeddings]


# ---------- The live demo ----------


def send_from_browser(model, action, message, api_key):
    """Send one request with the browser itself. Return the reply as a dictionary."""
    from js import XMLHttpRequest  # The browser's own tool for web requests

    key = find_key(api_key)
    request = XMLHttpRequest.new()
    request.open("POST", f"{GEMINI_ADDRESS}/{model}:{action}", False)  # False = wait for the reply
    request.timeout = GEMINI_TIMEOUT_SECONDS * 1000  # The browser wants milliseconds
    request.setRequestHeader("Content-Type", "application/json")
    request.setRequestHeader("x-goog-api-key", key)  # The key goes only to Google
    try:
        request.send(json.dumps(message))
    except Exception as error:  # For example: no internet
        raise make_error(error) from error
    if request.status != 200:
        raise LLMError(explain_error(request.status), request.status)
    return json.loads(request.responseText)


def ask_from_browser(instructions, prompt, schema, api_key):
    """The same as ask_llm, but sent by the browser."""
    message = {
        "systemInstruction": {"parts": [{"text": instructions}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "responseJsonSchema": schema},
    }
    reply = send_from_browser(ANSWER_MODEL, "generateContent", message, api_key)
    try:
        parts = reply["candidates"][0]["content"]["parts"]
        return json.loads("".join(part.get("text", "") for part in parts))
    except (KeyError, IndexError, ValueError) as error:  # An empty or cut reply
        raise make_error(error) from error


def embed_from_browser(texts, api_key):
    """The same as embed_texts, but sent by the browser."""
    requests = []
    for text in texts:
        requests.append({
            "model": f"models/{EMBEDDING_MODEL}",
            "content": {"parts": [{"text": text}]},
            "outputDimensionality": VECTOR_SIZE,
        })
    reply = send_from_browser(EMBEDDING_MODEL, "batchEmbedContents", {"requests": requests}, api_key)
    vectors = [embedding["values"] for embedding in reply.get("embeddings", [])]
    if len(vectors) != len(texts):
        raise LLMError("Gemini returned the wrong number of vectors.")
    return vectors
