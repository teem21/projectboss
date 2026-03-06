"""WP-5: OpenClaw Agent Framework Integration — orchestrates specialist agents"""
from __future__ import annotations

import asyncio
import uuid
from typing import Any

from agents.shared_workspace import SharedWorkspace
from agents.specialists.design_agent import DesignAgent
from agents.specialists.backend_agent import BackendAgent
from agents.specialists.frontend_agent import FrontendAgent
from agents.specialists.marketing_agent import MarketingAgent
from agents.specialists.qa_agent import QAAgent
from agents.base_agent import BaseAgent
from core.database import get_db

AGENT_REGISTRY: dict[str, type[BaseAgent]] = {
    "design":    DesignAgent,
    "backend":   BackendAgent,
    "frontend":  FrontendAgent,
    "marketing": MarketingAgent,
    "qa":        QAAgent,
}

MAX_COLLABORATIVE_ITERATIONS = 3


class ProjectbossOrchestrator:
    def __init__(self) -> None:
        self._agents: dict[str, BaseAgent] = {
            key: cls() for key, cls in AGENT_REGISTRY.items()
        }

    # ── Public entry ──────────────────────────────────────────────
    async def run(
        self,
        project_id: str,
        execution_id: str,
        agent_names: list[str],
        mode: str,
        task_description: str,
        additional_context: dict[str, Any],
        ws_broadcast: Any = None,  # async callable for WebSocket push
    ) -> dict[str, Any]:
        agents = [self._agents[n] for n in agent_names if n in self._agents]
        task_input = {"description": task_description, **additional_context}
        workspace = SharedWorkspace(execution_id, project_id)
        workspace.set_context(task_input)

        if mode == "parallel":
            results = await self._parallel(agents, task_input, ws_broadcast)
        elif mode == "sequential":
            results = await self._sequential(agents, task_input, ws_broadcast)
        else:  # collaborative
            results = await self._collaborative(agents, task_input, workspace, ws_broadcast)

        await workspace.persist()
        merged = self._merge_results(results)
        await self._save_tasks(project_id, execution_id, merged)
        return merged

    # ── Execution modes ───────────────────────────────────────────
    async def _parallel(
        self, agents: list[BaseAgent], task_input: dict[str, Any], ws_broadcast
    ) -> list[dict[str, Any]]:
        async def run_one(agent: BaseAgent) -> dict[str, Any]:
            await self._broadcast(ws_broadcast, agent.name, "running")
            try:
                result = await agent.execute(task_input)
                await self._broadcast(ws_broadcast, agent.name, "completed")
                return result
            except Exception as e:
                await self._broadcast(ws_broadcast, agent.name, "failed")
                return {"agent": agent.name, "error": str(e), "output": {}}

        return list(await asyncio.gather(*[run_one(a) for a in agents]))

    async def _sequential(
        self, agents: list[BaseAgent], task_input: dict[str, Any], ws_broadcast
    ) -> list[dict[str, Any]]:
        results: list[dict[str, Any]] = []
        context = dict(task_input)
        for agent in agents:
            await self._broadcast(ws_broadcast, agent.name, "running")
            try:
                result = await agent.execute(context)
                results.append(result)
                # Pass previous output forward
                context["previous_output"] = result.get("output", {})
                await self._broadcast(ws_broadcast, agent.name, "completed")
            except Exception as e:
                results.append({"agent": agent.name, "error": str(e), "output": {}})
                await self._broadcast(ws_broadcast, agent.name, "failed")
        return results

    async def _collaborative(
        self,
        agents: list[BaseAgent],
        task_input: dict[str, Any],
        workspace: SharedWorkspace,
        ws_broadcast,
    ) -> list[dict[str, Any]]:
        for iteration in range(1, MAX_COLLABORATIVE_ITERATIONS + 1):
            for agent in agents:
                await self._broadcast(ws_broadcast, agent.name, "running")
                ctx = workspace.get_context_for_agent(agent.name)
                try:
                    result = await agent.execute(task_input, ctx)
                    workspace.add_contribution(agent.name, iteration, result.get("output", {}))
                    await self._broadcast(ws_broadcast, agent.name, "completed")
                except Exception as e:
                    workspace.add_contribution(agent.name, iteration, {"error": str(e)})
                    await self._broadcast(ws_broadcast, agent.name, "failed")

            if workspace.check_consensus():
                break

        # Collect last contributions
        latest: dict[str, dict[str, Any]] = {}
        for c in workspace.contributions:
            latest[c["agent"]] = c
        return [{"agent": k, "output": v.get("content", {})} for k, v in latest.items()]

    # ── Helpers ───────────────────────────────────────────────────
    @staticmethod
    async def _broadcast(ws_broadcast, agent: str, status: str) -> None:
        if ws_broadcast:
            try:
                await ws_broadcast({"type": "agent_status", "agent": agent, "status": status})
            except Exception:
                pass

    @staticmethod
    def _merge_results(results: list[dict[str, Any]]) -> dict[str, Any]:
        merged: dict[str, Any] = {"agents": {}}
        all_tasks: list[dict[str, Any]] = []
        for r in results:
            agent = r.get("agent", "unknown")
            output = r.get("output", {})
            merged["agents"][agent] = output
            if isinstance(output, dict) and "tasks" in output:
                for t in output["tasks"]:
                    if isinstance(t, dict):
                        t.setdefault("agent_source", agent)
                        all_tasks.append(t)
        merged["generated_tasks"] = all_tasks
        return merged

    async def _save_tasks(
        self, project_id: str, execution_id: str, merged: dict[str, Any]
    ) -> None:
        db = get_db()
        tasks = merged.get("generated_tasks", [])
        for t in tasks:
            try:
                db.table("tasks").insert({
                    "project_id": project_id,
                    "title": t.get("title", "Untitled task"),
                    "description": t.get("description"),
                    "priority": t.get("priority", "medium"),
                    "agent_source": t.get("agent_source"),
                    "status": "todo",
                    "dependencies": [],
                    "metadata": {"execution_id": execution_id},
                }).execute()
            except Exception:
                pass
