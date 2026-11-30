"""Similar players: same position, similar average, judged against the average they carried in."""
from __future__ import annotations

import unittest
from types import SimpleNamespace as P

from nba_prop_analyzer.analysis.similar_players import similar_vs_opponent, stat_value


def g(day, opp, pts, minutes=30, reb=5, ast=3):
    return {"date": f"2026-11-{day:02d}", "opponent": opp, "minutes": minutes, "pts": pts, "reb": reb, "ast": ast}


IDENT = lambda t: t  # noqa: E731


class SimilarPlayersTests(unittest.TestCase):
    def setUp(self):
        self.me = P(name="Me", position="PG", team_abbr="AAA")
        self.players = [
            self.me,
            P(name="Guard", position="SG", team_abbr="BBB"),     # similar: guard, ~20 ppg
            P(name="Big", position="C", team_abbr="CCC"),        # wrong position
            P(name="Star", position="PG", team_abbr="DDD"),      # guard but 35 ppg: not similar
        ]
        self.logs = {
            "Me": [g(1, "XXX", 20), g(2, "YYY", 22)],
            "Guard": [g(1, "AAA", 18), g(2, "BBB", 20), g(3, "CCC", 22), g(4, "OPP", 30), g(5, "DDD", 20),
                      g(6, "OPP", 10, minutes=0)],
            "Big": [g(d, "OPP" if d == 5 else "ZZZ", 20) for d in range(1, 8)],
            "Star": [g(d, "OPP" if d == 5 else "ZZZ", 35) for d in range(1, 8)],
        }

    def test_only_same_position_and_similar_average_count(self):
        out = similar_vs_opponent(self.me, "OPP", "points", self.players, self.logs, IDENT)
        self.assertEqual([r["player"] for r in out["rows"]], ["Guard"])
        row = out["rows"][0]
        self.assertEqual(row["avg_before"], 20.0)   # 18, 20, 22 before that night
        self.assertEqual(row["result"], 30)
        self.assertEqual(row["diff_pct"], 50)
        self.assertEqual((out["games"], out["beat"]), (1, 1))

    def test_a_game_without_enough_earlier_games_is_skipped(self):
        self.logs["Guard"][0]["opponent"] = "OPP"   # his first game: no average going in
        out = similar_vs_opponent(self.me, "OPP", "points", self.players, self.logs, IDENT)
        self.assertEqual(out["games"], 1)

    def test_nothing_against_the_opponent_returns_none(self):
        self.assertIsNone(similar_vs_opponent(self.me, "NOPE", "points", self.players, self.logs, IDENT))

    def test_combo_props_add_their_parts(self):
        self.assertEqual(stat_value(g(1, "X", 20, reb=7, ast=4), "pra"), 31)
        self.assertIsNone(stat_value({"pts": 3}, "rebounds"))


if __name__ == "__main__":
    unittest.main()
