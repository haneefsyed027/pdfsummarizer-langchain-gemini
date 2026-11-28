import os
import re
from typing import Any

from dotenv import load_dotenv
from langchain_core.runnables import RunnableLambda
from langchain_google_genai import ChatGoogleGenerativeAI

from prompts import ANALYSIS, CHUNK_SUMMARY, COMBINE, QUOTES, STYLES

load_dotenv()


class PDFSummarizer:
    def __init__(self, model: str | None = None, llm: Any | None = None):
        if llm is None:
            llm = ChatGoogleGenerativeAI(
                model=model or os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite"),
                temperature=0.3,
                google_api_key=os.getenv("GEMINI_API_KEY"),
            )
        self.llm = llm
        parser = RunnableLambda(lambda message: str(message.text))
        self.chunk_chain = CHUNK_SUMMARY | self.llm | parser
        self.combine_chain = COMBINE | self.llm | parser
        self.analysis_chain = ANALYSIS | self.llm | parser
        self.quotes_chain = QUOTES | self.llm | parser

    def summarize_text(self, text: str, summary_type: str = "detailed") -> str:
        style = STYLES.get(summary_type, STYLES["detailed"])
        return self.chunk_chain.invoke({"style": style, "text": text})

    def summarize_chunks(self, chunks: list[str], summary_type: str = "detailed") -> dict:
        style = STYLES.get(summary_type, STYLES["detailed"])
        inputs = [{"style": style, "text": chunk} for chunk in chunks]
        results = self.chunk_chain.batch(
            inputs,
            config={"max_concurrency": 4},
            return_exceptions=True,
        )

        summaries = []
        for index, (chunk, result) in enumerate(zip(chunks, results), start=1):
            ok = not isinstance(result, Exception)
            summary = result if ok else f"Error processing chunk: {result}"
            summaries.append(
                {
                    "chunk_number": index,
                    "summary": summary,
                    "ok": ok,
                    "original_length": len(chunk),
                    "summary_length": len(summary) if ok else 0,
                }
            )

        return {
            "individual_summaries": summaries,
            "combined_summary": self.combine_summaries(summaries, summary_type),
            "total_chunks": len(chunks),
            "summary_type": summary_type,
        }

    def combine_summaries(self, chunk_summaries: list[dict], summary_type: str) -> str:
        valid = [item["summary"] for item in chunk_summaries if item.get("ok")]
        if not valid:
            return "No valid summaries were generated."
        if len(valid) == 1:
            return valid[0]

        sections = "\n\n".join(
            f"Section {index}: {summary}" for index, summary in enumerate(valid, start=1)
        )
        style = STYLES.get(summary_type, STYLES["detailed"])
        try:
            return self.combine_chain.invoke({"style": style, "summaries": sections})
        except Exception:
            return f"Combined Summary:\n\n{sections}"

    def analyze_document_structure(self, text: str) -> dict:
        try:
            analysis = self.analysis_chain.invoke({"text": text[:3000]})
            return {"analysis": analysis, "status": "success"}
        except Exception as exc:
            return {"analysis": f"Error analyzing document: {exc}", "status": "error"}

    def extract_key_quotes(self, text: str) -> list[str]:
        response = self.quotes_chain.invoke({"text": text})
        lines = (
            re.sub(r"^\s*(\d+[.)]|[-*•])\s*", "", line).strip(' "“”')
            for line in response.splitlines()
        )
        return [line for line in lines if line][:10]
