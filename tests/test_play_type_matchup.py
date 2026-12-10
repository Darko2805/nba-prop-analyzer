"""Play types: the player's mix, matched with the opponent's closest defensive number and ranked."""
from __future__ import annotations

import unittest

from nba_prop_analyzer.analysis.play_type_matchup import defense_table, play_type_matchup
from nba_prop_analyzer.data.play_types import parse_row

IDENT = lambda t: t  # noqa: E731


def team(abbr, unast2, unast3, ast3, ast2, gp=10):
    return {"TeamAbbreviation": abbr, "GamesPlayed": gp, "PtsUnassisted2s": unast2, "PtsUnassisted3s": unast3,
            "PtsAssisted3s": ast3, "PtsAssisted2s": ast2}


RAW = {"opponent": {"team_data": [team("AAA", 200, 100, 300, 300), team("BBB", 150, 50, 400, 200),
                                  team("CCC", 100, 50, 200, 350)]}}


class PlayTypeTests(unittest.TestCase):
    def test_defense_rank_one_allows_the_most(self):
        d = defense_table(RAW, IDENT)
        self.assertEqual(d["creation"]["AAA"], {"per_game": 30.0, "rank": 1, "of": 3})
        self.assertEqual(d["spacing"]["BBB"]["rank"], 1)
        self.assertEqual(d["finishing"]["CCC"]["rank"], 1)

    def test_rows_follow_the_players_mix_and_skip_tiny_buckets(self):
        profile = parse_row({"GamesPlayed": 20, "TeamAbbreviation": "OKC",
                             "final_creation_TSA100": 24.0, "final_creation_TS": 0.53, "final_creation_rTS": 0.007,
                             "final_shooting_TSA100": 6.0, "final_shooting_TS": 0.5, "final_shooting_rTS": -0.04,
                             "final_transition_TSA100": 9.5, "final_transition_TS": 0.7, "final_transition_rTS": 0.08,
                             "final_ee_TSA100": 0.5, "final_ee_TS": 0.6, "final_ee_rTS": 0.0})
        rows = play_type_matchup(profile, "BBB", defense_table(RAW, IDENT), IDENT)
        self.assertEqual([r["bucket"] for r in rows], ["creation", "transition", "spacing"])  # finishing is 1%
        self.assertEqual(rows[0]["share"], 60)
        self.assertEqual(rows[0]["rank"], 2)
        self.assertIsNone(rows[1]["rank"])  # transition: no team number
        self.assertEqual(rows[0]["rts"], 0.7)

    def test_names_match_across_suffixes_and_accents(self):
        from nba_prop_analyzer.analysis.play_type_matchup import match_key
        self.assertEqual(match_key("Robert Williams III"), match_key("Robert Williams"))
        self.assertEqual(match_key("Luka Dončić"), match_key("Luka Doncic"))
        self.assertEqual(match_key("De'Aaron Fox"), match_key("DeAaron Fox"))
        self.assertNotEqual(match_key("Jaren Jackson Jr."), match_key("Jalen Jackson"))

    def test_too_few_games_gives_nothing(self):
        self.assertIsNone(play_type_matchup({"games": 1}, "AAA", {}, IDENT))


if __name__ == "__main__":
    unittest.main()
