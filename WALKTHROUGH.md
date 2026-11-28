# Walkthrough

1. Create a virtual environment and install `requirements.txt`.
2. Copy `.env.example` to `.env` and add your Gemini API key.
3. Start the app with `streamlit run app.py`.
4. Open the local URL printed by Streamlit.
5. Choose a model, summary type, chunk size, analysis, and quotes in the sidebar.
6. Upload a text-based PDF and select `Process PDF`.
7. Review the final summary, optional analysis, quotes, and per-chunk statistics.
8. Download the TXT report or CSV statistics.

The app keeps results in Streamlit session state, so downloads do not trigger
another summarization run. Changing the uploaded file clears stale results.

For local verification, install `requirements-dev.txt` and run:

```powershell
python -m pytest
python -m ruff check .
```
