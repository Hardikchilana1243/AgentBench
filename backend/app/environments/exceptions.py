class EnvironmentEngineError(Exception):
    """Base exception for expected lifecycle and configuration errors in environments.

    Named `EnvironmentEngineError` rather than `EnvironmentError` to avoid
    shadowing Python's built-in `EnvironmentError` (alias for `OSError`).
    """


class EnvironmentNotInitializedError(EnvironmentEngineError):
    """Raised when an operation is attempted before `reset()` initializes an episode."""


class EpisodeAlreadyFinishedError(EnvironmentEngineError):
    """Raised when `step()` is called after the episode terminated or truncated."""


class InvalidEnvironmentConfigError(EnvironmentEngineError):
    """Raised when environment construction or `reset()` receives invalid configuration."""


class EnvironmentStateSerializationError(EnvironmentEngineError):
    """Raised when environment state cannot be safely serialized to a JSON snapshot."""
