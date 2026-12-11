from __future__ import annotations

import copy
import json
from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from app.environments.exceptions import EnvironmentStateSerializationError


def clone_json_safe(value: Any) -> Any:
    """Deep-copy a value after verifying it is strictly JSON-serializable."""
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise EnvironmentStateSerializationError(
            f"Value is not JSON-serializable: {exc}"
        ) from exc
    return copy.deepcopy(value)


class BaseEnvironmentState(BaseModel):
    """Base contract for internal simulation state (never exposed directly to agents)."""

    model_config = ConfigDict(extra="forbid")

    def to_snapshot(self) -> dict[str, Any]:
        """Return an isolated, JSON-compatible deep copy of the internal state."""
        return clone_json_safe(self.model_dump(mode="json"))


class BaseObservation(BaseModel):
    """Base contract for agent-authorized observations."""

    model_config = ConfigDict(extra="forbid")

    step_count: int = Field(ge=0)
    remaining_steps: int = Field(ge=0)

    def to_snapshot(self) -> dict[str, Any]:
        """Return an isolated, JSON-compatible deep copy of this observation."""
        return clone_json_safe(self.model_dump(mode="json"))


class EvaluationContext(BaseModel):
    """Hidden task expectations reserved for trusted evaluators, isolated from agents."""

    model_config = ConfigDict(extra="allow")

    task_id: str | None = None
    expected_state: dict[str, Any] = Field(default_factory=dict)
    constraints: dict[str, Any] = Field(default_factory=dict)
