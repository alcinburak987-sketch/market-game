# Market Game

[![Tests](https://github.com/alcinburak987-sketch/market-game/actions/workflows/tests.yml/badge.svg)](https://github.com/alcinburak987-sketch/market-game/actions/workflows/tests.yml)

A small text game in Python. Buy and sell coffee, perfume, umbrellas
and teddy bears, and grow your 1000 coins in 10 days.
Play in English or Turkish: the game asks at the start.

There is also a [Unity version with buttons](https://github.com/alcinburak987-sketch/market-game-unity),
written in C# with the same rules.

Every day brings a rumor about one product. If it is true, tomorrow's price moves
the way you expect. If it is false, the price moves the other way.

| Difficulty | Goal | True rumors |
|---|---|---|
| easy | 1400 coins | 85% |
| normal | 1500 coins | 75% |
| hard | 1700 coins | 65% |

Money you do not spend earns 2% interest every night, so every purchase is a choice
between a safe gain and a risky one. On some nights a surprise event happens, good or bad.

## Play

```
py game.py
```

On Windows you can also double-click `play.bat`.

Commands: `buy coffee 2`, `sell coffee 1`, `next`, `quit`
(in Turkish: `al kahve 2`, `sat kahve 1`, `devam`, `çık`)

Your best score for each difficulty is saved in `best_scores.json` next to the game.

## Test

```
py -m unittest
```

Python 3, no extra packages. Developed with an AI coding assistant.
