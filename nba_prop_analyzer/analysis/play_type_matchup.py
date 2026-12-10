"""
How a player scores, set against how tonight's opponent defends that kind of play.

The player side is databallr's Synergy play-type buckets (data/play_types.py). Team defense is not
published by play type, so each bucket is matched with the closest thing the opponent table does
carry, and the page names exactly which number it is:
  creation   (iso, PnR handler, post-up)  <- unassisted points allowed per game (self-created shots)
  spacing    (spot-ups, catch-and-shoot)  <- assisted three-point points allowed per game
  finishing  (cuts, rolls, putbacks)      <- assisted two-point points allowed per game
  transition                              <- no team number: shown without a rank
Rank 1 = allows the most of the 30 teams (the friendliest matchup for that play type).
"""
from __future__ import annotations

import unicodedata

LABELS = {"creation": "Creation", "spacing": "Spot-up and catch", "transition": "Transition", "finishing": "Finishing"}
WHAT = {"creation": "Isolation, pick-and-roll ball handler, post-ups",
        "spacing": "Spot-ups and catch-and-shoot",
        "transition": "Fast breaks",
        "finishing": "Cuts, rolls to the rim, putbacks"}
DEFENSE = {
    "creation": ("unassisted points allowed", ("PtsUnassisted2s", "PtsUnassisted3s")),
    "spacing": ("assisted 3-point points allowed", ("PtsAssisted3s",)),
    "finishing": ("assisted 2-point points allowed", ("PtsAssisted2s",)),
}
_SUFFIXES = ("jr", "sr", "ii", "iii", "iv")


def match_key(name: str) -> str:
    """Name key that ignores accents, punctuation and Jr./II/III, which the two sources spell differently."""
    plain = "".join(c for c in unicodedata.normalize("NFKD", name or "") if not unicodedata.combining(c))
    plain = plain.lower().replace(".", "").replace("'", "")
    words = "".join(c if c.isalnum() or c.isspace() else " " for c in plain).split()
    while words and words[-1] in _SUFFIXES:
        words.pop()
    return "".join(words)


MIN_SHARE = 0.03          # buckets under 3% of a player's shots are left out
MIN_GAMES = 3


def defense_table(team_stats_raw: dict, normalize_team) -> dict:
    """{bucket: {team: {"per_game", "rank"}}} from the snapshot's databallr opponent table."""
    rows = (team_stats_raw or {}).get("opponent", {}).get("team_data", [])
    out = {}
    for bucket, (_, fields) in DEFENSE.items():
        per_game = {}
        for r in rows:
            abbr = normalize_team(r.get("TeamAbbreviation", ""))
            gp = r.get("GamesPlayed") or 0
            if abbr and gp:
                per_game[abbr] = sum(r.get(f) or 0 for f in fields) / gp
        ordered = sorted(per_game, key=lambda t: per_game[t], reverse=True)
        out[bucket] = {t: {"per_game": round(per_game[t], 1), "rank": i + 1, "of": len(ordered)}
                       for i, t in enumerate(ordered)}
    return out


def play_type_matchup(profile: dict | None, opponent: str, defense: dict, normalize_team):
    """
    Rows for the result screen, biggest share of the player's shots first, or None without data.
    Each row: bucket, label, what, share (of his true shot attempts), ts, rts, and for the defense
    side measure, per_game, rank, of (or None for transition).
    """
    if not profile or profile.get("games", 0) < MIN_GAMES:
        return None
    total = sum(profile[b]["tsa100"] for b in LABELS if b in profile)
    if total <= 0:
        return None
    opp = normalize_team(opponent)
    rows = []
    for bucket in LABELS:
        p = profile.get(bucket) or {}
        share = p.get("tsa100", 0) / total
        if share < MIN_SHARE:
            continue
        d = (defense.get(bucket) or {}).get(opp) if bucket in DEFENSE else None
        rows.append({
            "bucket": bucket, "label": LABELS[bucket], "what": WHAT[bucket],
            "share": round(share * 100), "ts": round(p.get("ts", 0) * 100, 1), "rts": round(p.get("rts", 0) * 100, 1),
            "measure": DEFENSE[bucket][0] if d else None,
            "per_game": d["per_game"] if d else None, "rank": d["rank"] if d else None, "of": d["of"] if d else None,
        })
    rows.sort(key=lambda r: r["share"], reverse=True)
    return rows or None
