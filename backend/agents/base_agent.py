"""WP-5/6-10: Base specialist agent class"""
from __future__ import annotations

import asyncio
import json
import time
from typing import Any

import anthropic
from core.config import settings
from agents.tool_registry import get_tool_names_for_agent


class BaseAgent:
    name: str = "base"
    role_prompt: str = "You are a specialist agent."

    def __init__(self) -> None:
        self.claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)
        self.tools = get_tool_names_for_agent(self.name)

    async def execute(self, task_input: dict[str, Any], workspace_context: dict[str, Any] | None = None) -> dict[str, Any]:
        """Execute the agent with retry logic."""
        last_error: Exception | None = None
        for attempt in range(settings.max_agent_retries):
            try:
                return await self._run(task_input, workspace_context or {})
            except Exception as e:
                last_error = e
                wait = 2 ** attempt
                await asyncio.sleep(wait)
        raise RuntimeError(f"{self.name} failed after {settings.max_agent_retries} retries: {last_error}")

    async def _run(self, task_input: dict[str, Any], workspace_context: dict[str, Any]) -> dict[str, Any]:
        prompt = self._build_prompt(task_input, workspace_context)
        t0 = time.time()

        response = self.claude.messages.create(
            model=settings.agent_model,
            max_tokens=4096,
            system=self.role_prompt,
            messages=[{"role": "user", "content": prompt}],
        )

        text = response.content[0].text.strip()
        tokens = response.usage.input_tokens + response.usage.output_tokens
        latency_ms = round((time.time() - t0) * 1000)

        # Extract JSON from response
        output = self._parse_json(text)
        return {
            "agent": self.name,
            "output": output,
            "raw_text": text,
            "tokens_used": tokens,
            "latency_ms": latency_ms,
        }

    def _build_prompt(self, task_input: dict[str, Any], workspace_context: dict[str, Any]) -> str:
        base = f"Task: {json.dumps(task_input)}"
        if workspace_context.get("peer_contributions"):
            peers = json.dumps(workspace_context["peer_contributions"], indent=2)
            base += f"\n\nPeer agent contributions (consider these in your output):\n{peers}"
        base += f"\n\nAvailable tools for this task: {', '.join(self.tools)}"
        base += "\n\nRespond with a JSON object containing your analysis and recommendations."
        return base

    @staticmethod
    def _parse_json(text: str) -> dict[str, Any]:
        try:
            start = text.find("{")
            end = text.rfind("}") + 1
            if start != -1:
                return json.loads(text[start:end])
        except json.JSONDecodeError:
            pass
        return {"raw_output": text}
