"""Builds db/database.duckdb from the raw NHL data saved in db/data/raw/.

Run with: uv run python db/build.py

This does not call the NHL API. Run db/fetch_data.py first if db/data/raw/
is empty or out of date.
"""

import json
from pathlib import Path

import duckdb

DATA_DIR = Path(__file__).parent / "data"
RAW_DIR = DATA_DIR / "raw"
DB_PATH = Path(__file__).parent / "database.duckdb"

# Must match the seasons fetched by fetch_data.py.
SEASONS = [20192020, 20202021, 20212022, 20222023, 20232024]


def load_raw(name, season):
    """Reads one saved JSON file back into a list of dicts."""
    path = RAW_DIR / f"{name}_{season}.json"
    return json.loads(path.read_text())


def load_all_seasons(name, id_key=None):
    """Reads and concatenates one kind of file across every season, in season order.

    If id_key is given, drops any row whose id repeats within the same season.
    The NHL stats API's pagination isn't fully stable, so a season's fetch can
    occasionally contain the same player twice; we keep the first copy and
    report how many extra rows were dropped.
    """
    rows = []
    total_dupes = 0
    for season in SEASONS:
        season_rows = load_raw(name, season)
        if id_key is None:
            rows.extend(season_rows)
            continue
        seen = set()
        for row in season_rows:
            key = row[id_key]
            if key in seen:
                total_dupes += 1
                continue
            seen.add(key)
            rows.append(row)
    if total_dupes:
        print(f"{name}: dropped {total_dupes} duplicate rows (same id appeared twice within one season's fetch)")
    return rows


def dedupe_latest(records, id_key):
    """Keeps only the last record seen for each id, so a later season overwrites an earlier one."""
    out = {}
    for record in records:
        out[record[id_key]] = record
    return out


def build_team_lookup():
    """Maps the NHL's numeric team id to (abbreviation, full name)."""
    reference = load_raw("team_reference", "all")
    return {team["id"]: (team["triCode"], team["fullName"]) for team in reference}


def build_teams(team_summaries, team_lookup):
    """Builds one row per team that appears in our seasons, keyed by its abbreviation."""
    teams = {}
    missing = 0
    for row in team_summaries:
        looked_up = team_lookup.get(row["teamId"])
        if looked_up is None:
            missing += 1
            continue
        tri_code, full_name = looked_up
        teams[tri_code] = full_name
    print(f"TEAMS: {len(teams)} teams ({missing} team/summary rows had no matching reference team, skipped)")
    return [{"team_id": tri_code, "full_name": full_name} for tri_code, full_name in teams.items()]


def build_standings(team_summaries, team_lookup):
    """Builds one row per team per season of real win/loss/point totals."""
    rows = []
    missing = 0
    for row in team_summaries:
        looked_up = team_lookup.get(row["teamId"])
        if looked_up is None:
            missing += 1
            continue
        tri_code, _ = looked_up
        rows.append(
            {
                "team_id": tri_code,
                "season": row["seasonId"],
                "games_played": row["gamesPlayed"],
                "wins": row["wins"],
                "losses": row["losses"],
                "ot_losses": row["otLosses"],
                "points": row["points"],
                "point_pct": row["pointPct"],
                "goal_diff": row["goalsFor"] - row["goalsAgainst"],
            }
        )
    print(f"STANDINGS: {len(rows)} rows ({missing} skipped for missing team reference)")
    return rows


