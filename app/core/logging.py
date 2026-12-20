"""Small logging setup shared by the application."""

import logging
import sys

_LOGGER_NAME = "autonomous_qa_ai"


def configure_logging(level: int | str = logging.INFO) -> logging.Logger:
    """Configure the application logger once and return it."""

    if isinstance(level, str):
        numeric_level = getattr(logging, level.upper(), None)
        if not isinstance(numeric_level, int):
            numeric_level = logging.INFO
    else:
        numeric_level = level

    logger = logging.getLogger(_LOGGER_NAME)

    if not logger.handlers:
        stream = sys.stdout
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            try:
                reconfigure(errors="backslashreplace")
            except (OSError, ValueError):
                pass
        handler = logging.StreamHandler(stream)
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s %(levelname)s %(name)s: %(message)s"
            )
        )
        logger.addHandler(handler)
        logger.propagate = False

    logger.setLevel(numeric_level)
    return logger


def get_logger(name: str | None = None) -> logging.Logger:
    """Return a child logger under the application namespace."""

    if not name:
        return logging.getLogger(_LOGGER_NAME)
    if name.startswith(_LOGGER_NAME):
        return logging.getLogger(name)
    return logging.getLogger(f"{_LOGGER_NAME}.{name}")
