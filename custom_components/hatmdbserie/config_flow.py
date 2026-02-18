"""Config flow for HATMDBSerie."""

from __future__ import annotations

import logging
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult
from homeassistant.helpers.selector import TextSelector, TextSelectorConfig, TextSelectorType

from .const import CONF_API_TOKEN, DOMAIN
from .tmdb_api import TMDBApi

_LOGGER = logging.getLogger(__name__)

STEP_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_API_TOKEN): TextSelector(
            TextSelectorConfig(type=TextSelectorType.PASSWORD)
        ),
    }
)


class TMDBSerieConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle config flow for HATMDBSerie."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Handle the initial step."""
        await self.async_set_unique_id(DOMAIN)
        self._abort_if_unique_id_configured()

        errors: dict[str, str] = {}

        if user_input is not None:
            api_token = user_input[CONF_API_TOKEN].strip()

            # Validate token against TMDB
            from pathlib import Path
            import tempfile
            api = TMDBApi(api_token, Path(tempfile.gettempdir()))
            is_valid = await self.hass.async_add_executor_job(api.validate_token)

            if is_valid:
                _LOGGER.info("TMDB token validated — creating config entry")
                return self.async_create_entry(
                    title="TMDB Serie Weekly Premieres",
                    data={CONF_API_TOKEN: api_token},
                )

            errors[CONF_API_TOKEN] = "invalid_token"
            _LOGGER.warning("TMDB token validation failed")

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_SCHEMA,
            errors=errors,
        )
