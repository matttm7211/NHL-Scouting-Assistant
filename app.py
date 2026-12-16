import marimo

__generated_with = "0.25.1"
app = marimo.App(width="full")


@app.cell
def _():
    import marimo as mo

    return (mo,)


@app.cell
def _(mo):
    # A single injected <style> block that reskins the whole app: a bold,
    # high-contrast "editorial" look (near-black text and bars, a deep
    # maroon accent, a warm off-white page background, square-edged cards
    # and buttons, thin rule dividers, and a chunky condensed display font
    # for headings) inspired by two reference screenshots the user shared
    # - a dark-sidebar personal site and a stark black/white sports-event
    # page. Pushed through marimo's shared CSS variables so it cascades
    # into every built-in component (buttons, tabs, stats, callouts)
    # without needing a separate CSS file, plus a few typography rules
    # scoped to the markdown blocks we write ourselves (the intro text
    # above each tab).
    _css = """
    @import url('https://fonts.googleapis.com/css2?family=Archivo:wght@600;700;800;900&family=Inter:wght@400;500;600&display=swap');

    :root {
        --background: #faf9f6;
        --foreground: #141414;
        --card: #ffffff;
        --card-foreground: #141414;
        --popover: #ffffff;
        --popover-foreground: #141414;
        --primary: #6e2a3a;
        --primary-foreground: #ffffff;
        --secondary: #141414;
        --secondary-foreground: #faf9f6;
        --muted: #f1efe9;
        --muted-foreground: #5c574f;
        --accent: #f1e5e8;
        --accent-foreground: #6e2a3a;
        --destructive: #a8283f;
        --destructive-foreground: #ffffff;
        --border: #e3e0d8;
        --input: #e3e0d8;
        --ring: #6e2a3a;
        --radius: 2px;

        --marimo-heading-font: "Archivo", "Inter", sans-serif;
        --marimo-text-font: "Inter", sans-serif;
    }

    body {
        background: var(--background);
        font-family: var(--marimo-text-font);
    }

    .markdown h1 {
        font-family: var(--marimo-heading-font);
        color: var(--foreground);
        font-weight: 800;
        font-size: 2.4rem;
        letter-spacing: -0.02em;
        line-height: 1.05;
        border-bottom: 4px solid var(--primary);
        padding-bottom: 0.5rem;
        margin-bottom: 0.75rem;
        display: inline-block;
    }

    .markdown h2 {
        font-family: var(--marimo-heading-font);
        color: var(--primary);
        font-weight: 700;
        text-transform: uppercase;
        font-size: 0.95rem;
        letter-spacing: 0.12em;
        border-top: 1px solid var(--border);
        padding-top: 1.25rem;
        margin-top: 2rem;
        margin-bottom: 0.75rem;
    }

    .markdown p {
        color: var(--muted-foreground);
        line-height: 1.6;
        max-width: 70ch;
    }

    .markdown strong {
        color: var(--foreground);
    }

    hr {
        border: none;
        border-top: 1px solid var(--border);
        margin: 2rem 0;
    }

    button {
        border-radius: var(--radius) !important;
        letter-spacing: 0.04em;
        font-weight: 600;
    }

    table {
        border-collapse: collapse;
    }
    th {
        background: var(--secondary);
        color: var(--secondary-foreground);
        text-transform: uppercase;
        font-size: 0.75rem;
        letter-spacing: 0.08em;
    }
    """
    custom_style = mo.Html(f"<style>{_css}</style>")
    return (custom_style,)


