"""
How players like this one have done against tonight's opponent this season.

"Like this one" means the same position group (guards, forwards, centers) and a season average for
this stat within SIMILAR_RANGE of the player's own. Each of their games against the opponent is
compared with the average they carried INTO that game (their earlier games only), the same "line =
average" convention the rest of the site uses. Nothing here is estimated: every row is a real box
score.
"""
from __future__ import annotations

import datetime

from ..config import COMBO_PROP_TYPES
from .context_factors import position_group

SIMILAR_RANGE = 0.25      # a season average within 25% either side of the player's
MIN_GAMES = 5             # games played before a player's average says who he is
MIN_PRIOR_GAMES = 3       # earlier games needed to have an average going into a game
MAX_ROWS = 8

_FIELD = {"points": "pts", "rebounds": "reb", "assists": "ast", "3pm": "fg3", "fgm": "fgm", "fga": "fga",
          "3pa": "fg3a", "turnovers": "tov"}


def stat_value(game: dict, prop_type: str):
    """The game's value for a prop, or None when the box score does not carry it."""
    fields = [_FIELD[c] for c in COMBO_PROP_TYPES[prop_type]] if prop_type in COMBO_PROP_TYPES else [_FIELD.get(prop_type)]
    if None in fields or any(game.get(f) is None for f in fields):
        return None
    return sum(game[f] for f in fields)


def similar_vs_opponent(player, opponent: str, prop_type: str, players: list, logs_by_name: dict,
                        normalize_team, limit: int = MAX_ROWS):
    """
    {"rows": [...newest first, at most `limit`], "games": n, "players": n, "avg_diff", "avg_diff_pct",
     "beat": n} over every qualifying game, or None when there is none.
    player / players: objects with name, position, team_abbr. logs_by_name: this season's raw logs.
    """
    group = position_group(getattr(player, "position", ""))
    own = _played(logs_by_name.get(player.name), prop_type)
    if not group or len(own) < 1:
        return None
    own_avg = sum(v for _, v in own) / len(own)
    if own_avg <= 0:
        return None
    opp = normalize_team(opponent)

    rows = []
    for other in players:
        if other.name == player.name or position_group(other.position) != group:
            continue
        games = _played(logs_by_name.get(other.name), prop_type)
        if len(games) < MIN_GAMES:
            continue
        season_avg = sum(v for _, v in games) / len(games)
        if abs(season_avg - own_avg) > SIMILAR_RANGE * own_avg:
            continue
        for i, (game, value) in enumerate(games):
            if i < MIN_PRIOR_GAMES or normalize_team(game.get("opponent", "")) != opp:
                continue
            before = sum(v for _, v in games[:i]) / i
            if before <= 0:
                continue
            rows.append({
                "date": game["date"], "player": other.name, "team": other.team_abbr,
                "avg_before": round(before, 1), "result": value,
                "diff": round(value - before, 1), "diff_pct": round((value - before) / before * 100),
            })

    if not rows:
        return None
    rows.sort(key=lambda r: r["date"], reverse=True)
    n = len(rows)
    for r in rows[:limit]:
        d = datetime.date.fromisoformat(r["date"])
        r["date_label"] = f"{d:%b} {d.day}"
    return {
        "rows": rows[:limit],
        "games": n,
        "players": len({r["player"] for r in rows}),
        "avg_diff": round(sum(r["diff"] for r in rows) / n, 1),
        "avg_diff_pct": round(sum((r["result"] - r["avg_before"]) / r["avg_before"] for r in rows) / n * 100),
        "beat": sum(1 for r in rows if r["result"] > r["avg_before"]),
        "group": group,
        "own_avg": round(own_avg, 1),
    }


def _played(games, prop_type: str) -> list:
    """[(game, value)] for games actually played, oldest first."""
    out = []
    for g in sorted(games or [], key=lambda g: g.get("date", "")):
        if (g.get("minutes") or 0) <= 0:
            continue
        v = stat_value(g, prop_type)
        if v is not None:
            out.append((g, v))
    return out
