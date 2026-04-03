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
    """View to serve serie poster images by rank (1, 2, 3)."""

    url = "/api/hatmdbserie/poster/{rank}"
    name = "api:hatmdbserie:poster"
    requires_auth = False  # Media players need unauthenticated access

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize view."""
        self.hass = hass

    async def get(self, request: web.Request, rank: str) -> web.Response:
        """Serve poster image by rank."""
        rank = rank.replace(".jpg", "")

        if not rank.isdigit() or not 1 <= int(rank) <= 3:
            return web.Response(status=404, text="Poster not found")

        poster_path = Path(f"/media/tmdb_serie/{rank}.jpg")
        if not poster_path.exists():
            _LOGGER.warning("Poster file does not exist: %s", poster_path)
            return web.Response(status=404, text="Poster not found")

        return web.FileResponse(poster_path)
