from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.environments.state import clone_json_safe


class ActionValidationErrorCode(StrEnum):
    """Structured error codes for expected agent-side action failures."""

    UNKNOWN_ACTION = "unknown_action"
    INVALID_PARAMETERS = "invalid_parameters"
    PRECONDITION_FAILED = "precondition_failed"


class StrictActionParams(BaseModel):
    """Base schema for action parameters enforcing strict types and no extra fields."""

    model_config = ConfigDict(extra="forbid", strict=True)


class ActionRequest(BaseModel):
    """Structured action payload submitted by an agent or orchestration harness."""

    model_config = ConfigDict(extra="forbid", strict=True)

    name: str = Field(min_length=1)
    parameters: dict[str, Any] = Field(default_factory=dict)


class ActionSpec(BaseModel):
    """Public, serializable description of an allowlisted environment action."""

    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    parameters_schema: dict[str, Any]

    def to_llm_tool_definition(self) -> dict[str, Any]:
        """Convert this action contract to a standard JSON tool-calling schema."""
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": clone_json_safe(self.parameters_schema),
            },
        }


@dataclass(frozen=True, slots=True)
class ActionDefinition:
    """Internal binding between an action name, description, and Pydantic validator."""

    name: str
    description: str
    params_model: type[BaseModel]

    def to_spec(self) -> ActionSpec:
        return ActionSpec(
            name=self.name,
            description=self.description,
            parameters_schema=clone_json_safe(self.params_model.model_json_schema()),
        )


class ValidationResult(BaseModel):
    """Outcome of non-mutating action validation."""

    is_valid: bool
    action_name: str | None = None
    error_code: ActionValidationErrorCode | None = None
    message: str | None = None
    errors: list[dict[str, Any]] = Field(default_factory=list)


class ActionOutcome(BaseModel):
    """Domain-level result produced by executing a validated action."""

    reward: float = 0.0
    message: str = ""
    data: dict[str, Any] = Field(default_factory=dict)


class ActionExecutionResult(BaseModel):
    """Structured action execution summary surfaced in step `info`."""

    action_name: str
    success: bool
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
    error_code: ActionValidationErrorCode | None = None
    validation_errors: list[dict[str, Any]] = Field(default_factory=list)


class EpisodeMetadata(BaseModel):
    """Explicit episode lifecycle counters and termination flags."""

    initialized: bool
    seed: int | None
    step_count: int
    max_steps: int
    remaining_steps: int
    invalid_action_count: int
    terminated: bool
    truncated: bool
    completion_reason: str | None
