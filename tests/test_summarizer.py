from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda

from summarizer import PDFSummarizer


def make_summarizer(response="summary", error_on=None):
    def respond(messages):
        if error_on and error_on in str(messages):
            raise ValueError("boom")
        return AIMessage(content=response)

    return PDFSummarizer(llm=RunnableLambda(respond))


def test_summarize_text_returns_model_text():
    summarizer = make_summarizer(response="brief summary")
    assert summarizer.summarize_text("document text", "brief") == "brief summary"


def test_summarize_chunks_records_failed_chunks():
    summarizer = make_summarizer(response="chunk summary", error_on="BAD")
    result = summarizer.summarize_chunks(["GOOD text", "BAD text"], "detailed")

    assert result["total_chunks"] == 2
    assert result["summary_type"] == "detailed"
    assert result["individual_summaries"][0]["ok"] is True
    assert result["individual_summaries"][1]["ok"] is False
    assert "boom" in result["individual_summaries"][1]["summary"]
    assert result["combined_summary"] == "chunk summary"


def test_combine_summaries_returns_single_summary_without_llm_call():
    summarizer = make_summarizer(response="should not be used")
    result = summarizer.combine_summaries([{"summary": "only summary", "ok": True}], "brief")
    assert result == "only summary"


def test_combine_summaries_handles_no_valid_summaries():
    summarizer = make_summarizer()
    result = summarizer.combine_summaries([{"summary": "failed", "ok": False}], "brief")
    assert result == "No valid summaries were generated."


def test_analyze_document_structure_reports_errors():
    summarizer = make_summarizer(error_on="BAD")
    result = summarizer.analyze_document_structure("BAD document")
    assert result["status"] == "error"
    assert "boom" in result["analysis"]


def test_extract_key_quotes_strips_numbering_and_bullets():
    summarizer = make_summarizer(response='1. "First quote"\n- Second quote\n\n')
    assert summarizer.extract_key_quotes("document") == ["First quote", "Second quote"]
