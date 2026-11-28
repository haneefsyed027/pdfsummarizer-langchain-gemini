# PDF AI Summarizer

A Streamlit app that summarizes PDF documents with Google Gemini through LangChain.

## Features

- Extracts and cleans text from PDF uploads
- Splits text into token-limited, sentence-aware chunks
- Summarizes each chunk, then combines them into one final summary
- Four summary styles: `brief`, `detailed`, `bullet_points`, and `executive`
- Optional document structure analysis and key quote extraction
- TXT summary and CSV statistics downloads
- Clear errors for empty, scanned, or unreadable PDFs

## Setup

Requires Python 3.10+.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

Set `GEMINI_API_KEY` in `.env`. Create a key at https://aistudio.google.com/apikey.
`GEMINI_MODEL` controls the default model and can be changed in the app sidebar.

## Run

```powershell
streamlit run app.py
```

## Architecture

```text
PDF upload
  -> extract text
  -> clean text
  -> count tokens
  -> chunk by token limit
  -> map: summarize each chunk in parallel
  -> reduce: combine chunk summaries
  -> final summary, analysis, quotes, statistics, exports
```

All prompts live in `prompts.py` as LangChain `ChatPromptTemplate` objects.
`pdf_processor.py` handles PDF I/O and chunking, `summarizer.py` owns Gemini calls,
`utils.py` handles display/export helpers, and `app.py` is the Streamlit UI.

## Adding a style

Add a new instruction to `STYLES` in `prompts.py`, then add its key to the
`Summary Type` options in `app.py`.

## Tests and checks

```powershell
pip install -r requirements-dev.txt
python -m pytest
python -m ruff check .
python -m compileall -q .
```

Tests use mocked LangChain runnables, so they do not consume API quota.

## Troubleshooting

- `No extractable text`: the PDF is likely scanned images. Run OCR before uploading.
- `429` or rate-limit errors: wait, retry, reduce chunk count, or choose another model.
- `404` model errors: set `GEMINI_MODEL` to a model available to your key.
- `GEMINI_API_KEY not found`: create `.env` next to `app.py` and restart the app.

## Security

`.env` is ignored by Git. Never commit API keys or paste them into issues, logs,
screenshots, or pull requests.
