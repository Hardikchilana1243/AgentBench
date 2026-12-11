import pytest

from app.environments import EnvironmentStateSerializationError, EvaluationContext
from app.environments.demo import InventoryCounterEnvironment
from app.environments.state import clone_json_safe


def test_independent_environment_instances_do_not_interfere() -> None:
    env_a = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=2)
    env_b = InventoryCounterEnvironment(capacity=20, max_steps=10, initial_stock=8)

    env_a.reset(seed=1)
    env_b.reset(seed=2)

    env_a.step({"name": "add_item", "parameters": {"quantity": 5}})

    assert env_a.get_state()["current_stock"] == 7
    assert env_b.get_state()["current_stock"] == 8
    assert env_a.get_episode_metadata().step_count == 1
    assert env_b.get_episode_metadata().step_count == 0


def test_mutating_returned_state_snapshot_does_not_mutate_internal_state() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=3)
    env.reset(seed=7)

    snapshot = env.get_state()
    snapshot["current_stock"] = 999
    snapshot["internal_audit_log"].append("tampered")

    fresh_snapshot = env.get_state()
    assert fresh_snapshot["current_stock"] == 3
    assert fresh_snapshot["internal_audit_log"] == ["initialized:stock=3"]


def test_mutating_returned_observation_does_not_mutate_internal_state() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=4)
    obs, _ = env.reset(seed=7)

    obs.current_stock = 999
    obs.last_message = "tampered"

    next_obs = env.get_observation()
    assert next_obs.current_stock == 4
    assert next_obs.last_message == "Episode initialized."
    assert env.get_state()["current_stock"] == 4


def test_hidden_state_and_evaluation_context_never_leak_into_observations() -> None:
    eval_ctx = EvaluationContext(
        task_id="task-001",
        expected_state={"current_stock": 9},
        constraints={"max_invalid": 0},
    )
    env = InventoryCounterEnvironment(
        capacity=10,
        max_steps=10,
        initial_stock=2,
        evaluation_context=eval_ctx,
    )
    obs, info = env.reset(seed=42)
    obs_dict = obs.model_dump()

    assert "internal_audit_log" not in obs_dict
    assert "hidden_diagnostic_code" not in obs_dict
    assert "expected_state" not in obs_dict
    assert "task_id" not in obs_dict
    assert "evaluation_context" not in info

    # Privileged evaluation context remains isolated and copy-protected
    ctx_copy = env.get_evaluation_context()
    ctx_copy.expected_state["current_stock"] = 0
    assert env.get_evaluation_context().expected_state["current_stock"] == 9


def test_clone_json_safe_rejects_non_json_values() -> None:
    with pytest.raises(EnvironmentStateSerializationError):
        clone_json_safe({"invalid": {1, 2, 3}})