def build_players(skater_bios_latest, goalie_bios_latest):
    """Builds one bio row per player, from each player's most recent season of bio data."""
    players = {}
    for player_id, bio in skater_bios_latest.items():
        players[player_id] = {
            "player_id": player_id,
            "full_name": bio["skaterFullName"],
            "position": bio["positionCode"],
            "shoots_catches": bio["shootsCatches"],
            "birth_date": bio["birthDate"],
            "birth_country": bio["birthCountryCode"],
            "height": bio["height"],
            "weight": bio["weight"],
        }
    for player_id, bio in goalie_bios_latest.items():
        players[player_id] = {
            "player_id": player_id,
            "full_name": bio["goalieFullName"],
            "position": "G",  # not given on the goalie bios endpoint, but true by definition
            "shoots_catches": bio["shootsCatches"],
            "birth_date": bio["birthDate"],
            "birth_country": bio["birthCountryCode"],
            "height": bio["height"],
            "weight": bio["weight"],
        }
    print(f"PLAYERS: {len(players)} unique players")
    return list(players.values())


def build_player_season_stats(skater_stats, goalie_stats, valid_team_ids, valid_player_ids):
    """Builds one row per player per season, with nulls in the columns that don't apply to that position type."""
    rows = []
    skipped_team = 0
    skipped_player = 0

    for row in skater_stats:
        # A player traded mid-season has a combined row like "PHI,COL": we use
        # the last team in that list, i.e. the team they finished the season with.
        team_id = row["teamAbbrevs"].split(",")[-1]
        if team_id not in valid_team_ids:
            skipped_team += 1
            continue
        if row["playerId"] not in valid_player_ids:
            skipped_player += 1
            continue
        rows.append(
            {
                "player_id": row["playerId"],
                "season": row["seasonId"],
                "team_id": team_id,
                "position_type": "skater",
                "games_played": row["gamesPlayed"],
                "goals": row["goals"],
                "assists": row["assists"],
                "points": row["points"],
                "plus_minus": row["plusMinus"],
                "pim": row["penaltyMinutes"],
                "shots": row["shots"],
                "wins": None,
                "losses": None,
                "ot_losses": None,
                "saves": None,
                "save_pct": None,
                "shots_against": None,
                "gaa": None,
                "shutouts": None,
            }
        )

    for row in goalie_stats:
        team_id = row["teamAbbrevs"].split(",")[-1]
        if team_id not in valid_team_ids:
            skipped_team += 1
            continue
        if row["playerId"] not in valid_player_ids:
            skipped_player += 1
            continue
        rows.append(
            {
                "player_id": row["playerId"],
                "season": row["seasonId"],
                "team_id": team_id,
                "position_type": "goalie",
                "games_played": row["gamesPlayed"],
                "goals": None,
                "assists": None,
                "points": None,
                "plus_minus": None,
                "pim": row["penaltyMinutes"],
                "shots": None,
                "wins": row["wins"],
                "losses": row["losses"],
                "ot_losses": row["otLosses"],
                "saves": row["saves"],
                "save_pct": row["savePct"],
                "shots_against": row["shotsAgainst"],
                "gaa": row["goalsAgainstAverage"],
                "shutouts": row["shutouts"],
            }
        )

    skater_count = sum(1 for r in rows if r["position_type"] == "skater")
    goalie_count = sum(1 for r in rows if r["position_type"] == "goalie")
    print(
        f"PLAYER_SEASON_STATS: {len(rows)} rows ({skater_count} skater, {goalie_count} goalie); "
        f"skipped {skipped_team} rows for an unrecognized team, {skipped_player} rows for an unrecognized player"
    )
    return rows


def build_draft_history(skater_bios_latest, goalie_bios_latest):
    """Builds one draft record per player who was drafted, skipping undrafted players."""
    all_bios = {**skater_bios_latest, **goalie_bios_latest}
    rows = []
    undrafted = 0
    for player_id, bio in all_bios.items():
        if bio.get("draftYear") is None:
            undrafted += 1
            continue
        rows.append(
            {
                "player_id": player_id,
                "draft_year": bio["draftYear"],
                "draft_round": bio["draftRound"],
                "overall_pick": bio["draftOverall"],
            }
        )
    print(f"DRAFT_HISTORY: {len(rows)} drafted players, {undrafted} undrafted players skipped")
    return rows


