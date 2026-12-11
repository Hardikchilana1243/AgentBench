import random

import numpy as np

from app.environments.demo import InventoryCounterEnvironment


def _run_scripted_trajectory(seed: int) -> tuple[dict, list[tuple], dict]:
    env = InventoryCounterEnvironment(capacity=20, max_steps=15)
    obs0, _ = env.reset(seed=seed)
    init_state = env.get_state()

    actions = [
        {"name": "check_inventory", "parameters": {}},
        {"name": "add_item", "parameters": {"quantity": 2}},
        {"name": "remove_item", "parameters": {"quantity": 1}},
        {"name": "unknown", "parameters": {}},
        {"name": "finish", "parameters": {"summary": "done"}},
    ]

    trajectory = []
    for action in actions:
        obs, reward, terminated, truncated, _ = env.step(action)
        trajectory.append((obs.model_dump(), reward, terminated, truncated))

    return init_state, trajectory, {"obs0": obs0.model_dump(), "final": env.get_state()}


def test_same_seed_produces_identical_initial_state_and_trajectory() -> None:
    init_1, traj_1, extra_1 = _run_scripted_trajectory(seed=12345)
    init_2, traj_2, extra_2 = _run_scripted_trajectory(seed=12345)

    assert init_1 == init_2
    assert traj_1 == traj_2
    assert extra_1 == extra_2


def test_different_seeds_produce_different_initial_states() -> None:
    states = []
    for seed in (1, 2, 3, 4, 5):
        env = InventoryCounterEnvironment(capacity=50, max_steps=10)
        env.reset(seed=seed)
        states.append(
            (
                env.get_state()["current_stock"],
                env.get_state()["hidden_diagnostic_code"],
            )
        )

    assert len(set(states)) > 1


def test_instance_local_rng_isolated_from_global_and_peer_rngs() -> None:
    env_baseline = InventoryCounterEnvironment(capacity=100, max_steps=10)
    env_baseline.reset(seed=777)
    baseline_state = env_baseline.get_state()

    # Mutate global Python and NumPy RNGs and step a separate environment
    random.seed(999)
    np.random.seed(999)
    other_env = InventoryCounterEnvironment(capacity=100, max_steps=10)
    other_env.reset(seed=888)
    other_env.step({"name": "add_item", "parameters": {"quantity": 1}})

    env_isolated = InventoryCounterEnvironment(capacity=100, max_steps=10)
    env_isolated.reset(seed=777)
    assert env_isolated.get_state() == baseline_state


def test_reset_does_not_retain_previous_episode_state() -> None:
    env = InventoryCounterEnvironment(capacity=20, max_steps=10)
    env.reset(seed=42)
    env.step({"name": "add_item", "parameters": {"quantity": 1}})
    env.step({"name": "bad_action", "parameters": {}})
    env.step({"name": "finish", "parameters": {}})

    assert env.get_episode_metadata().step_count == 3
    assert env.get_episode_metadata().invalid_action_count == 1
    assert env.is_terminal() is True

    obs, info = env.reset(seed=42)
    state = env.get_state()
    meta = env.get_episode_metadata()

    assert obs.step_count == 0
    assert obs.remaining_steps == 10
    assert obs.last_action_succeeded is None
    assert state["operations_completed"] == 0
    assert state["finished_requested"] is False
    assert len(state["internal_audit_log"]) == 1
    assert meta.step_count == 0
    assert meta.invalid_action_count == 0
    assert meta.terminated is False
    assert meta.truncated is False
    assert meta.completion_reason is None
    assert info["episode"]["step_count"] == 0
