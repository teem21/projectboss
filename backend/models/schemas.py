from __future__ import annotations
from datetime import datetime
from typing import Any, Literal
from pydantic import BaseModel, Field


# ── Users ──────────────────────────────────────────────────────────
class User(BaseModel):
    id: str
    email: str
    name: str
    role: str = "member"
    avatar: str | None = None
    preferences: dict[str, Any] = Field(default_factory=dict)


# ── Projects ───────────────────────────────────────────────────────
class CreateProjectRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    settings: dict[str, Any] = Field(default_factory=dict)


class UpdateProjectRequest(BaseModel):
    name: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    settings: dict[str, Any] | None = None


class ProjectResponse(BaseModel):
    id: str
    name: str
    description: str | None
    owner_id: str
    settings: dict[str, Any]
    status: str
    created_at: str
    updated_at: str


# ── Tasks ──────────────────────────────────────────────────────────
class CreateTaskRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str | None = None
    status: Literal["todo", "in_progress", "review", "done", "blocked"] = "todo"
    priority: Literal["low", "medium", "high", "critical"] = "medium"
    assignee_id: str | None = None
    due_date: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)


class UpdateTaskRequest(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    status: Literal["todo", "in_progress", "review", "done", "blocked"] | None = None
    priority: Literal["low", "medium", "high", "critical"] | None = None
    assignee_id: str | None = None
    due_date: str | None = None


class PatchTaskStatusRequest(BaseModel):
    status: Literal["todo", "in_progress", "review", "done", "blocked"]


class TaskResponse(BaseModel):
    id: str
    project_id: str
    title: str
    description: str | None
    status: str
    priority: str
    assignee_id: str | None
    agent_source: str | None
    dependencies: list[str]
    metadata: dict[str, Any]
    due_date: str | None
    created_at: str
    updated_at: str


# ── Messages ───────────────────────────────────────────────────────
class SendMessageRequest(BaseModel):
    content: str = Field(..., min_length=1, max_length=4000)


class MessageResponse(BaseModel):
    id: str
    project_id: str
    role: str
    content: str
    metadata: dict[str, Any]
    created_at: str


# ── Agent Executions ───────────────────────────────────────────────
class AgentExecutionRequest(BaseModel):
    agents: list[Literal["design", "backend", "frontend", "marketing", "qa"]]
    execution_mode: Literal["parallel", "sequential", "collaborative"]
    task_description: str = Field(..., min_length=1, max_length=2000)
    additional_context: dict[str, Any] = Field(default_factory=dict)


class AgentExecutionResponse(BaseModel):
    id: str
    project_id: str
    agent_name: str
    execution_mode: str
    status: str
    duration_ms: int | None
    tokens_used: int | None
    error_message: str | None
    started_at: str | None
    completed_at: str | None
    created_at: str


# ── Auth ───────────────────────────────────────────────────────────
class LoginRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=6)


class RegisterRequest(BaseModel):
    email: str
    password: str = Field(..., min_length=8)
    name: str = Field(..., min_length=1, max_length=100)


class AuthResponse(BaseModel):
    access_token: str
    user: User