@app.cell
def _(mo):
    scouting_intro = mo.md("""
    # NHL Scouting Assistant

    Describe the kind of player you need in one sentence, pick a season, and
    get a ranked list of real candidates with their stats and their current
    team's standing.
    """)
    return (scouting_intro,)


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
def _():
    # Each team's real primary brand color, keyed by its tri-code, so charts
    # can color bars by team instead of a default single color. A few teams
    # share a similar red/navy (that's true of their real colors too) - teams
    # not in this dict (there shouldn't be any in our data) fall back to grey.
    NHL_TEAM_COLORS = {
        "ANA": "#F47A38",
        "ARI": "#8C2633",
        "BOS": "#FFB81C",
        "BUF": "#002654",
        "CGY": "#C8102E",
        "CAR": "#CC0000",
        "CHI": "#CF0A2C",
        "COL": "#6F263D",
        "CBJ": "#002654",
        "DAL": "#006847",
        "DET": "#CE1126",
        "EDM": "#FF4C00",
        "FLA": "#C8102E",
        "LAK": "#111111",
        "MIN": "#154734",
        "MTL": "#AF1E2D",
        "NSH": "#FFB81C",
        "NJD": "#CE1126",
        "NYI": "#00539B",
        "NYR": "#0038A8",
        "OTT": "#C52032",
        "PHI": "#F74902",
        "PIT": "#FCB514",
        "SJS": "#006D75",
        "SEA": "#001628",
        "STL": "#002F87",
        "TBL": "#002868",
        "TOR": "#00205B",
        "VAN": "#00843D",
        "VGK": "#B4975A",
        "WSH": "#041E42",
        "WPG": "#004C97",
    }
    return (NHL_TEAM_COLORS,)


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
    scouting_inputs_display = mo.vstack([need_input, season_input, run_button])
    return need_input, run_button, scouting_inputs_display, season_input


