"""WP-11: Document Analysis Service (NotebookLLM pattern)"""
from __future__ import annotations

import json
from typing import Any

import anthropic
from core.config import settings

ANALYSIS_SYSTEM = """\
You are a document analyst. Extract structured information from the provided document content.

Return a JSON object with:
- document_type: "requirements" | "design_brief" | "technical_spec" | "general"
- summary: brief overview (2-3 sentences)
- features: list of {name, description, priority}
- constraints: list of technical or business constraints mentioned
- stakeholders: mentioned teams or personas
- timeline_mentions: any dates or deadlines found
- technical_requirements: specific tech mentioned
- open_questions: unclear or unspecified items
- key_entities: important nouns (products, systems, people)
"""


class DocumentAnalysisService:
    def __init__(self) -> None:
        self.claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    async def analyze(self, content: str, file_type: str) -> dict[str, Any]:
        """Run structured extraction on document content."""
        # Truncate very large documents
        truncated = content[:30_000] if len(content) > 30_000 else content

        response = self.claude.messages.create(
            model=settings.agent_model,
            max_tokens=2048,
            system=ANALYSIS_SYSTEM,
            messages=[
                {"role": "user", "content": f"File type: {file_type}\n\nContent:\n{truncated}"}
            ],
        )
        text = response.content[0].text.strip()
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            return json.loads(text[start:end]) if start != -1 else {"raw": text}
        except json.JSONDecodeError:
            return {"raw": text}

    async def extract_text(self, file_path: str, file_type: str) -> str:
        """Extract text from uploaded file (placeholder for real parsers)."""
        if file_type in ("txt", "csv", "md"):
            with open(file_path, encoding="utf-8", errors="ignore") as f:
                return f.read()
        # For PDF/DOCX we'd use pdfplumber / python-docx in production
        # For now return a stub so the pipeline doesn't crash
        return f"[{file_type.upper()} content — install pdfplumber/python-docx for full extraction]"
