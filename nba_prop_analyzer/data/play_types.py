"""
How each player gets his shots, by play type, from databallr (Synergy play-type tracking).

databallr groups Synergy's play types into four buckets:
  creation    isolation, pick-and-roll ball handler, post-up
  spacing     spot-ups and other catch-and-shoot looks  (databallr's field prefix: "shooting")
  transition  transition
  finishing   cuts, roll man, putbacks, misc            (databallr's field prefix: "ee")
For each: true shot attempts per 100 possessions, true shooting %, and true shooting relative to
league average. Fetched by the daily refresh into the snapshot (play_types.json), never at page load.
"""
from __future__ import annotations

import time

import requests

from ..config import CURRENT_SEASON_YEAR, REQUEST_HEADERS

URL = "https://api.databallr.com/v1/nba/players/stats/advanced"
BUCKETS = (("creation", "creation"), ("spacing", "shooting"), ("transition", "transition"), ("finishing", "ee"))


def _num(row: dict, key: str) -> float:
    try:
        return float(row.get(key) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def parse_row(row: dict) -> dict:
    """One databallr row -> {"games": n, "team": abbr, bucket: {"tsa100", "ts", "rts"}, ...}."""
    out = {"games": int(_num(row, "GamesPlayed")), "team": row.get("TeamAbbreviation", "")}
    for bucket, field in BUCKETS:
        out[bucket] = {
            "tsa100": round(_num(row, f"final_{field}_TSA100"), 2),
            "ts": round(_num(row, f"final_{field}_TS"), 3),
            "rts": round(_num(row, f"final_{field}_rTS"), 3),
        }
    return out


def fetch_play_types(season_year: int = CURRENT_SEASON_YEAR, attempts: int = 3) -> dict:
    """{player name: parse_row(...)} for every player databallr lists this season."""
    last = None
    for attempt in range(attempts):
        try:
            resp = requests.get(URL, params={"season": season_year}, headers=REQUEST_HEADERS, timeout=60)
            resp.raise_for_status()
            rows = resp.json()
            if not isinstance(rows, list):
                raise ValueError("unexpected databallr response shape")
            return {r["Name"]: parse_row(r) for r in rows if r.get("Name")}
        except Exception as e:  # the endpoint has answered 503 now and then
            last = e
            time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"play types fetch failed after {attempts} attempts: {last}")
