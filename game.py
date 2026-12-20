"""Market Game: buy and sell everyday products before the prices change."""
import random
from pathlib import Path

BEST_SCORE_FILE = Path(__file__).with_name("best_score.txt")

START_MONEY = 1000
GOAL = 1500
DAYS = 10
INTEREST_PERCENT = 2  # the bank pays this every night on unspent money

START_PRICES = {"coffee": 40, "perfume": 250, "umbrella": 90, "teddy": 60}

# Each rumor: text, product, expected price change in percent
RUMORS = [
    ("Heavy rain is expected this week.", "umbrella", 30),
    ("The sky will be clear for days.", "umbrella", -25),
    ("The coffee harvest was bad this year.", "coffee", 35),
    ("A new coffee shop is giving away free drinks.", "coffee", -20),
    ("A cold winter is coming and everyone wants hot coffee.", "coffee", 20),
    ("Young people are switching from coffee to tea.", "coffee", -25),
    ("A famous singer loves this perfume.", "perfume", 25),
    ("Cheap copies of the perfume are everywhere.", "perfume", -30),
    ("Teddy bears are this year's favorite gift.", "teddy", 30),
    ("Children only want video games now.", "teddy", -25),
]
RUMOR_IS_TRUE = 0.75  # 3 out of 4 rumors turn out to be true


def change_price(price, percent):
    """Return the price after a percent change, never below 1 coin."""
    return max(1, round(price * (1 + percent / 100)))


def buy(money, stock, prices, product, amount):
    """Buy products if there is enough money. Return the money left and a message."""
    cost = prices[product] * amount
    if cost > money:
        return money, f"Not enough money: you need {cost} coins."
    stock[product] += amount
    return money - cost, f"You bought {amount} {product} for {cost} coins."


def sell(money, stock, prices, product, amount):
    """Sell products if the player owns them. Return the new money and a message."""
    if amount > stock[product]:
        return money, f"You only have {stock[product]} {product}."
    income = prices[product] * amount
    stock[product] -= amount
    return money + income, f"You sold {amount} {product} for {income} coins."


def nightly_interest(money):
    """Return the interest the bank pays for one night."""
    return round(money * INTEREST_PERCENT / 100)


def total_value(money, stock, prices):
    """Return the money plus the value of everything the player owns."""
    return money + sum(prices[product] * stock[product] for product in stock)


def next_day(prices, rumor):
    """Change the prices for the next day. Return True if the rumor was true."""
    _, rumor_product, percent = rumor
    is_true = random.random() < RUMOR_IS_TRUE
    for product in prices:
        if product == rumor_product:
            change = percent if is_true else -percent
        else:
            change = random.randint(-5, 5)
        prices[product] = change_price(prices[product], change)
    return is_true


def load_best_score():
    """Return the saved best score, or 0 if there is none yet."""
    try:
        return int(BEST_SCORE_FILE.read_text())
    except (FileNotFoundError, ValueError):
        return 0


def save_best_score(score):
    """Write the best score to a file so it is kept after the game closes."""
    BEST_SCORE_FILE.write_text(str(score))


def show_day(day, money, stock, prices, rumor):
    """Print everything the player needs to decide."""
    print(f"\n--- Day {day} of {DAYS} ---")
    print("Rumor:", rumor[0])
    for product in prices:
        print(f"  {product:<10} {prices[product]:>4} coins   you have {stock[product]}")
    print(f"Money: {money} coins   Total: {total_value(money, stock, prices)} coins")


def play_day(money, stock, prices):
    """Let the player trade until the day ends. Return the money, or None to quit."""
    while True:
        words = input("> ").lower().split()
        if words == ["next"]:
            return money
        if words == ["quit"]:
            return None
        if (
            len(words) == 3
            and words[0] in ("buy", "sell")
            and words[1] in prices
            and words[2].isdecimal()
            and int(words[2]) > 0
        ):
            action = buy if words[0] == "buy" else sell
            money, message = action(money, stock, prices, words[1], int(words[2]))
            print(f"{message} Money: {money} coins.")
        else:
            print("Try: buy coffee 2, sell coffee 1, next, quit")


def main():
    print("Welcome to the market!")
    name = input("What is your name? ")
    print(f"Hello {name}! Turn {START_MONEY} coins into {GOAL} in {DAYS} days.")
    best = load_best_score()
    if best > 0:
        print(f"Best score so far: {best} coins.")
    print("Today's rumor changes tomorrow's price, but some rumors are false.")
    print(f"Money you do not spend earns {INTEREST_PERCENT}% interest every night.")
    print("Commands: buy coffee 2, sell coffee 1, next, quit")

    money = START_MONEY
    prices = START_PRICES.copy()
    stock = {product: 0 for product in prices}

    for day in range(1, DAYS + 1):
        rumor = random.choice(RUMORS)
        show_day(day, money, stock, prices, rumor)
        money = play_day(money, stock, prices)
        if money is None:
            print("Goodbye!")
            return
        if next_day(prices, rumor):
            print("The rumor was true!")
        else:
            print("The rumor was false!")
        interest = nightly_interest(money)
        money += interest
        print(f"The bank paid you {interest} coins of interest.")

    result = total_value(money, stock, prices)
    print(f"\n{name}, you finished with {result} coins.")
    print("You reached the goal!" if result >= GOAL else "You missed the goal. Try again!")
    if result > best:
        save_best_score(result)
        print("New best score!")
    else:
        print(f"The best score is still {best} coins.")


if __name__ == "__main__":
    main()
