import pytest

from app.environments import ActionValidationErrorCode
from app.environments.demo import InventoryCounterEnvironment


def test_valid_actions_execute_and_update_state() -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=4)
    env.reset(seed=1)

    obs, reward, term, trunc, info = env.step(
        {"name": "add_item", "parameters": {"quantity": 3}}
    )
    assert obs.current_stock == 7
    assert reward == pytest.approx(0.1)
    assert term is False
    assert trunc is False
    assert info["action_result"]["success"] is True

    obs, reward, _, _, _ = env.step(
        {"name": "remove_item", "parameters": {"quantity": 2}}
    )
    assert obs.current_stock == 5
    assert reward == pytest.approx(0.1)

    obs, reward, _, _, _ = env.step(
        {"name": "check_inventory", "parameters": {}}
    )
    assert obs.current_stock == 5
    assert reward == 0.0


@pytest.mark.parametrize(
    ("action", "expected_code"),
    [
        # Unsupported action name
        ({"name": "drop_database", "parameters": {}}, ActionValidationErrorCode.UNKNOWN_ACTION),
        # Missing required parameter
        ({"name": "add_item", "parameters": {}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Type coercion rejected (string instead of int)
        ({"name": "add_item", "parameters": {"quantity": "2"}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Type coercion rejected (bool instead of int)
        ({"name": "add_item", "parameters": {"quantity": True}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Type coercion rejected (float instead of int)
        ({"name": "add_item", "parameters": {"quantity": 2.0}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Unexpected parameter
        (
            {"name": "add_item", "parameters": {"quantity": 1, "extra_flag": True}},
            ActionValidationErrorCode.INVALID_PARAMETERS,
        ),
        (
            {"name": "check_inventory", "parameters": {"unexpected": 1}},
            ActionValidationErrorCode.INVALID_PARAMETERS,
        ),
        # Invalid quantity (<= 0)
        ({"name": "add_item", "parameters": {"quantity": 0}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        ({"name": "remove_item", "parameters": {"quantity": -3}}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Malformed top-level envelope
        ({"name": "add_item", "parameters": {"quantity": 1}, "bypass": True}, ActionValidationErrorCode.INVALID_PARAMETERS),
        # Precondition failures
        ({"name": "add_item", "parameters": {"quantity": 7}}, ActionValidationErrorCode.PRECONDITION_FAILED),
        ({"name": "remove_item", "parameters": {"quantity": 6}}, ActionValidationErrorCode.PRECONDITION_FAILED),
    ],
)
def test_invalid_actions_rejected_without_state_mutation(
    action: dict, expected_code: ActionValidationErrorCode
) -> None:
    env = InventoryCounterEnvironment(capacity=10, max_steps=10, initial_stock=5)
    env.reset(seed=9)
    before_state = env.get_state()

    # Non-mutating pre-check
    validation = env.validate_action(action)
    assert validation.is_valid is False
    assert validation.error_code == expected_code
    assert env.get_state() == before_state
    assert env.get_episode_metadata().step_count == 0
    assert env.get_episode_metadata().invalid_action_count == 0

    # Step execution rejects safely without partial state mutation
    obs, reward, terminated, truncated, info = env.step(action)
    assert reward == 0.0
    assert terminated is False
    assert truncated is False
    assert obs.last_action_succeeded is False
    assert info["action_result"]["success"] is False
    assert info["action_result"]["error_code"] == expected_code
    assert env.get_state() == before_state
    assert env.get_episode_metadata().step_count == 1
    assert env.get_episode_metadata().invalid_action_count == 1
