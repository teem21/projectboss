"""WP-15: Unit tests for Alex K orchestrator"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch


@pytest.fixture
def orchestrator():
    with patch("core.orchestrator.settings") as mock_settings:
        mock_settings.anthropic_api_key = "test"
        mock_settings.orchestrator_model = "claude-opus-4-6"
        from core.orchestrator import AlexKOrchestrator
        orch = AlexKOrchestrator()
        orch.claude = MagicMock()
        return orch


class TestIntentClassifier:
    def test_classifies_task_creation(self, orchestrator):
        orchestrator.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text='{"intent": "task_creation", "confidence": 0.95, "entities": {}}')]
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            orchestrator.classify_intent("Create a login page", {})
        )
        assert result["intent"] == "task_creation"
        assert result["confidence"] > 0.8

    def test_classifies_search(self, orchestrator):
        orchestrator.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text='{"intent": "search", "confidence": 0.9, "entities": {}}')]
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            orchestrator.classify_intent("Find all design tasks", {})
        )
        assert result["intent"] == "search"

    def test_handles_malformed_json(self, orchestrator):
        orchestrator.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text="not json at all")]
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            orchestrator.classify_intent("hmm interesting", {})
        )
        assert result["intent"] == "conversation"


class TestTaskDecomposer:
    def test_decomposes_complex_request(self, orchestrator):
        tasks = [
            {"agent": "design", "title": "Design login UI", "priority": "high", "depends_on": []},
            {"agent": "backend", "title": "Build auth API", "priority": "high", "depends_on": []},
            {"agent": "frontend", "title": "Implement login form", "priority": "medium", "depends_on": [0]},
        ]
        orchestrator.claude.messages.create.return_value = MagicMock(
            content=[MagicMock(text=json.dumps(tasks))]
        )
        import asyncio
        result = asyncio.get_event_loop().run_until_complete(
            orchestrator.decompose_tasks("Build a complete login system", {})
        )
        assert len(result) >= 2
        agent_names = [t["agent"] for t in result]
        assert "design" in agent_names
        assert "backend" in agent_names
