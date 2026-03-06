"""WP-15: Unit tests for specialist agents"""
import pytest
from unittest.mock import MagicMock, patch


def make_agent(agent_class):
    with patch("agents.base_agent.settings") as s:
        s.anthropic_api_key = "test"
        s.agent_model = "claude-sonnet-4-6"
        s.max_agent_retries = 1
        agent = agent_class()
        agent.claude = MagicMock()
        return agent


class TestDesignAgent:
    def test_generates_design_output(self):
        from agents.specialists.design_agent import DesignAgent
        agent = make_agent(DesignAgent)
        agent.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text='{"screens": [], "components": [], "tasks": [{"title": "Design login", "priority": "high"}]}')],
            usage=MagicMock(input_tokens=100, output_tokens=200),
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            agent.execute({"description": "Build a login page"})
        )
        assert result["agent"] == "design"
        assert "output" in result
        assert "tasks" in result["output"]


class TestBackendAgent:
    def test_generates_api_spec(self):
        from agents.specialists.backend_agent import BackendAgent
        agent = make_agent(BackendAgent)
        agent.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text='{"endpoints": [{"path": "/api/auth/login", "method": "POST"}], "tasks": []}')],
            usage=MagicMock(input_tokens=100, output_tokens=200),
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            agent.execute({"description": "Build auth endpoints"})
        )
        assert result["agent"] == "backend"
        output = result["output"]
        assert "endpoints" in output
        assert all(e.get("method") in ("GET","POST","PUT","DELETE","PATCH") for e in output["endpoints"])


class TestQAAgent:
    def test_generates_test_cases(self):
        from agents.specialists.qa_agent import QAAgent
        agent = make_agent(QAAgent)
        agent.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text='{"test_cases": [{"name": "happy path", "layer": "unit"}], "tasks": []}')],
            usage=MagicMock(input_tokens=100, output_tokens=200),
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            agent.execute({"description": "Test the login feature"})
        )
        assert result["agent"] == "qa"
        assert "test_cases" in result["output"]
