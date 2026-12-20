"""Market Game: buy and sell everyday products before the prices change."""
import json
import random
from pathlib import Path

from texts import EVENTS, RUMORS, TEXTS

BEST_SCORES_FILE = Path(__file__).with_name("best_scores.json")

START_MONEY = 1000
DAYS = 10
INTEREST_PERCENT = 2  # the bank pays this every night on unspent money

START_PRICES = {"coffee": 40, "perfume": 250, "umbrella": 90, "teddy": 60}

# A harder game has a higher goal and fewer true rumors
DIFFICULTIES = {
    "easy": {"goal": 1400, "true_percent": 85},
    "normal": {"goal": 1500, "true_percent": 75},
    "hard": {"goal": 1700, "true_percent": 65},
}
EVENT_CHANCE = 0.3  # a surprise happens on about 3 out of 10 nights


def change_price(price, percent):
    """Return the price after a percent change, never below 1 coin."""
    return max(1, round(price * (1 + percent / 100)))


def buy(money, stock, prices, product, amount):
    """Buy products. Return the money left, or None if there is not enough."""
    cost = prices[product] * amount
    if cost > money:
        return None
    stock[product] += amount
    return money - cost


def sell(money, stock, prices, product, amount):
    """Sell products. Return the new money, or None if the player owns too few."""
    if amount > stock[product]:
        return None
    stock[product] -= amount
    return money + prices[product] * amount


def nightly_interest(money):
    """Return the interest the bank pays for one night."""
    return round(money * INTEREST_PERCENT / 100)


def total_value(money, stock, prices):
    """Return the money plus the value of everything the player owns."""
    return money + sum(prices[product] * stock[product] for product in stock)


def next_day(prices, rumor, true_percent):
    """Change the prices for the next day. Return True if the rumor was true."""
    is_true = random.random() < true_percent / 100
    for product in prices:
        if product == rumor["product"]:
            change = rumor["percent"] if is_true else -rumor["percent"]
        else:
            change = random.randint(-5, 5)
        prices[product] = change_price(prices[product], change)
    return is_true


def possible_events(money, stock):
    """Return the events that can happen: nobody can lose what they do not have."""
    owned = {"money": money, **stock}
    return [event for event in EVENTS if event["amount"] > 0 or owned[event["changes"]] > 0]


def apply_event(event, money, stock):
    """Apply a surprise event. Return the new money and how much was won or lost."""
    target = event["changes"]
    owned = money if target == "money" else stock[target]
    change = max(event["amount"], -owned)  # never go below zero
    if target == "money":
        money += change
    else:
        stock[target] += change
    return money, abs(change)


def load_best_scores():
    """Return the saved best score of each difficulty, or {} if there are none yet."""
    try:
        return json.loads(BEST_SCORES_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return {}


def save_best_score(difficulty, score):
    """Write the new best score to a file so it is kept after the game closes."""
    BEST_SCORES_FILE.write_text(json.dumps({**load_best_scores(), difficulty: score}))


def simplify(text):
    """Return lowercase text without Turkish letters, so ŞEMSİYE and semsiye match."""
    return text.replace("İ", "i").lower().translate(str.maketrans("çğıöşü", "cgiosu"))


def ask_language():
    """Ask until the player picks a language. Return "tr" or "en"."""
    while True:
        answer = simplify(input("Türkçe / English? (tr/en) ").strip())
        if answer in ("tr", "turkce"):
            return "tr"
        if answer in ("en", "english"):
            return "en"


def ask_difficulty(text):
    """Ask until the player picks a difficulty. Return "easy", "normal" or "hard"."""
    names = {simplify(word): name for name, word in text["difficulties"].items()}
    while True:
        answer = simplify(input(text["ask_difficulty"]).strip())
        if answer in names:
            return names[answer]


def read_command(line, text):
    """Turn a typed line into (command, product, amount), or None if it is wrong."""
    commands = {simplify(word): command for command, word in text["commands"].items()}
    products = {simplify(word): product for product, word in text["products"].items()}
    words = simplify(line).split()
    if len(words) == 1 and commands.get(words[0]) in ("next", "quit"):
        return commands[words[0]], None, None
    if (
        len(words) == 3
        and commands.get(words[0]) in ("buy", "sell")
        and words[1] in products
        and words[2].isdecimal()
        and int(words[2]) > 0
    ):
        return commands[words[0]], products[words[1]], int(words[2])
    return None


def show_day(day, money, stock, prices, rumor_text, text):
    """Print everything the player needs to decide."""
    print()
    print(text["day"].format(day=day, days=DAYS))
    print(text["rumor"].format(rumor=rumor_text))
    for product in prices:
        print(text["price"].format(
            product=text["products"][product], price=prices[product], amount=stock[product]
        ))
    print(text["money"].format(money=money, total=total_value(money, stock, prices)))


def play_day(money, stock, prices, text):
    """Let the player trade until the day ends. Return the money, or None to quit."""
    while True:
        command = read_command(input("> "), text)
        if command is None:
            print(text["help"])
            continue
        action, product, amount = command
        if action == "next":
            return money
        if action == "quit":
            return None

        if action == "buy":
            new_money = buy(money, stock, prices, product, amount)
            message = text["no_money"] if new_money is None else text["bought"]
        else:
            new_money = sell(money, stock, prices, product, amount)
            message = text["no_stock"] if new_money is None else text["sold"]
        if new_money is not None:
            money = new_money
        print(message.format(
            amount=amount,
            product=text["products"][product],
            coins=prices[product] * amount,
            money=money,
            owned=stock[product],
        ))


def main():
    language = ask_language()
    text = TEXTS[language]
    print(text["welcome"])
    name = input(text["ask_name"])
    difficulty = ask_difficulty(text)
    goal = DIFFICULTIES[difficulty]["goal"]
    true_percent = DIFFICULTIES[difficulty]["true_percent"]
    print(text["goal"].format(name=name, start=START_MONEY, goal=goal, days=DAYS))
    best = load_best_scores().get(difficulty, 0)
    if best > 0:
        print(text["best"].format(difficulty=text["difficulties"][difficulty], best=best))
    print(text["rule_rumor"].format(percent=true_percent))
    print(text["rule_bank"].format(percent=INTEREST_PERCENT))
    print(text["help"])

    money = START_MONEY
    prices = START_PRICES.copy()
    stock = {product: 0 for product in prices}

    for day in range(1, DAYS + 1):
        rumor = random.choice(RUMORS)
        show_day(day, money, stock, prices, rumor[language], text)
        money = play_day(money, stock, prices, text)
        if money is None:
            print(text["bye"])
            return
        rumor_was_true = next_day(prices, rumor, true_percent)
        print(text["rumor_true"] if rumor_was_true else text["rumor_false"])
        interest = nightly_interest(money)
        money += interest
        print(text["interest"].format(interest=interest))
        if random.random() < EVENT_CHANCE:
            event = random.choice(possible_events(money, stock))
            money, amount = apply_event(event, money, stock)
            print(text["surprise"].format(event=event[language].format(amount=amount)))

    result = total_value(money, stock, prices)
    print()
    print(text["result"].format(name=name, result=result))
    print(text["won"] if result >= goal else text["lost"])
    if result > best:
        save_best_score(difficulty, result)
        print(text["new_best"])
    else:
        print(text["old_best"].format(best=best))


if __name__ == "__main__":
    main()
