from __future__ import annotations

from typing import Any

import numpy as np
from gymnasium import spaces
from pydantic import BaseModel, Field, StrictInt, StrictStr

from app.environments.base import BaseEnvironment
from app.environments.exceptions import InvalidEnvironmentConfigError
from app.environments.gym_adapter import BaseGymAdapter
from app.environments.schemas import (
    ActionDefinition,
    ActionOutcome,
    ActionRequest,
    StrictActionParams,
)
from app.environments.state import (
    BaseEnvironmentState,
    BaseObservation,
    EvaluationContext,
)


class AddItemParams(StrictActionParams):
    quantity: StrictInt = Field(gt=0, description="Positive integer quantity to add.")


class RemoveItemParams(StrictActionParams):
    quantity: StrictInt = Field(
        gt=0, description="Positive integer quantity to remove."
    )


class CheckInventoryParams(StrictActionParams):
    """Takes no parameters."""


class FinishParams(StrictActionParams):
    summary: StrictStr | None = Field(
        default=None,
        description="Optional agent completion note.",
    )


class InventoryState(BaseEnvironmentState):
    """Internal state for the demonstration Inventory Counter environment."""

    current_stock: int = Field(ge=0)
    capacity: int = Field(gt=0)
    operations_completed: int = Field(ge=0)
    finished_requested: bool = False
    internal_audit_log: list[str] = Field(default_factory=list)
    hidden_diagnostic_code: str


class InventoryObservation(BaseObservation):
    """Agent-authorized view of the Inventory Counter environment."""

    current_stock: int = Field(ge=0)
    capacity: int = Field(gt=0)
    available_capacity: int = Field(ge=0)
    last_action_succeeded: bool | None = None
    last_message: str = ""


class InventoryCounterEnvironment(
    BaseEnvironment[InventoryState, InventoryObservation]
):
    """Minimal deterministic demonstration environment for engine verification.

    Maintains a bounded inventory counter with strict validation, hidden
    diagnostic state excluded from observations, and explicit termination.
    """

    def __init__(
        self,
        capacity: int = 20,
        max_steps: int = 25,
        initial_stock: int | None = None,
        evaluation_context: EvaluationContext | dict[str, Any] | None = None,
    ) -> None:
        if isinstance(capacity, bool) or not isinstance(capacity, int) or capacity <= 0:
            raise InvalidEnvironmentConfigError("capacity must be a positive integer")
        if initial_stock is not None:
            if (
                isinstance(initial_stock, bool)
                or not isinstance(initial_stock, int)
                or initial_stock < 0
                or initial_stock > capacity
            ):
                raise InvalidEnvironmentConfigError(
                    "initial_stock must be an integer between 0 and capacity"
                )

        self.capacity = capacity
        self.default_initial_stock = initial_stock
        super().__init__(max_steps=max_steps, evaluation_context=evaluation_context)

    def _define_actions(self) -> list[ActionDefinition]:
        return [
            ActionDefinition(
                name="add_item",
                description="Add items to inventory without exceeding capacity.",
                params_model=AddItemParams,
            ),
            ActionDefinition(
                name="remove_item",
                description="Remove items from inventory without going below zero.",
                params_model=RemoveItemParams,
            ),
            ActionDefinition(
                name="check_inventory",
                description="Inspect current stock and available capacity.",
                params_model=CheckInventoryParams,
            ),
            ActionDefinition(
                name="finish",
                description="Conclude the episode.",
                params_model=FinishParams,
            ),
        ]

    def _initialize_state(
        self, rng: np.random.Generator, options: dict[str, Any] | None
    ) -> InventoryState:
        stock = self.default_initial_stock
        if options and "initial_stock" in options:
            opt_stock = options["initial_stock"]
            if (
                isinstance(opt_stock, bool)
                or not isinstance(opt_stock, int)
                or opt_stock < 0
                or opt_stock > self.capacity
            ):
                raise InvalidEnvironmentConfigError(
                    "options['initial_stock'] must be an integer between 0 and capacity"
                )
            stock = opt_stock

        if stock is None:
            stock = int(rng.integers(0, self.capacity + 1))

        diagnostic_code = f"diag-{int(rng.integers(100000, 999999))}"

        return InventoryState(
            current_stock=stock,
            capacity=self.capacity,
            operations_completed=0,
            finished_requested=False,
            internal_audit_log=[f"initialized:stock={stock}"],
            hidden_diagnostic_code=diagnostic_code,
        )

    def _build_observation(self) -> InventoryObservation:
        s = self.state
        last = self.last_action_result
        return InventoryObservation(
            current_stock=s.current_stock,
            capacity=s.capacity,
            available_capacity=s.capacity - s.current_stock,
            step_count=self._step_count,
            remaining_steps=self.remaining_steps,
            last_action_succeeded=last.success if last is not None else None,
            last_message=last.message if last is not None else "Episode initialized.",
        )

    def _validate_preconditions(
        self, action_name: str, params: BaseModel
    ) -> str | None:
        s = self.state
        if action_name == "add_item":
            assert isinstance(params, AddItemParams)
            if s.current_stock + params.quantity > s.capacity:
                return (
                    f"Cannot add {params.quantity}: stock {s.current_stock} + "
                    f"{params.quantity} exceeds capacity {s.capacity}"
                )
        elif action_name == "remove_item":
            assert isinstance(params, RemoveItemParams)
            if s.current_stock - params.quantity < 0:
                return (
                    f"Cannot remove {params.quantity}: only {s.current_stock} "
                    "items currently in stock"
                )
        return None

    def _execute_action(
        self, action_name: str, params: BaseModel
    ) -> ActionOutcome:
        s = self.state

        if action_name == "add_item":
            assert isinstance(params, AddItemParams)
            s.current_stock += params.quantity
            s.operations_completed += 1
            s.internal_audit_log.append(f"add_item:{params.quantity}")
            return ActionOutcome(
                reward=0.1,
                message=f"Added {params.quantity} item(s). Stock is now {s.current_stock}.",
                data={"current_stock": s.current_stock},
            )

        if action_name == "remove_item":
            assert isinstance(params, RemoveItemParams)
            s.current_stock -= params.quantity
            s.operations_completed += 1
            s.internal_audit_log.append(f"remove_item:{params.quantity}")
            return ActionOutcome(
                reward=0.1,
                message=f"Removed {params.quantity} item(s). Stock is now {s.current_stock}.",
                data={"current_stock": s.current_stock},
            )

        if action_name == "check_inventory":
            s.operations_completed += 1
            s.internal_audit_log.append("check_inventory")
            return ActionOutcome(
                reward=0.0,
                message=f"Current stock is {s.current_stock}/{s.capacity}.",
                data={
                    "current_stock": s.current_stock,
                    "capacity": s.capacity,
                },
            )

        if action_name == "finish":
            assert isinstance(params, FinishParams)
            s.finished_requested = True
            s.operations_completed += 1
            s.internal_audit_log.append("finish")
            return ActionOutcome(
                reward=0.5,
                message="Episode finished by agent.",
                data={"summary": params.summary, "final_stock": s.current_stock},
            )

        raise RuntimeError(f"Unhandled allowlisted action: {action_name}")

    def _is_terminal_state(self) -> bool:
        return self.state.finished_requested


