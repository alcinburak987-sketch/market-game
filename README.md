# Market Game

A small text game in Python. Buy and sell coffee, perfume, umbrellas
and teddy bears, and turn 1000 coins into 1500 in 10 days.
Play in English or Turkish: the game asks at the start.

Every day brings a rumor about one product. If it is true, tomorrow's price moves
the way you expect. One in four rumors is false, and then the price moves the other way.

Money you do not spend earns 2% interest every night, so every purchase is a choice
between a safe gain and a risky one. On some nights a surprise event happens, good or bad.

## Play

```
py game.py
```

On Windows you can also double-click `play.bat`.

Commands: `buy coffee 2`, `sell coffee 1`, `next`, `quit`
(in Turkish: `al kahve 2`, `sat kahve 1`, `devam`, `çık`)

Your best score is saved in `best_score.txt` next to the game.

## Test

```
py -m unittest
```

Python 3, no extra packages. Developed with an AI coding assistant.
