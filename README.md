# Ask Your Documents

**[Open the live demo](https://syed-abdullah-hassan-zaidi0.github.io/ask-your-documents/)**. The first visit can take a minute.

![Screenshot of the app](docs/screenshot.png)

Ask questions about PDF documents and get a short answer with document name and page number.
The example documents are 9 chapters (191 pages) of the Pakistan Economic Survey: IT and telecom,
education and inflation, for 2023-24, 2024-25 and 2025-26.

It is written in plain Python, without LangChain or a vector database.

## How it works

```mermaid
flowchart LR
    A[PDF files] --> B[Text and tables per page]
    B --> C[Chunks]
    C --> D[Vectors and keyword index]
    Q[Question] --> R[Full question]
    R --> S[Meaning search + BM25]
    D --> S
    S --> T[Top 20]
    T --> U[Gemini picks the best 5]
    U --> V[Gemini writes the answer]
    V --> W[Code checks sources and numbers]
```

## Measured accuracy

40 questions: 25 direct, 10 that need two pages, 5 that the documents cannot answer.
"Pages in top 5" and "Correct page first" leave out the 5 questions without an answer.

| Search | Pages in top 5 | Correct page first | Correct answers | Correct: direct | Correct: two pages | Correct: no answer |
|---|---|---|---|---|---|---|
| meaning | 30 / 35 | 24 / 35 | 35 / 40 | 24 / 25 | 6 / 10 | 5 / 5 |
| hybrid | 31 / 35 | 24 / 35 | 32 / 40 | 22 / 25 | 6 / 10 | 4 / 5 |
| reranked | 34 / 35 | 34 / 35 | 36 / 40 | 24 / 25 | 8 / 10 | 4 / 5 |

What the numbers say:

- Reranking helped most with finding pages: the correct page was first 34 times instead of 24.
- For complete answers the gain was small: 36 instead of 35. This difference can be chance.
- Hybrid search alone did not give better answers than meaning search (32 against 35).
- Some answers count as wrong because the surveys print different numbers for the same fact, for
  example 765 and 766 million dollars of telecom investment. The answer key was not changed after
  the test.

- One run per version, with `gemini-3.5-flash-lite` and `gemini-embedding-2`.
- 35 page questions are a small sample: a difference of one or two questions can be chance.
- The questions were written by the AI assistant that helped to build the project, from facts it
  had seen in the documents. Real users may ask harder questions.
- An answer counts as correct if it contains the needed numbers. This is checked by code.

## The live demo

GitHub Pages can only publish files. It cannot run Python. So `index.html` uses
[stlite](https://github.com/whitphx/stlite) to run the same app inside the visitor's browser.

- There is no API key in the demo, because everybody could read it there.
- The suggested questions work without a key. They show answers that Gemini wrote earlier, and the page says so.
- An uploaded PDF in Chinese, Japanese or Korean is not read correctly in the demo. The tables for these
  letters are left out, because every visitor would have to download them.
- For any other question, visitors paste their own free Gemini key. It goes from their browser directly to Google.

## Run it

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m streamlit run app.py
```

Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and put your Gemini key in the copy.
Git ignores the copy.
The suggested questions work without a key, because their answers are saved.

To read the PDFs again, download them from the links in `sources.csv` into `documents/`, and run
`python read_documents.py` and `python split_documents.py`.

Tests: `python -m pytest` (no key needed), `python -m pytest -m gemini` (PDF that attacks the AI).
Accuracy: `python run_eval.py meaning`, `hybrid`, `reranked`, and then `table`.

## Limits

- Text only: scans and the values in charts are not read reliably.
- The number check finds numbers that are not in the source. It cannot see that a number
  belongs to another year.
- One attack PDF is tested. This does not prove that every attack fails.
- The free Gemini limit is 15 requests per minute. One question needs 2, a follow-up 3.
- Your text is sent to Google Gemini. Do not upload private documents.

Documents: [Ministry of Finance, Pakistan](https://www.finance.gov.pk). Links are in `sources.csv`.
