"""Services for HATMDBSerie integration."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant, ServiceCall

from .const import DOMAIN, SERVICE_REFRESH

_LOGGER = logging.getLogger(__name__)


class TMDBSerieServicesSetup:
    """Handle HATMDBSerie services."""

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize services."""
        self.hass = hass
        self.setup_services()

    def setup_services(self) -> None:
        """Register services."""
        self.hass.services.async_register(
            DOMAIN,
            SERVICE_REFRESH,
            self.async_manual_refresh,
        )
        _LOGGER.info("HATMDBSerie services registered")

    async def async_manual_refresh(self, service_call: ServiceCall) -> None:
        """Manually refresh TMDB series data."""
        _LOGGER.info("Manual refresh triggered")

        config_entries = self.hass.config_entries.async_loaded_entries(DOMAIN)

        if not config_entries:
            _LOGGER.warning("No HATMDBSerie config entries found")
            return

        for config_entry in config_entries:
            coordinator = config_entry.runtime_data.coordinator
            await coordinator.async_request_refresh()

        _LOGGER.info("Manual refresh completed")