@app.cell
def _(OPENROUTER_API_KEY, OPENROUTER_MODEL, json, requests):
    def parse_scouting_need(sentence):
        """Sends the scout's sentence to an OpenRouter model and gets back
        a position, an age ceiling, a team-situation signal, a specific team
        name if one was mentioned, and a shooting/catching hand, as JSON.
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
            '"team_situation": one of "contending", "bubble", "rebuilding", or "any"; '
            '"team": the NHL team mentioned, in whatever form the sentence used '
            '(a city, a nickname, or a full name, e.g. "Rangers" or "New Jersey '
            'Devils"), or null if no specific team is mentioned; '
            '"shoots": "L" or "R" if the sentence asks for a left- or '
            "right-handed player (this is the player's shooting or catching "
            'hand, not their position), otherwise "any". '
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

    def normalize_team_situation(raw):
        """The AI step is asked to reply with exactly "contending", "bubble",
        "rebuilding", or "any", but a model doesn't always obey that enum -
        it will sometimes echo back the user's own word (e.g. "struggling")
        instead of mapping it. Caught this by testing "a team that's
        struggling": the filter silently did nothing because "struggling"
        isn't one of the three keys the SQL below checks for, so every team
        tier - including Colorado and Tampa Bay - passed through. This is a
        code-side safety net that maps common synonyms onto our three tiers
        even when the model's raw answer doesn't match the enum exactly."""
        if not raw:
            return "any"
        cleaned = "".join(ch if ch.isalpha() else " " for ch in str(raw).lower())
        tokens = set(cleaned.split())

        rebuilding_words = {
            "rebuilding", "struggling", "struggle", "bad", "weak", "losing",
            "lose", "tanking", "poor", "lottery", "worst", "awful", "terrible",
        }
        contending_words = {
            "contending", "contend", "good", "strong", "playoff", "playoffs",
            "winning", "win", "elite", "best", "top", "cup",
        }
        bubble_words = {
            "bubble", "average", "mediocre", "middling", "borderline",
            "close", "wildcard",
        }

        if tokens & rebuilding_words:
            return "rebuilding"
        if tokens & contending_words:
            return "contending"
        if tokens & bubble_words:
            return "bubble"
        return raw if raw in ("contending", "bubble", "rebuilding", "any") else "any"

    def find_candidates(season, filters):
        """Runs the core join: player_season_stats -> players -> teams -> standings,
        filtered by the season the user picked and the AI step's parsed need.

        Every value the person chose or typed (directly, or indirectly through the
        AI step) goes in as a ? parameter - never pasted into the SQL text.
        """
        position = filters.get("position") or "any"
        age_ceiling = filters.get("age_ceiling")
        team_situation = normalize_team_situation(filters.get("team_situation"))

        position_type = "goalie" if position == "G" else "skater"

        # Birth year vs. the season's starting year is an approximation of
        # age (it ignores the exact birth month), which is fine both for the
        # age filter below and for the age column shown in the table.
        season_start_year = season // 10000

        where_clauses = ["pss.season = ?", "pss.position_type = ?"]
        params = [season, position_type]

        if position == "F":
            where_clauses.append("p.position IN ('C', 'L', 'R')")
        elif position not in ("any", "G"):
            where_clauses.append("p.position = ?")
            params.append(position)

        if isinstance(age_ceiling, (int, float)):
            where_clauses.append("(? - EXTRACT(YEAR FROM p.birth_date)) <= ?")
            params.extend([season_start_year, age_ceiling])

        tier_by_situation = {"contending": 1, "bubble": 2, "rebuilding": 3}
        if team_situation in tier_by_situation:
            where_clauses.append("tier.tier = ?")
            params.append(tier_by_situation[team_situation])

        team = filters.get("team")
        if team:
            # Match either the team's tri-code (if the AI happened to return
            # one) or a substring of its full name, so "Rangers" matches
            # "New York Rangers" and "NJD" matches via the exact code.
            where_clauses.append("(t.full_name ILIKE ? OR t.team_id = ?)")
            params.extend([f"%{team}%", team.upper()])

        shoots = filters.get("shoots")
        if shoots in ("L", "R"):
            where_clauses.append("p.shoots_catches = ?")
            params.append(shoots)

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
                p.shoots_catches,
                CAST(? - EXTRACT(YEAR FROM p.birth_date) AS INTEGER) AS age,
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
        full_params = [
            season, position_type, season_start_year, GOALIE_K, GOALIE_K, SKATER_K, SKATER_K
        ] + params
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
    if not run_button.value:
        candidates = []
        position_type = None
        scouting_results_display = mo.md(
            "Describe a need above and click **Find candidates** to search."
        )
    else:
        filters = parse_scouting_need(need_input.value)
        candidates, position_type = find_candidates(season_input.value, filters)
        scouting_results_display = mo.vstack(
            [
                mo.callout(mo.md(f"AI read this as: `{filters}`"), kind="info"),
                mo.ui.table(candidates, label=f"Top {len(candidates)} candidates"),
            ]
        )
    return candidates, position_type, scouting_results_display


@app.cell
def _(NHL_TEAM_COLORS, alt, candidates, mo, pl, position_type):
    if not candidates:
        scouting_chart_display = mo.md("Run a search above to see this chart.")
    else:
        # score (not the raw points/save_pct) is what the table is ranked by, so
        # the chart shows the same thing: a small-sample standout won't tower
        # over a proven full-season player here the way the raw rate would.
        raw_metric = "points" if position_type == "skater" else "save_pct"
        # Altair needs a real dataframe (not a plain list of dicts) to read each
        # column's type - polars is already installed alongside marimo, so we
        # avoid adding pandas just for this.
        candidates_df = pl.DataFrame(candidates)
        # Horizontal bars (name on y, value on x) so player names read
        # left-to-right instead of being rotated or truncated on an x-axis.
        # Bars are colored by each candidate's real team color.
        scouting_chart_display = (
            alt.Chart(candidates_df)
            .mark_bar()
            .encode(
                y=alt.Y("full_name:N", sort="-x", title="Player"),
                x=alt.X("score:Q", title="score (sample-size adjusted)"),
                color=alt.Color(
                    "team_id:N",
                    title="Team",
                    scale=alt.Scale(
                        domain=list(NHL_TEAM_COLORS.keys()),
                        range=list(NHL_TEAM_COLORS.values()),
                    ),
                ),
                tooltip=["full_name", "team_full_name", raw_metric, "score", "games_played"],
            )
            .properties(title="Candidates by score")
        )
    return (scouting_chart_display,)


@app.cell
def _(mo):
    fantasy_intro = mo.md("""
    ## Build your fantasy team

    Check players to add them to a 30-player roster (15 forwards, 12
    defensemen, 3 goalies) or to an unlimited watchlist, then see how your
    picks stack up. Stats are from the 2023-24 season, the most recent
    complete season in this dataset - not a live current season.
    """)
    return (fantasy_intro,)


@app.cell
def _():
    FANTASY_SEASON = 20232024
    ROSTER_CAPS = {"F": 15, "D": 12, "G": 3}
    BUCKET_LABELS = {"F": "forward", "D": "defenseman", "G": "goalie"}
    return BUCKET_LABELS, FANTASY_SEASON, ROSTER_CAPS


@app.cell
def _(mo):
    mode_toggle = mo.ui.radio(
        options=["Roster builder", "Watchlist"],
        value="Roster builder",
        label="Mode",
        inline=True,
    )
    return (mode_toggle,)


@app.cell
def _(mo):
    # These three hold the fantasy team's state for this browser session -
    # they do not write anything to the database, and they reset if the
    # page is reloaded or the app restarts.
    get_roster, set_roster = mo.state({})
    get_watchlist, set_watchlist = mo.state({})
    get_pending_swap, set_pending_swap = mo.state(None)
    return (
        get_pending_swap,
        get_roster,
        get_watchlist,
        set_pending_swap,
        set_roster,
        set_watchlist,
    )


@app.cell
def _(mo):
    fantasy_need_input = mo.ui.text_area(
        label="Describe a player you want",
        placeholder="e.g. a high-scoring young winger",
        full_width=True,
        rows=2,
    )
    fantasy_run_button = mo.ui.run_button(label="Search players")
    return fantasy_need_input, fantasy_run_button


@app.cell
def _(FANTASY_SEASON, conn):
    def find_fantasy_candidates(filters):
        """Same join as the scouting search above (player_season_stats ->
        players -> teams), but always looks at FANTASY_SEASON, and adds two
        columns the scouting query doesn't need: position_bucket (F/D/G, so
        the roster builder knows which cap a player counts against) and
        fantasy_points (weighted differently from real NHL points - goals
        count for more - so the two numbers on the dashboard actually say
        different things)."""

        def rows_to_dicts(cursor):
            columns = [d[0] for d in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

        position = filters.get("position") or "any"
        age_ceiling = filters.get("age_ceiling")
        position_type = "goalie" if position == "G" else "skater"
        # Same birth-year approximation the scouting query above uses, needed
        # both for the age filter below and for the age column in the table.
        season_start_year = FANTASY_SEASON // 10000

        where_clauses = ["pss.season = ?", "pss.position_type = ?"]
        params = [FANTASY_SEASON, position_type]

        if position == "F":
            where_clauses.append("p.position IN ('C', 'L', 'R')")
        elif position not in ("any", "G"):
            where_clauses.append("p.position = ?")
            params.append(position)

        if isinstance(age_ceiling, (int, float)):
            where_clauses.append("(? - EXTRACT(YEAR FROM p.birth_date)) <= ?")
            params.extend([season_start_year, age_ceiling])

        team = filters.get("team")
        if team:
            # Same team-name matching the scouting query above uses.
            where_clauses.append("(t.full_name ILIKE ? OR t.team_id = ?)")
            params.extend([f"%{team}%", team.upper()])

        shoots = filters.get("shoots")
        if shoots in ("L", "R"):
            where_clauses.append("p.shoots_catches = ?")
            params.append(shoots)

        sql = f"""
            SELECT
                p.player_id,
                p.full_name,
                p.position,
                p.shoots_catches,
                CAST(? - EXTRACT(YEAR FROM p.birth_date) AS INTEGER) AS age,
                CASE
                    WHEN p.position IN ('C', 'L', 'R') THEN 'F'
                    WHEN p.position = 'D' THEN 'D'
                    ELSE 'G'
                END AS position_bucket,
                t.team_id,
                t.full_name AS team_full_name,
                pss.games_played,
                pss.goals,
                pss.assists,
                pss.points,
                pss.wins,
                pss.saves,
                pss.shots_against,
                ROUND(
                    CASE
                        WHEN pss.position_type = 'goalie' THEN
                            pss.wins * 5 + pss.saves * 0.2
                                - (pss.shots_against - pss.saves) * 1
                        ELSE
                            pss.goals * 3 + pss.assists * 2
                    END,
                    1
                ) AS fantasy_points
            FROM player_season_stats pss
            JOIN players p ON pss.player_id = p.player_id
            JOIN teams t ON pss.team_id = t.team_id
            WHERE {" AND ".join(where_clauses)}
            ORDER BY fantasy_points DESC
            LIMIT 25
        """
        full_params = [season_start_year] + params
        cursor = conn.execute(sql, full_params)
        return rows_to_dicts(cursor)

    return (find_fantasy_candidates,)


@app.cell
def _(
    fantasy_need_input,
    fantasy_run_button,
    find_fantasy_candidates,
    mo,
    parse_scouting_need,
):
    if not fantasy_run_button.value:
        candidate_table = mo.ui.table([], selection="multi", label="No search yet")
        fantasy_search_display = mo.md(
            "Describe a player above and click **Search players**."
        )
    else:
        # Reuses the same AI step as the scouting search above - same function,
        # same justification: it turns this free-text sentence into the
        # position/age filters the query needs.
        fantasy_filters = parse_scouting_need(fantasy_need_input.value)
        fantasy_candidates = find_fantasy_candidates(fantasy_filters)

        candidate_table = mo.ui.table(
            fantasy_candidates,
            selection="multi",
            label=f"{len(fantasy_candidates)} matching players - check the ones to add",
        )
        fantasy_search_display = mo.vstack(
            [
                mo.callout(mo.md(f"AI read this as: `{fantasy_filters}`"), kind="info"),
                candidate_table,
            ]
        )
    return candidate_table, fantasy_search_display


@app.cell
def _(mo):
    add_button = mo.ui.run_button(label="Add checked players")
    return (add_button,)


@app.cell
def _(
    BUCKET_LABELS,
    ROSTER_CAPS,
    add_button,
    candidate_table,
    get_roster,
    get_watchlist,
    mo,
    mode_toggle,
    set_pending_swap,
    set_roster,
    set_watchlist,
):
    if not add_button.value:
        add_status_display = mo.md("")
    else:
        checked_players = candidate_table.value
        status_lines = []
        status_kind = "success"

        if mode_toggle.value == "Watchlist":
            _watchlist = dict(get_watchlist())
            for _player in checked_players:
                _watchlist[_player["player_id"]] = _player
            set_watchlist(_watchlist)
            status_lines.append(f"Added {len(checked_players)} player(s) to your watchlist.")
        else:
            _roster = dict(get_roster())
            overflow = []
            added_count = 0
            for _player in checked_players:
                if _player["player_id"] in _roster:
                    continue  # already on the roster, nothing to do
                _bucket = _player["position_bucket"]
                current_count = sum(
                    1 for p in _roster.values() if p["position_bucket"] == _bucket
                )
                if current_count < ROSTER_CAPS[_bucket]:
                    _roster[_player["player_id"]] = _player
                    added_count += 1
                else:
                    overflow.append(_player)
            set_roster(_roster)
            status_lines.append(f"Added {added_count} player(s) to your roster.")

            if overflow:
                status_kind = "warn"
                # Only the first overflowing player gets a swap prompt right
                # away, to keep the drop-someone panel to one decision at a
                # time - the simplest version of this that still works.
                _bucket = overflow[0]["position_bucket"]
                incoming = overflow[0]
                set_pending_swap({"position_bucket": _bucket, "incoming": incoming})
                status_lines.append(
                    f"Your {BUCKET_LABELS[_bucket]} list is full - resolve the swap "
                    f"below for {incoming['full_name']}."
                )
                if len(overflow) > 1:
                    status_lines.append(
                        "Some other checked players weren't added because of "
                        "position limits - check them again once this swap is resolved."
                    )

        add_status_display = mo.callout(mo.md("\n\n".join(status_lines)), kind=status_kind)
    return (add_status_display,)


@app.cell
def _(BUCKET_LABELS, get_pending_swap, get_roster, mo):
    pending_swap = get_pending_swap()

    if pending_swap is None:
        swap_panel_display = mo.md("")
        drop_table = mo.ui.table([], selection="single", label="No swap pending")
        confirm_swap_button = mo.ui.run_button(label="Confirm swap")
        cancel_swap_button = mo.ui.run_button(label="Cancel")
    else:
        _roster = get_roster()
        _bucket = pending_swap["position_bucket"]
        same_position = [p for p in _roster.values() if p["position_bucket"] == _bucket]

        drop_table = mo.ui.table(
            same_position,
            selection="single",
            label=(
                f"Your {BUCKET_LABELS[_bucket]} list is full - pick one to drop "
                f"for {pending_swap['incoming']['full_name']}"
            ),
        )
        confirm_swap_button = mo.ui.run_button(label="Confirm swap")
        cancel_swap_button = mo.ui.run_button(label="Cancel")
        swap_panel_display = mo.callout(
            mo.vstack(
                [drop_table, mo.hstack([confirm_swap_button, cancel_swap_button])]
            ),
            kind="warn",
        )
    return (
        cancel_swap_button,
        confirm_swap_button,
        drop_table,
        pending_swap,
        swap_panel_display,
    )


@app.cell
def _(
    cancel_swap_button,
    confirm_swap_button,
    drop_table,
    get_roster,
    mo,
    pending_swap,
    set_pending_swap,
    set_roster,
):
    if not cancel_swap_button.value and not confirm_swap_button.value:
        swap_resolve_display = mo.md("")
    elif cancel_swap_button.value:
        set_pending_swap(None)
        swap_resolve_display = mo.callout(
            mo.md("Swap cancelled - the new player was not added."), kind="neutral"
        )
    else:
        chosen_to_drop = drop_table.value
        if len(chosen_to_drop) != 1:
            swap_resolve_display = mo.callout(
                mo.md("Pick exactly one player to drop, then click **Confirm swap** again."),
                kind="warn",
            )
        else:
            _roster = dict(get_roster())
            del _roster[chosen_to_drop[0]["player_id"]]
            _roster[pending_swap["incoming"]["player_id"]] = pending_swap["incoming"]
            set_roster(_roster)
            set_pending_swap(None)
            swap_resolve_display = mo.callout(
                mo.md(f"Swapped in {pending_swap['incoming']['full_name']}."), kind="success"
            )
    return (swap_resolve_display,)


@app.cell
def _(get_roster, get_watchlist, mo):
    _roster = get_roster()
    counts = {"F": 0, "D": 0, "G": 0}
    for _player in _roster.values():
        counts[_player["position_bucket"]] += 1

    roster_stats_display = mo.hstack(
        [
            mo.stat(value=f"{counts['F']}/15", label="Forwards", bordered=True),
            mo.stat(value=f"{counts['D']}/12", label="Defensemen", bordered=True),
            mo.stat(value=f"{counts['G']}/3", label="Goalies", bordered=True),
        ],
        gap=2,
    )

    roster_display = mo.vstack(
        [
            mo.md("**Your team**"),
            roster_stats_display,
            mo.ui.table(list(_roster.values()), label="Roster"),
            mo.ui.table(list(get_watchlist().values()), label="Watchlist"),
        ]
    )
    return (roster_display,)


@app.cell
def _(FANTASY_SEASON, conn):
    def fantasy_leaderboard():
        """Top 10 skaters league-wide for the dashboard, by real points and
        by fantasy points - a plain ranked query, no AI step needed, separate
        from the player search above."""

        def rows_to_dicts(cursor):
            columns = [d[0] for d in cursor.description]
            return [dict(zip(columns, row)) for row in cursor.fetchall()]

        sql = """
            SELECT
                p.player_id,
                p.full_name,
                t.team_id,
                pss.points,
                ROUND(pss.goals * 3 + pss.assists * 2, 1) AS fantasy_points
            FROM player_season_stats pss
            JOIN players p ON pss.player_id = p.player_id
            JOIN teams t ON pss.team_id = t.team_id
            WHERE pss.season = ? AND pss.position_type = 'skater'
            ORDER BY fantasy_points DESC
            LIMIT 10
        """
        cursor = conn.execute(sql, [FANTASY_SEASON])
        return rows_to_dicts(cursor)

    return (fantasy_leaderboard,)


@app.cell
def _(FANTASY_SEASON, conn, fantasy_leaderboard, mo):
    def verify_fantasy_points(player_id):
        """Recomputes fantasy_points for one player straight from the raw
        player_season_stats table - goals*3 + assists*2 - independently of
        the SQL in fantasy_leaderboard() above, so this isn't just trusting
        that the query's own arithmetic is right. This is the README's
        'how I know these numbers are right' check, and it runs every time
        this cell runs (not just something described in prose)."""
        goals, assists = conn.execute(
            "SELECT goals, assists FROM player_season_stats "
            "WHERE season = ? AND player_id = ? AND position_type = 'skater'",
            [FANTASY_SEASON, player_id],
        ).fetchone()
        return round(goals * 3 + assists * 2, 1)

    _top = fantasy_leaderboard()[0]
    _recomputed = verify_fantasy_points(_top["player_id"])
    _matches = _recomputed == _top["fantasy_points"]

    verify_display = mo.callout(
        mo.md(
            f"**Check:** the dashboard's top skater by fantasy points is "
            f"**{_top['full_name']}**. `fantasy_leaderboard()`'s SQL query "
            f"says `{_top['fantasy_points']}` fantasy points; recomputing "
            f"`goals * 3 + assists * 2` straight from the raw "
            f"`player_season_stats` row (bypassing the query entirely) gives "
            f"`{_recomputed}`. **{'These match.' if _matches else 'These do NOT match - something is wrong.'}**"
        ),
        kind="success" if _matches else "danger",
    )
    return (verify_display,)


@app.cell
def _(NHL_TEAM_COLORS, alt, fantasy_leaderboard, get_roster, mo, pl):
    _team_color_scale = alt.Scale(
        domain=list(NHL_TEAM_COLORS.keys()), range=list(NHL_TEAM_COLORS.values())
    )

    leaderboard_df = pl.DataFrame(fantasy_leaderboard())
    # Horizontal bars (name on y, value on x) so player names read
    # left-to-right instead of being rotated or truncated on an x-axis.
    # Bars are colored by each player's real team color, same as the
    # scouting chart.
    leaderboard_chart = (
        alt.Chart(leaderboard_df)
        .mark_bar()
        .encode(
            y=alt.Y("full_name:N", sort="-x", title="Player"),
            x=alt.X("fantasy_points:Q"),
            color=alt.Color("team_id:N", title="Team", scale=_team_color_scale),
            tooltip=["full_name", "team_id", "points", "fantasy_points"],
        )
        .properties(title="Top 10 skaters by fantasy points, 2023-24")
    )

    roster_players = list(get_roster().values())
    if roster_players:
        roster_df = pl.DataFrame(roster_players)
        team_chart = (
            alt.Chart(roster_df)
            .mark_bar()
            .encode(
                y=alt.Y("full_name:N", sort="-x", title="Player"),
                x=alt.X("fantasy_points:Q"),
                color=alt.Color("team_id:N", title="Team", scale=_team_color_scale),
                tooltip=["full_name", "position_bucket", "team_id", "fantasy_points"],
            )
            .properties(title="Your roster by fantasy points")
        )
    else:
        team_chart = mo.md("Add players to your roster to see this chart.")

    dashboard_display = mo.hstack(
        [leaderboard_chart, team_chart], widths=[1, 1], gap=2, align="start"
    )
    return (dashboard_display,)


@app.cell
def _(
    add_button,
    add_status_display,
    custom_style,
    dashboard_display,
    fantasy_intro,
    fantasy_need_input,
    fantasy_run_button,
    fantasy_search_display,
    mo,
    mode_toggle,
    roster_display,
    scouting_chart_display,
    scouting_inputs_display,
    scouting_intro,
    scouting_results_display,
    swap_panel_display,
    swap_resolve_display,
    verify_display,
):
    scouting_tab = mo.vstack(
        [
            scouting_intro,
            scouting_inputs_display,
            scouting_results_display,
            scouting_chart_display,
        ]
    )
    fantasy_tab = mo.vstack(
        [
            fantasy_intro,
            mode_toggle,
            fantasy_need_input,
            fantasy_run_button,
            fantasy_search_display,
            add_button,
            add_status_display,
            swap_panel_display,
            swap_resolve_display,
            roster_display,
        ]
    )
    dashboard_tab = mo.vstack([mo.md("## Dashboard"), dashboard_display, verify_display])

    mo.vstack(
        [
            custom_style,
            mo.tabs(
                {
                    "Scout a player": scouting_tab,
                    "Build your fantasy team": fantasy_tab,
                    "Dashboard": dashboard_tab,
                }
            ),
        ]
    )
    return


if __name__ == "__main__":
    app.run()
