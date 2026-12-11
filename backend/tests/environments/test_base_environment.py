import numpy as np
import pytest
from pydantic import BaseModel

from app.environments import (
    ActionDefinition,
    ActionOutcome,
    BaseEnvironment,
    BaseEnvironmentState,
    BaseObservation,
    EnvironmentNotInitializedError,
    InvalidEnvironmentConfigError,
    StrictActionParams,
)
from app.environments.demo import InventoryCounterEnvironment


def test_operations_before_reset_raise_not_initialized() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=5)

    with pytest.raises(EnvironmentNotInitializedError):
        env.step({"name": "check_inventory", "parameters": {}})
    with pytest.raises(EnvironmentNotInitializedError):
        env.get_state()
    with pytest.raises(EnvironmentNotInitializedError):
        env.get_observation()
    with pytest.raises(EnvironmentNotInitializedError):
        env.validate_action({"name": "check_inventory", "parameters": {}})
    with pytest.raises(EnvironmentNotInitializedError):
        env.is_terminal()
    with pytest.raises(EnvironmentNotInitializedError):
        env.is_truncated()

    meta = env.get_episode_metadata()
    assert meta.initialized is False
    assert meta.step_count == 0
    assert meta.remaining_steps == 5


def test_initial_state_observation_and_counters() -> None:
    env = InventoryCounterEnvironment(capacity=12, max_steps=8, initial_stock=4)
    obs, info = env.reset(seed=10)

    assert obs.current_stock == 4
    assert obs.capacity == 12
    assert obs.available_capacity == 8
    assert obs.step_count == 0
    assert obs.remaining_steps == 8
    assert obs.last_action_succeeded is None

    state = env.get_state()
    assert state["current_stock"] == 4
    assert state["capacity"] == 12
    assert state["operations_completed"] == 0
    assert state["finished_requested"] is False

    assert info["episode"]["initialized"] is True
    assert info["episode"]["seed"] == 10
    assert info["episode"]["step_count"] == 0
    assert info["episode"]["invalid_action_count"] == 0


def test_available_actions_and_llm_tool_definitions() -> None:
    env = InventoryCounterEnvironment()
    specs = env.get_available_actions()
    names = [spec.name for spec in specs]

    assert names == ["add_item", "remove_item", "check_inventory", "finish"]

    tool_defs = [spec.to_llm_tool_definition() for spec in specs]
    add_tool = next(t for t in tool_defs if t["function"]["name"] == "add_item")
    assert add_tool["type"] == "function"
    assert "quantity" in add_tool["function"]["parameters"]["properties"]
    assert add_tool["function"]["parameters"]["additionalProperties"] is False


@pytest.mark.parametrize(
    ("kwargs", "reset_kwargs"),
    [
        ({"max_steps": 0}, {}),
        ({"max_steps": -2}, {}),
        ({"max_steps": True}, {}),
        ({"capacity": 0}, {}),
        ({"capacity": -5}, {}),
        ({"initial_stock": -1}, {}),
        ({"capacity": 5, "initial_stock": 6}, {}),
        ({}, {"seed": -1}),
        ({}, {"seed": True}),
    ],
)
def test_invalid_configuration_raises_config_error(
    kwargs: dict, reset_kwargs: dict
) -> None:
    if kwargs:
        with pytest.raises(InvalidEnvironmentConfigError):
            InventoryCounterEnvironment(**kwargs)
    else:
        env = InventoryCounterEnvironment()
        with pytest.raises(InvalidEnvironmentConfigError):
            env.reset(**reset_kwargs)


def test_unexpected_internal_exception_is_not_swallowed() -> None:
    class BrokenState(BaseEnvironmentState):
        value: int = 0

    class BrokenObs(BaseObservation):
        value: int = 0

    class PingParams(StrictActionParams):
        pass

    class BrokenEnvironment(BaseEnvironment[BrokenState, BrokenObs]):
        def _define_actions(self) -> list[ActionDefinition]:
            return [
                ActionDefinition(
                    name="explode",
                    description="Triggers an unexpected internal failure.",
                    params_model=PingParams,
                )
            ]

        def _initialize_state(
            self, rng: np.random.Generator, options: dict | None
        ) -> BrokenState:
            return BrokenState()

        def _build_observation(self) -> BrokenObs:
            return BrokenObs(
                step_count=self._step_count,
                remaining_steps=self.remaining_steps,
                value=self.state.value,
            )

        def _execute_action(
            self, action_name: str, params: BaseModel
        ) -> ActionOutcome:
            raise RuntimeError("Simulated internal bug")

        def _is_terminal_state(self) -> bool:
            return False

    env = BrokenEnvironment(max_steps=5)
    env.reset(seed=1)

    with pytest.raises(RuntimeError, match="Simulated internal bug"):
        env.step({"name": "explode", "parameters": {}})


def test_complete_demonstration_episode_integration() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=3)
    obs, _ = env.reset(seed=42)
    assert obs.current_stock == 3

    # 1. Valid action
    obs, reward, terminated, truncated, info = env.step(
        {"name": "add_item", "parameters": {"quantity": 4}}
    )
    assert obs.current_stock == 7
    assert reward == pytest.approx(0.1)
    assert terminated is False
    assert truncated is False
    assert info["action_result"]["success"] is True

    # 2. Invalid action (exceeds capacity)
    obs, reward, terminated, truncated, info = env.step(
        {"name": "add_item", "parameters": {"quantity": 5}}
    )
    assert obs.current_stock == 7
    assert reward == 0.0
    assert terminated is False
    assert truncated is False
    assert info["action_result"]["success"] is False
    assert info["action_result"]["error_code"] == "precondition_failed"

    # 3. Verify internal state integrity after invalid action
    mid_state = env.get_state()
    assert mid_state["current_stock"] == 7
    assert mid_state["operations_completed"] == 1
    assert mid_state["internal_audit_log"] == ["initialized:stock=3", "add_item:4"]

    # 4. Additional valid action
    obs, reward, terminated, truncated, info = env.step(
        {"name": "remove_item", "parameters": {"quantity": 2}}
    )
    assert obs.current_stock == 5
    assert obs.available_capacity == 5
    assert reward == pytest.approx(0.1)

    # 5. Finish episode
    obs, reward, terminated, truncated, info = env.step(
        {"name": "finish", "parameters": {"summary": "Target reached"}}
    )
    assert terminated is True
    assert truncated is False
    assert reward == pytest.approx(0.5)

    # 6. Inspect final state and counters
    final_state = env.get_state()
    meta = env.get_episode_metadata()
    assert final_state["current_stock"] == 5
    assert final_state["operations_completed"] == 3
    assert final_state["finished_requested"] is True
    assert meta.step_count == 4
    assert meta.invalid_action_count == 1
    assert meta.remaining_steps == 6
    assert meta.completion_reason == "terminated"
