import marimo

__generated_with = "0.25.1"
app = marimo.App(width="medium")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    mo.md("""
    # NHL Scouting Assistant

    Describe the kind of player you need in one sentence, pick a season, and
    get a ranked list of real candidates with their stats and their current
    team's standing.
    """)
    return


@app.cell
def _():
    import json
    import os
    from pathlib import Path

    import altair as alt
    import duckdb
    import polars as pl
    import requests
    from dotenv import load_dotenv

    load_dotenv()

    OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
    OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "deepseek/deepseek-v4.1-flash-1017")
    DB_PATH = Path(__file__).parent / "db" / "database.duckdb"
    return (
        DB_PATH,
        OPENROUTER_API_KEY,
        OPENROUTER_MODEL,
        alt,
        duckdb,
        json,
        pl,
        requests,
    )


@app.cell
def _(DB_PATH, duckdb):
    # read_only=True so the app can never accidentally change the committed data
    conn = duckdb.connect(str(DB_PATH), read_only=True)
    return (conn,)


@app.cell
def _(mo):
    need_input = mo.ui.text_area(
        label="Describe the player you need",
        placeholder="e.g. a young puck-moving defenseman for a team that's struggling",
        full_width=True,
        rows=2,
    )
    season_input = mo.ui.dropdown(
        options={
            "2023-24": 20232024,
            "2022-23": 20222023,
            "2021-22": 20212022,
            "2020-21": 20202021,
            "2019-20": 20192020,
        },
        value="2023-24",
        label="Season",
    )
    run_button = mo.ui.run_button(label="Find candidates")
    mo.vstack([need_input, season_input, run_button])
    return need_input, run_button, season_input


@app.cell
def _(OPENROUTER_API_KEY, OPENROUTER_MODEL, json, requests):
    def parse_scouting_need(sentence):
        """Sends the scout's sentence to an OpenRouter model and gets back
        a position, an age ceiling, and a team-situation signal, as JSON.
        This is the AI step: it turns free text into the exact parameters
        the SQL query below needs.
        """
        system_prompt = (
            "You read a hockey scout's one-sentence description of the player "
            "they need, and reply with strict JSON and exactly these keys: "
            '"position": one of "C", "L", "R", "D", "G", "F", or "any" '
            '("F" means any forward, "any" means the sentence does not say); '
            '"age_ceiling": a whole number max age if the sentence implies one '
            '(e.g. "young" means 25), otherwise null; '
            '"team_situation": one of "contending", "bubble", "rebuilding", or "any". '
            "Reply with only the JSON object and nothing else."
        )
        response = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {OPENROUTER_API_KEY}"},
            json={
                "model": OPENROUTER_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": sentence},
                ],
                "response_format": {"type": "json_object"},
            },
            timeout=30,
        )
        response.raise_for_status()
        content = response.json()["choices"][0]["message"]["content"]
        return json.loads(content)

    return (parse_scouting_need,)


