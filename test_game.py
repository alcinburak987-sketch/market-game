import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import game


def run_game(answers):
    """Play the whole game with prepared answers and return the printed text."""
    output = io.StringIO()
    with patch("builtins.input", side_effect=answers), redirect_stdout(output):
        game.main()
    return output.getvalue()


class GameTest(unittest.TestCase):
    def setUp(self):
        self.prices = {"coffee": 40, "perfume": 250}
        self.stock = {"coffee": 2, "perfume": 0}

        # Use a temporary file so the tests never touch the real best score
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.score_file = Path(folder.name) / "best_score.txt"
        patcher = patch("game.BEST_SCORE_FILE", self.score_file)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_buy_takes_money_and_adds_stock(self):
        money, _ = game.buy(100, self.stock, self.prices, "coffee", 2)
        self.assertEqual(money, 20)
        self.assertEqual(self.stock["coffee"], 4)

    def test_cannot_buy_without_enough_money(self):
        money, _ = game.buy(100, self.stock, self.prices, "perfume", 1)
        self.assertEqual(money, 100)
        self.assertEqual(self.stock["perfume"], 0)

    def test_sell_adds_money_and_removes_stock(self):
        money, _ = game.sell(0, self.stock, self.prices, "coffee", 1)
        self.assertEqual(money, 40)
        self.assertEqual(self.stock["coffee"], 1)

    def test_cannot_sell_more_than_owned(self):
        money, _ = game.sell(0, self.stock, self.prices, "coffee", 3)
        self.assertEqual(money, 0)
        self.assertEqual(self.stock["coffee"], 2)

    def test_total_value_counts_money_and_stock(self):
        self.assertEqual(game.total_value(100, self.stock, self.prices), 180)

    def test_price_never_falls_below_one(self):
        self.assertEqual(game.change_price(1, -90), 1)

    def test_true_rumor_moves_price_as_expected(self):
        with patch("game.random.random", return_value=0):
            self.assertTrue(game.next_day(self.prices, ("", "coffee", 50)))
        self.assertEqual(self.prices["coffee"], 60)

    def test_false_rumor_moves_price_the_other_way(self):
        with patch("game.random.random", return_value=0.99):
            self.assertFalse(game.next_day(self.prices, ("", "coffee", 50)))
        self.assertEqual(self.prices["coffee"], 20)

    def test_interest_is_a_percent_of_the_money(self):
        self.assertEqual(game.nightly_interest(1000), 20)
        self.assertEqual(game.nightly_interest(0), 0)

    def test_game_without_trading_earns_compound_interest(self):
        text = run_game(["Ada"] + ["next"] * game.DAYS)
        self.assertIn("Ada, you finished with 1219 coins.", text)

    def test_wrong_commands_do_not_crash(self):
        wrong = ["", "buy", "buy tea 1", "buy coffee -1", "buy coffee 0", "buy coffee x"]
        text = run_game(["Ada"] + wrong + ["quit"])
        self.assertEqual(text.count("Try:"), len(wrong))
        self.assertIn("Goodbye!", text)

    def test_best_score_is_zero_without_a_usable_file(self):
        self.assertEqual(game.load_best_score(), 0)
        self.score_file.write_text("broken")
        self.assertEqual(game.load_best_score(), 0)

    def test_first_finished_game_saves_the_best_score(self):
        text = run_game(["Ada"] + ["next"] * game.DAYS)
        self.assertIn("New best score!", text)
        self.assertEqual(game.load_best_score(), 1219)

    def test_lower_result_keeps_the_best_score(self):
        game.save_best_score(1800)
        text = run_game(["Ada"] + ["next"] * game.DAYS)
        self.assertIn("The best score is still 1800 coins.", text)
        self.assertEqual(game.load_best_score(), 1800)

    def test_quitting_does_not_save_a_score(self):
        run_game(["Ada", "quit"])
        self.assertFalse(self.score_file.exists())


if __name__ == "__main__":
    unittest.main()
