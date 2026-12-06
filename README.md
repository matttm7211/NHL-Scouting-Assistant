# NHL Scouting Assistant

## The Plan

**Who will use it:** NHL scouts, assistant GMs, hockey analytics staff, or a knowledgeable hockey fan who wants to quickly browse surface level roster-fit candidates for a specific need. 


**What they choose or type, and what they will see:** The user types a free-text sentence describing a player need (e.g. A young puck-moving defenseman for a team that's struggling) and picks a season. They see a ranked table of matching players with their stats and current team's standing, plus a chart comparing the candidates. 


**Which table holds real data, and where it comes from:** `PLAYER_SEASON_STATS` (along with `TEAMS`, `STANDINDS`, and `DRAFT_HISTORY`) hold real data pulled from the NHL's public API. 


**Which tables the answer comes from, and how they connect:** The core answer joins `PLAYER_SEASON_STATS` to `PLAYERS` through `player_id` (for bio info) and to `TEAMS` and `STANDINGS` through `team_id`, so a player's real stats line up with whether their current team is contending or rebuilding.


**What the AI step does:** The AI step turns the scout's free-text sentence into structured parameters: position, an age ceiling, and a team situation signal, which become the query's filters


## How to use it

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
