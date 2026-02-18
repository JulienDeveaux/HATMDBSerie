"""DataUpdateCoordinator for HATMDBSerie."""

from __future__ import annotations

from datetime import datetime, timedelta
import logging
from pathlib import Path

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import CONF_API_TOKEN, DOMAIN
from .tmdb_api import TMDBApi, TMDBApiError, TMDBConnectionError, TMDBSerie

_LOGGER = logging.getLogger(__name__)


class TMDBSerieCoordinator(DataUpdateCoordinator[list[TMDBSerie]]):
    """Coordinator for TMDB series data with Monday scheduling."""

    data: list[TMDBSerie]

    def __init__(self, hass: HomeAssistant, config_entry: ConfigEntry) -> None:
        """Initialize coordinator."""
        super().__init__(
            hass,
            _LOGGER,
            name=f"{DOMAIN} ({config_entry.unique_id})",
            update_method=self.async_update_data,
            # No update_interval — we schedule manually every Monday
        )

        api_token = config_entry.data[CONF_API_TOKEN]
        cache_dir = Path("/media/tmdb_serie")
        self.api = TMDBApi(api_token, cache_dir)

        self._scheduled_update = None

    async def async_update_data(self) -> list[TMDBSerie]:
        """Fetch premiering series from TMDB."""
        _LOGGER.info("Starting TMDB serie data update")

        try:
            await self.hass.async_add_executor_job(self.api.clear_cache)

            series = await self.hass.async_add_executor_job(
                self.api.fetch_weekly_premieres
            )

            _LOGGER.info("Successfully fetched %d series from TMDB", len(series))

            self._schedule_next_monday_update()
            return series

        except TMDBConnectionError as err:
            _LOGGER.error("Connection error: %s", err)
            raise UpdateFailed(f"Failed to connect to TMDB: {err}") from err
        except TMDBApiError as err:
            _LOGGER.error("API error: %s", err)
            raise UpdateFailed(f"TMDB API error: {err}") from err
        except Exception as err:
            _LOGGER.exception("Unexpected error during update")
            raise UpdateFailed(f"Unexpected error: {err}") from err

    def _schedule_next_monday_update(self) -> None:
        """Schedule update for next Monday at 03:00."""
        if self._scheduled_update:
            self._scheduled_update.cancel()
            self._scheduled_update = None

        now = datetime.now()
        days_until_monday = (0 - now.weekday()) % 7  # Monday is 0

        if days_until_monday == 0:
            # Today is Monday — schedule for next Monday
            days_until_monday = 7

        next_monday = now + timedelta(days=days_until_monday)
        next_monday = next_monday.replace(hour=3, minute=0, second=0, microsecond=0)

        seconds_until = (next_monday - now).total_seconds()

        _LOGGER.info(
            "Scheduling next update for %s (in %.1f hours)",
            next_monday.strftime("%Y-%m-%d %H:%M"),
            seconds_until / 3600,
        )

        self._scheduled_update = self.hass.loop.call_later(
            seconds_until,
            lambda: self.hass.create_task(self.async_request_refresh()),
        )

    async def async_shutdown(self) -> None:
        """Cancel scheduled updates on shutdown."""
        _LOGGER.info("Shutting down coordinator")
        if self._scheduled_update:
            self._scheduled_update.cancel()
            self._scheduled_update = None
