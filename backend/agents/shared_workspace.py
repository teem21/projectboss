"""WP-5: Shared Workspace for collaborative agent execution"""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from core.database import get_db


class SharedWorkspace:
    def __init__(self, execution_id: str, project_id: str) -> None:
        self.execution_id = execution_id
        self.project_id = project_id
        self.context: dict[str, Any] = {}
        self.contributions: list[dict[str, Any]] = []
        self.feedback: list[dict[str, Any]] = []
        self.consensus_state = "pending"

    def set_context(self, task: dict[str, Any]) -> None:
        self.context = task

    def add_contribution(self, agent_name: str, iteration: int, content: dict[str, Any]) -> None:
        self.contributions.append({
            "agent": agent_name,
            "iteration": iteration,
            "content": content,
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })

    def get_context_for_agent(self, agent_name: str) -> dict[str, Any]:
        """Return all contributions except this agent's own (avoids echo chamber)."""
        others = [c for c in self.contributions if c["agent"] != agent_name]
        return {"task": self.context, "peer_contributions": others}

    def check_consensus(self) -> bool:
        """Simple consensus check: agents agree if they don't contradict key fields."""
        if len(self.contributions) < 2:
            return False
        latest = {}
        for c in self.contributions:
            latest[c["agent"]] = c["content"]
        # Check for tech stack conflicts
        stacks = [v.get("tech_stack") for v in latest.values() if v.get("tech_stack")]
        if len(set(str(s) for s in stacks)) > 1:
            return False
        self.consensus_state = "reached"
        return True

    async def persist(self) -> None:
        try:
            db = get_db()
            db.table("shared_workspaces").upsert({
                "execution_id": self.execution_id,
                "project_id": self.project_id,
                "context_data": self.context,
                "contributions": self.contributions,
                "consensus_state": self.consensus_state,
                "iteration_count": max((c["iteration"] for c in self.contributions), default=0),
            }).execute()
        except Exception:
            pass
