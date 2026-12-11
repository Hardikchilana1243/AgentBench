from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Generic, TypeVar

import gymnasium as gym

from app.environments.base import BaseEnvironment
from app.environments.schemas import ActionRequest
from app.environments.state import BaseEnvironmentState, BaseObservation

StateT = TypeVar("StateT", bound=BaseEnvironmentState)
ObsT = TypeVar("ObsT", bound=BaseObservation)
GymObsT = TypeVar("GymObsT")
GymActT = TypeVar("GymActT")


class BaseGymAdapter(
    gym.Env[GymObsT, GymActT], ABC, Generic[StateT, ObsT, GymObsT, GymActT]
):
    """Reusable Gymnasium adapter bridging RL spaces with `BaseEnvironment`.

    Each concrete enterprise environment provides its own subclass defining
    domain-specific `action_space`, `observation_space`, `_decode_action`, and
    `_encode_observation`, without forcing all domains into a single fixed space.
    """

    def __init__(self, core_env: BaseEnvironment[StateT, ObsT]) -> None:
        super().__init__()
        self._core_env = core_env

    @property
    def core_env(self) -> BaseEnvironment[StateT, ObsT]:
        return self._core_env

    def reset(
        self,
        *,
        seed: int | None = None,
        options: dict[str, Any] | None = None,
    ) -> tuple[GymObsT, dict[str, Any]]:
        super().reset(seed=seed)
        obs, info = self._core_env.reset(seed=seed, options=options)
        return self._encode_observation(obs), info

    def step(
        self, action: GymActT
    ) -> tuple[GymObsT, float, bool, bool, dict[str, Any]]:
        if not self.action_space.contains(action):
            raise ValueError(
                f"Action {action!r} is outside declared action_space {self.action_space}"
            )
        structured_action = self._decode_action(action)
        obs, reward, terminated, truncated, info = self._core_env.step(
            structured_action
        )
        return (
            self._encode_observation(obs),
            float(reward),
            bool(terminated),
            bool(truncated),
            info,
        )

    @abstractmethod
    def _decode_action(self, action: GymActT) -> ActionRequest:
        """Translate a Gymnasium action-space sample into a structured ActionRequest."""

    @abstractmethod
    def _encode_observation(self, observation: ObsT) -> GymObsT:
        """Translate a typed agent observation into the declared observation_space."""
