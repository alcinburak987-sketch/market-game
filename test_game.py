import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from string import Formatter
from unittest.mock import patch

import game
from texts import EVENTS, RUMORS, TEXTS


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
        self.score_file = Path(folder.name) / "best_scores.json"
        # No surprises either, so every result can be predicted
        for name, value in (("BEST_SCORES_FILE", self.score_file), ("EVENT_CHANCE", 0)):
            patcher = patch(f"game.{name}", value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_buy_takes_money_and_adds_stock(self):
        self.assertEqual(game.buy(100, self.stock, self.prices, "coffee", 2), 20)
        self.assertEqual(self.stock["coffee"], 4)

    def test_cannot_buy_without_enough_money(self):
        self.assertIsNone(game.buy(100, self.stock, self.prices, "perfume", 1))
        self.assertEqual(self.stock["perfume"], 0)

    def test_sell_adds_money_and_removes_stock(self):
        self.assertEqual(game.sell(0, self.stock, self.prices, "coffee", 1), 40)
        self.assertEqual(self.stock["coffee"], 1)

    def test_cannot_sell_more_than_owned(self):
        self.assertIsNone(game.sell(0, self.stock, self.prices, "coffee", 3))
        self.assertEqual(self.stock["coffee"], 2)

    def test_total_value_counts_money_and_stock(self):
        self.assertEqual(game.total_value(100, self.stock, self.prices), 180)

    def test_price_never_falls_below_one(self):
        self.assertEqual(game.change_price(1, -90), 1)

    def test_true_rumor_moves_price_as_expected(self):
        with patch("game.random.random", return_value=0):
            self.assertTrue(game.next_day(self.prices, {"product": "coffee", "percent": 50}, 75))
        self.assertEqual(self.prices["coffee"], 60)

    def test_false_rumor_moves_price_the_other_way(self):
        with patch("game.random.random", return_value=0.99):
            self.assertFalse(game.next_day(self.prices, {"product": "coffee", "percent": 50}, 75))
        self.assertEqual(self.prices["coffee"], 20)

    def test_interest_is_a_percent_of_the_money(self):
        self.assertEqual(game.nightly_interest(1000), 20)
        self.assertEqual(game.nightly_interest(0), 0)

    def test_game_without_trading_earns_compound_interest(self):
        text = run_game(["en", "Ada", "normal"] + ["next"] * game.DAYS)
        self.assertIn("Ada, you finished with 1219 coins.", text)

    def test_wrong_commands_do_not_crash(self):
        wrong = ["", "buy", "buy tea 1", "buy coffee -1", "buy coffee 0", "buy coffee x", "next 2"]
        text = run_game(["en", "Ada", "normal"] + wrong + ["quit"])
        self.assertEqual(text.count("Commands:"), len(wrong) + 1)
        self.assertIn("Goodbye!", text)

    def test_failed_trades_keep_the_money(self):
        text = run_game(["en", "Ada", "normal", "buy perfume 5", "sell teddy 1", "buy coffee 1", "quit"])
        self.assertIn("Not enough money: you need 1250 coins.", text)
        self.assertIn("You only have 0 teddy.", text)
        self.assertIn("You bought 1 coffee for 40 coins. Money: 960 coins.", text)

    def test_best_score_is_zero_without_a_usable_file(self):
        self.assertEqual(game.load_best_scores(), {})
        self.score_file.write_text("broken")
        self.assertEqual(game.load_best_scores(), {})

    def test_first_finished_game_saves_the_best_score(self):
        text = run_game(["en", "Ada", "normal"] + ["next"] * game.DAYS)
        self.assertIn("New best score!", text)
        self.assertEqual(game.load_best_scores(), {"normal": 1219})

    def test_lower_result_keeps_the_best_score(self):
        game.save_best_score("normal", 1800)
        text = run_game(["en", "Ada", "normal"] + ["next"] * game.DAYS)
        self.assertIn("The best score is still 1800 coins.", text)
        self.assertEqual(game.load_best_scores(), {"normal": 1800})

    def test_quitting_does_not_save_a_score(self):
        run_game(["en", "Ada", "normal", "quit"])
        self.assertFalse(self.score_file.exists())

    def test_language_is_asked_again_after_a_wrong_answer(self):
        self.assertIn("Pazara hoş geldin!", run_game(["", "de", " TÜRKÇE ", "Ada", "normal", "çık"]))

    def test_whole_game_works_in_turkish(self):
        text = run_game(["tr", "Ada", "normal", "al kahve 2", "sat kahve 2"] + ["devam"] * game.DAYS)
        self.assertIn("2 kahve aldın, 80 para ödedin. Kalan paran: 920.", text)
        self.assertIn("Ada, oyunu 1219 parayla bitirdin.", text)

    def test_turkish_commands_work_with_any_keyboard(self):
        for line in ("al şemsiye 1", "AL ŞEMSİYE 1", "al semsiye 1"):
            self.assertEqual(game.read_command(line, TEXTS["tr"]), ("buy", "umbrella", 1))
        for line in ("çık", "ÇIK", "cik"):
            self.assertEqual(game.read_command(line, TEXTS["tr"])[0], "quit")

    def test_both_languages_have_the_same_texts(self):
        english, turkish = TEXTS["en"], TEXTS["tr"]
        self.assertEqual(english.keys(), turkish.keys())
        for key in english:
            if isinstance(english[key], dict):
                self.assertEqual(english[key].keys(), turkish[key].keys())
            else:
                fields = [
                    {field for _, field, _, _ in Formatter().parse(text[key]) if field}
                    for text in (english, turkish)
                ]
                self.assertEqual(fields[0], fields[1], key)

    def test_every_product_has_a_name_and_every_rumor_a_product(self):
        self.assertEqual(game.START_PRICES.keys(), TEXTS["en"]["products"].keys())
        for rumor in RUMORS:
            self.assertIn(rumor["product"], game.START_PRICES)
            self.assertTrue(rumor["en"] and rumor["tr"])

    def test_event_changes_money_or_stock(self):
        money, amount = game.apply_event({"changes": "money", "amount": 50}, 100, self.stock)
        self.assertEqual((money, amount), (150, 50))
        money, amount = game.apply_event({"changes": "perfume", "amount": 1}, 100, self.stock)
        self.assertEqual((money, amount, self.stock["perfume"]), (100, 1, 1))

    def test_event_never_takes_more_than_the_player_has(self):
        money, amount = game.apply_event({"changes": "money", "amount": -60}, 25, self.stock)
        self.assertEqual((money, amount), (0, 25))
        _, amount = game.apply_event({"changes": "coffee", "amount": -3}, 0, self.stock)
        self.assertEqual((amount, self.stock["coffee"]), (2, 0))

    def test_player_without_anything_gets_only_good_events(self):
        empty = {product: 0 for product in game.START_PRICES}
        events = game.possible_events(0, empty)
        self.assertTrue(events)
        self.assertTrue(all(event["amount"] > 0 for event in events))

    def test_every_event_works_in_both_languages(self):
        for event in EVENTS:
            self.assertIn(event["changes"], ["money", *game.START_PRICES])
            for language in TEXTS:
                self.assertIn("{amount}", event[language])

    def test_events_show_up_in_the_game(self):
        with patch("game.EVENT_CHANCE", 1):
            text = run_game(["tr", "Ada", "normal"] + ["devam"] * game.DAYS)
        self.assertEqual(text.count("Sürpriz!"), game.DAYS)

    def test_each_difficulty_has_its_own_goal_and_best_score(self):
        self.assertEqual(game.DIFFICULTIES.keys(), TEXTS["tr"]["difficulties"].keys())
        for word, goal in (("kolay", 1400), ("NORMAL", 1500), ("zor", 1700)):
            text = run_game(["tr", "Ada", "", "imkansız", word] + ["devam"] * game.DAYS)
            self.assertIn(f"1000 paranı {goal} yapmaya", text)
            self.assertIn("Yeni rekor!", text)
        self.assertEqual(game.load_best_scores(), {"easy": 1219, "normal": 1219, "hard": 1219})

    def test_harder_games_have_fewer_true_rumors(self):
        rumor = {"product": "coffee", "percent": 50}
        with patch("game.random.random", return_value=0.7):
            for difficulty, expected in (("easy", True), ("normal", True), ("hard", False)):
                percent = game.DIFFICULTIES[difficulty]["true_percent"]
                self.assertEqual(game.next_day(self.prices, rumor, percent), expected)

    def test_result_is_compared_with_the_chosen_goal(self):
        with patch("game.INTEREST_PERCENT", 4):  # ten nights turn 1000 coins into 1481
            easy = run_game(["en", "Ada", "easy"] + ["next"] * game.DAYS)
            hard = run_game(["en", "Ada", "hard"] + ["next"] * game.DAYS)
        self.assertIn("You reached the goal!", easy)
        self.assertIn("You missed the goal.", hard)


if __name__ == "__main__":
    unittest.main()
