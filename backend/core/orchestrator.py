"""WP-4: Alex K — Main Orchestrator (Claude Opus)"""
from __future__ import annotations

import json
import time
from typing import Any

import anthropic
from core.config import settings
from core.database import get_db

INTENT_TYPES = [
    "task_creation",
    "search",
    "status_check",
    "document_upload",
    "agent_execution",
    "conversation",
]

INTENT_SYSTEM = """\
You are the intent classifier for Projectboss. Given the user's message and project context,
determine what the user wants to do.

Return ONLY valid JSON: {"intent": "<intent>", "confidence": <0.0-1.0>, "entities": {}}

Intents: task_creation, search, status_check, document_upload, agent_execution, conversation
"""

DECOMPOSE_SYSTEM = """\
You are a senior project manager. Break down the user request into discrete tasks for specialist agents.

For each task return a JSON array:
[{
  "agent": "design|backend|frontend|marketing|qa",
  "title": "clear task name",
  "input": "what the agent needs",
  "output_format": "json schema description",
  "priority": "high|medium|low",
  "depends_on": []
}]
"""


class AlexKOrchestrator:
    def __init__(self) -> None:
        self.claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)

    # ── Intent Classification ──────────────────────────────────────
    async def classify_intent(self, message: str, context: dict[str, Any]) -> dict[str, Any]:
        response = self.claude.messages.create(
            model=settings.orchestrator_model,
            max_tokens=256,
            system=INTENT_SYSTEM,
            messages=[
                {"role": "user", "content": f"Message: {message}\nContext summary: {json.dumps(context)[:500]}"}
            ],
        )
        text = response.content[0].text.strip()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return {"intent": "conversation", "confidence": 0.5, "entities": {}}

    # ── Context Loader ─────────────────────────────────────────────
    def load_context(self, project_id: str) -> dict[str, Any]:
        db = get_db()
        try:
            project = db.table("projects").select("*").eq("id", project_id).single().execute()
            tasks = db.table("tasks").select("id,title,status,priority,agent_source").eq("project_id", project_id).limit(50).execute()
            messages = db.table("messages").select("role,content,created_at").eq("project_id", project_id).order("created_at", desc=True).limit(20).execute()
            docs = db.table("documents").select("id,name,file_type,analysis_result").eq("project_id", project_id).execute()
            return {
                "project": project.data,
                "tasks": tasks.data or [],
                "recent_messages": list(reversed(messages.data or [])),
                "documents": docs.data or [],
            }
        except Exception:
            return {}

    # ── Task Decomposer ────────────────────────────────────────────
    async def decompose_tasks(self, request: str, context: dict[str, Any]) -> list[dict[str, Any]]:
        response = self.claude.messages.create(
            model=settings.orchestrator_model,
            max_tokens=2048,
            system=DECOMPOSE_SYSTEM,
            messages=[
                {"role": "user", "content": f"Request: {request}\nProject: {json.dumps(context.get('project', {}))[:300]}"}
            ],
        )
        text = response.content[0].text.strip()
        try:
            # Extract JSON array from response
            start = text.find("[")
            end = text.rfind("]") + 1
            return json.loads(text[start:end]) if start != -1 else []
        except json.JSONDecodeError:
            return []

    # ── Synthesize Response ────────────────────────────────────────
    async def synthesize_response(self, message: str, context: dict[str, Any]) -> str:
        project_name = context.get("project", {}).get("name", "your project") if context.get("project") else "your project"
        task_count = len(context.get("tasks", []))
        history = context.get("recent_messages", [])[-6:]
        messages_payload = [{"role": m["role"], "content": m["content"]} for m in history]
        messages_payload.append({"role": "user", "content": message})

        response = self.claude.messages.create(
            model=settings.orchestrator_model,
            max_tokens=1024,
            system=f"You are Alex K, the AI project manager for Projectboss. You are helping with '{project_name}' which has {task_count} tasks. Be concise and helpful.",
            messages=messages_payload,
        )
        return response.content[0].text

    # ── Log Event ─────────────────────────────────────────────────
    def log_event(self, project_id: str, event_type: str, actor: str, payload: dict[str, Any]) -> None:
        try:
            get_db().table("events").insert({
                "project_id": project_id,
                "event_type": event_type,
                "actor": actor,
                "payload": payload,
            }).execute()
        except Exception:
            pass  # Don't crash on logging failure

    # ── Main Entry ─────────────────────────────────────────────────
    async def process_message(self, project_id: str, user_id: str, message: str) -> dict[str, Any]:
        t0 = time.time()
        context = self.load_context(project_id)
        intent_result = await self.classify_intent(message, context)
        intent = intent_result.get("intent", "conversation")

        self.log_event(project_id, "intent_classified", user_id, {"intent": intent, "message": message[:200]})

        response_text = await self.synthesize_response(message, context)

        # Save assistant message
        try:
            get_db().table("messages").insert({
                "project_id": project_id,
                "role": "assistant",
                "content": response_text,
                "metadata": {"intent": intent, "latency_ms": round((time.time() - t0) * 1000)},
            }).execute()
        except Exception:
            pass

        return {
            "intent": intent,
            "response": response_text,
            "context_loaded": bool(context),
        }
