"""Constants for Assist Timeout."""

from __future__ import annotations

from typing import Any, Final

DOMAIN: Final = "assist_timeout"

CONF_TIMEOUT: Final = "timeout"

# The limit Home Assistant ships with (assist_pipeline.const.DEFAULT_PIPELINE_TIMEOUT).
STOCK_TIMEOUT: Final = 300  # seconds

DEFAULT_TIMEOUT: Final = 900  # seconds = 15 minutes
MIN_TIMEOUT: Final = 60  # seconds
MAX_TIMEOUT: Final = 7200  # seconds

# Limits offered in the setup and options menus, in minutes.
CHOICES_MINUTES: Final = (10, 15, 20, 30, 60)

# Where Home Assistant keeps the limit that the Assist websocket handler reads.
TARGET_MODULE: Final = "homeassistant.components.assist_pipeline.websocket_api"
TARGET_NAME: Final = "DEFAULT_PIPELINE_TIMEOUT"


def clamp_timeout(value: Any) -> int:
    """Return a usable limit in seconds; bad or missing values give the default."""
    if isinstance(value, bool):
        return DEFAULT_TIMEOUT
    try:
        seconds = int(value)
    except (TypeError, ValueError):
        return DEFAULT_TIMEOUT
    return max(MIN_TIMEOUT, min(MAX_TIMEOUT, seconds))
