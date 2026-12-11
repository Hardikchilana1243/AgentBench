import pytest
from gymnasium import spaces
from gymnasium.utils.env_checker import check_env

from app.environments.demo import InventoryCounterGymEnv


def test_gym_spaces_and_reset_step_contracts() -> None:
    env = InventoryCounterGymEnv(capacity=10, max_steps=8, initial_stock=3)

    assert isinstance(env.action_space, spaces.Discrete)
    assert env.action_space.n == 4
    assert isinstance(env.observation_space, spaces.Dict)

    obs, info = env.reset(seed=42)
    assert env.observation_space.contains(obs)
    assert obs["current_stock"] == 3
    assert obs["available_capacity"] == 7
    assert info["episode"]["seed"] == 42

    obs, reward, terminated, truncated, info = env.step(0)  # add_item(1)
    assert env.observation_space.contains(obs)
    assert obs["current_stock"] == 4
    assert isinstance(reward, float)
    assert isinstance(terminated, bool)
    assert isinstance(truncated, bool)
    assert terminated is False
    assert truncated is False

    obs, reward, terminated, truncated, _ = env.step(3)  # finish
    assert env.observation_space.contains(obs)
    assert terminated is True
    assert truncated is False
    assert reward == pytest.approx(0.5)


def test_gym_seed_propagation_determinism() -> None:
    env1 = InventoryCounterGymEnv(capacity=25, max_steps=10)
    env2 = InventoryCounterGymEnv(capacity=25, max_steps=10)

    obs1, _ = env1.reset(seed=2026)
    obs2, _ = env2.reset(seed=2026)
    assert obs1 == obs2

    for action in (2, 0, 1, 3):
        step1 = env1.step(action)
        step2 = env2.step(action)
        assert step1[:4] == step2[:4]


def test_gym_invalid_space_action_rejected() -> None:
    env = InventoryCounterGymEnv(capacity=10, max_steps=5, initial_stock=2)
    env.reset(seed=1)

    with pytest.raises(ValueError, match="outside declared action_space"):
        env.step(99)


def test_gymnasium_env_checker_passes() -> None:
    env = InventoryCounterGymEnv(capacity=10, max_steps=12)
    check_env(env)
