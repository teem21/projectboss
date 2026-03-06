"""WP-5: Tool Registry — maps agent types to their available tools"""
from __future__ import annotations

from typing import Any, Callable

_tools: dict[str, dict[str, Any]] = {}

AGENT_TOOLS: dict[str, list[str]] = {
    "design":    ["generate_design_requirements", "create_component_spec", "validate_accessibility", "generate_user_flow"],
    "backend":   ["generate_api_spec", "design_database_schema", "select_tech_stack", "generate_architecture_diagram"],
    "frontend":  ["generate_react_components", "select_ui_framework", "create_page_structure", "generate_state_management"],
    "marketing": ["create_content_plan", "seo_analysis", "market_research", "create_launch_plan"],
    "qa":        ["generate_test_cases", "create_quality_checklist", "define_acceptance_criteria", "generate_bug_report_template"],
}


def register(name: str, description: str, fn: Callable) -> None:
    _tools[name] = {"name": name, "description": description, "fn": fn}


def get_tools_for_agent(agent_type: str) -> list[dict[str, Any]]:
    return [_tools[t] for t in AGENT_TOOLS.get(agent_type, []) if t in _tools]


def get_tool_names_for_agent(agent_type: str) -> list[str]:
    return AGENT_TOOLS.get(agent_type, [])
