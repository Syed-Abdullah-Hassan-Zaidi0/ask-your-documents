# The web page: choose a PDF, chat, sources, upload and accuracy table.
# Run it with: python -m streamlit run app.py

import json

import streamlit as st

from answer import answer_question, format_source
from chunker import split_pages
from config import (
    ALL_DOCUMENTS,
    MAX_UPLOAD_PAGES,
    SAVED_ANSWERS_PATH,
    SUGGESTIONS_PATH,
    get_api_key,
)
from llm import LLMError
from look import draw_header, show_scanner
from pdf_reader import read_pdf
from run_eval import make_table
from search import build_index, filter_index, load_chunks


@st.cache_resource
def load_index():
    """Load the documents once for all visitors. Their vectors are already saved."""
    return build_index(load_chunks(), save=False)  # Do not store what visitors ask


def main():
    """Draw the page: first choose a PDF, then ask questions about it."""
    st.set_page_config(page_title="Ask Your Documents", page_icon=":material/description:")
    draw_header()
    st.session_state.setdefault("turns", [])
    st.session_state.setdefault("document", None)
    api_key, upload_index = draw_sidebar()
    index = upload_index or load_index()
    if upload_index is None:
        if st.session_state.document is None:
            draw_document_list(index)
            draw_accuracy()
            return
        index = draw_chosen_document(index)
    question = draw_suggestions(upload_index is not None)
    turns = st.session_state.turns
    for number, turn in enumerate(turns, start=1):
        # Only the newest answer gets the printer animation
        draw_turn(turn, "answer_new" if number == len(turns) else f"answer_{number}")
    question = st.chat_input("Ask a question about this document") or question
    if question:
        answer_and_save(question, index, api_key)
    draw_accuracy()


def draw_sidebar():
    """Draw the key and the upload. Return the visitor's key and the index of the upload, or None."""
    with st.sidebar:
        api_key = st.text_input("Your Gemini API key (optional)", type="password") or None
        upload = st.file_uploader("Your own PDF", type="pdf")
        st.warning("Your text is sent to Google Gemini. Do not upload private documents.")
        if upload:
            return api_key, get_upload_index(upload, api_key)
        if "upload_id" in st.session_state:  # The visitor has removed the file, so forget it
            del st.session_state.upload_id, st.session_state.upload_index
            st.session_state.turns = []
    return api_key, None


def get_titles(index):
    """Return the title of every document: file name -> title."""
    return {chunk["document"]: chunk["title"] for chunk in index["chunks"]}


def draw_document_list(index):
    """Draw one button per PDF, and one to search in all of them."""
    st.subheader("1. Choose a PDF")
    choices = {**get_titles(index), ALL_DOCUMENTS: "All documents together"}
    with st.container(key="pdf_list"):  # The style file draws this container as file icons
        for document, title in choices.items():
            if st.button(title, key=document, width="stretch"):
                st.session_state.document = document
                st.rerun()


def draw_chosen_document(index):
    """Show the chosen PDF and a way back. Return the index to search in."""
    document = st.session_state.document
    st.subheader(get_titles(index).get(document, "All documents together"))
    if st.button("Choose another PDF", icon=":material/arrow_back:"):
        st.session_state.document = None
        st.session_state.turns = []  # The old answers belong to the other PDF
        st.rerun()
    return index if document == ALL_DOCUMENTS else filter_index(index, document)


def get_upload_index(upload, api_key):
    """Prepare an uploaded PDF. It stays only in the session of this visitor."""
    if st.session_state.get("upload_id") == upload.file_id:
        return st.session_state.upload_index
    try:
        with show_scanner("READING YOUR PDF"):
            pages = read_pdf(upload, upload.name)
            chunks = split_pages(pages[:MAX_UPLOAD_PAGES])
            if not chunks:
                st.error("This PDF has no text. It is probably a scan.")
                return None
            for chunk in chunks:
                chunk["title"] = upload.name
            index = build_index(chunks, api_key, save=False)
    except LLMError as error:
        st.error(str(error))
        return None
    except Exception:  # pdfplumber has many different errors for broken files
        st.error("This PDF could not be read.")
        return None
    if len(pages) > MAX_UPLOAD_PAGES:
        st.info(f"Only the first {MAX_UPLOAD_PAGES} pages are used.")
    st.session_state.upload_id = upload.file_id
    st.session_state.upload_index = index
    st.session_state.turns = []  # The old answers belong to other documents
    return index


def draw_suggestions(is_upload):
    """Draw the suggested questions of the chosen PDF. Return the one that was clicked."""
    if is_upload or st.session_state.turns:
        return None
    suggestions = json.loads(SUGGESTIONS_PATH.read_text(encoding="utf-8"))
    st.write("2. Choose a question, or write your own below")
    for question in suggestions[st.session_state.document]:
        if st.button(question, width="stretch"):
            return question
    return None


def find_saved_answer(question):
    """Return the saved answer of a suggested question, or None. It needs no key."""
    if st.session_state.turns or "upload_id" in st.session_state:
        return None
    saved = json.loads(SAVED_ANSWERS_PATH.read_text(encoding="utf-8"))
    return saved.get(st.session_state.document, {}).get(question)


def answer_and_save(question, index, api_key):
    """Answer a new question and remember it, also for follow-up questions."""
    turns = st.session_state.turns
    saved_answer = find_saved_answer(question)
    if saved_answer:
        turn = {**saved_answer, "is_saved": True}
    elif not (api_key or get_api_key()):
        st.info("This question needs a Gemini API key. Paste your own free key in the side panel.")
        return
    else:
        history = [{"question": t["full_question"], "answer": t["answer"]} for t in turns]
        try:
            with show_scanner("SEARCHING THE PDF"):
                # The cached index is shared, so the key goes into a copy of it
                own_index = {**index, "api_key": api_key}
                turn = answer_question(question, own_index, history, api_key=api_key)
        except LLMError as error:
            st.error(str(error))
            return
    turns.append(turn)
    st.rerun()  # Draw the page again, now without the suggested questions


def draw_turn(turn, key):
    """Draw one question with its answer and its sources. The key is used by the style file."""
    st.chat_message("user", avatar=":material/person:").write(turn["question"])
    with st.container(key=key):
        if not turn["statements"]:
            st.write(turn["answer"])
        sources = []
        for statement in turn["statements"]:
            st.text(statement["text"])  # st.text, because a "$" would be drawn as a formula
            if statement["unproven_numbers"]:
                numbers = ", ".join(statement["unproven_numbers"])
                st.warning(f"Calculated or not in the source, please check: {numbers}")
            sources += [source for source in statement["sources"] if source not in sources]
        if turn["missing"]:
            st.info(f"Not in the documents: {turn['missing']}")
        for source in sources:
            with st.expander(f"Source: {format_source(source)}"):
                st.text(source["text"])
        if turn.get("is_saved"):
            st.caption("Saved answer, written earlier by Gemini.")


def draw_accuracy():
    """Show the real results of the accuracy test."""
    with st.expander("How accurate is this?"):
        st.write("40 test questions: 25 direct, 10 that need two pages, 5 without an answer. "
                 "This app uses the version 'reranked'.")
        st.dataframe(make_table(), hide_index=True)
        st.caption("One run per question. The questions were written during the project by the AI "
                   "assistant that helped to build it. New questions can score lower.")


if __name__ == "__main__":
    main()
