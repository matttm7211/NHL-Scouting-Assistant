"""Fetches real NHL data from the NHL's public stats API and saves it to db/data/.

Run with: uv run python db/fetch_data.py

This only downloads and saves raw JSON. db/build.py reads those files and
builds the database; it does not call the API itself.
"""

import json
import time
from pathlib import Path

import requests

DATA_DIR = Path(__file__).parent / "data"
RAW_DIR = DATA_DIR / "raw"

# Last 5 completed NHL seasons, in the API's "20192020" style season ids.
SEASONS = [20192020, 20202021, 20212022, 20222023, 20232024]

STATS_BASE = "https://api.nhle.com/stats/rest/en"


def fetch_json(url, params=None):
    """Gets one URL as JSON, raising an error if the request failed."""
    response = requests.get(url, params=params, timeout=30)
    response.raise_for_status()
    return response.json()


def fetch_team_reference():
    """Gets the NHL's reference list of every team: numeric id, abbreviation, full name.

    This is not season-specific. We need it because team/summary (below) only
    gives a numeric teamId, but the skater and goalie stats endpoints only give
    a text abbreviation (e.g. "PHI") - this is what connects the two.
    """
    return fetch_json(f"{STATS_BASE}/team")["data"]


def fetch_team_summary(season):
    """Gets one season's team-level regular-season totals (games, wins, losses, points)."""
    url = f"{STATS_BASE}/team/summary"
    params = {"cayenneExp": f"seasonId={season} and gameTypeId=2"}
    return fetch_json(url, params)["data"]


def fetch_skater_stats(season):
    """Gets every skater's regular-season totals for one season, one row per team played for.

    isAggregate=false keeps a player traded mid-season as separate rows per
    team, instead of one combined row with both teams' abbreviations.
    """
    return fetch_all_pages(f"{STATS_BASE}/skater/summary", season, extra_params={"isAggregate": "false"})


def fetch_skater_bios(season):
    """Gets every skater's bio info (birth date, country, height, weight, draft) for one season."""
    return fetch_all_pages(f"{STATS_BASE}/skater/bios", season)


def fetch_goalie_stats(season):
    """Gets every goalie's regular-season totals for one season, one row per team played for."""
    return fetch_all_pages(f"{STATS_BASE}/goalie/summary", season, extra_params={"isAggregate": "false"})


def fetch_goalie_bios(season):
    """Gets every goalie's bio info for one season."""
    return fetch_all_pages(f"{STATS_BASE}/goalie/bios", season)


def fetch_all_pages(url, season, page_size=100, extra_params=None):
    """Gets every row for one season from a paged NHL stats endpoint, 100 rows at a time.

    The server always caps a response at 100 rows, no matter what limit we
    ask for, so we do need to page through with start=0, 100, 200, ...
    We also sort explicitly by playerId: without an explicit sort, the API's
    default ordering isn't stable between separate requests, which caused
    the same player to appear on two pages (or, worse, to be skipped
    entirely) when we first tried this without a sort.
    """
    rows = []
    start = 0
    while True:
        params = {
            "cayenneExp": f"seasonId={season} and gameTypeId=2",
            "start": start,
            "limit": page_size,
            "sort": json.dumps([{"property": "playerId", "direction": "ASC"}]),
        }
        if extra_params:
            params.update(extra_params)
        page = fetch_json(url, params)["data"]
        rows.extend(page)
        if len(page) < page_size:
            break
        start += page_size
        time.sleep(0.2)  # be polite to the API
    return rows


def save_raw(name, season, payload):
    """Saves one season's raw API response as JSON, so we never have to call the API twice for the same data."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    path = RAW_DIR / f"{name}_{season}.json"
    path.write_text(json.dumps(payload, indent=2))
    return path


def main():
    team_reference = fetch_team_reference()
    save_raw("team_reference", "all", team_reference)
    print(f"team reference: {len(team_reference)} rows")

    for season in SEASONS:
        print(f"Fetching season {season}...")

        team_summary = fetch_team_summary(season)
        save_raw("team_summary", season, team_summary)
        print(f"  team/summary: {len(team_summary)} rows")

        skater_stats = fetch_skater_stats(season)
        save_raw("skater_stats", season, skater_stats)
        print(f"  skater/summary: {len(skater_stats)} rows")

        skater_bios = fetch_skater_bios(season)
        save_raw("skater_bios", season, skater_bios)
        print(f"  skater/bios: {len(skater_bios)} rows")

        goalie_stats = fetch_goalie_stats(season)
        save_raw("goalie_stats", season, goalie_stats)
        print(f"  goalie/summary: {len(goalie_stats)} rows")

        goalie_bios = fetch_goalie_bios(season)
        save_raw("goalie_bios", season, goalie_bios)
        print(f"  goalie/bios: {len(goalie_bios)} rows")

    print("\nDone. Raw files are in db/data/raw/.")
    print("Open one file and check its first row before we write build.py from it.")


if __name__ == "__main__":
    main()
