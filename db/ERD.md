# Database ERD

Entity-relationship diagram for `db/database.duckdb`, built by `db/build.py`. GitHub renders this diagram automatically since it's a Mermaid code block.

```mermaid
erDiagram
    TEAMS ||--o{ STANDINGS : "has one row per season in"
    TEAMS ||--o{ PLAYER_SEASON_STATS : "fielded the players in"
    PLAYERS ||--o{ PLAYER_SEASON_STATS : "has one row per season in"
    PLAYERS ||--o| DRAFT_HISTORY : "has at most one"

    TEAMS {
        varchar team_id PK
        varchar full_name
    }

    STANDINGS {
        varchar team_id PK, FK
        int season PK
        int games_played
        int wins
        int losses
        int ot_losses
        int points
        double point_pct
        int goal_diff
    }

    PLAYERS {
        bigint player_id PK
        varchar full_name
        varchar position
        varchar shoots_catches
        date birth_date
        varchar birth_country
        int height
        int weight
    }

    PLAYER_SEASON_STATS {
        bigint player_id PK, FK
        int season PK
        varchar team_id FK
        varchar position_type
        int games_played
        int goals
        int assists
        int points
        int plus_minus
        int pim
        int shots
        int wins
        int losses
        int ot_losses
        int saves
        double save_pct
        int shots_against
        double gaa
        int shutouts
    }

    DRAFT_HISTORY {
        bigint player_id PK, FK
        int draft_year
        int draft_round
        int overall_pick
    }
```

## Keys and relationships

- **teams.team_id** is the primary key of `teams` (the NHL's three-letter abbreviation, e.g. `BOS`).
- **standings** has a composite primary key of `(team_id, season)`, one row per team per season. `team_id` is a foreign key back to `teams`.
- **players.player_id** is the primary key of `players` (the NHL's numeric player id), one row per player, built from each player's most recent season of bio data.
- **player_season_stats** has a composite primary key of `(player_id, season)`, one row per player per season. `player_id` is a foreign key to `players`, and `team_id` is a foreign key to `teams` (the team that player finished that season with).
- **draft_history.player_id** is both the primary key and a foreign key to `players`: at most one draft record per player, and undrafted players simply have no row here, so this is a zero-or-one relationship.

## How these joins are used

The Scout tab's `find_candidates` query (`app.py`) joins `player_season_stats -> players -> teams -> standings`, so a scouting search can filter and rank on stats, bio fields, and the player's team's season record all in one query. The fantasy tab's `find_fantasy_candidates` and `fantasy_leaderboard` queries reuse the same `player_season_stats -> players` join, fixed to one season, to compute fantasy points per player.
