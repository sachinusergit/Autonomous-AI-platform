"""Application-specific exceptions."""


class QAAIError(Exception):
    """Base class for all application exceptions."""


class AgentExecutionError(QAAIError, RuntimeError):
    """Raised when an autonomous QA agent cannot complete its task."""


class InvalidRequirementError(QAAIError, ValueError):
    """Raised when a requirement is missing or invalid."""


class NotFoundError(QAAIError):
    """Raised when a requested run or artifact does not exist."""


class StorageError(QAAIError, RuntimeError):
    """Raised when persisting or reading artifacts fails."""
