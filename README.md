# HATMDBSerie

A Home Assistant custom integration that fetches the **top 3 most popular TV series premiering this week in France** from [TMDB](https://www.themoviedb.org/) and makes their posters available in the media browser.

Sister integration to [HAAllocine](https://github.com/JulienDeveaux/HAAllocine) — designed to complement it in the Cinématoscope automation.

## How It Works

Every **Monday at 03:00**, the integration:

1. Queries the TMDB `/discover/tv` endpoint for shows airing in France this week
2. Fetches details for the top candidates and filters for **season premieres only**:
   - Weekly shows where episode 1 is the last aired episode
   - Brand-new shows that launched this week (including binge drops)
   - Returning shows whose latest season started this week
3. Sorts by popularity and keeps the top 3
4. Downloads their posters to `/media/tmdb_serie/1.jpg`, `2.jpg`, `3.jpg`

> Only premiere-week series are selected — ongoing series are excluded so the same poster never repeats week after week.

## Installation

### HACS (recommended)

1. Add this repository as a custom HACS repository (Integration category)
2. Install **TMDB Serie Weekly Premieres**
3. Restart Home Assistant

### Manual

Copy `custom_components/hatmdbserie/` into your HA `custom_components/` directory and restart.

## Setup

1. Go to **Settings → Devices & Services → Add Integration**
2. Search for **TMDB Serie Weekly Premieres**
3. Enter your **TMDB Read Access Token** (not the API key — the long JWT token)
   - Get it at [themoviedb.org/settings/api](https://www.themoviedb.org/settings/api)

## Usage in Automation

The posters are saved to `/media/tmdb_serie/` and can be used directly in automations:

```yaml
action: media_player.play_media
target:
  entity_id: media_player.blooming_media_player
data:
  media_content_id: /media/tmdb_serie/1.jpg
  media_content_type: image/jpeg
```

Or browse them in the HA media browser under **TMDB Serie Weekly Premieres**.

## Manual Refresh

Call the service `hatmdbserie.refresh` to force an immediate update outside of the Monday schedule.