def create_schema(conn):
    """Creates every table with its real column types and primary/foreign keys."""
    conn.execute("""
        CREATE TABLE teams (
            team_id VARCHAR PRIMARY KEY,
            full_name VARCHAR
        )
    """)
    conn.execute("""
        CREATE TABLE standings (
            team_id VARCHAR REFERENCES teams(team_id),
            season INTEGER,
            games_played INTEGER,
            wins INTEGER,
            losses INTEGER,
            ot_losses INTEGER,
            points INTEGER,
            point_pct DOUBLE,
            goal_diff INTEGER,
            PRIMARY KEY (team_id, season)
        )
    """)
    conn.execute("""
        CREATE TABLE players (
            player_id BIGINT PRIMARY KEY,
            full_name VARCHAR,
            position VARCHAR,
            shoots_catches VARCHAR,
            birth_date DATE,
            birth_country VARCHAR,
            height INTEGER,
            weight INTEGER
        )
    """)
    conn.execute("""
        CREATE TABLE player_season_stats (
            player_id BIGINT REFERENCES players(player_id),
            season INTEGER,
            team_id VARCHAR REFERENCES teams(team_id),
            position_type VARCHAR,
            games_played INTEGER,
            goals INTEGER,
            assists INTEGER,
            points INTEGER,
            plus_minus INTEGER,
            pim INTEGER,
            shots INTEGER,
            wins INTEGER,
            losses INTEGER,
            ot_losses INTEGER,
            saves INTEGER,
            save_pct DOUBLE,
            shots_against INTEGER,
            gaa DOUBLE,
            shutouts INTEGER,
            PRIMARY KEY (player_id, season)
        )
    """)
    conn.execute("""
        CREATE TABLE draft_history (
            player_id BIGINT PRIMARY KEY REFERENCES players(player_id),
            draft_year INTEGER,
            draft_round INTEGER,
            overall_pick INTEGER
        )
    """)


def insert_rows(conn, table, rows):
    """Inserts a list of same-shaped dicts into one table, in the dict's own column order."""
    if not rows:
        return
    columns = list(rows[0].keys())
    placeholders = ", ".join(["?"] * len(columns))
    column_list = ", ".join(columns)
    values = [[row[col] for col in columns] for row in rows]
    conn.executemany(f"INSERT INTO {table} ({column_list}) VALUES ({placeholders})", values)


def main():
    team_lookup = build_team_lookup()

    team_summaries = load_all_seasons("team_summary")
    teams = build_teams(team_summaries, team_lookup)
    standings = build_standings(team_summaries, team_lookup)

    skater_bios_latest = dedupe_latest(load_all_seasons("skater_bios", id_key="playerId"), "playerId")
    goalie_bios_latest = dedupe_latest(load_all_seasons("goalie_bios", id_key="playerId"), "playerId")
    players = build_players(skater_bios_latest, goalie_bios_latest)

    valid_team_ids = {row["team_id"] for row in teams}
    valid_player_ids = {row["player_id"] for row in players}
    skater_stats = load_all_seasons("skater_stats", id_key="playerId")
    goalie_stats = load_all_seasons("goalie_stats", id_key="playerId")
    player_season_stats = build_player_season_stats(skater_stats, goalie_stats, valid_team_ids, valid_player_ids)

    draft_history = build_draft_history(skater_bios_latest, goalie_bios_latest)

    if DB_PATH.exists():
        DB_PATH.unlink()  # rebuild from scratch every time, so stale rows never linger

    conn = duckdb.connect(str(DB_PATH))
    create_schema(conn)
    insert_rows(conn, "teams", teams)
    insert_rows(conn, "standings", standings)
    insert_rows(conn, "players", players)
    insert_rows(conn, "player_season_stats", player_season_stats)
    insert_rows(conn, "draft_history", draft_history)
    conn.close()

    print(f"\nBuilt {DB_PATH}")


if __name__ == "__main__":
    main()