@app.cell
def _(conn):
    def rows_to_dicts(cursor):
        """Turns a duckdb query result into a list of plain dicts, one per row,
        so marimo and altair can use it without needing pandas installed."""
        columns = [description[0] for description in cursor.description]
        return [dict(zip(columns, row)) for row in cursor.fetchall()]

    def find_candidates(season, filters):
        """Runs the core join: player_season_stats -> players -> teams -> standings,
        filtered by the season the user picked and the AI step's parsed need.

        Every value the person chose or typed (directly, or indirectly through the
        AI step) goes in as a ? parameter - never pasted into the SQL text.
        """
        position = filters.get("position") or "any"
        age_ceiling = filters.get("age_ceiling")
        team_situation = filters.get("team_situation") or "any"

        position_type = "goalie" if position == "G" else "skater"

        where_clauses = ["pss.season = ?", "pss.position_type = ?"]
        params = [season, position_type]

        if position == "F":
            where_clauses.append("p.position IN ('C', 'L', 'R')")
        elif position not in ("any", "G"):
            where_clauses.append("p.position = ?")
            params.append(position)

        if isinstance(age_ceiling, (int, float)):
            # Birth year vs. the season's starting year is an approximation of
            # age (it ignores the exact birth month), which is fine for a
            # scouting-level filter.
            season_start_year = season // 10000
            where_clauses.append("(? - EXTRACT(YEAR FROM p.birth_date)) <= ?")
            params.extend([season_start_year, age_ceiling])

        tier_by_situation = {"contending": 1, "bubble": 2, "rebuilding": 3}
        if team_situation in tier_by_situation:
            where_clauses.append("tier.tier = ?")
            params.append(tier_by_situation[team_situation])

        # A player with only a handful of games can show an extreme rate
        # (one shutout in one start is a 1.000 save pct). Instead of hiding
        # small samples, we pull each player's rate toward the league
        # average by an amount that shrinks as their own sample grows -
        # GOALIE_K and SKATER_K are how many "league-average" games/shots
        # we blend in. A goalie with far more than 150 shots faced is barely
        # affected; one with only a handful is pulled close to average.
        GOALIE_K = 150  # pseudo shots-against
        SKATER_K = 20  # pseudo games played

        sql = f"""
            WITH tier AS (
                SELECT
                    team_id,
                    season,
                    NTILE(3) OVER (PARTITION BY season ORDER BY point_pct DESC) AS tier
                FROM standings
            ),
            league AS (
                SELECT
                    SUM(points) * 1.0 / NULLIF(SUM(games_played), 0) AS avg_points_per_game,
                    SUM(saves) * 1.0 / NULLIF(SUM(shots_against), 0) AS avg_save_pct
                FROM player_season_stats
                WHERE season = ? AND position_type = ?
            )
            SELECT
                p.full_name,
                p.position,
                p.birth_date,
                pss.team_id,
                t.full_name AS team_full_name,
                pss.games_played,
                pss.goals,
                pss.assists,
                pss.points,
                ROUND(pss.points * 1.0 / NULLIF(pss.games_played, 0), 2) AS points_per_game,
                pss.wins,
                pss.losses,
                pss.save_pct,
                pss.shots_against,
                pss.shutouts,
                s.points AS team_points,
                s.point_pct AS team_point_pct,
                ROUND(
                    CASE
                        WHEN pss.position_type = 'goalie' THEN
                            (pss.saves + ? * league.avg_save_pct) / NULLIF(pss.shots_against + ?, 0)
                        ELSE
                            (pss.points + ? * league.avg_points_per_game) / NULLIF(pss.games_played + ?, 0)
                    END,
                    4
                ) AS score
            FROM player_season_stats pss
            JOIN players p ON pss.player_id = p.player_id
            JOIN teams t ON pss.team_id = t.team_id
            JOIN standings s ON pss.team_id = s.team_id AND pss.season = s.season
            JOIN tier ON tier.team_id = pss.team_id AND tier.season = pss.season
            CROSS JOIN league
            WHERE {" AND ".join(where_clauses)}
            ORDER BY score DESC
            LIMIT 15
        """
        full_params = [season, position_type, GOALIE_K, GOALIE_K, SKATER_K, SKATER_K] + params
        cursor = conn.execute(sql, full_params)
        return rows_to_dicts(cursor), position_type

    return (find_candidates,)


@app.cell
def _(
    find_candidates,
    mo,
    need_input,
    parse_scouting_need,
    run_button,
    season_input,
):
    mo.stop(
        not run_button.value,
        mo.md("Describe a need above and click **Find candidates** to search."),
    )

    filters = parse_scouting_need(need_input.value)
    candidates, position_type = find_candidates(season_input.value, filters)

    mo.vstack(
        [
            mo.md(f"AI read this as: `{filters}`"),
            mo.ui.table(candidates, label=f"Top {len(candidates)} candidates"),
        ]
    )
    return candidates, position_type


@app.cell
def _(alt, candidates, mo, pl, position_type, run_button):
    mo.stop(not run_button.value or not candidates)

    # score (not the raw points/save_pct) is what the table is ranked by, so
    # the chart shows the same thing: a small-sample standout won't tower
    # over a proven full-season player here the way the raw rate would.
    raw_metric = "points" if position_type == "skater" else "save_pct"
    # Altair needs a real dataframe (not a plain list of dicts) to read each
    # column's type - polars is already installed alongside marimo, so we
    # avoid adding pandas just for this.
    candidates_df = pl.DataFrame(candidates)
    chart = (
        alt.Chart(candidates_df)
        .mark_bar()
        .encode(
            x=alt.X("full_name:N", sort="-y", title="Player"),
            y=alt.Y("score:Q", title="score (sample-size adjusted)"),
            tooltip=["full_name", "team_full_name", raw_metric, "score", "games_played"],
        )
        .properties(title="Candidates by score")
    )
    chart
    return


if __name__ == "__main__":
    app.run()
