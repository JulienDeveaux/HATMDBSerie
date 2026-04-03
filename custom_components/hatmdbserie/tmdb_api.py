"""TMDB API client for fetching weekly series premieres."""

from __future__ import annotations

from dataclasses import dataclass
import datetime
import logging
from pathlib import Path
from typing import Any

import requests

from .const import (
    DISCOVER_LOOKBACK_DAYS,
    DISCOVER_LOOKAHEAD_DAYS,
    TMDB_BASE_URL,
    TMDB_DISCOVER_CANDIDATES,
    TMDB_IMAGE_BASE_URL,
)

_LOGGER = logging.getLogger(__name__)


@dataclass
class TMDBSerie:
    """Represents a premiering series from TMDB."""

    id: str
    title: str
    poster_url: str
    season_number: int
    episode_number: int
    popularity: float
    local_poster_path: str | None = None


class TMDBApi:
    """Client for the TMDB REST API."""

    def __init__(self, api_token: str, cache_dir: Path) -> None:
        """Initialize with bearer token and cache directory."""
        self.api_token = api_token
        self.cache_dir = cache_dir
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self._session = requests.Session()
        self._session.headers.update({"Authorization": f"Bearer {self.api_token}"})
        _LOGGER.debug("TMDBApi initialized with cache dir: %s", self.cache_dir)

    # ------------------------------------------------------------------
    # Public interface
    # ------------------------------------------------------------------

    def validate_token(self) -> bool:
        """Return True if the token is valid (used during config flow)."""
        try:
            resp = self._session.get(
                f"{TMDB_BASE_URL}/authentication", timeout=10
            )
            return resp.status_code == 200
        except requests.RequestException:
            return False

    def fetch_weekly_premieres(self) -> list[TMDBSerie]:
        """Fetch top-3 series premiering this week in France (blocking)."""
        today = datetime.date.today()
        date_from = (today - datetime.timedelta(days=DISCOVER_LOOKBACK_DAYS)).isoformat()
        date_to = (today + datetime.timedelta(days=DISCOVER_LOOKAHEAD_DAYS)).isoformat()

        _LOGGER.info(
            "Searching TMDB premieres in France from %s to %s", date_from, date_to
        )

        candidates = self._discover(date_from, date_to)
        _LOGGER.info("Got %d candidates from discover endpoint", len(candidates))

        premieres: list[TMDBSerie] = []
        for show in candidates:
            try:
                serie = self._check_premiere(show, date_from)
                if serie:
                    premieres.append(serie)
            except Exception as err:
                _LOGGER.warning("Error checking show %s: %s", show.get("id"), err)
                continue

        # Sort by popularity descending, keep top 3
        premieres.sort(key=lambda s: s.popularity, reverse=True)
        top = premieres[:3]

        _LOGGER.info("Found %d premieres, keeping top 3", len(premieres))
        for i, s in enumerate(top, 1):
            _LOGGER.info(
                "  #%d: %s (S%dE%d) pop=%.1f", i, s.title, s.season_number, s.episode_number, s.popularity
            )

        self._download_posters(top)
        return top

    def clear_cache(self) -> None:
        """Delete all locally cached poster images."""
        count = 0
        for poster in self.cache_dir.glob("*.jpg"):
            try:
                poster.unlink()
                count += 1
            except Exception as err:
                _LOGGER.warning("Failed to delete %s: %s", poster, err)
        _LOGGER.info("Cleared %d cached posters", count)

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _get(self, path: str, **params: Any) -> dict[str, Any]:
        """Make an authenticated GET request and return parsed JSON."""
        url = f"{TMDB_BASE_URL}/{path.lstrip('/')}"
        resp = self._session.get(url, params=params, timeout=15)
        resp.raise_for_status()
        return resp.json()

    def _discover(self, date_from: str, date_to: str) -> list[dict[str, Any]]:
        """Return shows airing in France within the date window (multiple pages)."""
        results: list[dict[str, Any]] = []
        page = 1
        while len(results) < TMDB_DISCOVER_CANDIDATES:
            data = self._get(
                "/discover/tv",
                **{
                    "air_date.gte": date_from,
                    "air_date.lte": date_to,
                },
                watch_region="FR",
                sort_by="popularity.desc",
                language="fr-FR",
                page=page,
            )
            page_results = data.get("results", [])
            if not page_results:
                break
            results.extend(page_results)
            if page >= data.get("total_pages", 1):
                break
            page += 1
        return results[:TMDB_DISCOVER_CANDIDATES]

    def _check_premiere(
        self, show: dict[str, Any], week_start: str
    ) -> TMDBSerie | None:
        """Return a TMDBSerie if this show is in its premiere week, else None."""
        details = self._get(f"/tv/{show['id']}", language="fr-FR")

        last = details.get("last_episode_to_air") or {}
        ep_num = last.get("episode_number", 99)
        season_num = last.get("season_number", 0)

        first_air = details.get("first_air_date") or ""
        poster_path = details.get("poster_path") or ""

        # A show has no poster → skip
        if not poster_path:
            return None

        # Check 1: weekly show in premiere week (only episode 1 has aired so far)
        is_weekly_premiere = ep_num == 1

        # Check 2: brand-new show that launched this week (any delivery model)
        is_new_show = first_air >= week_start

        # Check 3: returning season whose latest season started this week
        seasons = details.get("seasons") or []
        latest_season_start = max(
            (s.get("air_date") or "" for s in seasons if s.get("season_number", 0) >= 1),
            default="",
        )
        is_returning_premiere = latest_season_start >= week_start and season_num >= 2

        if not (is_weekly_premiere or is_new_show or is_returning_premiere):
            return None

        poster_url = f"{TMDB_IMAGE_BASE_URL}{poster_path}"
        _LOGGER.debug(
            "Premiere found: %s S%dE%d (new=%s, weekly=%s, returning=%s)",
            details.get("name"),
            season_num,
            ep_num,
            is_new_show,
            is_weekly_premiere,
            is_returning_premiere,
        )

        return TMDBSerie(
            id=str(details["id"]),
            title=details.get("name", "Unknown"),
            poster_url=poster_url,
            season_number=season_num,
            episode_number=ep_num,
            popularity=details.get("popularity", 0.0),
        )

    def _download_posters(self, series: list[TMDBSerie]) -> None:
        """Download poster images to the cache directory as 1.jpg, 2.jpg, 3.jpg."""
        _LOGGER.info("Downloading %d posters to %s", len(series), self.cache_dir)
        for rank, serie in enumerate(series, 1):
            try:
                poster_path = self.cache_dir / f"{rank}.jpg"
                resp = requests.get(serie.poster_url, timeout=30)
                resp.raise_for_status()
                poster_path.write_bytes(resp.content)
                serie.local_poster_path = str(poster_path)
                _LOGGER.info(
                    "Downloaded poster #%d: %s (%d KB)",
                    rank,
                    serie.title,
                    len(resp.content) // 1024,
                )
            except Exception as err:
                _LOGGER.warning(
                    "Failed to download poster for %s: %s", serie.title, err
                )


class TMDBConnectionError(Exception):
    """Raised when the TMDB API is unreachable."""


class TMDBApiError(Exception):
    """Raised when the TMDB API returns an unexpected response."""
