import pytest

from app.environments import EpisodeAlreadyFinishedError
from app.environments.demo import InventoryCounterEnvironment


def test_step_progression_and_natural_termination() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=5, initial_stock=2)
    env.reset(seed=1)

    obs, _, term, trunc, _ = env.step({"name": "check_inventory", "parameters": {}})
    assert obs.step_count == 1
    assert obs.remaining_steps == 4
    assert term is False
    assert trunc is False

    obs, reward, term, trunc, info = env.step({"name": "finish", "parameters": {}})
    assert obs.step_count == 2
    assert obs.remaining_steps == 3
    assert reward == pytest.approx(0.5)
    assert term is True
    assert trunc is False
    assert info["episode"]["completion_reason"] == "terminated"

    with pytest.raises(EpisodeAlreadyFinishedError):
        env.step({"name": "add_item", "parameters": {"quantity": 1}})

    # State and counters must remain unchanged after failed post-completion step
    assert env.get_state()["current_stock"] == 2
    assert env.get_episode_metadata().step_count == 2


def test_step_limit_truncation_on_valid_actions() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=2, initial_stock=0)
    env.reset(seed=1)

    _, _, term1, trunc1, _ = env.step({"name": "add_item", "parameters": {"quantity": 1}})
    assert term1 is False
    assert trunc1 is False

    obs2, _, term2, trunc2, info2 = env.step(
        {"name": "add_item", "parameters": {"quantity": 1}}
    )
    assert obs2.step_count == 2
    assert obs2.remaining_steps == 0
    assert term2 is False
    assert trunc2 is True
    assert info2["episode"]["completion_reason"] == "max_steps_reached"

    with pytest.raises(EpisodeAlreadyFinishedError):
        env.step({"name": "finish", "parameters": {}})


def test_invalid_actions_consume_budget_and_trigger_truncation() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=2, initial_stock=0)
    env.reset(seed=1)

    _, _, term1, trunc1, _ = env.step({"name": "unknown", "parameters": {}})
    assert (term1, trunc1) == (False, False)

    _, _, term2, trunc2, info2 = env.step({"name": "unknown", "parameters": {}})
    assert term2 is False
    assert trunc2 is True
    assert info2["episode"]["invalid_action_count"] == 2
    assert info2["episode"]["step_count"] == 2
    assert env.get_state()["current_stock"] == 0


def test_simultaneous_termination_and_truncation() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=2, initial_stock=1)
    env.reset(seed=1)

    env.step({"name": "add_item", "parameters": {"quantity": 2}})
    obs, reward, terminated, truncated, info = env.step(
        {"name": "finish", "parameters": {}}
    )

    assert obs.current_stock == 3
    assert reward == pytest.approx(0.5)
    assert terminated is True
    assert truncated is True
    assert info["episode"]["completion_reason"] == "terminated_and_truncated"
    assert env.is_terminal() is True
    assert env.is_truncated() is True

    with pytest.raises(EpisodeAlreadyFinishedError):
        env.step({"name": "check_inventory", "parameters": {}})
