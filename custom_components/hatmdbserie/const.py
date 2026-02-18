"""Constants for HATMDBSerie integration."""

DOMAIN = "hatmdbserie"

# Config entry keys
CONF_API_TOKEN = "api_token"

# Service names
SERVICE_REFRESH = "refresh"

# TMDB API
TMDB_BASE_URL = "https://api.themoviedb.org/3"
TMDB_IMAGE_BASE_URL = "https://image.tmdb.org/t/p/w780"

# How many candidates to inspect from the discover endpoint
TMDB_DISCOVER_CANDIDATES = 40

# Days to look back / forward when searching for premieres
DISCOVER_LOOKBACK_DAYS = 10
DISCOVER_LOOKAHEAD_DAYS = 3
