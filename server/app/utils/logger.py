"""
Centralized logging configuration for the application.
This module provides a consistent logger interface for all classes.
"""

import logging
import os


def get_logger(name: str | None = None) -> logging.Logger:
    """
    Get a configured logger instance.

    Args:
        name: Logger name (usually __name__ from the calling module)

    Returns:
        Configured logger instance
    """
    if name is None:
        name = __name__

    logger = logging.getLogger(name)

    # Only configure if not already configured
    if not logger.handlers:
        # Get log level from environment variable or default to INFO
        log_level = os.getenv("LOG_LEVEL", "INFO").upper()

        # Create formatter
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s", datefmt="%Y-%m-%d %H:%M:%S"
        )

        # Create console handler
        console_handler = logging.StreamHandler()
        console_handler.setFormatter(formatter)

        # Configure logger
        logger.addHandler(console_handler)
        logger.setLevel(getattr(logging, log_level, logging.INFO))

        # Prevent propagation to avoid duplicate messages
        logger.propagate = False

    return logger


def setup_application_logging():
    """
    Setup application-wide logging configuration.
    Should be called once during application initialization.
    """
    # Get log level from environment
    log_level = os.getenv("LOG_LEVEL", "INFO").upper()

    # Configure root logger
    logging.basicConfig(
        level=getattr(logging, log_level, logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[logging.StreamHandler()],
        force=True,  # Override any existing configuration
    )

    # Set specific loggers to appropriate levels
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # Reduce Flask noise
    logging.getLogger("urllib3").setLevel(logging.WARNING)  # Reduce requests noise

    return logging.getLogger(__name__)


# Create a default logger for this module
logger = get_logger(__name__)
