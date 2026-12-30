"""Offline correctness checks. Generated test positions never become research data."""

import io
import random
import unittest

import chess
import chess.engine
import chess.pgn

from research_core import choose_position, inspect_game, rating_tier, read_complete_game


def legal_test_game(plies=52):
    for seed in range(100):
        rng = random.Random(seed)
        game = chess.pgn.Game()
        game.headers.update({
            "Event": "Rated Rapid game", "Site": "https://lichess.org/AbCdEf12",
            "White": "TestWhite", "Black": "TestBlack", "WhiteElo": "1200",
            "BlackElo": "1400", "TimeControl": "600+0", "Result": "1-0",
        })
        board, node = game.board(), game
        for _ in range(plies):
            if board.is_game_over():
                break
            move = rng.choice(list(board.legal_moves))
            node = node.add_main_variation(move)
            board.push(move)
        if len(list(game.mainline_moves())) == plies:
            return game
    raise AssertionError("Could not generate the offline test fixture.")


class ResearchRulesTest(unittest.TestCase):
    def test_nonoverlapping_rating_boundaries(self):
        self.assertEqual(rating_tier(1299.5), "1000_to_below_1300")
        self.assertEqual(rating_tier(1300), "1300_to_below_1600")
        self.assertEqual(rating_tier(2200), "2200_to_below_2500")
        with self.assertRaises(ValueError):
            rating_tier(2500)

    def test_truncated_movetext_is_rejected_even_with_result_header(self):
        text = str(legal_test_game())
        game, result = read_complete_game(io.StringIO(text))
        self.assertEqual(result, "1-0")
        self.assertEqual(inspect_game(game, result, set(), set())["result"], "1-0")
        truncated = text.rsplit("1-0", 1)[0]
        partial, result = read_complete_game(io.StringIO(truncated))
        self.assertEqual(partial.headers["Result"], "1-0")
        self.assertIsNone(result)
        with self.assertRaisesRegex(ValueError, "incomplete"):
            inspect_game(partial, result, set(), set())

    def test_position_has_later_move_and_only_earlier_history(self):
        game = legal_test_game(42)
        move, board = choose_position(game, random.Random(2026))
        self.assertEqual(move, 20)
        self.assertEqual(len(board.move_stack), 40)
        self.assertEqual(board.turn, chess.WHITE)
        with self.assertRaisesRegex(ValueError, "no_eligible_position"):
            choose_position(legal_test_game(40), random.Random(2026))

    def test_bot_duplicate_and_repeated_accounts_are_excluded(self):
        game = legal_test_game()
        with self.assertRaisesRegex(ValueError, "reused_account"):
            inspect_game(game, "1-0", set(), {"testwhite"})
        with self.assertRaisesRegex(ValueError, "duplicate_game"):
            inspect_game(game, "1-0", {"AbCdEf12"}, set())
        game.headers["BlackTitle"] = "BOT"
        with self.assertRaisesRegex(ValueError, "bot_account"):
            inspect_game(game, "1-0", set(), set())

    def test_wrong_time_control_and_rating_are_excluded(self):
        game = legal_test_game()
        game.headers["TimeControl"] = "600+5"
        with self.assertRaisesRegex(ValueError, "wrong_time_control"):
            inspect_game(game, "1-0", set(), set())
        game.headers["TimeControl"] = "600+0"
        game.headers["WhiteElo"] = "2500"
        with self.assertRaisesRegex(ValueError, "rating_out_of_range"):
            inspect_game(game, "1-0", set(), set())

    def test_negative_black_score_becomes_positive_white_score(self):
        score = chess.engine.PovScore(chess.engine.Cp(-50), chess.BLACK)
        self.assertEqual(score.pov(chess.WHITE).score(), 50)


if __name__ == "__main__":
    unittest.main(verbosity=2)
