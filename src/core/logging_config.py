"""
Shared logging setup.

Why this exists:
- Every service/agent in this system should log the same way (same format,
  same timestamp style, same way of setting the level) so logs are easy to
  correlate when you have multiple processes running (agent + tool service).
- Centralizing this avoids each module calling logging.basicConfig() with
  slightly different settings, which is a common source of confusing,
  inconsistent logs in small multi-process projects.
"""

import logging
import sys


def configure_logging(level: str = "INFO") -> None:
    """Configure root logging once, at process startup.

    Args:
        level: Logging level name, e.g. "DEBUG", "INFO", "WARNING".
    """
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        stream=sys.stdout,
    )


def get_logger(name: str) -> logging.Logger:
    """Return a module-scoped logger. Use __name__ as `name` at call sites."""
    return logging.getLogger(name)
