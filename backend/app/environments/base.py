from __future__ import annotations

import copy
from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

import numpy as np
from pydantic import BaseModel, ValidationError

from app.environments.exceptions import (
    EnvironmentNotInitializedError,
    EpisodeAlreadyFinishedError,
    InvalidEnvironmentConfigError,
)
from app.environments.schemas import (
    ActionDefinition,
    ActionExecutionResult,
    ActionOutcome,
    ActionRequest,
    ActionSpec,
    ActionValidationErrorCode,
    EpisodeMetadata,
    ValidationResult,
)
from app.environments.state import (
    BaseEnvironmentState,
    BaseObservation,
    EvaluationContext,
    clone_json_safe,
)

StateT = TypeVar("StateT", bound=BaseEnvironmentState)
ObsT = TypeVar("ObsT", bound=BaseObservation)


class BaseEnvironment(ABC, Generic[StateT, ObsT]):
    """Domain-independent base engine for deterministic enterprise environments.

    Responsibilities owned by `BaseEnvironment`:
        - Instance-local RNG management (`np.random.default_rng`)
        - Episode lifecycle state, step budget, termination & truncation flags
        - Action allowlisting, strict Pydantic parameter validation, and dispatch
        - Non-mutating invalid-action handling and invalid-action counting
        - Deep-copy isolation for state snapshots, observations, and eval context

    Responsibilities implemented by concrete environment subclasses:
        - `_define_actions()`: declare allowlisted actions and parameter schemas
        - `_initialize_state()`: generate seeded initial domain state
        - `_build_observation()`: project internal state to agent-visible observation
        - `_validate_preconditions()`: optional domain business rule checks (non-mutating)
        - `_execute_action()`: apply validated state transition and optional step reward
        - `_is_terminal_state()`: detect natural environment-defined completion
    """

    def __init__(
        self,
        max_steps: int = 50,
        evaluation_context: EvaluationContext | dict[str, Any] | None = None,
    ) -> None:
        if isinstance(max_steps, bool) or not isinstance(max_steps, int) or max_steps <= 0:
            raise InvalidEnvironmentConfigError("max_steps must be a positive integer")

        self.max_steps = max_steps
        self._rng: np.random.Generator | None = None
        self._seed: int | None = None
        self._initialized: bool = False
        self._step_count: int = 0
        self._invalid_action_count: int = 0
        self._terminated: bool = False
        self._truncated: bool = False
        self._completion_reason: str | None = None
        self._state: StateT | None = None
        self._last_action_result: ActionExecutionResult | None = None

        if evaluation_context is None:
            self._evaluation_context = EvaluationContext()
        elif isinstance(evaluation_context, EvaluationContext):
            self._evaluation_context = evaluation_context.model_copy(deep=True)
        elif isinstance(evaluation_context, dict):
            self._evaluation_context = EvaluationContext(**clone_json_safe(evaluation_context))
        else:
            raise InvalidEnvironmentConfigError(
                "evaluation_context must be an EvaluationContext, dict, or None"
            )

        self._action_registry: dict[str, ActionDefinition] = self._build_action_registry()

    def _build_action_registry(self) -> dict[str, ActionDefinition]:
        registry: dict[str, ActionDefinition] = {}
        for definition in self._define_actions():
            if not definition.name or not definition.name.strip():
                raise InvalidEnvironmentConfigError("Action names must be non-empty")
            if definition.name in registry:
                raise InvalidEnvironmentConfigError(
                    f"Duplicate action registration: {definition.name!r}"
                )
            registry[definition.name] = definition
        return registry

    def _require_initialized(self) -> StateT:
        if not self._initialized or self._state is None:
            raise EnvironmentNotInitializedError(
                "Environment must be initialized via reset() before use"
            )
        return self._state

    @property
    def state(self) -> StateT:
        """Internal state accessor for subclass hooks and trusted internal methods."""
        return self._require_initialized()

    @property
    def last_action_result(self) -> ActionExecutionResult | None:
        """Read-only copy of the most recent action outcome for observation rendering."""
        if self._last_action_result is None:
            return None
        return self._last_action_result.model_copy(deep=True)

    @property
    def remaining_steps(self) -> int:
        return max(0, self.max_steps - self._step_count)

    def reset(
        self,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[ObsT, dict[str, Any]]:
        """Initialize or reset an episode with an instance-local seeded RNG."""
        if seed is not None:
            if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
                raise InvalidEnvironmentConfigError(
                    "seed must be a non-negative integer or None"
                )

        if options is not None and not isinstance(options, dict):
            raise InvalidEnvironmentConfigError("options must be a dictionary or None")

        self._seed = seed
        self._rng = np.random.default_rng(seed)
        self._initialized = True
        self._step_count = 0
        self._invalid_action_count = 0
        self._terminated = False
        self._truncated = False
        self._completion_reason = None
        self._last_action_result = None

        safe_options = copy.deepcopy(options) if options is not None else None
        self._state = self._initialize_state(self._rng, safe_options)

        observation = self.get_observation()
        info = self._build_info(action_result=None)
        return observation, info

    def step(
        self, action: ActionRequest | dict[str, Any]
    ) -> tuple[ObsT, float, bool, bool, dict[str, Any]]:
        """Execute one controlled step through validation, transition, and lifecycle checks.

        Note on invalid actions:
            Attempted invalid actions do not modify domain state, increment
            `invalid_action_count`, and consume 1 step toward `max_steps` to
            prevent infinite invalid-action loops. Step reward on invalid actions
            defaults to `0.0` to avoid double-penalizing alongside the future
            evaluation engine formula.
        """
        self._require_initialized()

        if self._terminated or self._truncated or self._step_count >= self.max_steps:
            raise EpisodeAlreadyFinishedError(
                "Episode has finished; call reset() before calling step() again"
            )

        validation, normalized_name, validated_params = self._validate_action_internal(
            action
        )

        if not validation.is_valid or validated_params is None or normalized_name is None:
            self._invalid_action_count += 1
            self._step_count += 1
            self._truncated = self._step_count >= self.max_steps
            if self._truncated:
                self._completion_reason = "max_steps_reached"

            result = ActionExecutionResult(
                action_name=normalized_name or "<invalid>",
                success=False,
                message=validation.message or "Action validation failed",
                error_code=validation.error_code,
                validation_errors=validation.errors,
            )
            self._last_action_result = result
            observation = self.get_observation()
            info = self._build_info(action_result=result)
            return observation, self._invalid_action_reward(), False, self._truncated, info

        outcome = self._execute_action(normalized_name, validated_params)
        self._step_count += 1

        self._terminated = bool(self._is_terminal_state())
        self._truncated = self._step_count >= self.max_steps

        if self._terminated and self._truncated:
            self._completion_reason = "terminated_and_truncated"
        elif self._terminated:
            self._completion_reason = "terminated"
        elif self._truncated:
            self._completion_reason = "max_steps_reached"

        result = ActionExecutionResult(
            action_name=normalized_name,
            success=True,
            message=outcome.message,
            data=clone_json_safe(outcome.data),
        )
        self._last_action_result = result
        observation = self.get_observation()
        info = self._build_info(action_result=result)
        return (
            observation,
            float(outcome.reward),
            self._terminated,
            self._truncated,
            info,
        )

    def get_state(self) -> dict[str, Any]:
        """Return an isolated JSON-compatible snapshot of the complete internal state."""
        return self._require_initialized().to_snapshot()

    def get_observation(self) -> ObsT:
        """Return an isolated copy of the agent-authorized observation."""
        self._require_initialized()
        return self._build_observation().model_copy(deep=True)

    def get_available_actions(self) -> list[ActionSpec]:
        """Return allowlisted action definitions with JSON parameter schemas."""
        return [defn.to_spec() for defn in self._action_registry.values()]

    def validate_action(
        self, action: ActionRequest | dict[str, Any]
    ) -> ValidationResult:
        """Validate an action against allowlist, parameter schema, and preconditions."""
        self._require_initialized()
        validation, _, _ = self._validate_action_internal(action)
        return validation

    def is_terminal(self) -> bool:
        """Return whether the current episode has reached natural termination."""
        self._require_initialized()
        return self._terminated

    def is_truncated(self) -> bool:
        """Return whether the current episode has reached step-limit truncation."""
        self._require_initialized()
        return self._truncated

    def get_episode_metadata(self) -> EpisodeMetadata:
        """Return structured episode lifecycle counters and completion status."""
        return EpisodeMetadata(
            initialized=self._initialized,
            seed=self._seed,
            step_count=self._step_count,
            max_steps=self.max_steps,
            remaining_steps=self.remaining_steps,
            invalid_action_count=self._invalid_action_count,
            terminated=self._terminated,
            truncated=self._truncated,
            completion_reason=self._completion_reason,
        )

    def get_evaluation_context(self) -> EvaluationContext:
        """Privileged evaluator accessor; never exposed through agent observations."""
        return self._evaluation_context.model_copy(deep=True)

    def _validate_action_internal(
        self, action: ActionRequest | dict[str, Any]
    ) -> tuple[ValidationResult, str | None, BaseModel | None]:
        if isinstance(action, ActionRequest):
            request = action
        elif isinstance(action, dict):
            try:
                request = ActionRequest.model_validate(action)
            except ValidationError as exc:
                raw_name = action.get("name")
                name_str = raw_name if isinstance(raw_name, str) else None
                return (
                    ValidationResult(
                        is_valid=False,
                        action_name=name_str,
                        error_code=ActionValidationErrorCode.INVALID_PARAMETERS,
                        message="Malformed action envelope",
                        errors=self._format_validation_errors(exc),
                    ),
                    name_str,
                    None,
                )
        else:
            return (
                ValidationResult(
                    is_valid=False,
                    error_code=ActionValidationErrorCode.INVALID_PARAMETERS,
                    message="Action must be an ActionRequest or dictionary",
                ),
                None,
                None,
            )

        definition = self._action_registry.get(request.name)
        if definition is None:
            return (
                ValidationResult(
                    is_valid=False,
                    action_name=request.name,
                    error_code=ActionValidationErrorCode.UNKNOWN_ACTION,
                    message=f"Unsupported action: {request.name!r}",
                ),
                request.name,
                None,
            )

        try:
            validated_params = definition.params_model.model_validate(
                request.parameters
            )
        except ValidationError as exc:
            return (
                ValidationResult(
                    is_valid=False,
                    action_name=request.name,
                    error_code=ActionValidationErrorCode.INVALID_PARAMETERS,
                    message=f"Invalid parameters for action {request.name!r}",
                    errors=self._format_validation_errors(exc),
                ),
                request.name,
                None,
            )

        precondition_error = self._validate_preconditions(
            request.name, validated_params
        )
        if precondition_error is not None:
            return (
                ValidationResult(
                    is_valid=False,
                    action_name=request.name,
                    error_code=ActionValidationErrorCode.PRECONDITION_FAILED,
                    message=precondition_error,
                ),
                request.name,
                None,
            )

        return (
            ValidationResult(is_valid=True, action_name=request.name),
            request.name,
            validated_params,
        )

    @staticmethod
    def _format_validation_errors(exc: ValidationError) -> list[dict[str, Any]]:
        return [
            {
                "loc": [str(part) for part in err.get("loc", ())],
                "msg": err.get("msg", "Validation error"),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]

    def _build_info(
        self, action_result: ActionExecutionResult | None
    ) -> dict[str, Any]:
        info: dict[str, Any] = {
            "episode": self.get_episode_metadata().model_dump(mode="json"),
        }
        if action_result is not None:
            info["action_result"] = action_result.model_dump(mode="json")
        return info

    def _invalid_action_reward(self) -> float:
        """Default zero step reward on invalid actions to prevent double-penalizing."""
        return 0.0

    @abstractmethod
    def _define_actions(self) -> list[ActionDefinition]:
        """Declare the environment's allowlisted actions and Pydantic schemas."""

    @abstractmethod
    def _initialize_state(
        self, rng: np.random.Generator, options: dict[str, Any] | None
    ) -> StateT:
        """Create a fresh seeded initial internal state for a new episode."""

    @abstractmethod
    def _build_observation(self) -> ObsT:
        """Project internal state into an agent-authorized observation."""

    def _validate_preconditions(
        self, action_name: str, params: BaseModel
    ) -> str | None:
        """Optional non-mutating domain precondition check; return error message or None."""
        return None

    @abstractmethod
    def _execute_action(
        self, action_name: str, params: BaseModel
    ) -> ActionOutcome:
        """Apply a validated domain state transition and return step feedback."""

    @abstractmethod
    def _is_terminal_state(self) -> bool:
        """Return True when the domain reaches a natural terminal condition."""
