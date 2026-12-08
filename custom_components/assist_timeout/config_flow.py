"""Config flow for Assist Timeout.

Setup and the options dialog are both a one-tap menu of ready-made limits, so
there is no form to fill in.
"""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import (
    ConfigEntry,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlow,
)
from homeassistant.core import callback

from .const import (
    CHOICES_MINUTES,
    CONF_TIMEOUT,
    DEFAULT_TIMEOUT,
    DOMAIN,
    clamp_timeout,
)

MENU_OPTIONS = [f"minutes_{minutes}" for minutes in CHOICES_MINUTES]


def _make_step(minutes: int) -> Any:
    """Build the step that handles one menu choice."""

    async def step(self: Any, user_input: dict[str, Any] | None = None) -> Any:
        return self._finish(minutes)

    step.__name__ = f"async_step_minutes_{minutes}"
    return step


class _MenuChoices:
    """One menu step per choice; each one ends the flow with that many minutes."""

    def _finish(self, minutes: int) -> Any:
        """Finish the flow with the chosen limit (implemented by the flows)."""
        raise NotImplementedError


for _minutes in CHOICES_MINUTES:
    setattr(_MenuChoices, f"async_step_minutes_{_minutes}", _make_step(_minutes))


class AssistTimeoutConfigFlow(_MenuChoices, ConfigFlow, domain=DOMAIN):
    """Set up Assist Timeout by picking the new limit."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the menu of limits."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()
        return self.async_show_menu(step_id="user", menu_options=MENU_OPTIONS)

    def _finish(self, minutes: int) -> ConfigFlowResult:
        """Create the entry with the chosen limit."""
        return self.async_create_entry(
            title="Assist time limit",
            data={},
            options={CONF_TIMEOUT: minutes * 60},
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        """Return the options flow."""
        return AssistTimeoutOptionsFlow()


class AssistTimeoutOptionsFlow(_MenuChoices, OptionsFlow):
    """Change the limit later with the entry's Configure button."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Show the menu of limits, with the current one in the text."""
        seconds = clamp_timeout(
            self.config_entry.options.get(CONF_TIMEOUT, DEFAULT_TIMEOUT)
        )
        return self.async_show_menu(
            step_id="init",
            menu_options=MENU_OPTIONS,
            description_placeholders={"current": f"{seconds / 60:g}"},
        )

    def _finish(self, minutes: int) -> ConfigFlowResult:
        """Store the chosen limit as the entry's options."""
        return self.async_create_entry(title="", data={CONF_TIMEOUT: minutes * 60})
