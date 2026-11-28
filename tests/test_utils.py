import utils


class SidebarStub:
    def __init__(self):
        self.captions = []

    def caption(self, message):
        self.captions.append(message)


class StreamlitStub:
    def __init__(self):
        self.errors = []
        self.infos = []
        self.sidebar = SidebarStub()

    def error(self, message):
        self.errors.append(message)

    def info(self, message):
        self.infos.append(message)


def sample_summary_data():
    return {
        "total_chunks": 2,
        "summary_type": "bullet_points",
        "combined_summary": "Final summary text",
        "individual_summaries": [
            {
                "chunk_number": 1,
                "summary": "First chunk summary",
                "ok": True,
                "original_length": 100,
                "summary_length": 25,
            },
            {
                "chunk_number": 2,
                "summary": "Error processing chunk: boom",
                "ok": False,
                "original_length": 80,
                "summary_length": 0,
            },
        ],
    }


def test_export_summary_to_text_includes_report_parts():
    report = utils.export_summary_to_text(sample_summary_data(), "sample.pdf")
    assert "File: sample.pdf" in report
    assert "Summary Type: Bullet Points" in report
    assert "Final summary text" in report
    assert "Chunk 2 (FAILED)" in report


def test_create_summary_dataframe_calculates_statistics():
    dataframe = utils.create_summary_dataframe(sample_summary_data())
    assert list(dataframe.columns) == [
        "Chunk",
        "Original Length",
        "Summary Length",
        "Compression Ratio",
        "Status",
    ]
    assert dataframe.loc[0, "Compression Ratio"] == 0.25
    assert dataframe.loc[1, "Status"] == "Error"


def test_estimate_processing_time_for_small_document():
    assert utils.estimate_processing_time(4) == "~8 seconds"


def test_validate_api_key_success(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x" * 24)
    stub = StreamlitStub()
    monkeypatch.setattr(utils, "st", stub)

    assert utils.validate_api_key() is True
    assert stub.sidebar.captions == ["Gemini API key loaded"]


def test_validate_api_key_missing(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    stub = StreamlitStub()
    monkeypatch.setattr(utils, "st", stub)

    assert utils.validate_api_key() is False
    assert len(stub.errors) == 1
    assert len(stub.infos) == 1
