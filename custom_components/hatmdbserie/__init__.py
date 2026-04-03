"""The HATMDBSerie integration."""

from __future__ import annotations

from dataclasses import dataclass
import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryNotReady

from .const import DOMAIN
from .coordinator import TMDBSerieCoordinator
from .services import TMDBSerieServicesSetup

_LOGGER = logging.getLogger(__name__)

type MyConfigEntry = ConfigEntry[RuntimeData]


@dataclass
class RuntimeData:
    """Class to hold runtime data."""

    coordinator: TMDBSerieCoordinator


async def async_setup_entry(hass: HomeAssistant, config_entry: MyConfigEntry) -> bool:
    """Set up HATMDBSerie from a config entry."""
    _LOGGER.info("Setting up HATMDBSerie integration")

    coordinator = TMDBSerieCoordinator(hass, config_entry)

    await coordinator.async_config_entry_first_refresh()

    if coordinator.data is None:
        raise ConfigEntryNotReady("Failed to fetch initial data from TMDB")

    config_entry.runtime_data = RuntimeData(coordinator=coordinator)

    TMDBSerieServicesSetup(hass)

    _LOGGER.info("HATMDBSerie integration setup complete")
    return True


async def async_unload_entry(hass: HomeAssistant, config_entry: MyConfigEntry) -> bool:
    """Unload integration and clean up resources."""
    _LOGGER.info("Unloading HATMDBSerie integration")

    coordinator = config_entry.runtime_data.coordinator
    await coordinator.async_shutdown()

    for service in hass.services.async_services_for_domain(DOMAIN):
        hass.services.async_remove(DOMAIN, service)

    return True
