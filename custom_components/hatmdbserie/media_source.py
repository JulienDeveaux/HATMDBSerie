"""Media source for HATMDBSerie posters."""

from __future__ import annotations

import logging

from homeassistant.components.media_player import MediaClass, MediaType
from homeassistant.components.media_source import (
    BrowseMediaSource,
    MediaSource,
    MediaSourceItem,
    PlayMedia,
    Unresolvable,
)
from homeassistant.core import HomeAssistant

from .const import DOMAIN
from .http_view import TMDBSeriePosterView

_LOGGER = logging.getLogger(__name__)


async def async_get_media_source(hass: HomeAssistant) -> TMDBSerieMediaSource:
    """Set up TMDB serie media source."""
    hass.http.register_view(TMDBSeriePosterView(hass))
    return TMDBSerieMediaSource(hass)


class TMDBSerieMediaSource(MediaSource):
    """TMDB serie poster media source."""

    name: str = "TMDB Serie Weekly Premieres"

    def __init__(self, hass: HomeAssistant) -> None:
        """Initialize media source."""
        super().__init__(DOMAIN)
        self.hass = hass

    async def async_resolve_media(self, item: MediaSourceItem) -> PlayMedia:
        """Resolve media item to playable URL."""
        serie_id = item.identifier

        config_entries = self.hass.config_entries.async_loaded_entries(DOMAIN)
        if not config_entries:
            raise Unresolvable("Integration not configured")

        coordinator = config_entries[0].runtime_data.coordinator

        serie = next(
            (s for s in coordinator.data if s.id == serie_id),
            None,
        )

        if not serie:
            raise Unresolvable(f"Serie {serie_id} not found")

        url = f"/api/hatmdbserie/poster/{serie_id}.jpg"
        return PlayMedia(url=url, mime_type="image/jpeg")

    async def async_browse_media(self, item: MediaSourceItem) -> BrowseMediaSource:
        """Browse available series."""
        config_entries = self.hass.config_entries.async_loaded_entries(DOMAIN)
        if not config_entries:
            raise Unresolvable("Integration not configured")

        coordinator = config_entries[0].runtime_data.coordinator

        if not item.identifier:
            return BrowseMediaSource(
                domain=DOMAIN,
                identifier="",
                media_class=MediaClass.DIRECTORY,
                media_content_type=MediaType.IMAGE,
                title="TMDB Serie Weekly Premieres",
                can_play=False,
                can_expand=True,
                children=[
                    BrowseMediaSource(
                        domain=DOMAIN,
                        identifier=serie.id,
                        media_class=MediaClass.IMAGE,
                        media_content_type=MediaType.IMAGE,
                        title=f"{serie.title} (S{serie.season_number})",
                        can_play=True,
                        can_expand=False,
                        thumbnail=f"/api/hatmdbserie/poster/{serie.id}.jpg",
                    )
                    for serie in coordinator.data
                ],
            )

        serie = next(
            (s for s in coordinator.data if s.id == item.identifier),
            None,
        )

        if not serie:
            raise Unresolvable(f"Serie {item.identifier} not found")

        return BrowseMediaSource(
            domain=DOMAIN,
            identifier=serie.id,
            media_class=MediaClass.IMAGE,
            media_content_type=MediaType.IMAGE,
            title=f"{serie.title} (S{serie.season_number})",
            can_play=True,
            can_expand=False,
            thumbnail=f"/api/hatmdbserie/poster/{serie.id}.jpg",
        )
