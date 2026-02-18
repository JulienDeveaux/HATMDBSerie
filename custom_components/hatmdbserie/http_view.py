"""HTTP view for serving TMDB serie poster images."""

from __future__ import annotations

import logging
from pathlib import Path

from aiohttp import web
from aiohttp.web import HTTPNotFound

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)


class TMDBSeriePosterView(HomeAssistantView):
    """View to serve serie poster images."""

    url = "/api/hatmdbserie/poster/{serie_id}"
    name = "api:hatmdbserie:poster"
    requires_auth = False  # Media players need unauthenticated access

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize view."""
        self.hass = hass

    async def get(self, request: web.Request, serie_id: str) -> web.Response:
        """Serve poster image."""
        serie_id = serie_id.replace(".jpg", "")

        if not (config_entries := self.hass.config_entries.async_loaded_entries(DOMAIN)):
            raise HTTPNotFound

        coordinator = config_entries[0].runtime_data.coordinator

        serie = next(
            (s for s in coordinator.data if s.id == serie_id),
            None,
        )

        if not serie or not serie.local_poster_path:
            _LOGGER.warning("Poster not found for serie ID: %s", serie_id)
            return web.Response(status=404, text="Poster not found")

        poster_path = Path(serie.local_poster_path)
        if not poster_path.exists():
            _LOGGER.warning("Poster file does not exist: %s", poster_path)
            return web.Response(status=404, text="Poster file not found")

        return web.FileResponse(poster_path)
