# NHL Scouting Assistant

## The Plan

## Who will use it: 
NHL scouts, assistant GMs, hockey analytics staff, or a knowledgeable hockey fan who wants to quickly browse surface level roster-fit candidates for a specific need. 


## What they choose or type, and what they will see:
 The user types a free-text sentence describing a player need (e.g. A young puck-moving defenseman for a team that's struggling) and picks a season, and sees a ranked table of matching players with their stats and team standing, plus a comparison chart. They can also build and manage a fantasy roster from real players, track candidates on a watchlist, and see their team's fantasy points against a league leaderboard on a separate dashboard. 


## Which table holds real data, and where it comes from:
 `PLAYER_SEASON_STATS` (along with `TEAMS`, `STANDINDS`, and `DRAFT_HISTORY`) hold real data pulled from the NHL's public API. 


## Which tables the answer comes from, and how they connect:
 The core answer joins `PLAYER_SEASON_STATS` to `PLAYERS` through `player_id` (for bio info) and to `TEAMS` and `STANDINGS` through `team_id`, so a player's real stats line up with whether their current team is contending or rebuilding.


## What the AI step does:
 The AI step turns the scout's free-text sentence into structured parameters: position, an age ceiling, and a team situation signal, which become the query's filters


## Data sources

Real data for `PLAYER_SEASON_STATS`, `PLAYERS`, `TEAMS`, `STANDINGS`, and `DRAFT_HISTORY` comes from the NHL's public stats API, `https://api.nhle.com/stats/rest/en` (`team`, `team/summary`, `skater/summary`, `skater/bios`, `goalie/summary`, `goalie/bios`), covering the 2019-20 through 2023-24 regular seasons. Downloaded 2026-12-11 by `db/fetch_data.py`, saved as raw JSON in `db/data/raw/`, and turned into tables by `db/build.py`.

## How to use it

The product is live on Render: https://nhl-scouting-assistant.onrender.com/

If Render ever goes down, it still runs from the root folder of this repo with `uv sync` and then `uv run marimo run app.py`.

This is for an NHL scout, assistant GM, or hockey analytics person who wants a quick answer to "who fits this need" without writing SQL. On the Scout a player tab, you type a plain sentence like "a young puck-moving defenseman for a team that's struggling," pick a season, and get back a ranked table and chart of real players. The other two tabs let you turn those same searches into a fantasy roster and see how it compares league-wide.

## The person who tried it

My roomate tried this app and first used the Scouting assistant tab. He asked "I need a veteran right handed defensemen on a rebuilding team" and it returned multiple players on teams that aren't doing very good. He then switched to the fantasy builder and asked the same question, he added a few players to his roster, and finally switched over to the dashboard to see they points compared to the best fantasy leaders. This is where I first got the idea to set the colors to the players team for the colors on the chart. 

## How I know these numbers are right

The Dashboard tab shows the top 10 skaters by fantasy points, computed in SQL as `goals * 3 + assists * 2`. To check that number isn't wrong, I added a cell near the bottom of the notebook that takes the top player from that list, goes back to the raw stats table on its own (not using the same query at all), and recomputes goals times 3 plus assists times 2 by hand in Python. It then compares the two numbers and prints whether they match. Since it's its own cell, it reruns and rechecks every time the notebook runs, instead of just being something I checked once and wrote down.

## Your SQL join and your AI step

The main query, `find_candidates`, is what runs the Scout tab. Its join looks like this:

```sql
FROM player_season_stats pss
JOIN players p   ON pss.player_id = p.player_id
JOIN teams t     ON pss.team_id = t.team_id
JOIN standings s ON pss.team_id = s.team_id AND pss.season = s.season
JOIN tier        ON tier.team_id = pss.team_id AND tier.season = pss.season
CROSS JOIN league
```

`player_season_stats` has a player's real numbers for a season, but on its own it doesn't know who the player is or whether their team is any good. Joining in `players` adds bio info like name, position, and birth date. Joining in `teams` and `standings` adds that team's actual record for the same season, so the query can filter on "a struggling team" at the same time as position and age. `tier` and `league` are two small subqueries joined in alongside the rest: `tier` splits every team into thirds by that season's record, and `league` works out the league-average points-per-game and save percentage, which gets used to pull a small-sample player's rate back toward average so one hot game doesn't shoot someone to the top of the list. Every value that came from the user, or from the AI step, gets passed in as a `?` parameter instead of being pasted into the SQL text.

The AI step is `parse_scouting_need`. It sends the scout's sentence to a model over OpenRouter and asks it to reply with JSON holding position, an age ceiling, a team-situation word, a team name if one was mentioned, and a shooting hand. This is what lets someone use the product without knowing the schema - instead of filling out a form with a position code and an age cutoff, they just write a sentence the way they'd actually say it, and this function turns that sentence into the exact filters the query needs. The fantasy tab reuses this exact same function.

## The verification question

Testing the sentence "a young puck-moving defenseman for a team that's struggling" brought back players from Colorado and Tampa Bay at the top of the list, which are both playoff-contending teams - the opposite of struggling. The AI step itself turned out to be fine; the model's JSON for team_situation came back as the literal word "struggling" instead of one of the three words the prompt asked for ("contending," "bubble," "rebuilding"). My original code just checked if that value was one of those three words, so when it wasn't, the team-strength filter quietly did nothing and every team's players stayed eligible.

What I changed: I added a small function that runs on whatever the model sends back and maps common synonyms onto the three tiers before the filter runs - words like "struggling," "bad," "tanking," and "lottery" all map to "rebuilding," with similar lists for the other two. That way the filter still works even when the model doesn't use the exact word I asked for.

How I knew: I didn't just read the code and assume it was right - I ran an actual search with a team-strength word in it and looked at who came back. Seeing Colorado and Tampa Bay players at the top of a "struggling team" search was the giveaway, since I know both were strong teams in that stretch of seasons. As seen in commit `cc5bf7b`.

## Going further

The assignment only required one AI step, one join, and an interface - the example product in the instructions stops there. I went further by adding a second half to the product: a fantasy team builder, which is the Build your fantasy team and Dashboard tabs.

It reuses the same AI step, but runs it through a second query that scores players differently (goals count for more than assists, on purpose, so this number means something different from the scouting tab's score) and adds a column marking each player as a forward, defenseman, or goalie so the app can enforce an actual roster shape. On top of that, the product keeps session state for a 30-player roster (15 forwards, 12 defensemen, 3 goalies) and a separate unlimited watchlist, including logic for when an addition would go over a position's limit - instead of silently dropping it or silently letting the roster go over, it asks the user which current player to drop. None of this touches the database, it's all in-session state, which is also why it doesn't need to remember anything between visits. The Dashboard tab ties it together with a league-wide leaderboard and a chart of your own roster.
