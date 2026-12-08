"""Assist Timeout: raise Home Assistant's built-in 5 minute Assist time limit.

Home Assistant stops every Assist request that runs longer than
``DEFAULT_PIPELINE_TIMEOUT`` (300 s) and shows "Timeout running pipeline". The
browser frontend and the Android companion app do not send a limit of their
own, so that default applies to all of them, and a slow local model can need
longer.

While this integration is loaded it changes that one module-level number, and
it puts Home Assistant's own value back when it is unloaded or removed. Before
changing anything it checks that the Assist websocket handler really reads that
number. If a Home Assistant update has changed that code, it changes nothing,
fails its own setup and says so in the log. It never touches anything else.
"""

from __future__ import annotations

import importlib
import inspect
import logging
import sys
from types import ModuleType
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import __version__ as HA_VERSION
from homeassistant.core import HomeAssistant, ServiceCall, SupportsResponse

from .const import (
    CONF_TIMEOUT,
    DEFAULT_TIMEOUT,
    DOMAIN,
    TARGET_MODULE,
    TARGET_NAME,
    clamp_timeout,
)

_LOGGER = logging.getLogger(__name__)

SERVICE_SHOW = "show"


class _PatchState:
    """What was changed, so that it can be shown and undone."""

    def __init__(self) -> None:
        """Start with nothing changed."""
        self.module: ModuleType | None = None  # module holding the limit, while loaded
        self.original: int | float | None = None  # Home Assistant's own value
        self.applied: int | None = None  # the value this integration put there
        self.handler_check: bool | None = None  # True ok / False failed / None unknown


def _state(hass: HomeAssistant) -> _PatchState:
    """Return the shared state object."""
    state = hass.data.get(DOMAIN)
    if not isinstance(state, _PatchState):
        state = hass.data[DOMAIN] = _PatchState()
    return state


def _is_number(value: Any) -> bool:
    """Return True for a real int or float (not a bool)."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def handler_reads_constant(module: ModuleType) -> bool | None:
    """Check that the Assist websocket handler looks the limit up in its module.

    True  - the handler reads the module-level name, so changing it works.
    False - it does not (Home Assistant changed), so changing it would do nothing.
    None  - could not tell.
    """
    handler = getattr(module, "websocket_run", None)
    if handler is None:
        return False
    try:
        code = inspect.unwrap(handler).__code__
    except (AttributeError, ValueError):
        return None
    return TARGET_NAME in code.co_names


def _describe(hass: HomeAssistant) -> dict[str, Any]:
    """Describe the limit Home Assistant is using right now."""
    state = _state(hass)
    module = state.module or sys.modules.get(TARGET_MODULE)
    live = getattr(module, TARGET_NAME, None) if module is not None else None
    if not _is_number(live):
        live = None
    stock = state.original if state.original is not None else live
    checks = {True: "ok", False: "failed", None: "unknown"}
    return {
        "limit_seconds": live,
        "limit_minutes": round(live / 60, 1) if live is not None else None,
        "home_assistant_default_seconds": stock,
        "active": state.applied is not None and live == state.applied,
        "handler_check": (
            checks[state.handler_check] if state.module is not None else "not loaded"
        ),
        "home_assistant_version": HA_VERSION,
    }


async def async_setup(hass: HomeAssistant, config: dict[str, Any]) -> bool:
    """Register the 'show' action, which works even before an entry is loaded."""
    _state(hass)

    async def _async_show(call: ServiceCall) -> dict[str, Any]:
        return _describe(hass)

    hass.services.async_register(
        DOMAIN, SERVICE_SHOW, _async_show, supports_response=SupportsResponse.ONLY
    )
    return True


def _apply(state: _PatchState, entry: ConfigEntry) -> None:
    """Put the chosen limit where the Assist websocket handler reads it."""
    seconds = clamp_timeout(entry.options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT))
    setattr(state.module, TARGET_NAME, seconds)
    state.applied = seconds
    _LOGGER.info(
        "Assist time limit set to %s s (Home Assistant's own limit: %s s)",
        seconds,
        state.original,
    )


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Raise the Assist time limit."""
    state = _state(hass)

    try:
        module = await hass.async_add_import_executor_job(
            importlib.import_module, TARGET_MODULE
        )
    except ImportError as err:
        _LOGGER.error(
            "Cannot load Home Assistant's Assist pipeline code (%s). "
            "The Assist time limit was not changed",
            err,
        )
        return False

    current = getattr(module, TARGET_NAME, None)
    if not _is_number(current):
        _LOGGER.error(
            "Home Assistant no longer has %s in %s, so this version of Assist "
            "Timeout cannot change the limit. Nothing was changed. Look for an "
            "updated Assist Timeout",
            TARGET_NAME,
            TARGET_MODULE,
        )
        return False

    checked = handler_reads_constant(module)
    if checked is False:
        _LOGGER.error(
            "Home Assistant's Assist websocket handler no longer reads %s, so "
            "changing it would have no effect. Nothing was changed. Look for an "
            "updated Assist Timeout",
            TARGET_NAME,
        )
        return False
    if checked is None:
        _LOGGER.warning(
            "Could not check that the Assist websocket handler reads %s. "
            "Applying the new limit anyway; use the 'Assist Timeout: Show Assist "
            "time limit' action and a slow question to confirm it works",
            TARGET_NAME,
        )

    if state.applied is None:
        # First time (or first time since an unload): remember Home Assistant's own value.
        state.original = current
    state.module = module
    state.handler_check = checked
    _apply(state, entry)

    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Apply a limit that was changed in the options dialog."""
    state = _state(hass)
    if state.module is not None:
        _apply(state, entry)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Put Home Assistant's own limit back."""
    state = _state(hass)
    if state.module is not None:
        # Only undo our own change; leave the value alone if someone else changed it.
        if getattr(state.module, TARGET_NAME, None) == state.applied:
            setattr(state.module, TARGET_NAME, state.original)
            _LOGGER.info(
                "Assist time limit put back to Home Assistant's own %s s", state.original
            )
    state.module = None
    state.applied = None
    return True