class InventoryCounterGymEnv(
    BaseGymAdapter[InventoryState, InventoryObservation, dict[str, int], int]
):
    """Gymnasium adapter mapping Discrete(4) RL actions onto InventoryCounterEnvironment."""

    metadata: dict[str, Any] = {"render_modes": []}

    _ACTION_MAP: dict[int, ActionRequest] = {
        0: ActionRequest(name="add_item", parameters={"quantity": 1}),
        1: ActionRequest(name="remove_item", parameters={"quantity": 1}),
        2: ActionRequest(name="check_inventory", parameters={}),
        3: ActionRequest(name="finish", parameters={}),
    }

    def __init__(
        self,
        capacity: int = 20,
        max_steps: int = 25,
        initial_stock: int | None = None,
    ) -> None:
        core_env = InventoryCounterEnvironment(
            capacity=capacity,
            max_steps=max_steps,
            initial_stock=initial_stock,
        )
        super().__init__(core_env=core_env)
        self.action_space = spaces.Discrete(4)
        self.observation_space = spaces.Dict(
            {
                "current_stock": spaces.Discrete(capacity + 1),
                "capacity": spaces.Discrete(capacity + 1),
                "available_capacity": spaces.Discrete(capacity + 1),
                "step_count": spaces.Discrete(max_steps + 1),
                "remaining_steps": spaces.Discrete(max_steps + 1),
            }
        )

    def _decode_action(self, action: int) -> ActionRequest:
        action_int = int(action)
        request = self._ACTION_MAP.get(action_int)
        if request is None:
            raise ValueError(f"Unsupported discrete action: {action!r}")
        return request.model_copy(deep=True)

    def _encode_observation(
        self, observation: InventoryObservation
    ) -> dict[str, int]:
        return {
            "current_stock": observation.current_stock,
            "capacity": observation.capacity,
            "available_capacity": observation.available_capacity,
            "step_count": observation.step_count,
            "remaining_steps": observation.remaining_steps,
        }
